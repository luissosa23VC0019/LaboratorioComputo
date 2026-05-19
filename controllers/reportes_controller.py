from datetime import date, time
from html import escape
from io import BytesIO
import textwrap

from flask import Blueprint, Response, redirect, render_template, request, session

from models.reportes_model import (
    obtener_bitacora_accesos,
    obtener_bitacora_incidencias,
    obtener_reporte_equipos,
    obtener_reporte_usuarios,
    obtener_resumen_reporte,
)


reportes_bp = Blueprint('reportes', __name__)

TIPOS_REPORTE = ("General", "Accesos", "Incidencias", "Equipos")
MOVIMIENTOS_ACCESO = ("Entrada", "Salida", "Ambas")


def requiere_sesion():
    return 'user_id' in session


def fecha_iso(valor):
    if hasattr(valor, "strftime"):
        return valor.strftime("%Y-%m-%d")
    return str(valor or "")


def normalizar_hora(valor, predeterminada):
    try:
        return time.fromisoformat(valor or "").strftime("%H:%M")
    except ValueError:
        return predeterminada


def obtener_parametros_reporte():
    hoy = date.today()
    inicio_default = hoy.replace(day=1)

    tipo = request.args.get("tipo", "General")
    if tipo not in TIPOS_REPORTE:
        tipo = "General"

    try:
        fecha_inicio = date.fromisoformat(request.args.get("fecha_inicio", ""))
    except ValueError:
        fecha_inicio = inicio_default

    try:
        fecha_fin = date.fromisoformat(request.args.get("fecha_fin", ""))
    except ValueError:
        fecha_fin = hoy

    if tipo == "Accesos":
        hora_inicio = normalizar_hora(request.args.get("hora_inicio"), "00:00")
        hora_fin = normalizar_hora(request.args.get("hora_fin"), "23:59")
        movimiento = request.args.get("movimiento", "Entrada")
        if movimiento not in MOVIMIENTOS_ACCESO:
            movimiento = "Entrada"
    else:
        hora_inicio = "00:00"
        hora_fin = "23:59"
        movimiento = "Ambas"

    if fecha_inicio > fecha_fin:
        fecha_inicio, fecha_fin = fecha_fin, fecha_inicio

    if hora_inicio > hora_fin:
        hora_inicio, hora_fin = hora_fin, hora_inicio

    return tipo, fecha_inicio.isoformat(), fecha_fin.isoformat(), hora_inicio, hora_fin, movimiento


def formatear_accesos(rows):
    return [
        {
            "id": f"#{row[0]}",
            "usuario": row[1],
            "accion": row[2],
            "equipo": row[3],
            "fecha": fecha_iso(row[4]),
            "hora": row[5],
            "rol": row[6] if len(row) > 6 else "",
            "carrera": row[7] if len(row) > 7 else "",
            "grupo": row[8] if len(row) > 8 else "",
            "fecha_hora": row[9] if len(row) > 9 else None,
            "matricula": row[10] if len(row) > 10 else "",
        }
        for row in rows
    ]


def formatear_incidencias(rows):
    return [
        {
            "folio": row[0],
            "equipo": row[1],
            "descripcion": row[2],
            "reportado_por": row[3],
            "fecha": fecha_iso(row[4]),
            "estado": row[5],
        }
        for row in rows
    ]


def formatear_equipos(rows):
    return [
        {
            "codigo": row[0],
            "nombre": row[1],
            "tipo": row[2] or "N/A",
            "ubicacion": row[3] or "N/A",
            "estado": row[4],
            "condicion": row[5],
            "asignado_a": row[6],
            "fecha": fecha_iso(row[7]) if len(row) > 7 else "N/A",
        }
        for row in rows
    ]


def formatear_usuarios(rows):
    return [
        {
            "nombre": row[0],
            "numero_control": row[1] or "N/A",
            "correo": row[2],
            "rol": row[3],
            "estado": row[4],
            "fecha": fecha_iso(row[5]),
        }
        for row in rows
    ]


