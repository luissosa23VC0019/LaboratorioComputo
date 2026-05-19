from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape
from io import BytesIO
import smtplib

import bcrypt
import cv2
from flask import Blueprint, current_app, redirect, render_template, request, session, url_for
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from models.usuario_model import (
    actualizar_usuario,
    crear_usuario,
    desactivar_usuario,
    existe_usuario,
    obtener_usuario_por_id,
    obtener_usuarios,
)

usuarios_bp = Blueprint('usuarios', __name__)

ROLES = ("Administrador", "Estudiante", "Docente", "Visita")
ESTADOS = ("Activo", "Inactivo")
USUARIOS_FEEDBACK_KEY = "usuarios_feedback"


def requiere_sesion():
    return 'user_id' in session


def redirigir_usuarios(mensaje="", tipo="ok"):
    if mensaje:
        session[USUARIOS_FEEDBACK_KEY] = {"mensaje": mensaje, "tipo": tipo}
    return redirect(url_for('usuarios.usuarios'))


def limpiar_texto(valor):
    return (valor or "").strip()


def unir_partes_nombre(*partes):
    return " ".join(parte for parte in (limpiar_texto(parte) for parte in partes) if parte)


def separar_nombre_completo(nombre):
    partes = [parte for parte in limpiar_texto(nombre).split() if parte]

    if len(partes) >= 3:
        return {
            "nombres": " ".join(partes[:-2]),
            "apellido_paterno": partes[-2],
            "apellido_materno": partes[-1],
        }

    if len(partes) == 2:
        return {
            "nombres": partes[0],
            "apellido_paterno": partes[1],
            "apellido_materno": "",
        }

    return {
        "nombres": partes[0] if partes else "",
        "apellido_paterno": "",
        "apellido_materno": "",
    }


def obtener_datos_formulario():
    nombres = limpiar_texto(request.form.get("nombres"))
    apellido_paterno = limpiar_texto(request.form.get("apellido_paterno"))
    apellido_materno = limpiar_texto(request.form.get("apellido_materno"))
    nombre_compatible = limpiar_texto(request.form.get("nombre"))
    nombre = unir_partes_nombre(nombres, apellido_paterno, apellido_materno) or nombre_compatible

    datos = {
        "nombre": nombre,
        "nombres": nombres,
        "apellido_paterno": apellido_paterno,
        "apellido_materno": apellido_materno,
        "nombre_compatible": nombre_compatible,
        "numero_control": limpiar_texto(request.form.get("numero_control")),
        "carrera": limpiar_texto(request.form.get("carrera")),
        "grupo": limpiar_texto(request.form.get("grupo")),
        "correo": limpiar_texto(request.form.get("correo")).lower(),
        "rol": limpiar_texto(request.form.get("rol")) or "Estudiante",
        "estado": limpiar_texto(request.form.get("estado")) or "Activo",
    }

    if datos["rol"] != "Estudiante":
        datos["carrera"] = ""
        datos["grupo"] = ""

    return datos


def validar_datos(datos, id_excluir=None):
    if not datos["nombre"] or not datos["numero_control"] or not datos["correo"]:
        return "Nombre, numero de control y correo son obligatorios"

    if not datos["nombres"] and not datos.get("nombre_compatible"):
        return "El campo Nombres es obligatorio"

    if datos["rol"] not in ROLES:
        return "Rol no valido"

    if datos["estado"] not in ESTADOS:
        return "Estado no valido"

    if existe_usuario(datos["correo"], datos["numero_control"], id_excluir):
        return "Ya existe un usuario con ese correo o numero de control"

    return None


def hash_password_temporal(numero_control):
    password = numero_control.encode("utf-8")
    return bcrypt.hashpw(password, bcrypt.gensalt()).decode("utf-8")


def cargar_fuente(tamano, negrita=False):
    archivo = "arialbd.ttf" if negrita else "arial.ttf"
    ruta = f"C:/Windows/Fonts/{archivo}"

    try:
        return ImageFont.truetype(ruta, tamano)
    except Exception:
        return ImageFont.load_default()


def generar_qr_png_bytes(texto, escala=10, borde=4):
    qr = cv2.QRCodeEncoder_create().encode(texto)
    qr = np.pad(qr, pad_width=borde, mode="constant", constant_values=255)
    qr = cv2.resize(qr, None, fx=escala, fy=escala, interpolation=cv2.INTER_NEAREST)

    imagen = Image.fromarray(qr).convert("RGB")
    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    return buffer.getvalue()


