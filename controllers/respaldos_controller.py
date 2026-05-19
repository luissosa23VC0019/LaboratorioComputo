from flask import Blueprint, redirect, render_template, request, send_file, session, url_for

from models.respaldo_model import (
    crear_respaldo,
    ejecutar_respaldos_pendientes,
    guardar_configuracion,
    listar_respaldos,
    obtener_archivo_respaldo,
    obtener_configuracion,
    obtener_resumen,
    restaurar_desde_archivo,
    restaurar_desde_stream,
)


respaldos_bp = Blueprint("respaldos", __name__)
RESPALDOS_FEEDBACK_KEY = "respaldos_feedback"


def requiere_sesion():
    return "user_id" in session


def redirigir_respaldos(mensaje="", tipo="ok"):
    if mensaje:
        session[RESPALDOS_FEEDBACK_KEY] = {"mensaje": mensaje, "tipo": tipo}
    return redirect(url_for("respaldos.respaldos"))


def usuario_actual():
    return session.get("user_name", "Sistema")


@respaldos_bp.route("/respaldos")
def respaldos():
    if not requiere_sesion():
        return redirect("/")

    feedback = session.pop(RESPALDOS_FEEDBACK_KEY, {})

    try:
        creados = ejecutar_respaldos_pendientes(usuario_actual())
        if creados and not feedback:
            feedback = {
                "mensaje": f"Se genero {len(creados)} respaldo automatico pendiente",
                "tipo": "ok",
            }
    except Exception as error:
        if not feedback:
            feedback = {
                "mensaje": f"No se pudo verificar la programacion automatica: {error}",
                "tipo": "error",
            }

    return render_template(
        "respaldos.html",
        respaldos=listar_respaldos(),
        resumen=obtener_resumen(),
        configuracion=obtener_configuracion(),
        mensaje=feedback.get("mensaje", ""),
        tipo_mensaje=feedback.get("tipo", "ok"),
    )


@respaldos_bp.route("/respaldos/generar", methods=["POST"])
def generar():
    if not requiere_sesion():
        return redirect("/")

    try:
        respaldo = crear_respaldo("Manual", usuario_actual(), "manual")
    except Exception as error:
        return redirigir_respaldos(f"No se pudo generar el respaldo: {error}", "error")

    return redirigir_respaldos(f"Respaldo generado correctamente: {respaldo['archivo']}")


@respaldos_bp.route("/respaldos/programacion", methods=["POST"])
def programacion():
    if not requiere_sesion():
        return redirect("/")

    diario = request.form.get("diario") == "on"
    semanal = request.form.get("semanal") == "on"
    guardar_configuracion(diario, semanal)
    return redirigir_respaldos("Programacion de respaldos actualizada")


@respaldos_bp.route("/respaldos/restaurar", methods=["POST"])
def restaurar():
    if not requiere_sesion():
        return redirect("/")

    archivo = request.files.get("archivo")
    if not archivo or not archivo.filename:
        return redirigir_respaldos("Seleccione un archivo de respaldo", "error")

    try:
        restaurar_desde_stream(archivo.stream)
    except Exception as error:
        return redirigir_respaldos(f"No se pudo restaurar el respaldo: {error}", "error")

    return redirigir_respaldos("Sistema restaurado correctamente")


@respaldos_bp.route("/respaldos/<path:nombre_archivo>/restaurar", methods=["POST"])
def restaurar_existente(nombre_archivo):
    if not requiere_sesion():
        return redirect("/")

    ruta = obtener_archivo_respaldo(nombre_archivo)
    if not ruta:
        return redirigir_respaldos("Archivo de respaldo no encontrado", "error")

    try:
        restaurar_desde_archivo(ruta)
    except Exception as error:
        return redirigir_respaldos(f"No se pudo restaurar el respaldo: {error}", "error")

    return redirigir_respaldos("Sistema restaurado correctamente")


@respaldos_bp.route("/respaldos/<path:nombre_archivo>/descargar")
def descargar(nombre_archivo):
    if not requiere_sesion():
        return redirect("/")

    ruta = obtener_archivo_respaldo(nombre_archivo)
    if not ruta:
        return redirigir_respaldos("Archivo de respaldo no encontrado", "error")

    return send_file(ruta, as_attachment=True, download_name=ruta.name)