def obtener_datos_reporte(tipo, fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento):
    return {
        "tipo": tipo,
        "fecha_inicio": fecha_inicio,
        "fecha_fin": fecha_fin,
        "hora_inicio": hora_inicio,
        "hora_fin": hora_fin,
        "movimiento": movimiento,
        "resumen": obtener_resumen_reporte(fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento),
        "accesos": formatear_accesos(obtener_bitacora_accesos(fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento)),
        "incidencias": formatear_incidencias(obtener_bitacora_incidencias(fecha_inicio, fecha_fin)),
        "equipos": formatear_equipos(obtener_reporte_equipos(fecha_inicio, fecha_fin)),
        "usuarios": formatear_usuarios(obtener_reporte_usuarios()),
    }


def secciones_para_tipo(datos):
    tipo = datos["tipo"]
    secciones = []

    if tipo in ("General", "Accesos"):
        secciones.append((
            "Bitacora de Accesos",
            ["ID", "Usuario", "Matricula", "Accion", "Equipo", "Fecha", "Hora"],
            [
                [a["id"], a["usuario"], a["matricula"], a["accion"], a["equipo"], a["fecha"], a["hora"]]
                for a in datos["accesos"]
            ],
        ))

    if tipo in ("General", "Incidencias"):
        secciones.append((
            "Bitacora de Incidencias",
            ["Folio", "Equipo", "Descripcion", "Reportado Por", "Fecha", "Estado"],
            [
                [i["folio"], i["equipo"], i["descripcion"], i["reportado_por"], i["fecha"], i["estado"]]
                for i in datos["incidencias"]
            ],
        ))

    if tipo == "Equipos":
        secciones.append((
            "Inventario de Equipos",
            ["Codigo", "Nombre", "Tipo", "Ubicacion", "Estado", "Condicion", "Asignado a", "Fecha"],
            [
                [e["codigo"], e["nombre"], e["tipo"], e["ubicacion"], e["estado"], e["condicion"], e["asignado_a"], e["fecha"]]
                for e in datos["equipos"]
            ],
        ))

    return secciones


@reportes_bp.route('/reportes')
def reportes():
    if not requiere_sesion():
        return redirect('/')

    tipo, fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento = obtener_parametros_reporte()
    datos = obtener_datos_reporte(tipo, fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento)

    return render_template(
        'reportes.html',
        tipos_reporte=TIPOS_REPORTE,
        movimientos_acceso=MOVIMIENTOS_ACCESO,
        **datos
    )


@reportes_bp.route('/reportes/exportar/<formato>')
def exportar(formato):
    if not requiere_sesion():
        return redirect('/')

    tipo, fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento = obtener_parametros_reporte()
    datos = obtener_datos_reporte(tipo, fecha_inicio, fecha_fin, hora_inicio, hora_fin, movimiento)

    if formato == "excel":
        return exportar_excel(datos)

    if formato == "pdf":
        return exportar_pdf(datos)

    return redirect('/reportes')


