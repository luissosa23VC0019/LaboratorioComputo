import secrets

from flask import Blueprint, render_template, request, redirect, session, url_for
from utils.db import mysql

acceso_bp = Blueprint('acceso', __name__)
TIEMPO_ESPERA_MINUTOS = 5
FEEDBACK_KEY = "acceso_feedback"
REGISTRO_TOKEN_KEY = "acceso_registro_token"


def redirigir_acceso(mensaje="", tipo_registro=None, equipo_nombre=None):
    session[FEEDBACK_KEY] = {
        "mensaje": mensaje,
        "tipo_registro": tipo_registro,
        "equipo_nombre": equipo_nombre
    }
    return redirect(url_for('acceso.acceso'))


def render_acceso(mensaje="", tipo_registro=None, equipo_nombre=None):
    session[REGISTRO_TOKEN_KEY] = secrets.token_urlsafe(16)

    return render_template(
        'acceso.html',
        mensaje=mensaje,
        historial=formatear_historial(),
        tipo_registro=tipo_registro,
        equipo_nombre=equipo_nombre,
        registro_token=session[REGISTRO_TOKEN_KEY]
    )


def liberar_equipo_si_existe(cur, id_usuario):
    cur.execute("""
        UPDATE equipo
        SET estado = 'Disponible',
            id_usuario_asignado = NULL
        WHERE id_usuario_asignado = %s
    """, (id_usuario,))


# =========================
# HISTORIAL
# =========================
def obtener_historial():
    cur = mysql.connection.cursor()
    cur.execute("""
        SELECT u.nombre, a.tipo, a.fecha_hora, e.nombre, u.rol
        FROM acceso a
        JOIN usuario u ON a.id_usuario = u.id_usuario
        LEFT JOIN equipo e ON a.id_equipo = e.id_equipo
        WHERE u.rol <> 'Administrador'
        ORDER BY a.fecha_hora DESC
        LIMIT 10
    """)
    return cur.fetchall()


def formatear_historial():
    historial_raw = obtener_historial()
    historial = []
    for h in historial_raw:
        historial.append({
            "nombre": h[0],
            "tipo": h[1],
            "hora": h[2].strftime("%H:%M"),
            "equipo": "Docente en curso" if h[4] == "Docente" else (h[3] if h[3] else "N/A")
        })
    return historial


