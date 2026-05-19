from pathlib import Path
import re
import sys
import traceback

import pymysql

ROOT = Path(__file__).resolve().parent.parent
LOG_DIR = ROOT.parent / "logs"
SCHEMA_PATH = ROOT / "sql" / "schema.sql"
LOG_PATH = LOG_DIR / "init_database.log"


def log(message):
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    with LOG_PATH.open("a", encoding="utf-8") as handle:
        handle.write(message + "\n")


def cargar_env(path):
    if not path.exists():
        return {}

    env = {}
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        value = value.strip().strip('"').strip("'")
        env[key.strip()] = value
    return env


def env_int(env, key, default):
    try:
        return int(env.get(key, default))
    except ValueError:
        return default


def split_sql(sql):
    sql = re.sub(r"^\s*--.*$", "", sql, flags=re.MULTILINE)
    statements = []
    buffer = []
    quote = None
    escape = False

    for char in sql:
        buffer.append(char)

        if escape:
            escape = False
            continue

        if char == "\\":
            escape = True
            continue

        if char in ("'", '"'):
            if quote == char:
                quote = None
            elif quote is None:
                quote = char
            continue

        if char == ";" and quote is None:
            statement = "".join(buffer).strip()
            if statement:
                statements.append(statement[:-1].strip())
            buffer = []

    tail = "".join(buffer).strip()
    if tail:
        statements.append(tail)

    return statements


def main():
    env = cargar_env(ROOT / ".env")
    host = env.get("MYSQL_HOST", "127.0.0.1")
    user = env.get("MYSQL_USER", "root")
    password = env.get("MYSQL_PASSWORD", "")
    port = env_int(env, "MYSQL_PORT", 3307)

    log("Inicializando base de datos MySQL")
    log(f"Host={host} Puerto={port} Usuario={user}")

    if not SCHEMA_PATH.exists():
        log(f"No existe el schema: {SCHEMA_PATH}")
        return 2

    try:
        connection = pymysql.connect(
            host=host,
            user=user,
            password=password,
            port=port,
            charset="utf8mb4",
            autocommit=True,
            connect_timeout=8,
            read_timeout=20,
            write_timeout=20,
        )

        with connection.cursor() as cursor:
            for statement in split_sql(SCHEMA_PATH.read_text(encoding="utf-8")):
                cursor.execute(statement)

        connection.close()
        log("Base de datos inicializada correctamente")
        return 0

    except Exception:
        log("Error inicializando base de datos")
        log(traceback.format_exc())
        return 1


if __name__ == "__main__":
    sys.exit(main())
