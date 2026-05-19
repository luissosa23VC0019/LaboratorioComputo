from utils.db import mysql


def obtener_incidencias():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT i.id_incidencia, i.folio, i.id_equipo, e.nombre AS equipo,
               i.descripcion, i.estado, i.id_usuario_reporta,
               u.nombre AS reportado_por, i.fecha_reporte,
               i.fecha_actualizacion
        FROM incidencia i
        JOIN equipo e ON i.id_equipo = e.id_equipo
        JOIN usuario u ON i.id_usuario_reporta = u.id_usuario
        ORDER BY i.fecha_reporte DESC, i.id_incidencia DESC
    """)
    return cur.fetchall()


def obtener_incidencia_por_id(id_incidencia):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT i.id_incidencia, i.folio, i.id_equipo, e.nombre AS equipo,
               i.descripcion, i.estado, i.id_usuario_reporta,
               u.nombre AS reportado_por, i.fecha_reporte,
               i.fecha_actualizacion
        FROM incidencia i
        JOIN equipo e ON i.id_equipo = e.id_equipo
        JOIN usuario u ON i.id_usuario_reporta = u.id_usuario
        WHERE i.id_incidencia = %s
        LIMIT 1
    """, (id_incidencia,))
    return cur.fetchone()


def obtener_equipos_para_select():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_equipo, codigo, nombre, ubicacion
        FROM equipo
        ORDER BY nombre ASC, codigo ASC
    """)
    return cur.fetchall()


def existe_equipo(id_equipo):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_equipo
        FROM equipo
        WHERE id_equipo = %s
        LIMIT 1
    """, (id_equipo,))
    return cur.fetchone() is not None


def obtener_siguiente_folio():
    cur = mysql.connection.cursor()
    cur.execute("SELECT COALESCE(MAX(id_incidencia), 0) + 1 FROM incidencia")
    siguiente = cur.fetchone()[0]
    return f"INC-{siguiente:03d}"


def crear_incidencia(id_equipo, descripcion, id_usuario_reporta):
    cur = mysql.connection.cursor()

    for _ in range(5):
        folio = obtener_siguiente_folio()
        try:
            cur.execute("""
                INSERT INTO incidencia (
                    folio, id_equipo, descripcion, estado, id_usuario_reporta
                )
                VALUES (%s, %s, %s, 'Abierta', %s)
            """, (folio, id_equipo, descripcion, id_usuario_reporta))
            mysql.connection.commit()
            return cur.lastrowid
        except Exception:
            mysql.connection.rollback()
            raise

    raise RuntimeError("No se pudo generar el folio de incidencia")


def cambiar_estado_incidencia(id_incidencia, estado):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE incidencia
        SET estado = %s
        WHERE id_incidencia = %s
    """, (estado, id_incidencia))
    mysql.connection.commit()