# =========================
# CONTROL DE ACCESO
# =========================
@acceso_bp.route('/acceso', methods=['GET', 'POST'])
def acceso():
    mensaje = ""
    tipo_registro = None
    equipo_nombre = None

    if request.method == 'POST':
        token_formulario = request.form.get('registro_token')
        token_sesion = session.pop(REGISTRO_TOKEN_KEY, None)

        if not token_formulario or token_formulario != token_sesion:
            return redirigir_acceso(
                "⚠️ Registro ignorado por recarga de página",
                "Aviso",
                equipo_nombre
            )

        codigo = request.form.get('codigo')

        # 🔒 Validación básica
        if not codigo or codigo.strip() == "":
            return redirigir_acceso("❌ Código vacío", "Aviso", equipo_nombre)

        codigo = codigo.strip()

        cur = mysql.connection.cursor()

        try:
            # ================= USUARIO =================
            cur.execute("""
                SELECT id_usuario, nombre, rol, estado
                FROM usuario
                WHERE credencial_codigo = %s
            """, (codigo,))
            usuario = cur.fetchone()

            if not usuario:
                mensaje = "❌ Usuario no encontrado"

            else:
                id_usuario, nombre, rol, estado = usuario

                if estado != 'Activo':
                    return redirigir_acceso(
                        f"Usuario inactivo: {nombre}",
                        "Aviso",
                        equipo_nombre
                    )

                if rol == 'Administrador':
                    liberar_equipo_si_existe(cur, id_usuario)
                    mysql.connection.commit()
                    return redirigir_acceso(
                        "Administrador: solo inicio de sesion, no registra acceso ni equipo",
                        "Aviso",
                        equipo_nombre
                    )

                # ================= ÚLTIMO REGISTRO =================
                cur.execute("""
                    SELECT tipo, TIMESTAMPDIFF(SECOND, fecha_hora, NOW())
                    FROM acceso
                    WHERE id_usuario = %s
                    ORDER BY id_acceso DESC
                    LIMIT 1
                """, (id_usuario,))
                ultimo = cur.fetchone()

                tiempo_espera_segundos = TIEMPO_ESPERA_MINUTOS * 60

                if ultimo and ultimo[1] is not None and ultimo[1] < tiempo_espera_segundos:
                    segundos_restantes = tiempo_espera_segundos - ultimo[1]
                    minutos_restantes = max(1, (segundos_restantes + 59) // 60)
                    tipo_registro = "Aviso"
                    mensaje = (
                        f"⏳ {nombre}, espera {minutos_restantes} min "
                        "antes de registrar otro movimiento"
                    )
                    return redirigir_acceso(mensaje, tipo_registro, equipo_nombre)

                # 🔥 Lógica automática Entrada/Salida
                if rol == 'Docente':
                    liberar_equipo_si_existe(cur, id_usuario)
                    cur.execute("""
                        INSERT INTO acceso (id_usuario, tipo)
                        VALUES (%s, 'Entrada')
                    """, (id_usuario,))
                    mysql.connection.commit()
                    return redirigir_acceso(
                        f"Docente en curso: {nombre}",
                        "Entrada",
                        None
                    )

                if not ultimo or ultimo[0] == 'Salida':
                    tipo = 'Entrada'
                else:
                    tipo = 'Salida'

                tipo_registro = tipo

                # ================= ENTRADA =================
                if tipo == 'Entrada':
                    cur.execute("""
                        SELECT id_equipo, nombre
                        FROM equipo
                        WHERE estado = 'Disponible'
                        ORDER BY id_equipo ASC
                        LIMIT 1
                    """)
                    equipo = cur.fetchone()

                    if equipo:
                        id_equipo, equipo_nombre = equipo

                        # Asignar equipo
                        cur.execute("""
                            UPDATE equipo
                            SET estado = 'En uso',
                                id_usuario_asignado = %s
                            WHERE id_equipo = %s
                        """, (id_usuario, id_equipo))

                        # Registrar acceso
                        cur.execute("""
                            INSERT INTO acceso (id_usuario, id_equipo, tipo)
                            VALUES (%s, %s, 'Entrada')
                        """, (id_usuario, id_equipo))

                        mysql.connection.commit()
                        mensaje = f"✅ Bienvenido {nombre}"

                    else:
                        mensaje = "⚠️ No hay equipos disponibles"

                # ================= SALIDA =================
                else:
                    cur.execute("""
                        SELECT id_equipo, nombre
                        FROM equipo
                        WHERE id_usuario_asignado = %s
                        LIMIT 1
                    """, (id_usuario,))
                    equipo = cur.fetchone()

                    if equipo:
                        id_equipo, equipo_nombre = equipo

                        # Liberar equipo
                        cur.execute("""
                            UPDATE equipo
                            SET estado = 'Disponible',
                                id_usuario_asignado = NULL
                            WHERE id_equipo = %s
                        """, (id_equipo,))

                        # Registrar salida
                        cur.execute("""
                            INSERT INTO acceso (id_usuario, tipo)
                            VALUES (%s, 'Salida')
                        """, (id_usuario,))

                        mysql.connection.commit()
                        mensaje = f"👋 Hasta luego {nombre}"

                    else:
                        mensaje = "⚠️ No tenía equipo asignado"

        except Exception as e:
            mysql.connection.rollback()
            print("ERROR EN ACCESO:", e)
            mensaje = "❌ Error interno"

        return redirigir_acceso(mensaje, tipo_registro, equipo_nombre)

    feedback = session.pop(FEEDBACK_KEY, {})

    # ================= RENDER FINAL =================
    return render_acceso(
        mensaje=feedback.get("mensaje", ""),
        tipo_registro=feedback.get("tipo_registro"),
        equipo_nombre=feedback.get("equipo_nombre")
    )
