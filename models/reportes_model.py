from utils.db import mysql


def contar_tabla(tabla):
    cur = mysql.connection.cursor()
    cur.execute(f"SELECT COUNT(*) FROM {tabla}")
    return cur.fetchone()[0]


def obtener_resumen_reporte(fecha_inicio, fecha_fin, hora_inicio="00:00", hora_fin="23:59", movimiento="Entrada"):
    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*) FROM usuario")
    total_usuarios = cur.fetchone()[0]

    cur.execute("SELECT COUNT(*) FROM equipo")
    total_equipos = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM acceso a
        JOIN usuario u ON a.id_usuario = u.id_usuario
        WHERE DATE(a.fecha_hora) BETWEEN %s AND %s
          AND TIME(a.fecha_hora) BETWEEN %s AND %s
          AND u.rol <> 'Administrador'
          AND (%s = 'Ambas' OR a.tipo = %s)
    """, (fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento, movimiento))
    total_accesos = cur.fetchone()[0]

    cur.execute("""
        SELECT COUNT(*)
        FROM incidencia
        WHERE DATE(fecha_reporte) BETWEEN %s AND %s
    """, (fecha_inicio, fecha_fin))
    total_incidencias = cur.fetchone()[0]

    return {
        "total_usuarios": total_usuarios,
        "total_equipos": total_equipos,
        "total_accesos": total_accesos,
        "total_incidencias": total_incidencias,
    }


def obtener_bitacora_accesos(fecha_inicio, fecha_fin, hora_inicio="00:00", hora_fin="23:59", movimiento="Entrada"):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT a.id_acceso, u.nombre, a.tipo, COALESCE(e.nombre, '-'),
               DATE(a.fecha_hora), TIME_FORMAT(a.fecha_hora, '%%H:%%i'),
               u.rol, COALESCE(u.carrera, ''), COALESCE(u.grupo, ''),
               a.fecha_hora, COALESCE(u.numero_control, '')
        FROM acceso a
        JOIN usuario u ON a.id_usuario = u.id_usuario
        LEFT JOIN equipo e ON a.id_equipo = e.id_equipo
        WHERE DATE(a.fecha_hora) BETWEEN %s AND %s
          AND TIME(a.fecha_hora) BETWEEN %s AND %s
          AND u.rol <> 'Administrador'
          AND (%s = 'Ambas' OR a.tipo = %s)
        ORDER BY a.fecha_hora DESC, a.id_acceso DESC
    """, (fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento, movimiento))
    return cur.fetchall()


def obtener_bitacora_incidencias(fecha_inicio, fecha_fin):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT i.folio, e.nombre, i.descripcion, u.nombre,
               DATE(i.fecha_reporte), i.estado
        FROM incidencia i
        JOIN equipo e ON i.id_equipo = e.id_equipo
        JOIN usuario u ON i.id_usuario_reporta = u.id_usuario
        WHERE DATE(i.fecha_reporte) BETWEEN %s AND %s
        ORDER BY i.fecha_reporte DESC, i.id_incidencia DESC
    """, (fecha_inicio, fecha_fin))
    return cur.fetchall()


def obtener_reporte_equipos(fecha_inicio=None, fecha_fin=None):
    cur = mysql.connection.cursor()

    if fecha_inicio and fecha_fin:
        cur.execute("""
            SELECT e.codigo, e.nombre, e.tipo, e.ubicacion, e.estado,
                   e.condicion, COALESCE(u.nombre, '-'), DATE(e.fecha_registro)
            FROM equipo e
            LEFT JOIN usuario u ON e.id_usuario_asignado = u.id_usuario
            WHERE DATE(e.fecha_registro) BETWEEN %s AND %s
            ORDER BY e.id_equipo ASC
        """, (fecha_inicio, fecha_fin))
    else:
        cur.execute("""
            SELECT e.codigo, e.nombre, e.tipo, e.ubicacion, e.estado,
                   e.condicion, COALESCE(u.nombre, '-'), DATE(e.fecha_registro)
            FROM equipo e
            LEFT JOIN usuario u ON e.id_usuario_asignado = u.id_usuario
            ORDER BY e.id_equipo ASC
        """)

    return cur.fetchall()


def obtener_reporte_usuarios():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT nombre, numero_control, correo, rol, estado, DATE(fecha_registro)
        FROM usuario
        ORDER BY fecha_registro DESC, id_usuario DESC
    """)
    return cur.fetchall()