def exportar_excel(datos):
    resumen = datos["resumen"]
    partes = [
        "<html><head><meta charset='UTF-8'></head><body>",
        f"<h1>Reportes y Bitacora - {escape(datos['tipo'])}</h1>",
        f"<p>Periodo: {escape(datos['fecha_inicio'])} a {escape(datos['fecha_fin'])}</p>",
        (
            f"<p>Horario: {escape(datos['hora_inicio'])} a {escape(datos['hora_fin'])} | "
            f"Movimiento: {escape(datos['movimiento'])}</p>"
            if datos["tipo"] == "Accesos"
            else ""
        ),
        "<table border='1'>",
        "<tr><th>Total Usuarios</th><th>Total Equipos</th><th>Accesos Periodo</th><th>Incidencias Periodo</th></tr>",
        (
            f"<tr><td>{resumen['total_usuarios']}</td><td>{resumen['total_equipos']}</td>"
            f"<td>{resumen['total_accesos']}</td><td>{resumen['total_incidencias']}</td></tr>"
        ),
        "</table>",
    ]

    for titulo, encabezados, filas in secciones_para_tipo(datos):
        partes.append(f"<h2>{escape(titulo)}</h2>")
        partes.append("<table border='1'>")
        partes.append("<tr>" + "".join(f"<th>{escape(h)}</th>" for h in encabezados) + "</tr>")
        for fila in filas:
            partes.append("<tr>" + "".join(f"<td>{escape(str(celda))}</td>" for celda in fila) + "</tr>")
        partes.append("</table>")

    partes.append("</body></html>")
    contenido = "\n".join(partes).encode("utf-8")
    nombre = f"reporte_{datos['tipo'].lower()}_{datos['fecha_inicio']}_{datos['fecha_fin']}.xls"

    return Response(
        contenido,
        mimetype="application/vnd.ms-excel",
        headers={"Content-Disposition": f"attachment; filename={nombre}"}
    )


def pdf_escape(texto):
    texto = str(texto).replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    return texto


def generar_pdf_lineas(lineas):
    ancho, alto = 792, 612
    margen_x, y_inicial, salto = 36, 560, 14
    lineas_por_pagina = 38
    paginas = []

    for i in range(0, len(lineas), lineas_por_pagina):
        pagina = lineas[i:i + lineas_por_pagina]
        contenido = BytesIO()
        contenido.write(b"BT\n/F1 10 Tf\n")
        contenido.write(f"{margen_x} {y_inicial} Td\n".encode("latin-1"))
        for linea in pagina:
            texto = pdf_escape(linea).encode("latin-1", errors="replace").decode("latin-1")
            contenido.write(f"({texto}) Tj\n0 -{salto} Td\n".encode("latin-1", errors="replace"))
        contenido.write(b"ET\n")
        paginas.append(contenido.getvalue())

    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
    ]

    kids = []
    for idx, contenido in enumerate(paginas):
        page_id = 3 + idx * 2
        content_id = page_id + 1
        kids.append(f"{page_id} 0 R")
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho} {alto}] "
            f"/Resources << /Font << /F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica >> >> >> "
            f"/Contents {content_id} 0 R >>".encode("latin-1")
        )
        objetos.append(b"<< /Length " + str(len(contenido)).encode("latin-1") + b" >>\nstream\n" + contenido + b"endstream")

    objetos[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(paginas)} >>".encode("latin-1")

    pdf = BytesIO()
    pdf.write(b"%PDF-1.4\n")
    offsets = []

    for idx, objeto in enumerate(objetos, start=1):
        offsets.append(pdf.tell())
        pdf.write(f"{idx} 0 obj\n".encode("latin-1"))
        pdf.write(objeto)
        pdf.write(b"\nendobj\n")

    xref = pdf.tell()
    pdf.write(f"xref\n0 {len(objetos) + 1}\n".encode("latin-1"))
    pdf.write(b"0000000000 65535 f \n")
    for offset in offsets:
        pdf.write(f"{offset:010d} 00000 n \n".encode("latin-1"))
    pdf.write(
        f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode("latin-1")
    )
    return pdf.getvalue()


