"""Lectura en memoria de archivos Excel del SIDICO (.xlsx y .xls)."""

from io import BytesIO
from pathlib import Path

EXTENSIONES = (".xlsx", ".xls")
TAMANO_MAXIMO = 20 * 1024 * 1024
TAMANO_MAXIMO_MB = TAMANO_MAXIMO // (1024 * 1024)


class ArchivoInvalido(Exception):
    """El archivo no se puede leer como planilla del SIDICO."""


def leer_filas(nombre, contenido):
    """Devuelve `(encabezados, filas)` del archivo, sin guardarlo en disco."""
    extension = Path(nombre).suffix.lower()
    if extension == ".xlsx":
        return _leer_xlsx(contenido)
    if extension == ".xls":
        return _leer_xls(contenido)
    raise ArchivoInvalido("El archivo debe ser .xlsx o .xls.")


def _armar_filas(encabezados, filas):
    columnas = [str(encabezado).strip() for encabezado in encabezados if encabezado]
    datos = []
    for fila in filas:
        datos.append(
            {
                columna: fila[indice] if indice < len(fila) else None
                for indice, columna in enumerate(columnas)
            }
        )
    return columnas, datos


def _leer_xlsx(contenido):
    from openpyxl import load_workbook

    try:
        libro = load_workbook(
            filename=BytesIO(contenido), read_only=True, data_only=True
        )
    except Exception:
        raise ArchivoInvalido("El archivo no se pudo leer como planilla Excel.") from None
    hoja = libro.active
    if hoja is None:
        libro.close()
        raise ArchivoInvalido("El archivo no tiene hojas.")
    filas = hoja.iter_rows(values_only=True)
    try:
        encabezados = next(filas)
    except StopIteration:
        libro.close()
        return [], []
    columnas, datos = _armar_filas(encabezados, filas)
    libro.close()
    return columnas, datos


def _leer_xls(contenido):
    import xlrd

    try:
        libro = xlrd.open_workbook(file_contents=contenido)
    except Exception:
        raise ArchivoInvalido("El archivo no se pudo leer como planilla Excel.") from None
    if libro.nsheets == 0:
        raise ArchivoInvalido("El archivo no tiene hojas.")
    hoja = libro.sheet_by_index(0)
    if hoja.nrows == 0:
        return [], []
    encabezados = [hoja.cell_value(0, columna) for columna in range(hoja.ncols)]
    filas = [
        [hoja.cell_value(fila, columna) for columna in range(hoja.ncols)]
        for fila in range(1, hoja.nrows)
    ]
    return _armar_filas(encabezados, filas)
