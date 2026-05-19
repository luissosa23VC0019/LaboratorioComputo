from pathlib import Path
import os
import re
import subprocess
import sys
import traceback


ROOT = Path(__file__).resolve().parent.parent
ENV_PATH = ROOT / ".env"
LOG_DIR = ROOT.parent / "logs"
LOG_PATH = LOG_DIR / "configure_xampp.log"

DEFAULT_ENV = {
    "MYSQL_HOST": "127.0.0.1",
    "MYSQL_USER": "root",
    "MYSQL_PASSWORD": "",
    "MYSQL_DB": "laboratorio",
    "MYSQL_PORT": "3307",
    "XAMPP_ROOT": r"C:\xampp",
}


def log(message):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(message + "\n")


def unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return value[1:-1]
    return value


def load_env(path):
    if not path.exists():
        return [], {}

    lines = path.read_text(encoding="utf-8").splitlines()
    values = {}

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        values[key.strip()] = unquote(value)

    return lines, values


def save_env(path, lines, updates):
    seen = set()
    output = []

    for raw_line in lines:
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            output.append(raw_line)
            continue

        key = line.split("=", 1)[0].strip()
        if key in updates:
            output.append(f"{key}={updates[key]}")
            seen.add(key)
        else:
            output.append(raw_line)

    if output and output[-1].strip():
        output.append("")

    for key, value in updates.items():
        if key not in seen:
            output.append(f"{key}={value}")

    path.write_text("\n".join(output) + "\n", encoding="utf-8")


def is_valid_port(value):
    if not str(value).isdigit():
        return False

    port = int(value)
    return 1 <= port <= 65535


def normalize_root(value):
    if not value:
        return None

    return Path(unquote(value).strip().rstrip("\\/"))


def looks_like_xampp_root(path):
    if not path:
        return False

    return (
        (path / "mysql" / "bin" / "my.ini").exists()
        or (path / "xampp-control.ini").exists()
        or (path / "mysql_start.bat").exists()
        or (path / "xampp_start.exe").exists()
    )


def xampp_roots_from_services():
    roots = []

    for service in ("mysql", "mariadb"):
        try:
            result = subprocess.run(
                ["sc.exe", "qc", service],
                capture_output=True,
                text=True,
                timeout=5,
                check=False,
            )
        except Exception:
            continue

        text = (result.stdout or "") + "\n" + (result.stderr or "")
        matches = re.findall(
            r"([A-Za-z]:\\[^\"\r\n]*?xampp)\\mysql\\bin\\mysqld(?:\.exe)?",
            text,
            flags=re.IGNORECASE,
        )

        for match in matches:
            roots.append(Path(match))

    return roots


def candidate_roots(env):
    candidates = []

    for value in (env.get("XAMPP_ROOT"), os.environ.get("XAMPP_ROOT")):
        root = normalize_root(value)
        if root:
            candidates.append(root)

    candidates.extend(xampp_roots_from_services())

    for drive in "CDEFGHIJKLMNOPQRSTUVWXYZ":
        candidates.append(Path(f"{drive}:\\xampp"))
        candidates.append(Path(f"{drive}:\\XAMPP"))

    seen = set()
    unique = []
    for candidate in candidates:
        key = str(candidate).lower()
        if key not in seen:
            seen.add(key)
            unique.append(candidate)

    return unique


def parse_port_directives(path, preferred_sections):
    if not path.exists():
        return None

    current_section = ""
    found = []
    section_pattern = re.compile(r"^\s*\[([^\]]+)\]\s*$")
    port_pattern = re.compile(r"^\s*port\s*=\s*([0-9]+)\b", re.IGNORECASE)

    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue

        section_match = section_pattern.match(line)
        if section_match:
            current_section = section_match.group(1).strip().lower()
            continue

        port_match = port_pattern.match(line)
        if port_match and is_valid_port(port_match.group(1)):
            found.append((current_section, port_match.group(1)))

    for section in preferred_sections:
        section = section.lower()
        for found_section, port in found:
            if found_section == section:
                return port

    return found[0][1] if found else None