class PDFDibujo:
    def __init__(self):
        self.operaciones = []

    def texto(self, x, y, texto, tamano=9, fuente="F1", alineacion="left"):
        texto = str(texto or "").replace("\r", " ").replace("\n", " ").strip()
        ancho_estimado = len(texto) * tamano * 0.48
        if alineacion == "center":
            x -= ancho_estimado / 2
        elif alineacion == "right":
            x -= ancho_estimado

        self.operaciones.append(
            f"BT /{fuente} {tamano} Tf {x:.2f} {y:.2f} Td ({pdf_escape(texto)}) Tj ET"
        )

    def linea(self, x1, y1, x2, y2, grosor=0.6):
        self.operaciones.append(
            f"{grosor:.2f} w {x1:.2f} {y1:.2f} m {x2:.2f} {y2:.2f} l S"
        )

    def rectangulo(self, x, y, ancho, alto, grosor=0.6):
        self.operaciones.append(
            f"{grosor:.2f} w {x:.2f} {y:.2f} {ancho:.2f} {alto:.2f} re S"
        )

    def relleno_gris(self, x, y, ancho, alto, gris=0.92):
        self.operaciones.append(
            f"q {gris:.3f} g {x:.2f} {y:.2f} {ancho:.2f} {alto:.2f} re f Q"
        )

    def contenido(self):
        return "\n".join(self.operaciones).encode("latin-1", errors="replace")


def generar_pdf_dibujado(paginas, ancho=612, alto=792):
    if not paginas:
        paginas = [b""]

    objetos = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        None,
    ]
    kids = []
    recursos = (
        b"<< /Font << "
        b"/F1 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >> "
        b"/F2 << /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >> "
        b">> >>"
    )

    for idx, contenido in enumerate(paginas):
        page_id = 3 + idx * 2
        content_id = page_id + 1
        kids.append(f"{page_id} 0 R")
        objetos.append(
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {ancho} {alto}] "
            f"/Resources {recursos.decode('latin-1')} /Contents {content_id} 0 R >>".encode("latin-1")
        )
        objetos.append(
            b"<< /Length " + str(len(contenido)).encode("latin-1") +
            b" >>\nstream\n" + contenido + b"\nendstream"
        )

    objetos[1] = f"<< /Type /Pages /Kids [{' '.join(kids)}] /Count {len(paginas)} >>".encode("latin-1")

    pdf = BytesIO()
    pdf.write(b"%PDF-1.4\n")
    offsets = []

    for idx, objeto in enumerate(objetos, start=1):
        offsets.append(pdf.tell())
        pdf.write(f"{idx} 0 obj\n".encode("latin-1"))
        pdf.write(objeto)
        pdf.write(b"\nendobj\n")

    xref = pdf.tell()
    pdf.write(f"xref\n0 {len(objetos) + 1}\n".encode("latin-1"))
    pdf.write(b"0000000000 65535 f \n")
    for offset in offsets:
        pdf.write(f"{offset:010d} 00000 n \n".encode("latin-1"))
    pdf.write(
        f"trailer << /Size {len(objetos) + 1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF".encode("latin-1")
    )
    return pdf.getvalue()


def texto_limitado(texto, maximo):
    texto = str(texto or "").replace("\r", " ").replace("\n", " ").strip()
    if len(texto) <= maximo:
        return texto
    return texto[:max(0, maximo - 3)].rstrip() + "..."


def hora_corta(valor):
    if hasattr(valor, "strftime"):
        return valor.strftime("%H:%M")
    texto = str(valor or "")
    return texto[:5]


def fecha_de_acceso(acceso):
    fecha_hora = acceso.get("fecha_hora")
    if fecha_hora:
        return fecha_iso(fecha_hora)
    return acceso.get("fecha") or ""


def hora_de_acceso(acceso):
    fecha_hora = acceso.get("fecha_hora")
    if fecha_hora:
        return hora_corta(fecha_hora)
    return hora_corta(acceso.get("hora"))


def clave_fecha_hora(acceso):
    fecha_hora = acceso.get("fecha_hora")
    if hasattr(fecha_hora, "strftime"):
        return fecha_hora.strftime("%Y-%m-%d %H:%M:%S")
    return f"{acceso.get('fecha', '')} {acceso.get('hora', '')}"


def separar_nombre(nombre):
    partes = [parte for parte in str(nombre or "").split() if parte]
    if not partes:
        return "", "", ""
    if len(partes) == 1:
        return partes[0], "", ""
    if len(partes) == 2:
        return partes[0], partes[1], ""
    return " ".join(partes[:-2]), partes[-2], partes[-1]