def generar_credencial_png(usuario):
    ancho, alto = 900, 420
    imagen = Image.new("RGB", (ancho, alto), "white")
    draw = ImageDraw.Draw(imagen)

    azul = (20, 67, 130)
    gris = (225, 229, 235)
    gris_texto = (75, 85, 99)

    draw.rounded_rectangle((10, 10, ancho - 10, alto - 10), radius=34, outline=(120, 120, 120), width=3, fill="white")
    draw.polygon([(10, 240), (10, alto - 10), (ancho - 10, alto - 10), (ancho - 10, 325), (440, 325)], fill=azul)
    draw.polygon([(10, 220), (10, 270), (420, 320), (ancho - 10, 320), (ancho - 10, 260), (470, 270)], fill=gris)

    marca = cargar_fuente(155, True)
    draw.text((90, 70), "TEC", font=marca, fill=(235, 235, 235))

    fuente_titulo = cargar_fuente(26, True)
    fuente_subtitulo = cargar_fuente(34, True)
    fuente_label = cargar_fuente(23)
    fuente_valor = cargar_fuente(23, True)
    fuente_pie = cargar_fuente(24, True)

    qr_png = generar_qr_png_bytes(usuario["numero_control"], escala=8, borde=2)
    qr = Image.open(BytesIO(qr_png)).resize((210, 210), Image.Resampling.NEAREST)
    draw.rectangle((70, 70, 280, 280), outline=(80, 80, 80), width=3, fill="white")
    imagen.paste(qr, (70, 70))

    draw.text((395, 45), usuario["rol"].upper(), font=fuente_titulo, fill=azul)
    draw.text((545, 95), "LAB MANAGER", font=fuente_subtitulo, fill=azul)
    draw.text((545, 135), "CREDENCIAL VIRTUAL", font=fuente_titulo, fill=azul)

    datos = [
        ("Nombre:", usuario["nombre"]),
        ("Carrera:", usuario["carrera"] or "N/A"),
        ("Grupo:", usuario["grupo"] or "N/A"),
        ("Control:", usuario["numero_control"]),
    ]

    y = 205
    for etiqueta, valor in datos:
        draw.text((395, y), etiqueta, font=fuente_label, fill=gris_texto)
        draw.text((515, y), str(valor), font=fuente_valor, fill=(35, 35, 35))
        y += 34

    draw.text((45, 350), "Lab Manager", font=fuente_pie, fill="white")

    buffer = BytesIO()
    imagen.save(buffer, format="PNG")
    return buffer.getvalue()


def enviar_credencial_por_correo(usuario):
    servidor = current_app.config.get("MAIL_SERVER")
    puerto = current_app.config.get("MAIL_PORT", 587)
    usuario_smtp = current_app.config.get("MAIL_USERNAME")
    password_smtp = current_app.config.get("MAIL_PASSWORD")
    remitente = current_app.config.get("MAIL_DEFAULT_SENDER") or usuario_smtp
    usar_tls = current_app.config.get("MAIL_USE_TLS", True)
    usar_ssl = current_app.config.get("MAIL_USE_SSL", False)
    timeout = current_app.config.get("MAIL_TIMEOUT", 20)

    if not servidor or not remitente:
        return False

    imagen_credencial = generar_credencial_png(usuario)
    nombre = escape(usuario["nombre"])
    correo = escape(usuario["correo"])
    numero_control = escape(usuario["numero_control"])
    password_temporal = numero_control

    texto = (
        f"Hola {usuario['nombre']}, tu acceso a Lab Manager ya fue generado.\n\n"
        f"Correo: {usuario['correo']}\n"
        f"Contrasena temporal: {usuario['numero_control']}\n"
        f"Numero de control: {usuario['numero_control']}\n\n"
        "Adjuntamos tu credencial con QR para el control de acceso."
    )

    html = f"""
    <div style="font-family: Arial, sans-serif; color:#111827;">
      <h2 style="color:#1e3a8a;">Acceso y credencial virtual Lab Manager</h2>
      <p>Hola {nombre}, tu acceso a Lab Manager ya fue generado.</p>
      <div style="background:#f3f4f6;border:1px solid #e5e7eb;border-radius:10px;padding:14px 16px;margin:16px 0;">
        <p style="margin:0 0 8px;"><strong>Correo:</strong> {correo}</p>
        <p style="margin:0 0 8px;"><strong>Contrasena temporal:</strong> {password_temporal}</p>
        <p style="margin:0;"><strong>Numero de control:</strong> {numero_control}</p>
      </div>
      <p>Adjuntamos tu credencial con QR para el control de acceso.</p>
      <p><img src="cid:credencial_lab_manager" alt="Credencial virtual" style="max-width:650px;width:100%;border:1px solid #e5e7eb;border-radius:12px;"></p>
    </div>
    """

    mensaje = MIMEMultipart("related")
    mensaje["Subject"] = "Acceso y credencial virtual Lab Manager"
    mensaje["From"] = remitente
    mensaje["To"] = usuario["correo"]

    contenido = MIMEMultipart("alternative")
    contenido.attach(MIMEText(texto, "plain", "utf-8"))
    contenido.attach(MIMEText(html, "html", "utf-8"))
    mensaje.attach(contenido)

    imagen = MIMEImage(imagen_credencial, _subtype="png")
    imagen.add_header("Content-ID", "<credencial_lab_manager>")
    imagen.add_header("Content-Disposition", "attachment", filename=f"credencial_{usuario['numero_control']}.png")
    mensaje.attach(imagen)

    cliente_smtp = smtplib.SMTP_SSL if usar_ssl else smtplib.SMTP

    with cliente_smtp(servidor, puerto, timeout=timeout) as smtp:
        if usar_tls and not usar_ssl:
            smtp.starttls()
            smtp.ehlo()
        if usuario_smtp and password_smtp:
            smtp.login(usuario_smtp, password_smtp)
        smtp.send_message(mensaje)

    return True


