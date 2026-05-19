import os
from pathlib import Path


def cargar_env_local():
    env_path = Path(__file__).with_name(".env")

    if not env_path.exists():
        return

    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()

        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
            value = value[1:-1]

        if key and key not in os.environ:
            os.environ[key] = value


def env_bool(nombre, valor_default):
    valor = os.getenv(nombre)

    if valor is None:
        return valor_default

    return valor.strip().lower() in ("1", "true", "yes", "si", "on")


def env_int(nombre, valor_default):
    try:
        return int(os.getenv(nombre, str(valor_default)))
    except ValueError:
        return valor_default


cargar_env_local()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY", "super_secret_key")

    MYSQL_HOST = os.getenv("MYSQL_HOST", "127.0.0.1").strip()
    MYSQL_USER = os.getenv("MYSQL_USER", "root").strip()
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_DB = os.getenv("MYSQL_DB", "laboratorio").strip()
    MYSQL_PORT = env_int("MYSQL_PORT", 3307)
    MYSQL_CONNECT_TIMEOUT = env_int("MYSQL_CONNECT_TIMEOUT", 5)
    MYSQL_CUSTOM_OPTIONS = {
        "read_timeout": env_int("MYSQL_READ_TIMEOUT", 5),
        "write_timeout": env_int("MYSQL_WRITE_TIMEOUT", 5),
    }

    # Configuracion opcional para enviar credenciales por correo.
    # Si queda vacia, el sistema registra usuarios y deja disponible el QR en pantalla.
    MAIL_SERVER = os.getenv("MAIL_SERVER", "").strip()
    MAIL_PORT = env_int("MAIL_PORT", 587)
    MAIL_USERNAME = os.getenv("MAIL_USERNAME", "").strip()
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD", "")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "").strip() or MAIL_USERNAME
    MAIL_USE_TLS = env_bool("MAIL_USE_TLS", True)
    MAIL_USE_SSL = env_bool("MAIL_USE_SSL", False)
    MAIL_TIMEOUT = env_int("MAIL_TIMEOUT", 20)