def crear_sesiones_bitacora(accesos):
    registros = [
        acceso for acceso in accesos
        if acceso.get("rol") != "Administrador"
    ]
    registros.sort(key=clave_fecha_hora)

    sesiones = []
    actual = None

    for acceso in registros:
        rol = acceso.get("rol")
        fecha = fecha_de_acceso(acceso)

        if rol == "Docente" and acceso.get("accion") == "Entrada":
            actual = {
                "docente": acceso["usuario"],
                "docente_matricula": acceso.get("matricula", ""),
                "fecha": fecha,
                "inicio": acceso.get("fecha_hora"),
                "alumnos": [],
            }
            sesiones.append(actual)
            continue

        if rol == "Docente":
            continue

        if actual is None or actual["fecha"] != fecha:
            actual = {
                "docente": "N/A",
                "docente_matricula": "",
                "fecha": fecha,
                "inicio": acceso.get("fecha_hora"),
                "alumnos": [],
            }
            sesiones.append(actual)

        actual["alumnos"].append(acceso)

    if not sesiones:
        sesiones.append({
            "docente": "N/A",
            "docente_matricula": "",
            "fecha": "",
            "inicio": None,
            "alumnos": [],
        })

    return sesiones


def carreras_sesion(alumnos):
    carreras = sorted({
        str(alumno.get("carrera") or "").strip()
        for alumno in alumnos
        if str(alumno.get("carrera") or "").strip()
    })
    if len(carreras) == 1:
        return carreras[0]
    if len(carreras) > 1:
        return "Varias"
    return ""


def horario_sesion(sesion, alumnos):
    horas = []
    if sesion.get("inicio"):
        horas.append(hora_corta(sesion["inicio"]))
    horas.extend(hora_de_acceso(alumno) for alumno in alumnos if hora_de_acceso(alumno))
    horas = [hora for hora in horas if hora]
    if not horas:
        return ""
    if horas[0] == horas[-1]:
        return horas[0]
    return f"{horas[0]} - {horas[-1]}"


def dibujar_campo(pagina, etiqueta, valor, x, y, ancho, etiqueta_ancho):
    pagina.texto(x, y, etiqueta, 8, "F2")
    pagina.linea(x + etiqueta_ancho, y - 2, x + ancho, y - 2)
    if valor:
        pagina.texto(x + etiqueta_ancho + 3, y, texto_limitado(valor, int((ancho - etiqueta_ancho) / 4.2)), 8)


def dibujar_encabezado_bitacora(pagina, sesion, alumnos, horario):
    pagina.rectangulo(30, 724, 82, 38, 0.8)
    pagina.texto(71, 746, "TecNM", 17, "F2", "center")
    pagina.texto(71, 733, "CAMPUS", 6, "F1", "center")

    pagina.rectangulo(502, 724, 64, 38, 0.8)
    pagina.texto(534, 746, "ITSVC", 13, "F2", "center")
    pagina.texto(534, 733, "COMPUTO", 6, "F1", "center")

    pagina.texto(306, 756, "Instituto Tecnologico Superior de Venustiano Carranza", 9, "F1", "center")
    pagina.texto(306, 743, "Direccion General", 8, "F1", "center")
    pagina.texto(306, 731, "Centro de Computo", 8, "F1", "center")

    pagina.texto(306, 692, "BITACORA DE CLASE EN LABORATORIO DE COMPUTO", 11, "F2", "center")

    fecha = sesion.get("fecha") or ""
    dibujar_campo(pagina, "MATERIA:", "", 30, 666, 198, 52)
    dibujar_campo(pagina, "DOCENTE:", sesion.get("docente"), 238, 666, 228, 54)
    dibujar_campo(pagina, "MATRICULA:", sesion.get("docente_matricula"), 480, 666, 100, 58)

    dibujar_campo(pagina, "CARRERA:", carreras_sesion(alumnos), 30, 642, 184, 54)
    dibujar_campo(pagina, "SEMESTRE:", "", 224, 642, 120, 60)
    dibujar_campo(pagina, "HORARIO:", horario, 354, 642, 112, 52)
    dibujar_campo(pagina, "FECHA:", fecha, 480, 642, 100, 38)