def parse_xampp_control_port(path, key_name):
    if not path.exists():
        return None

    current_section = ""
    section_pattern = re.compile(r"^\s*\[([^\]]+)\]\s*$")
    value_pattern = re.compile(r"^\s*([^=]+?)\s*=\s*([0-9]+)\s*$")

    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue

        section_match = section_pattern.match(line)
        if section_match:
            current_section = section_match.group(1).strip().lower()
            continue

        if current_section != "serviceports":
            continue

        value_match = value_pattern.match(line)
        if not value_match:
            continue

        key = value_match.group(1).strip().lower()
        port = value_match.group(2)
        if key == key_name.lower() and is_valid_port(port):
            return port

    return None


def parse_apache_port(path, default):
    if not path.exists():
        return None

    listen_pattern = re.compile(r"^\s*Listen\s+(?:[^\s:]+:)?([0-9]+)\b", re.IGNORECASE)

    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue

        match = listen_pattern.match(line)
        if match and is_valid_port(match.group(1)):
            return match.group(1)

    return default


def detect_xampp(env):
    for root in candidate_roots(env):
        if looks_like_xampp_root(root):
            return root
    return None


def detect_ports(xampp_root):
    mysql_ini = xampp_root / "mysql" / "bin" / "my.ini"
    control_ini = xampp_root / "xampp-control.ini"
    httpd_conf = xampp_root / "apache" / "conf" / "httpd.conf"
    ssl_conf = xampp_root / "apache" / "conf" / "extra" / "httpd-ssl.conf"

    mysql_port = (
        parse_port_directives(mysql_ini, ("mysqld", "server", "client"))
        or parse_xampp_control_port(control_ini, "MySQL")
    )
    apache_port = (
        parse_apache_port(httpd_conf, None)
        or parse_xampp_control_port(control_ini, "Apache")
    )
    apache_ssl_port = (
        parse_apache_port(ssl_conf, None)
        or parse_xampp_control_port(control_ini, "ApacheSSL")
    )

    return mysql_port, apache_port, apache_ssl_port


def configure_environment():
    lines, env = load_env(ENV_PATH)
    merged_env = {**DEFAULT_ENV, **env}

    xampp_root = detect_xampp(merged_env)
    updates = {
        "MYSQL_HOST": merged_env.get("MYSQL_HOST", DEFAULT_ENV["MYSQL_HOST"]) or DEFAULT_ENV["MYSQL_HOST"],
        "MYSQL_USER": merged_env.get("MYSQL_USER", DEFAULT_ENV["MYSQL_USER"]),
        "MYSQL_PASSWORD": merged_env.get("MYSQL_PASSWORD", DEFAULT_ENV["MYSQL_PASSWORD"]),
        "MYSQL_DB": merged_env.get("MYSQL_DB", DEFAULT_ENV["MYSQL_DB"]) or DEFAULT_ENV["MYSQL_DB"],
    }

    if xampp_root:
        mysql_port, apache_port, apache_ssl_port = detect_ports(xampp_root)
        mysql_port = mysql_port or merged_env.get("MYSQL_PORT") or DEFAULT_ENV["MYSQL_PORT"]

        updates["MYSQL_PORT"] = mysql_port
        updates["XAMPP_ROOT"] = str(xampp_root)

        log("XAMPP detectado: " + str(xampp_root))
        log("Puerto MySQL detectado: " + mysql_port)
        if apache_port:
            log("Puerto Apache detectado: " + apache_port)
        if apache_ssl_port:
            log("Puerto Apache SSL detectado: " + apache_ssl_port)
    else:
        updates["MYSQL_PORT"] = merged_env.get("MYSQL_PORT") or DEFAULT_ENV["MYSQL_PORT"]
        updates["XAMPP_ROOT"] = merged_env.get("XAMPP_ROOT") or DEFAULT_ENV["XAMPP_ROOT"]
        log("No se detecto XAMPP. Se conserva MYSQL_PORT=" + updates["MYSQL_PORT"])

    save_env(ENV_PATH, lines, updates)
    log("Archivo .env actualizado: " + str(ENV_PATH))


def main():
    try:
        configure_environment()
        return 0
    except Exception:
        log("Error configurando XAMPP")
        log(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
