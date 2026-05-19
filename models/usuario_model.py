# models/usuario_model.py
from utils.db import mysql

def obtener_usuario_por_correo(correo):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_usuario, nombre, correo, password, rol, estado
        FROM usuario
        WHERE correo = %s
        LIMIT 1
    """, (correo,))
    return cur.fetchone()


def obtener_usuarios():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_usuario, nombre, numero_control, carrera, grupo, correo,
               rol, estado, credencial_codigo, fecha_registro
        FROM usuario
        ORDER BY fecha_registro DESC, id_usuario DESC
    """)
    return cur.fetchall()


def obtener_usuario_por_id(id_usuario):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT id_usuario, nombre, numero_control, carrera, grupo, correo,
               rol, estado, credencial_codigo, fecha_registro
        FROM usuario
        WHERE id_usuario = %s
        LIMIT 1
    """, (id_usuario,))
    return cur.fetchone()


def existe_usuario(correo, numero_control, id_excluir=None):
    cur = mysql.connection.cursor()

    if id_excluir:
        cur.execute("""
            SELECT id_usuario
            FROM usuario
            WHERE (correo = %s OR numero_control = %s OR credencial_codigo = %s)
              AND id_usuario <> %s
            LIMIT 1
        """, (correo, numero_control, numero_control, id_excluir))
    else:
        cur.execute("""
            SELECT id_usuario
            FROM usuario
            WHERE correo = %s OR numero_control = %s OR credencial_codigo = %s
            LIMIT 1
        """, (correo, numero_control, numero_control))

    return cur.fetchone() is not None


def crear_usuario(nombre, numero_control, carrera, grupo, correo, password_hash, rol, estado):
    cur = mysql.connection.cursor()
    cur.execute("""
        INSERT INTO usuario (
            nombre, numero_control, carrera, grupo, correo, password,
            rol, estado, credencial_codigo
        )
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (
        nombre, numero_control, carrera, grupo, correo, password_hash,
        rol, estado, numero_control
    ))
    mysql.connection.commit()
    return cur.lastrowid


def actualizar_usuario(id_usuario, nombre, numero_control, carrera, grupo, correo, rol, estado):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE usuario
        SET nombre = %s,
            numero_control = %s,
            carrera = %s,
            grupo = %s,
            correo = %s,
            rol = %s,
            estado = %s,
            credencial_codigo = %s
        WHERE id_usuario = %s
    """, (
        nombre, numero_control, carrera, grupo, correo, rol, estado,
        numero_control, id_usuario
    ))
    mysql.connection.commit()


def desactivar_usuario(id_usuario):
    cur = mysql.connection.cursor()
    cur.execute("""
        UPDATE usuario
        SET estado = 'Inactivo'
        WHERE id_usuario = %s
    """, (id_usuario,))
    mysql.connection.commit()
