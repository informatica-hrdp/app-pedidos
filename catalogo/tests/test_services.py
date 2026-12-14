"""Parser del archivo Excel del SIDICO (funciones puras, sin base)."""

from decimal import Decimal

from django.test import SimpleTestCase

from catalogo.services import (
    COLUMNAS_SIDICO,
    parsear_filas,
    resumen_importacion,
    validar_columnas,
)


def fila(**cambios):
    datos = {
        "Insumo": "0101",
        "SubIns.": 0,
        "Descripción Insumo": "Guante de examen",
        "Presentación": "Caja x 100",
        "Solicitado": "Guante",
        "Precio Ref.": 1500.5,
        "Estado": "Activo",
    }
    datos.update(cambios)
    return datos


class ValidarColumnasTests(SimpleTestCase):
    def test_archivo_con_todas_las_columnas(self):
        self.assertEqual(validar_columnas(list(COLUMNAS_SIDICO)), [])

    def test_informa_las_columnas_faltantes(self):
        encabezados = [c for c in COLUMNAS_SIDICO if c not in ("Presentación", "Estado")]
        faltantes = validar_columnas(encabezados)
        self.assertEqual(faltantes, ["Presentación", "Estado"])

    def test_ignora_espacios_y_columnas_vacias(self):
        encabezados = [f"  {c} " for c in COLUMNAS_SIDICO] + [None, ""]
        self.assertEqual(validar_columnas(encabezados), [])


class ParsearFilasTests(SimpleTestCase):
    def test_archivo_valido_devuelve_los_insumos_normalizados(self):
        insumos, errores = parsear_filas(
            [
                fila(),
                fila(**{"Insumo": "0102", "Descripción Insumo": "Venda", "SubIns.": 1}),
            ]
        )
        self.assertEqual(errores, [])
        self.assertEqual(len(insumos), 2)
        primero = insumos[0]
        self.assertEqual(primero["insumo"], "0101")
        self.assertEqual(primero["subins"], 0)
        self.assertEqual(primero["descripcion"], "Guante de examen")
        self.assertEqual(primero["precio_ref"], Decimal("1500.5"))

    def test_descarta_filas_completamente_vacias(self):
        insumos, errores = parsear_filas(
            [
                fila(),
                {"Insumo": None, "SubIns.": None, "Descripción Insumo": "  "},
                fila(**{"Insumo": "0102", "Descripción Insumo": "Venda"}),
            ]
        )
        self.assertEqual(errores, [])
        self.assertEqual(len(insumos), 2)

    def test_valores_nulos_en_campos_opcionales_quedan_vacios(self):
        insumos, errores = parsear_filas(
            [
                fila(
                    **{
                        "Presentación": None,
                        "Solicitado": None,
                        "Precio Ref.": None,
                        "Estado": None,
                    }
                )
            ]
        )
        self.assertEqual(errores, [])
        insumo = insumos[0]
        self.assertEqual(insumo["presentacion"], "")
        self.assertEqual(insumo["solicitado"], "")
        self.assertEqual(insumo["precio_ref"], Decimal("0"))
        self.assertEqual(insumo["estado"], "")

    def test_limpia_espacios_de_los_textos(self):
        insumos, _ = parsear_filas([fila(**{"Descripción Insumo": "  Guante  "})])
        self.assertEqual(insumos[0]["descripcion"], "Guante")

    def test_informa_fila_sin_insumo(self):
        _, errores = parsear_filas([fila(), fila(**{"Insumo": None})])
        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0]["fila"], 3)
        self.assertIn("insumo", errores[0]["motivo"].lower())

    def test_informa_fila_sin_descripcion(self):
        _, errores = parsear_filas([fila(**{"Descripción Insumo": "   "})])
        self.assertEqual(len(errores), 1)
        self.assertIn("descripci", errores[0]["motivo"].lower())

    def test_informa_subinsumo_no_numerico(self):
        _, errores = parsear_filas([fila(**{"SubIns.": "uno"})])
        self.assertEqual(len(errores), 1)
        self.assertIn("subinsumo", errores[0]["motivo"].lower())

    def test_informa_precio_no_numerico(self):
        _, errores = parsear_filas([fila(**{"Precio Ref.": "mil"})])
        self.assertEqual(len(errores), 1)
        self.assertIn("precio", errores[0]["motivo"].lower())

    def test_informa_precio_fuera_de_rango_con_fila_y_codigo(self):
        insumos, errores = parsear_filas(
            [fila(), fila(**{"Insumo": "0103", "Precio Ref.": 10000000000})]
        )
        self.assertEqual(len(insumos), 1)
        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0]["fila"], 3)
        self.assertIn("0103", errores[0]["motivo"])
        self.assertIn("rango", errores[0]["motivo"].lower())

    def test_informa_precio_negativo_fuera_de_rango(self):
        _, errores = parsear_filas(
            [fila(**{"Insumo": "0104", "Precio Ref.": -10000000000})]
        )
        self.assertEqual(len(errores), 1)
        self.assertIn("0104", errores[0]["motivo"])
        self.assertIn("rango", errores[0]["motivo"].lower())

    def test_acepta_precio_en_el_limite_del_rango(self):
        insumos, errores = parsear_filas(
            [fila(**{"Precio Ref.": Decimal("9999999999.99")})]
        )
        self.assertEqual(errores, [])
        self.assertEqual(insumos[0]["precio_ref"], Decimal("9999999999.99"))

    def test_informa_insumo_repetido_en_el_archivo(self):
        insumos, errores = parsear_filas([fila(), fila()])
        self.assertEqual(len(insumos), 1)
        self.assertEqual(len(errores), 1)
        self.assertEqual(errores[0]["fila"], 3)
        self.assertIn("repetido", errores[0]["motivo"].lower())

    def test_subinsumo_con_decimal_de_excel_se_convierte_a_entero(self):
        insumos, errores = parsear_filas([fila(**{"SubIns.": 2.0})])
        self.assertEqual(errores, [])
        self.assertEqual(insumos[0]["subins"], 2)

    def test_precio_con_coma_decimal(self):
        insumos, errores = parsear_filas([fila(**{"Precio Ref.": "1500,50"})])
        self.assertEqual(errores, [])
        self.assertEqual(insumos[0]["precio_ref"], Decimal("1500.50"))


class ResumenImportacionTests(SimpleTestCase):
    def test_resumen_sin_errores(self):
        resumen = resumen_importacion(10, 10, [])
        self.assertEqual(resumen["total"], 10)
        self.assertEqual(resumen["importados"], 10)
        self.assertIn("10", resumen["mensaje"])
        self.assertNotIn("error", resumen["mensaje"].lower())

    def test_resumen_con_errores_avisa_que_no_se_importo(self):
        errores = [{"fila": 3, "motivo": "Falta la descripción"}]
        resumen = resumen_importacion(10, 0, errores)
        self.assertEqual(resumen["importados"], 0)
        self.assertIn("No se importó", resumen["mensaje"])
        self.assertIn("1", resumen["mensaje"])