def dibujar_tabla_bitacora(pagina, alumnos, numero_inicial=1):
    x0 = 25
    y_top = 610
    header_h = 24
    row_h = 18
    rows = 25
    anchos = [34, 128, 128, 128, 70, 74]
    encabezados = ["No.", "NOMBRE(S)", "APELLIDO PATERNO", "APELLIDO MATERNO", "EQUIPO", "MATRICULA"]

    total = sum(anchos)
    y_bottom = y_top - header_h - (row_h * rows)

    pagina.relleno_gris(x0, y_top - header_h, total, header_h, 0.93)
    pagina.rectangulo(x0, y_bottom, total, header_h + row_h * rows, 0.8)

    x = x0
    for ancho in anchos[:-1]:
        x += ancho
        pagina.linea(x, y_bottom, x, y_top, 0.5)

    pagina.linea(x0, y_top - header_h, x0 + total, y_top - header_h, 0.7)
    for i in range(rows):
        y = y_top - header_h - row_h * (i + 1)
        pagina.linea(x0, y, x0 + total, y, 0.4)

    x = x0
    for encabezado, ancho in zip(encabezados, anchos):
        pagina.texto(x + ancho / 2, y_top - 15, encabezado, 7.5, "F2", "center")
        x += ancho

    for i in range(rows):
        alumno = alumnos[i] if i < len(alumnos) else None
        y_texto = y_top - header_h - row_h * (i + 1) + 5
        numero = numero_inicial + i
        pagina.texto(x0 + anchos[0] / 2, y_texto, str(numero), 8, "F1", "center")

        if not alumno:
            continue

        nombres, paterno, materno = separar_nombre(alumno["usuario"])
        equipo = alumno.get("equipo")
        equipo_texto = "" if equipo in ("-", "N/A", None) else str(equipo)
        valores = [
            texto_limitado(nombres, 25),
            texto_limitado(paterno, 22),
            texto_limitado(materno, 22),
            texto_limitado(equipo_texto, 12),
            texto_limitado(alumno.get("matricula", ""), 14),
        ]

        x = x0 + anchos[0]
        for valor, ancho in zip(valores, anchos[1:]):
            pagina.texto(x + 4, y_texto, valor, 8, "F1")
            x += ancho


def dibujar_pie_bitacora(pagina):
    pagina.texto(306, 82, "Av. Tecnologico S/N, Col. El Huasteco, Ciudad Lazaro Cardenas,", 8, "F1", "center")
    pagina.texto(306, 69, "Venustiano Carranza, Pue., C.P.73049, Tels. (746)8435753", 8, "F1", "center")
    pagina.texto(306, 56, "e-mail: c.computo@itsvc.edu.mx | vcarranza.tecnm.mx", 8, "F1", "center")


def generar_pdf_bitacora_clase(datos):
    paginas = []
    sesiones = crear_sesiones_bitacora(datos["accesos"])
    horario = f"{datos['hora_inicio']} - {datos['hora_fin']}"

    for sesion in sesiones:
        alumnos = sesion["alumnos"]
        bloques = [alumnos[i:i + 25] for i in range(0, len(alumnos), 25)] or [[]]

        for indice, bloque in enumerate(bloques):
            pagina = PDFDibujo()
            dibujar_encabezado_bitacora(pagina, sesion, alumnos, horario)
            dibujar_tabla_bitacora(pagina, bloque, numero_inicial=indice * 25 + 1)
            dibujar_pie_bitacora(pagina)
            paginas.append(pagina.contenido())

    return generar_pdf_dibujado(paginas)


