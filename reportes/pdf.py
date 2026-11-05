"""Generación del PDF institucional FG-68 de un pedido."""

from io import BytesIO
from xml.sax.saxutils import escape

from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.pdfgen import canvas
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from pedidos.services import formatear_necesidad, formatear_solicita

INSTITUCION = "HOSPITAL REGIONAL DIEGO PAROISSIEN"
SISTEMA = "Sistema de Gestión de Compras"
CALIDAD = "Sistema de Gestión de Calidad"
CODIGO = "FG-68"
REVISION = "Rev. 0"
FECHA_REVISION = "31/12/2006"
RUTA_LOGO = settings.BASE_DIR / "static" / "images" / "logo.png"

ENCABEZADOS = [
    "Renglón",
    "Código",
    "Descripción",
    "Unidad",
    "Cantidad",
    "Presentación",
    "Marca",
]
ANCHOS = [45, 110, 275, 60, 60, 125, 77]

ESTILOS = getSampleStyleSheet()
TITULO = ParagraphStyle(
    "titulo",
    parent=ESTILOS["Title"],
    fontName="Helvetica-Bold",
    fontSize=13,
    leading=16,
    spaceAfter=8,
)
NORMAL = ParagraphStyle(
    "normal",
    parent=ESTILOS["Normal"],
    fontName="Helvetica",
    fontSize=8.5,
    leading=11,
)
CELDA = ParagraphStyle("celda", parent=NORMAL, fontSize=8, leading=10)


def _cantidad(valor):
    """Cantidad con separador de miles y coma decimal (4,000)."""
    return f"{valor:,.3f}".replace(",", "X").replace(".", ",").replace("X", ".")


def datos_pdf(pedido):
    """Datos que se imprimen en el FG-68, separados de la generación del PDF."""
    return {
        "numero": pedido.pk,
        "fecha": pedido.fecha.strftime("%d/%m/%Y"),
        "hora": pedido.hora.strftime("%H:%M"),
        "necesidad": formatear_necesidad(pedido.necesidad),
        "origen": str(pedido.servicio),
        "solicitante": formatear_solicita(pedido.solicita),
        "observacion": str(pedido.observacion or "").strip(),
        "filas": [
            [
                renglon,
                f"{detalle.codigo} / {detalle.subins}",
                detalle.descripcion,
                detalle.unidad,
                _cantidad(detalle.cantidad),
                detalle.presentacion,
                "",
            ]
            for renglon, detalle in enumerate(pedido.detalles.all(), start=1)
        ],
    }


