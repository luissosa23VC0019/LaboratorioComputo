import base64
import json
import re
from datetime import date, datetime, time, timedelta
from decimal import Decimal
from pathlib import Path

from flask import current_app

from utils.db import mysql


BASE_DIR = Path(__file__).resolve().parent.parent
RESPALDOS_DIR = BASE_DIR / "respaldos_sistema"
CONFIG_FILE = RESPALDOS_DIR / "programacion.json"
IDENTIFICADOR_RE = re.compile(r"^[A-Za-z0-9_]+$")


def asegurar_directorio():
    RESPALDOS_DIR.mkdir(parents=True, exist_ok=True)


def validar_identificador(nombre):
    if not IDENTIFICADOR_RE.match(nombre or ""):
        raise ValueError(f"Identificador no valido: {nombre}")
    return f"`{nombre}`"


def serializar_valor(valor):
    if isinstance(valor, datetime):
        return {"__tipo__": "datetime", "valor": valor.isoformat(sep=" ")}
    if isinstance(valor, date):
        return {"__tipo__": "date", "valor": valor.isoformat()}
    if isinstance(valor, time):
        return {"__tipo__": "time", "valor": valor.isoformat()}
    if isinstance(valor, Decimal):
        return {"__tipo__": "decimal", "valor": str(valor)}
    if isinstance(valor, (bytes, bytearray)):
        return {
            "__tipo__": "bytes",
            "valor": base64.b64encode(bytes(valor)).decode("ascii"),
        }
    return valor


def deserializar_valor(valor):
    if isinstance(valor, dict) and "__tipo__" in valor:
        tipo = valor.get("__tipo__")
        dato = valor.get("valor")
        if tipo == "bytes":
            return base64.b64decode(dato.encode("ascii"))
        return dato
    return valor


def obtener_tablas():
    cur = mysql.connection.cursor()
    cur.execute("SHOW FULL TABLES WHERE Table_type = 'BASE TABLE'")
    return [fila[0] for fila in cur.fetchall()]


def obtener_columnas(tabla):
    cur = mysql.connection.cursor()
    cur.execute(f"SHOW COLUMNS FROM {validar_identificador(tabla)}")
    return [fila[0] for fila in cur.fetchall()]


def obtener_filas(tabla, columnas):
    cur = mysql.connection.cursor()
    cur.execute(f"SELECT * FROM {validar_identificador(tabla)}")

    filas = []
    for fila in cur.fetchall():
        filas.append({
            columna: serializar_valor(valor)
            for columna, valor in zip(columnas, fila)
        })
    return filas


def crear_respaldo(tipo="Manual", generado_por="Sistema", programacion="manual"):
    asegurar_directorio()

    tablas = {}
    total_registros = 0

    for tabla in obtener_tablas():
        columnas = obtener_columnas(tabla)
        filas = obtener_filas(tabla, columnas)
        total_registros += len(filas)
        tablas[tabla] = {
            "columnas": columnas,
            "filas": filas,
        }

    ahora = datetime.now()
    nombre_archivo = f"respaldo_laboratorio_{ahora.strftime('%Y%m%d_%H%M%S_%f')}.json"
    ruta = RESPALDOS_DIR / nombre_archivo

    payload = {
        "version": 1,
        "tipo": tipo,
        "programacion": programacion,
        "generado_por": generado_por,
        "generado_en": ahora.isoformat(sep=" ", timespec="seconds"),
        "base_datos": current_app.config.get("MYSQL_DB", "laboratorio"),
        "total_tablas": len(tablas),
        "total_registros": total_registros,
        "tablas": tablas,
    }

    ruta.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    return metadata_archivo(ruta)


