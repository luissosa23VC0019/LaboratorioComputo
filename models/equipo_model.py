from utils.db import mysql


def obtener_equipos():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT e.id_equipo, e.codigo, e.nombre, e.tipo, e.ubicacion,
               e.estado, e.condicion, e.id_usuario_asignado,
               u.nombre AS usuario_asignado, e.fecha_registro
        FROM equipo e
        LEFT JOIN usuario u ON e.id_usuario_asignado = u.id_usuario
        ORDER BY e.id_equipo ASC
    """)
    return cur.fetchall()


def obtener_equipo_por_id(id_equipo):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT e.id_equipo, e.codigo, e.nombre, e.tipo, e.ubicacion,
               e.estado, e.condicion, e.id_usuario_asignado,
               u.nombre AS usuario_asignado, e.fecha_registro
        FROM equipo e
        LEFT JOIN usuario u ON e.id_usuario_asignado = u.id_usuario
        WHERE e.id_equipo = %s
        LIMIT 1
    """, (id_equipo,))
    return cur.fetchone()


def existe_codigo_equipo(codigo, id_excluir=None):
    cur = mysql.connection.cursor()

    if id_excluir:
        cur.execute("""
            SELECT id_equipo
            FROM equipo
            WHERE codigo = %s AND id_equipo <> %s
            LIMIT 1
        """, (codigo, id_excluir))
    else:
        cur.execute("""
            SELECT id_equipo
            FROM equipo
            WHERE codigo = %s
            LIMIT 1
        """, (codigo,))

    return cur.fetchone() is not None


def crear_equipo(codigo, nombre, tipo, ubicacion, estado, condicion):
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO equipo (
            codigo, nombre, tipo, ubicacion, estado, condicion,
            id_usuario_asignado
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (
        codigo, nombre, tipo, ubicacion, estado, condicion,
        None
    ))
    mysql.connection.commit()
    return cur.lastrowid


def actualizar_equipo(id_equipo, codigo, nombre, tipo, ubicacion, estado, condicion):
    cur = mysql.connection.cursor()

    if estado == "En uso":
        cur.execute("""
            UPDATE equipo
            SET codigo = %s,
                nombre = %s,
                tipo = %s,
                ubicacion = %s,
                estado = %s,
                condicion = %s
            WHERE id_equipo = %s
        """, (
            codigo, nombre, tipo, ubicacion, estado, condicion,
            id_equipo
        ))
    else:
        cur.execute("""
            UPDATE equipo
            SET codigo = %s,
                nombre = %s,
                tipo = %s,
                ubicacion = %s,
                estado = %s,
                condicion = %s,
                id_usuario_asignado = NULL
            WHERE id_equipo = %s
        """, (
            codigo, nombre, tipo, ubicacion, estado, condicion,
            id_equipo
        ))

    mysql.connection.commit()


def cambiar_estado_equipo(id_equipo, estado):
    cur = mysql.connection.cursor()

    if estado in ("Disponible", "Mantenimiento"):
        cur.execute("""
            UPDATE equipo
            SET estado = %s,
                id_usuario_asignado = NULL
            WHERE id_equipo = %s
        """, (estado, id_equipo))
    else:
        cur.execute("""
            UPDATE equipo
            SET estado = %s
            WHERE id_equipo = %s
        """, (estado, id_equipo))

    mysql.connection.commit()


def eliminar_equipo(id_equipo):
    cur = mysql.connection.cursor()
    cur.execute("DELETE FROM equipo WHERE id_equipo = %s", (id_equipo,))
    mysql.connection.commit()
