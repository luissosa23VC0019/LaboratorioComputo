from utils.db import mysql


def obtener_resumen_dashboard():
    cur = mysql.connection.cursor()

    cur.execute("SELECT COUNT(*), SUM(estado = 'Activo') FROM usuario")
    usuarios_total, usuarios_activos = cur.fetchone()

    cur.execute("""
        SELECT COUNT(*),
               SUM(estado = 'Disponible'),
               SUM(estado = 'En uso')
        FROM equipo
    """)
    equipos_total, equipos_disponibles, equipos_en_uso = cur.fetchone()

    cur.execute("SELECT COUNT(*) FROM incidencia WHERE estado = 'Abierta'")
    incidencias_abiertas = cur.fetchone()[0]

    return {
        "usuarios_total": usuarios_total or 0,
        "usuarios_activos": usuarios_activos or 0,
        "equipos_total": equipos_total or 0,
        "equipos_disponibles": equipos_disponibles or 0,
        "equipos_en_uso": equipos_en_uso or 0,
        "incidencias_abiertas": incidencias_abiertas or 0,
    }


def obtener_accesos_por_hora_hoy():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT HOUR(a.fecha_hora), COUNT(*)
        FROM acceso a
        JOIN usuario u ON a.id_usuario = u.id_usuario
        WHERE DATE(a.fecha_hora) = CURDATE()
          AND u.rol <> 'Administrador'
        GROUP BY HOUR(a.fecha_hora)
    """)
    datos = {row[0]: row[1] for row in cur.fetchall()}
    horas = list(range(8, 19))
    maximo = max([datos.get(hora, 0) for hora in horas] + [1])

    return [
        {
            "hora": f"{hora:02d}:00",
            "total": datos.get(hora, 0),
            "altura": round((datos.get(hora, 0) / maximo) * 100),
        }
        for hora in horas
    ]


def obtener_accesos_recientes(limite=4):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT u.nombre, COALESCE(e.nombre, 'Sin equipo asignado'), a.tipo,
               TIME_FORMAT(a.fecha_hora, '%%H:%%i')
        FROM acceso a
        JOIN usuario u ON a.id_usuario = u.id_usuario
        LEFT JOIN equipo e ON a.id_equipo = e.id_equipo
        WHERE u.rol <> 'Administrador'
        ORDER BY a.fecha_hora DESC, a.id_acceso DESC
        LIMIT %s
    """, (limite,))
    return cur.fetchall()


def obtener_incidencias_recientes(limite=5):
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT e.nombre, i.descripcion, DATE(i.fecha_reporte), i.estado
        FROM incidencia i
        JOIN equipo e ON i.id_equipo = e.id_equipo
        ORDER BY i.fecha_reporte DESC, i.id_incidencia DESC
        LIMIT %s
    """, (limite,))
    return cur.fetchall()