def usuario_a_dict(usuario):
    fecha_registro = usuario[9].strftime("%Y-%m-%d") if usuario[9] else None
    nombre_partes = separar_nombre_completo(usuario[1])

    return {
        "id_usuario": usuario[0],
        "nombre": usuario[1],
        "nombres": nombre_partes["nombres"],
        "apellido_paterno": nombre_partes["apellido_paterno"],
        "apellido_materno": nombre_partes["apellido_materno"],
        "numero_control": usuario[2],
        "carrera": usuario[3],
        "grupo": usuario[4],
        "correo": usuario[5],
        "rol": usuario[6],
        "estado": usuario[7],
        "credencial_codigo": usuario[8],
        "fecha_registro": fecha_registro,
    }


@usuarios_bp.route('/usuarios')
def usuarios():
    if not requiere_sesion():
        return redirect('/')

    feedback = session.pop(USUARIOS_FEEDBACK_KEY, {})
    usuarios_raw = obtener_usuarios()
    usuarios_lista = [usuario_a_dict(usuario) for usuario in usuarios_raw]

    return render_template(
        'usuarios.html',
        usuarios=usuarios_lista,
        roles=ROLES,
        estados=ESTADOS,
        mensaje=feedback.get("mensaje", ""),
        tipo_mensaje=feedback.get("tipo", "ok")
    )


@usuarios_bp.route('/usuarios/crear', methods=['POST'])
def crear():
    if not requiere_sesion():
        return redirect('/')

    datos = obtener_datos_formulario()
    error = validar_datos(datos)

    if error:
        return redirigir_usuarios(error, "error")

    password_hash = hash_password_temporal(datos["numero_control"])
    id_usuario = crear_usuario(
        datos["nombre"],
        datos["numero_control"],
        datos["carrera"],
        datos["grupo"],
        datos["correo"],
        password_hash,
        datos["rol"],
        datos["estado"],
    )

    usuario = usuario_a_dict(obtener_usuario_por_id(id_usuario))

    try:
        correo_enviado = enviar_credencial_por_correo(usuario)
    except Exception as e:
        print("ERROR ENVIANDO CREDENCIAL:", e)
        correo_enviado = False

    if correo_enviado:
        return redirigir_usuarios("Usuario registrado y credencial enviada por correo")

    return redirigir_usuarios(
        "Usuario registrado. Credencial disponible en el boton QR"
    )


@usuarios_bp.route('/usuarios/<int:id_usuario>/editar', methods=['POST'])
def editar(id_usuario):
    if not requiere_sesion():
        return redirect('/')

    datos = obtener_datos_formulario()
    error = validar_datos(datos, id_excluir=id_usuario)

    if error:
        return redirigir_usuarios(error, "error")

    actualizar_usuario(
        id_usuario,
        datos["nombre"],
        datos["numero_control"],
        datos["carrera"],
        datos["grupo"],
        datos["correo"],
        datos["rol"],
        datos["estado"],
    )

    return redirigir_usuarios("Usuario actualizado correctamente")


@usuarios_bp.route('/usuarios/<int:id_usuario>/eliminar', methods=['POST'])
def eliminar(id_usuario):
    if not requiere_sesion():
        return redirect('/')

    desactivar_usuario(id_usuario)
    return redirigir_usuarios("Usuario marcado como inactivo")


@usuarios_bp.route('/usuarios/<int:id_usuario>/enviar-credencial', methods=['POST'])
def enviar_credencial(id_usuario):
    if not requiere_sesion():
        return redirect('/')

    usuario = obtener_usuario_por_id(id_usuario)

    if not usuario:
        return redirigir_usuarios("Usuario no encontrado", "error")

    try:
        enviado = enviar_credencial_por_correo(usuario_a_dict(usuario))
    except Exception as e:
        print("ERROR ENVIANDO CREDENCIAL:", e)
        enviado = False

    if enviado:
        return redirigir_usuarios("Credencial enviada por correo")

    return redirigir_usuarios(
        "No se pudo enviar. Revisa la configuracion SMTP",
        "error"
    )


@usuarios_bp.route('/usuarios/<int:id_usuario>/credencial')
def credencial(id_usuario):
    if not requiere_sesion():
        return redirect('/')

    usuario = obtener_usuario_por_id(id_usuario)

    if not usuario:
        return redirigir_usuarios("Usuario no encontrado", "error")

    return render_template(
        'credencial_usuario.html',
        usuario=usuario_a_dict(usuario)
    )