def metadata_archivo(ruta):
    try:
        payload = json.loads(ruta.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        payload = {}

    stat = ruta.stat()
    generado_en = payload.get("generado_en") or datetime.fromtimestamp(stat.st_mtime).isoformat(sep=" ")
    fecha, _, hora = generado_en.partition(" ")

    return {
        "archivo": ruta.name,
        "fecha": fecha,
        "hora": hora[:8] if hora else "",
        "tamano": formatear_tamano(stat.st_size),
        "bytes": stat.st_size,
        "tipo": payload.get("tipo", "Manual"),
        "programacion": payload.get("programacion", "manual"),
        "tablas": payload.get("total_tablas", 0),
        "registros": payload.get("total_registros", 0),
    }


def listar_respaldos():
    asegurar_directorio()
    respaldos = [
        metadata_archivo(ruta)
        for ruta in RESPALDOS_DIR.glob("respaldo_laboratorio_*.json")
        if ruta.is_file()
    ]
    return sorted(respaldos, key=lambda item: item["archivo"], reverse=True)


def formatear_tamano(bytes_total):
    if bytes_total < 1024:
        return f"{bytes_total} B"
    if bytes_total < 1024 * 1024:
        return f"{bytes_total / 1024:.1f} KB"
    return f"{bytes_total / (1024 * 1024):.1f} MB"


def obtener_archivo_respaldo(nombre_archivo):
    asegurar_directorio()
    nombre = Path(nombre_archivo).name
    ruta = RESPALDOS_DIR / nombre

    if not ruta.exists() or not ruta.is_file() or ruta.suffix.lower() != ".json":
        return None

    return ruta


def restaurar_payload(payload):
    tablas = payload.get("tablas")
    if not isinstance(tablas, dict) or not tablas:
        raise ValueError("El archivo no contiene tablas para restaurar")

    cur = mysql.connection.cursor()

    try:
        cur.execute("SET FOREIGN_KEY_CHECKS = 0")

        for tabla, datos_tabla in tablas.items():
            tabla_sql = validar_identificador(tabla)
            columnas = datos_tabla.get("columnas") or []
            filas = datos_tabla.get("filas") or []

            cur.execute(f"TRUNCATE TABLE {tabla_sql}")

            if not columnas or not filas:
                continue

            columnas_sql = ", ".join(validar_identificador(columna) for columna in columnas)
            placeholders = ", ".join(["%s"] * len(columnas))
            valores = [
                tuple(deserializar_valor(fila.get(columna)) for columna in columnas)
                for fila in filas
            ]

            cur.executemany(
                f"INSERT INTO {tabla_sql} ({columnas_sql}) VALUES ({placeholders})",
                valores,
            )

        cur.execute("SET FOREIGN_KEY_CHECKS = 1")
        mysql.connection.commit()

    except Exception:
        mysql.connection.rollback()
        try:
            cur.execute("SET FOREIGN_KEY_CHECKS = 1")
        except Exception:
            pass
        raise


def restaurar_desde_archivo(ruta):
    payload = json.loads(Path(ruta).read_text(encoding="utf-8"))
    restaurar_payload(payload)
    return payload


def restaurar_desde_stream(stream):
    contenido = stream.read()
    if isinstance(contenido, bytes):
        contenido = contenido.decode("utf-8")

    payload = json.loads(contenido)
    restaurar_payload(payload)
    return payload


def configuracion_default():
    return {
        "diario": True,
        "semanal": False,
        "ultimo_diario": "",
        "ultimo_semanal": "",
    }


def obtener_configuracion():
    asegurar_directorio()
    if not CONFIG_FILE.exists():
        return configuracion_default()

    try:
        datos = json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return configuracion_default()

    config = configuracion_default()
    config.update({clave: datos.get(clave, config[clave]) for clave in config})
    return config


def guardar_configuracion(diario, semanal):
    asegurar_directorio()
    config = obtener_configuracion()
    config["diario"] = bool(diario)
    config["semanal"] = bool(semanal)
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")
    return config


def guardar_configuracion_completa(config):
    asegurar_directorio()
    CONFIG_FILE.write_text(json.dumps(config, indent=2), encoding="utf-8")


def _fecha_config(valor):
    if not valor:
        return None
    try:
        return datetime.fromisoformat(valor)
    except ValueError:
        return None


def ejecutar_respaldos_pendientes(generado_por="Sistema"):
    config = obtener_configuracion()
    ahora = datetime.now()
    creados = []

    ultimo_diario = _fecha_config(config.get("ultimo_diario"))
    if config.get("diario") and (not ultimo_diario or ultimo_diario.date() < ahora.date()):
        creados.append(crear_respaldo("Automatico", generado_por, "diario"))
        config["ultimo_diario"] = ahora.isoformat(timespec="seconds")

    ultimo_semanal = _fecha_config(config.get("ultimo_semanal"))
    semana_vencida = not ultimo_semanal or ahora - ultimo_semanal >= timedelta(days=7)
    if config.get("semanal") and semana_vencida:
        creados.append(crear_respaldo("Automatico", generado_por, "semanal"))
        config["ultimo_semanal"] = ahora.isoformat(timespec="seconds")

    if creados:
        guardar_configuracion_completa(config)

    return creados


def obtener_resumen():
    respaldos = listar_respaldos()
    ultimo = respaldos[0] if respaldos else None

    return {
        "total": len(respaldos),
        "ultimo": ultimo,
        "tamano_total": formatear_tamano(sum(item["bytes"] for item in respaldos)),
    }
