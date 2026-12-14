"""Funciones puras para leer e interpretar el Excel del SIDICO.

No acceden a la base de datos ni al request: se prueban de forma unitaria.
"""

from decimal import Decimal, InvalidOperation

COLUMNAS_SIDICO = (
    "Insumo",
    "SubIns.",
    "Descripción Insumo",
    "Presentación",
    "Solicitado",
    "Precio Ref.",
    "Estado",
)

# La fila 1 del archivo es el encabezado; los datos empiezan en la fila 2.
PRIMERA_FILA_DE_DATOS = 2

# max_digits=12, decimal_places=2 en Insumo.precio_ref.
PRECIO_REF_MAXIMO = Decimal("9999999999.99")


def validar_columnas(encabezados):
    """Devuelve las columnas del SIDICO que faltan en el archivo."""
    presentes = {str(encabezado).strip() for encabezado in encabezados if encabezado}
    return [columna for columna in COLUMNAS_SIDICO if columna not in presentes]


def _texto(valor):
    if valor is None:
        return ""
    return str(valor).strip()


def _entero(valor, campo):
    texto = _texto(valor)
    if not texto:
        return 0
    try:
        return int(float(texto))
    except ValueError:
        raise ValueError(f"El {campo} no es un número: {texto}") from None


def _decimal(valor, campo):
    texto = _texto(valor)
    if not texto:
        return Decimal("0")
    try:
        return Decimal(texto.replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"El {campo} no es un número: {texto}") from None


def _normalizar_fila(fila):
    insumo = _texto(fila.get("Insumo"))
    descripcion = _texto(fila.get("Descripción Insumo"))
    if not insumo:
        raise ValueError("Falta el código de insumo")
    if not descripcion:
        raise ValueError("Falta la descripción del insumo")
    precio_ref = _decimal(fila.get("Precio Ref."), "precio de referencia")
    if abs(precio_ref) > PRECIO_REF_MAXIMO:
        raise ValueError(
            f"Precio de referencia fuera de rango para el insumo {insumo}; "
            f"el máximo es {PRECIO_REF_MAXIMO}."
        )
    return {
        "insumo": insumo,
        "subins": _entero(fila.get("SubIns."), "subinsumo"),
        "descripcion": descripcion,
        "presentacion": _texto(fila.get("Presentación")),
        "solicitado": _texto(fila.get("Solicitado")),
        "precio_ref": precio_ref,
        "estado": _texto(fila.get("Estado")),
    }


def parsear_filas(filas):
    """Normaliza las filas del SIDICO.

    Devuelve `(insumos, errores)`: la lista de insumos listos para guardar y la
    lista de errores con el número de fila y el motivo. Las filas vacías se
    descartan sin error.
    """
    insumos = []
    errores = []
    vistos = set()
    for numero, fila in enumerate(filas, start=PRIMERA_FILA_DE_DATOS):
        if all(not _texto(valor) for valor in fila.values()):
            continue
        try:
            insumo = _normalizar_fila(fila)
        except ValueError as error:
            errores.append({"fila": numero, "motivo": str(error)})
            continue
        clave = (insumo["insumo"], insumo["subins"])
        if clave in vistos:
            errores.append(
                {
                    "fila": numero,
                    "motivo": (
                        f"Insumo repetido en el archivo: {insumo['insumo']} / "
                        f"{insumo['subins']}"
                    ),
                }
            )
            continue
        vistos.add(clave)
        insumos.append(insumo)
    return insumos, errores


def resumen_importacion(total, importados, errores):
    """Arma el mensaje y los números que se muestran al terminar la importación."""
    if errores:
        mensaje = (
            f"No se importó el catálogo: {len(errores)} de {total} filas tienen errores."
        )
    else:
        mensaje = f"Se importaron {importados} insumos."
    return {
        "total": total,
        "importados": importados,
        "errores": errores,
        "mensaje": mensaje,
    }