class LienzoNumerado(canvas.Canvas):
    """Lienzo sin compresión y con "Pág. X de Y" al pie."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.setPageCompression(0)
        self._estados = []

    def showPage(self):
        self._estados.append(dict(self.__dict__))
        self._startPage()

    def save(self):
        total = len(self._estados)
        for estado in self._estados:
            self.__dict__.update(estado)
            self._pie(total)
            super().showPage()
        super().save()

    def _pie(self, total):
        ancho, _ = landscape(A4)
        self.setFont("Helvetica", 8)
        self.drawCentredString(ancho / 2, 22, f"Pág. {self._pageNumber} de {total}")


def _pagina(lienzo, documento):
    ancho, alto = landscape(A4)
    lienzo.saveState()
    if RUTA_LOGO.exists():
        lienzo.drawImage(
            str(RUTA_LOGO), 30, alto - 62, width=140, height=26, mask="auto"
        )
    lienzo.setFont("Helvetica-Bold", 12)
    lienzo.drawString(185, alto - 40, INSTITUCION)
    lienzo.setFont("Helvetica", 8.5)
    lienzo.drawString(185, alto - 52, SISTEMA)

    lienzo.setFont("Helvetica-Bold", 8.5)
    lienzo.drawRightString(ancho - 30, alto - 30, CALIDAD)
    lienzo.setFont("Helvetica", 8)
    lienzo.drawRightString(ancho - 30, alto - 42, f"{CODIGO} · {REVISION}")
    lienzo.drawRightString(
        ancho - 30, alto - 54, f"Fecha de revisión: {FECHA_REVISION}"
    )
    lienzo.setFont("Helvetica", 7.5)
    impreso = timezone.localtime().strftime("%d/%m/%Y %H:%M")
    lienzo.drawRightString(ancho - 30, alto - 66, f"Impreso: {impreso}")

    lienzo.setStrokeColor(colors.black)
    lienzo.setLineWidth(0.8)
    lienzo.line(30, alto - 76, ancho - 30, alto - 76)
    lienzo.restoreState()


def _campos(datos):
    filas = [
        ["Fecha de Pedido:", datos["fecha"], "Hora:", datos["hora"]],
        ["Necesidad:", datos["necesidad"], "Origen:", datos["origen"]],
        ["Solicitante:", datos["solicitante"], "", ""],
    ]
    tabla = Table(filas, colWidths=[95, 300, 60, 200])
    tabla.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
                ("FONTNAME", (2, 0), (2, 1), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
                ("SPAN", (1, 2), (3, 2)),
            ]
        )
    )
    return tabla


def _tabla(datos):
    filas = [ENCABEZADOS]
    for renglon, codigo, descripcion, unidad, cantidad, presentacion, marca in datos[
        "filas"
    ]:
        filas.append(
            [
                str(renglon),
                codigo,
                Paragraph(escape(descripcion), CELDA),
                unidad,
                cantidad,
                Paragraph(escape(presentacion), CELDA),
                marca,
            ]
        )
    if len(filas) == 1:
        filas.append(["", "", "Sin insumos", "", "", "", ""])

    tabla = Table(filas, colWidths=ANCHOS, repeatRows=1)
    tabla.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, colors.black),
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#E5E7EB")),
                ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (0, 0), (0, -1), "CENTER"),
                ("ALIGN", (4, 1), (4, -1), "RIGHT"),
                ("ALIGN", (6, 0), (6, -1), "CENTER"),
                ("TOPPADDING", (0, 0), (-1, -1), 3),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 3),
            ]
        )
    )
    return tabla


def _firmas():
    tabla = Table(
        [["", ""], ["Firma del Responsable", "Aclaración"]],
        colWidths=[260, 260],
        rowHeights=[28, 14],
    )
    tabla.setStyle(
        TableStyle(
            [
                ("LINEBELOW", (0, 0), (0, 0), 0.8, colors.black),
                ("LINEBELOW", (1, 0), (1, 0), 0.8, colors.black),
                ("ALIGN", (0, 0), (-1, -1), "CENTER"),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
            ]
        )
    )
    tabla.hAlign = "CENTER"
    return tabla


def _historia(datos):
    historia = [Paragraph(
        f"PEDIDO DE INSUMOS PARA COMPRAS N° {datos['numero']}", TITULO
    )]
    historia.append(_campos(datos))
    historia.append(Spacer(1, 10))
    historia.append(_tabla(datos))
    historia.append(Spacer(1, 12))

    observacion = escape(datos["observacion"])
    historia.append(Paragraph(f"<b>Observación:</b> {observacion}", NORMAL))
    historia.append(Spacer(1, 28))
    historia.append(_firmas())
    return historia


def generar_pdf_pedido(pedido):
    """Devuelve el contenido PDF del pedido con el formato FG-68."""
    datos = datos_pdf(pedido)
    salida = BytesIO()
    documento = SimpleDocTemplate(
        salida,
        pagesize=landscape(A4),
        leftMargin=30,
        rightMargin=30,
        topMargin=95,
        bottomMargin=45,
        title=f"Pedido {datos['numero']}",
        author=INSTITUCION,
    )
    documento.build(
        _historia(datos),
        onFirstPage=_pagina,
        onLaterPages=_pagina,
        canvasmaker=LienzoNumerado,
    )
    return salida.getvalue()