def exportar_pdf_bitacora_clase(datos):
    contenido = generar_pdf_bitacora_clase(datos)
    hora_inicio = datos["hora_inicio"].replace(":", "")
    hora_fin = datos["hora_fin"].replace(":", "")
    movimiento = datos["movimiento"].lower()
    nombre = f"bitacora_clase_{movimiento}_{datos['fecha_inicio']}_{datos['fecha_fin']}_{hora_inicio}_{hora_fin}.pdf"

    return Response(
        contenido,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nombre}"}
    )


def dibujar_encabezado_reporte(pagina, titulo, fecha_inicio, fecha_fin, pagina_actual, total_paginas):
    pagina.rectangulo(36, 546, 72, 32, 0.8)
    pagina.texto(72, 566, "TecNM", 15, "F2", "center")
    pagina.texto(72, 554, "CAMPUS", 6, "F1", "center")

    pagina.rectangulo(684, 546, 72, 32, 0.8)
    pagina.texto(720, 566, "ITSVC", 12, "F2", "center")
    pagina.texto(720, 554, "COMPUTO", 6, "F1", "center")

    pagina.texto(396, 574, "Instituto Tecnologico Superior de Venustiano Carranza", 10, "F1", "center")
    pagina.texto(396, 561, "Direccion General", 8, "F1", "center")
    pagina.texto(396, 548, "Centro de Computo", 8, "F1", "center")
    pagina.texto(396, 520, titulo, 13, "F2", "center")
    pagina.texto(396, 501, f"Periodo: {fecha_inicio} a {fecha_fin}", 9, "F1", "center")
    pagina.texto(748, 501, f"Pag. {pagina_actual}/{total_paginas}", 8, "F1", "right")


def dibujar_pie_reporte(pagina):
    pagina.texto(396, 32, "Av. Tecnologico S/N, Col. El Huasteco, Ciudad Lazaro Cardenas,", 7.5, "F1", "center")
    pagina.texto(396, 21, "Venustiano Carranza, Pue., C.P.73049, Tels. (746)8435753", 7.5, "F1", "center")
    pagina.texto(396, 10, "e-mail: c.computo@itsvc.edu.mx | vcarranza.tecnm.mx", 7.5, "F1", "center")


def dibujar_tabla_reporte(pagina, encabezados, filas, anchos, numero_inicial=1):
    x0 = 36
    y_top = 466
    header_h = 24
    row_h = 17
    total = sum(anchos)
    rows = 22
    y_bottom = y_top - header_h - (row_h * rows)

    pagina.relleno_gris(x0, y_top - header_h, total, header_h, 0.93)
    pagina.rectangulo(x0, y_bottom, total, header_h + row_h * rows, 0.8)

    x = x0
    for ancho in anchos[:-1]:
        x += ancho
        pagina.linea(x, y_bottom, x, y_top, 0.45)

    pagina.linea(x0, y_top - header_h, x0 + total, y_top - header_h, 0.7)
    for i in range(rows):
        y = y_top - header_h - row_h * (i + 1)
        pagina.linea(x0, y, x0 + total, y, 0.35)

    x = x0
    for encabezado, ancho in zip(encabezados, anchos):
        pagina.texto(x + ancho / 2, y_top - 15, encabezado, 7.2, "F2", "center")
        x += ancho

    if not filas:
        pagina.texto(x0 + total / 2, y_top - header_h - 28, "Sin registros en el periodo seleccionado", 9, "F1", "center")
        return

    for i, fila in enumerate(filas[:rows]):
        y_texto = y_top - header_h - row_h * (i + 1) + 5
        x = x0
        for valor, ancho in zip(fila, anchos):
            maximo = max(6, int(ancho / 4.2))
            pagina.texto(x + 3, y_texto, texto_limitado(valor, maximo), 7.2, "F1")
            x += ancho


