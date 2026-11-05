"""Lectura de planillas del SIDICO."""

from io import BytesIO
from unittest import mock

from django.test import SimpleTestCase
from openpyxl import Workbook

from catalogo.lectores import ArchivoInvalido, leer_filas
from catalogo.services import COLUMNAS_SIDICO


def crear_xlsx(encabezados, filas):
    libro = Workbook()
    hoja = libro.active
    hoja.append(list(encabezados))
    for fila in filas:
        hoja.append(list(fila))
    buffer = BytesIO()
    libro.save(buffer)
    return buffer.getvalue()


class HojaFalsa:
    nrows = 2
    ncols = 2

    def cell_value(self, fila, columna):
        return [["Insumo", "SubIns."], ["0101", 0]][fila][columna]


class LibroFalso:
    nsheets = 1

    def sheet_by_index(self, indice):
        return HojaFalsa()


class LeerXlsxTests(SimpleTestCase):
    def test_archivo_xlsx_valido(self):
        contenido = crear_xlsx(COLUMNAS_SIDICO, [["0101", 0, "Guante", "Caja", "", 10, "Activo"]])
        encabezados, filas = leer_filas("sidico.xlsx", contenido)
        self.assertEqual(encabezados, list(COLUMNAS_SIDICO))
        self.assertEqual(len(filas), 1)
        self.assertEqual(filas[0]["Descripción Insumo"], "Guante")

    def test_archivo_corrupto(self):
        with self.assertRaises(ArchivoInvalido):
            leer_filas("sidico.xlsx", b"no es una planilla")

    def test_archivo_vacio(self):
        contenido = crear_xlsx(COLUMNAS_SIDICO, [])
        encabezados, filas = leer_filas("sidico.xlsx", contenido)
        self.assertEqual(encabezados, list(COLUMNAS_SIDICO))
        self.assertEqual(filas, [])


class LeerXlsTests(SimpleTestCase):
    def test_extension_no_permitida(self):
        with self.assertRaises(ArchivoInvalido):
            leer_filas("sidico.txt", b"contenido")

    def test_archivo_corrupto(self):
        with self.assertRaises(ArchivoInvalido):
            leer_filas("sidico.xls", b"no es una planilla")

    def test_archivo_xls_valido(self):
        with mock.patch("xlrd.open_workbook", return_value=LibroFalso()):
            encabezados, filas = leer_filas("sidico.xls", b"contenido")
        self.assertEqual(encabezados, ["Insumo", "SubIns."])
        self.assertEqual(filas, [{"Insumo": "0101", "SubIns.": 0}])
