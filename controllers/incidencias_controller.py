from flask import Blueprint, redirect, render_template, request, session, url_for

from models.incidencia_model import (
    cambiar_estado_incidencia,
    crear_incidencia,
    existe_equipo,
    obtener_equipos_para_select,
    obtener_incidencia_por_id,
    obtener_incidencias,
)


incidencias_bp = Blueprint('incidencias', __name__)

ESTADOS = ("Abierta", "En proceso", "Resuelta")
INCIDENCIAS_FEEDBACK_KEY = "incidencias_feedback"


def requiere_sesion():
    return 'user_id' in session


def redirigir_incidencias(mensaje="", tipo="ok"):
    if mensaje:
        session[INCIDENCIAS_FEEDBACK_KEY] = {"mensaje": mensaje, "tipo": tipo}
    return redirect(url_for('incidencias.incidencias'))


def limpiar_texto(valor):
    return (valor or "").strip()


def incidencia_a_dict(incidencia):
    fecha_reporte = incidencia[8].strftime("%Y-%m-%d") if incidencia[8] else None
    fecha_actualizacion = incidencia[9].strftime("%Y-%m-%d %H:%M") if incidencia[9] else None

    return {
        "id_incidencia": incidencia[0],
        "folio": incidencia[1],
        "id_equipo": incidencia[2],
        "equipo": incidencia[3],
        "descripcion": incidencia[4],
        "estado": incidencia[5],
        "id_usuario_reporta": incidencia[6],
        "reportado_por": incidencia[7],
        "fecha_reporte": fecha_reporte,
        "fecha_actualizacion": fecha_actualizacion,
    }


def equipo_a_dict(equipo):
    ubicacion = equipo[3] or "Sin ubicación"
    return {
        "id_equipo": equipo[0],
        "codigo": equipo[1],
        "nombre": equipo[2],
        "ubicacion": ubicacion,
        "label": f"{equipo[2]} ({equipo[1]}) - {ubicacion}",
    }


def calcular_estadisticas(incidencias_lista):
    return {
        "abiertas": sum(1 for incidencia in incidencias_lista if incidencia["estado"] == "Abierta"),
        "en_proceso": sum(1 for incidencia in incidencias_lista if incidencia["estado"] == "En proceso"),
        "resueltas": sum(1 for incidencia in incidencias_lista if incidencia["estado"] == "Resuelta"),
    }


@incidencias_bp.route('/incidencias')
def incidencias():
    if not requiere_sesion():
        return redirect('/')

    feedback = session.pop(INCIDENCIAS_FEEDBACK_KEY, {})
    incidencias_lista = [incidencia_a_dict(incidencia) for incidencia in obtener_incidencias()]
    equipos_lista = [equipo_a_dict(equipo) for equipo in obtener_equipos_para_select()]

    return render_template(
        'incidencias.html',
        incidencias=incidencias_lista,
        equipos=equipos_lista,
        estados=ESTADOS,
        estadisticas=calcular_estadisticas(incidencias_lista),
        mensaje=feedback.get("mensaje", ""),
        tipo_mensaje=feedback.get("tipo", "ok")
    )


@incidencias_bp.route('/incidencias/crear', methods=['POST'])
def crear():
    if not requiere_sesion():
        return redirect('/')

    id_equipo = limpiar_texto(request.form.get("id_equipo"))
    descripcion = limpiar_texto(request.form.get("descripcion"))

    if not id_equipo or not id_equipo.isdigit():
        return redirigir_incidencias("Seleccione un equipo", "error")

    if not descripcion:
        return redirigir_incidencias("La descripcion del problema es obligatoria", "error")

    if len(descripcion) > 2000:
        return redirigir_incidencias("La descripcion no debe exceder 2000 caracteres", "error")

    id_equipo = int(id_equipo)

    if not existe_equipo(id_equipo):
        return redirigir_incidencias("Equipo no encontrado", "error")

    crear_incidencia(id_equipo, descripcion, session["user_id"])
    return redirigir_incidencias("Incidencia reportada correctamente")


@incidencias_bp.route('/incidencias/<int:id_incidencia>/estado', methods=['POST'])
def cambiar_estado(id_incidencia):
    if not requiere_sesion():
        return redirect('/')

    estado = limpiar_texto(request.form.get("estado"))

    if estado not in ESTADOS:
        return redirigir_incidencias("Estado no valido", "error")

    if not obtener_incidencia_por_id(id_incidencia):
        return redirigir_incidencias("Incidencia no encontrada", "error")

    cambiar_estado_incidencia(id_incidencia, estado)
    return redirigir_incidencias("Estado de la incidencia actualizado")