def generar_pdf_reporte_tabular(titulo, fecha_inicio, fecha_fin, encabezados, filas, anchos):
    rows = 22
    bloques = [filas[i:i + rows] for i in range(0, len(filas), rows)] or [[]]
    paginas = []
    total_paginas = len(bloques)

    for indice, bloque in enumerate(bloques, start=1):
        pagina = PDFDibujo()
        dibujar_encabezado_reporte(pagina, titulo, fecha_inicio, fecha_fin, indice, total_paginas)
        dibujar_tabla_reporte(pagina, encabezados, bloque, anchos, numero_inicial=(indice - 1) * rows + 1)
        dibujar_pie_reporte(pagina)
        paginas.append(pagina.contenido())

    return generar_pdf_dibujado(paginas, ancho=792, alto=612)


def exportar_pdf_incidencias(datos):
    encabezados = ["Folio", "Equipo", "Descripcion", "Reportado Por", "Fecha", "Estado"]
    filas = [
        [
            item["folio"],
            item["equipo"],
            item["descripcion"],
            item["reportado_por"],
            item["fecha"],
            item["estado"],
        ]
        for item in datos["incidencias"]
    ]
    contenido = generar_pdf_reporte_tabular(
        "REPORTE DE INCIDENCIAS",
        datos["fecha_inicio"],
        datos["fecha_fin"],
        encabezados,
        filas,
        [64, 100, 245, 120, 76, 115],
    )
    nombre = f"reporte_incidencias_{datos['fecha_inicio']}_{datos['fecha_fin']}.pdf"
    return Response(
        contenido,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nombre}"}
    )


def exportar_pdf_equipos(datos):
    encabezados = ["Codigo", "Nombre", "Tipo", "Ubicacion", "Estado", "Condicion", "Asignado a", "Fecha"]
    filas = [
        [
            item["codigo"],
            item["nombre"],
            item["tipo"],
            item["ubicacion"],
            item["estado"],
            item["condicion"],
            item["asignado_a"],
            item["fecha"],
        ]
        for item in datos["equipos"]
    ]
    contenido = generar_pdf_reporte_tabular(
        "REPORTE DE EQUIPOS",
        datos["fecha_inicio"],
        datos["fecha_fin"],
        encabezados,
        filas,
        [70, 105, 76, 90, 82, 86, 136, 75],
    )
    nombre = f"reporte_equipos_{datos['fecha_inicio']}_{datos['fecha_fin']}.pdf"
    return Response(
        contenido,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nombre}"}
    )


def exportar_pdf(datos):
    if datos["tipo"] == "Accesos":
        return exportar_pdf_bitacora_clase(datos)

    if datos["tipo"] == "Incidencias":
        return exportar_pdf_incidencias(datos)

    if datos["tipo"] == "Equipos":
        return exportar_pdf_equipos(datos)

    resumen = datos["resumen"]
    lineas = [
        f"Reportes y Bitacora - {datos['tipo']}",
        f"Periodo: {datos['fecha_inicio']} a {datos['fecha_fin']}",
        "",
        (
            "Resumen: "
            f"Usuarios {resumen['total_usuarios']} | "
            f"Equipos {resumen['total_equipos']} | "
            f"Accesos {resumen['total_accesos']} | "
            f"Incidencias {resumen['total_incidencias']}"
        ),
    ]

    for titulo, encabezados, filas in secciones_para_tipo(datos):
        lineas.extend(["", titulo, " | ".join(encabezados)])
        if not filas:
            lineas.append("Sin registros")
            continue

        for fila in filas:
            texto = " | ".join(str(celda) for celda in fila)
            lineas.extend(textwrap.wrap(texto, width=130) or [""])

    contenido = generar_pdf_lineas(lineas)
    nombre = f"reporte_{datos['tipo'].lower()}_{datos['fecha_inicio']}_{datos['fecha_fin']}.pdf"

    return Response(
        contenido,
        mimetype="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={nombre}"}
    )
