"""Generación de los Excel: cotización de un pedido y listado de la consulta."""

import io

from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, Side

INSTITUCION = "SISTEMA DE GESTIÓN DE COMPRAS\nHOSPITAL REGIONAL DIEGO PAROISSIEN"
TITULO = "PEDIDO DE COTIZACIÓN"
ENTREGA = (
    "La entrega de la mercadería deberá realizarse en el Hospital Regional "
    "Diego Paroissien, libre de flete, embalaje y seguro."
)
NOTA = "NOTA: Cotizar dentro de las 72 horas. Indicar validez de la oferta y plazo de entrega."
OFICINA = "OFICINA DE COMPRAS\nHospital Regional Diego Paroissien"

LADO = Side(style="thin")
BORDE = Border(left=LADO, right=LADO, top=LADO, bottom=LADO)
NEGRITA = Font(bold=True)
CENTRO = Alignment(horizontal="center", vertical="center", wrap_text=True)
IZQUIERDA = Alignment(horizontal="left", vertical="center", wrap_text=True)

ENCABEZADOS = [
    "RENGLÓN",
    "CÓDIGO-SUB",
    "INSUMOS",
    "PRESENTACIÓN / UNIDAD DE MEDIDA",
    "MARCA",
    "CANTIDAD",
    "PRECIO UNITARIO",
    "PRECIO TOTAL",
]

ANCHOS = {"A": 2, "B": 10, "C": 16, "D": 45, "E": 30, "F": 12, "G": 10, "H": 16, "I": 16}


def _presentacion(detalle):
    partes = [parte for parte in (detalle.presentacion, detalle.unidad) if parte]
    return " - ".join(partes)


def _codigo_sub(detalle):
    return f"{detalle.codigo}/{detalle.subins}"


def _guardar(libro):
    salida = io.BytesIO()
    libro.save(salida)
    return salida.getvalue()


def _preparar_hoja(hoja):
    hoja.sheet_view.showGridLines = False
    for letra, ancho in ANCHOS.items():
        hoja.column_dimensions[letra].width = ancho


def _encabezado(hoja, pedido):
    hoja.merge_cells("B1:C2")
    hoja["B1"] = INSTITUCION
    hoja["B1"].font = NEGRITA
    hoja["B1"].alignment = CENTRO

    hoja.merge_cells("D1:G2")
    hoja["D1"] = TITULO
    hoja["D1"].font = Font(bold=True, size=14)
    hoja["D1"].alignment = CENTRO

    hoja.merge_cells("H1:I2")
    hoja["H1"] = "Fecha: ____/____/______"
    hoja["H1"].alignment = CENTRO

    etiquetas = {
        "B4": "PROVEEDOR",
        "H4": "CUIT",
        "B5": "DOMICILIO",
        "H5": "TELÉFONO",
        "B6": "EMAIL",
        "B7": "NÚMERO DE PEDIDO",
        "F7": "FECHA",
        "H7": "NECESIDAD",
        "B8": "MOTIVO",
        "H8": "DEPÓSITO",
        "B9": "SOLICITA",
    }
    for celda, texto in etiquetas.items():
        hoja[celda] = texto
        hoja[celda].font = NEGRITA

    hoja["D7"] = pedido.pk
    hoja["G7"] = pedido.fecha.strftime("%d/%m/%Y")
    hoja["I7"] = pedido.get_necesidad_display()

    hoja.merge_cells("D8:G8")
    hoja["D8"] = pedido.observacion
    hoja["D8"].alignment = IZQUIERDA
    hoja["I8"] = str(pedido.servicio)

    hoja.merge_cells("D9:G9")
    hoja["D9"] = pedido.solicita
    hoja["D9"].alignment = IZQUIERDA


def _tabla(hoja, pedido):
    for columna, texto in enumerate(ENCABEZADOS, start=2):
        celda = hoja.cell(row=10, column=columna, value=texto)
        celda.font = NEGRITA
        celda.alignment = CENTRO
        celda.border = BORDE

    fila = 11
    for renglon, detalle in enumerate(pedido.detalles.all(), start=1):
        valores = {
            2: renglon,
            3: _codigo_sub(detalle),
            4: detalle.descripcion,
            5: _presentacion(detalle),
            7: float(detalle.cantidad),
        }
        for columna in range(2, 10):
            celda = hoja.cell(row=fila, column=columna, value=valores.get(columna))
            celda.border = BORDE
            celda.alignment = IZQUIERDA if columna in (4, 5) else CENTRO
        fila += 1

    total = hoja.cell(row=fila + 1, column=8, value="TOTAL")
    total.font = NEGRITA
    total.alignment = CENTRO
    hoja.cell(row=fila + 1, column=9).border = BORDE

    entrega = hoja.cell(row=fila + 3, column=2, value="ENTREGA: ")
    entrega.font = NEGRITA
    hoja.merge_cells(
        start_row=fila + 3, start_column=3, end_row=fila + 3, end_column=9
    )
    hoja.cell(row=fila + 3, column=3, value=ENTREGA).alignment = IZQUIERDA

    hoja.merge_cells(
        start_row=fila + 5, start_column=2, end_row=fila + 5, end_column=9
    )
    hoja.cell(row=fila + 5, column=2, value=NOTA)

    hoja.merge_cells(
        start_row=fila + 7, start_column=6, end_row=fila + 7, end_column=9
    )
    oficina = hoja.cell(row=fila + 7, column=6, value=OFICINA)
    oficina.alignment = CENTRO


def generar_excel_pedido(pedido):
    """Devuelve el contenido .xlsx de la cotización de un pedido."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Pedido de cotización"
    _preparar_hoja(hoja)
    _encabezado(hoja, pedido)
    _tabla(hoja, pedido)
    return _guardar(libro)


def generar_excel_consulta(pedidos):
    """Devuelve el contenido .xlsx del listado con los datos de la consulta."""
    libro = Workbook()
    hoja = libro.active
    hoja.title = "Pedidos"
    hoja.sheet_view.showGridLines = False

    encabezados = ["Número", "Fecha", "Hora", "Servicio", "Necesidad", "Insumos"]
    for columna, texto in enumerate(encabezados, start=1):
        celda = hoja.cell(row=1, column=columna, value=texto)
        celda.font = NEGRITA
        celda.border = BORDE
    for columna, ancho in enumerate((10, 12, 8, 30, 20, 10), start=1):
        hoja.column_dimensions[chr(64 + columna)].width = ancho

    fila = 2
    for pedido in pedidos:
        valores = [
            pedido.pk,
            pedido.fecha.strftime("%d/%m/%Y"),
            pedido.hora.strftime("%H:%M"),
            str(pedido.servicio),
            pedido.get_necesidad_display(),
            pedido.detalles.count(),
        ]
        for columna, valor in enumerate(valores, start=1):
            celda = hoja.cell(row=fila, column=columna, value=valor)
            celda.border = BORDE
        fila += 1

    return _guardar(libro)
