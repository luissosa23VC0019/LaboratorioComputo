from flask import Blueprint, redirect, render_template, request, session, url_for

from models.equipo_model import (
    actualizar_equipo,
    cambiar_estado_equipo,
    crear_equipo,
    eliminar_equipo,
    existe_codigo_equipo,
    obtener_equipo_por_id,
    obtener_equipos,
)


equipos_bp = Blueprint('equipos', __name__)

TIPOS = ("Computadora", "Laptop", "Impresora", "Proyector", "Otro")
ESTADOS = ("Disponible", "En uso", "Mantenimiento")
CONDICIONES = ("Funcional", "Dañado", "En reparación")
EQUIPOS_FEEDBACK_KEY = "equipos_feedback"


def requiere_sesion():
    return 'user_id' in session


def redirigir_equipos(mensaje="", tipo="ok"):
    if mensaje:
        session[EQUIPOS_FEEDBACK_KEY] = {"mensaje": mensaje, "tipo": tipo}
    return redirect(url_for('equipos.equipos'))


def limpiar_texto(valor):
    return (valor or "").strip()


def obtener_datos_formulario():
    return {
        "codigo": limpiar_texto(request.form.get("codigo")).upper(),
        "nombre": limpiar_texto(request.form.get("nombre")),
        "tipo": limpiar_texto(request.form.get("tipo")) or "Computadora",
        "ubicacion": limpiar_texto(request.form.get("ubicacion")),
        "estado": limpiar_texto(request.form.get("estado")) or "Disponible",
        "condicion": limpiar_texto(request.form.get("condicion")) or "Funcional",
    }


def validar_datos(datos, id_excluir=None):
    if not datos["codigo"] or not datos["nombre"]:
        return "Codigo de equipo y nombre son obligatorios"

    if len(datos["codigo"]) > 20:
        return "El codigo no debe exceder 20 caracteres"

    if len(datos["nombre"]) > 50:
        return "El nombre no debe exceder 50 caracteres"

    if datos["estado"] not in ESTADOS:
        return "Estado no valido"

    if datos["condicion"] not in CONDICIONES:
        return "Condicion no valida"

    if existe_codigo_equipo(datos["codigo"], id_excluir):
        return "Ya existe un equipo con ese codigo"

    return None


def equipo_a_dict(equipo):
    fecha_registro = equipo[9].strftime("%Y-%m-%d") if equipo[9] else None

    return {
        "id_equipo": equipo[0],
        "codigo": equipo[1],
        "nombre": equipo[2],
        "tipo": equipo[3] or "Computadora",
        "ubicacion": equipo[4] or "N/A",
        "estado": equipo[5] or "Disponible",
        "condicion": equipo[6] or "Funcional",
        "id_usuario_asignado": equipo[7],
        "usuario_asignado": equipo[8] or "",
        "fecha_registro": fecha_registro,
    }


def calcular_estadisticas(equipos_lista):
    return {
        "total": len(equipos_lista),
        "disponibles": sum(1 for equipo in equipos_lista if equipo["estado"] == "Disponible"),
        "en_uso": sum(1 for equipo in equipos_lista if equipo["estado"] == "En uso"),
        "mantenimiento": sum(1 for equipo in equipos_lista if equipo["estado"] == "Mantenimiento"),
    }


@equipos_bp.route('/equipos')
def equipos():
    if not requiere_sesion():
        return redirect('/')

    filtro = limpiar_texto(request.args.get("filtro")) or "Todos"
    if filtro not in ("Todos", *ESTADOS):
        filtro = "Todos"

    feedback = session.pop(EQUIPOS_FEEDBACK_KEY, {})
    equipos_raw = obtener_equipos()
    equipos_lista = [equipo_a_dict(equipo) for equipo in equipos_raw]
    estadisticas = calcular_estadisticas(equipos_lista)

    if filtro != "Todos":
        equipos_lista = [equipo for equipo in equipos_lista if equipo["estado"] == filtro]

    return render_template(
        'equipos.html',
        equipos=equipos_lista,
        estadisticas=estadisticas,
        tipos=TIPOS,
        estados=ESTADOS,
        condiciones=CONDICIONES,
        filtro=filtro,
        mensaje=feedback.get("mensaje", ""),
        tipo_mensaje=feedback.get("tipo", "ok")
    )


@equipos_bp.route('/equipos/crear', methods=['POST'])
def crear():
    if not requiere_sesion():
        return redirect('/')

    datos = obtener_datos_formulario()
    error = validar_datos(datos)

    if error:
        return redirigir_equipos(error, "error")

    crear_equipo(
        datos["codigo"],
        datos["nombre"],
        datos["tipo"],
        datos["ubicacion"],
        datos["estado"],
        datos["condicion"],
    )

    return redirigir_equipos("Equipo registrado correctamente")


@equipos_bp.route('/equipos/<int:id_equipo>/editar', methods=['POST'])
def editar(id_equipo):
    if not requiere_sesion():
        return redirect('/')

    if not obtener_equipo_por_id(id_equipo):
        return redirigir_equipos("Equipo no encontrado", "error")

    datos = obtener_datos_formulario()
    error = validar_datos(datos, id_excluir=id_equipo)

    if error:
        return redirigir_equipos(error, "error")

    actualizar_equipo(
        id_equipo,
        datos["codigo"],
        datos["nombre"],
        datos["tipo"],
        datos["ubicacion"],
        datos["estado"],
        datos["condicion"],
    )

    return redirigir_equipos("Equipo actualizado correctamente")


@equipos_bp.route('/equipos/<int:id_equipo>/estado', methods=['POST'])
def cambiar_estado(id_equipo):
    if not requiere_sesion():
        return redirect('/')

    estado = limpiar_texto(request.form.get("estado"))

    if estado not in ESTADOS:
        return redirigir_equipos("Estado no valido", "error")

    if not obtener_equipo_por_id(id_equipo):
        return redirigir_equipos("Equipo no encontrado", "error")

    cambiar_estado_equipo(id_equipo, estado)
    return redirigir_equipos("Estado del equipo actualizado")


@equipos_bp.route('/equipos/<int:id_equipo>/eliminar', methods=['POST'])
def eliminar(id_equipo):
    if not requiere_sesion():
        return redirect('/')

    if not obtener_equipo_por_id(id_equipo):
        return redirigir_equipos("Equipo no encontrado", "error")

    try:
        eliminar_equipo(id_equipo)
    except Exception:
        return redirigir_equipos(
            "No se puede eliminar porque el equipo tiene historial de acceso",
            "error"
        )

    return redirigir_equipos("Equipo eliminado correctamente")
