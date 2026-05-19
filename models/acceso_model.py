from utils.db import mysql

def obtener_usuario_por_codigo(codigo):
    cur = mysql.connection.cursor()
    cur.execute("SELECT id_usuario, nombre FROM usuario WHERE credencial_codigo = %s", (codigo,))
    return cur.fetchone()


def obtener_equipo_disponible():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_equipo FROM equipo
        WHERE estado = 'Disponible'
        ORDER BY id_equipo ASC
        LIMIT 1
    """)
    return cur.fetchone()


def asignar_equipo(id_equipo, id_usuario):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE equipo 
        SET estado = 'En uso', id_usuario_asignado = %s
        WHERE id_equipo = %s
    """, (id_usuario, id_equipo))
    mysql.connection.commit()


def liberar_equipo(id_usuario):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE equipo 
        SET estado = 'Disponible', id_usuario_asignado = NULL
        WHERE id_usuario_asignado = %s
    """, (id_usuario,))
    mysql.connection.commit()


def registrar_acceso(id_usuario, id_equipo, tipo):
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO acceso (id_usuario, id_equipo, tipo)
        VALUES (%s, %s, %s)
    """, (id_usuario, id_equipo, tipo))
    mysql.connection.commit()