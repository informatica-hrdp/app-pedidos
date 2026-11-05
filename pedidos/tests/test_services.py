"""Lógica pura de pedidos (sin base ni request)."""

from datetime import datetime, timedelta
from decimal import Decimal
from types import SimpleNamespace
from zoneinfo import ZoneInfo

from django.test import SimpleTestCase
from django.utils import timezone

from pedidos.models import Necesidad
from pedidos.services import (
    es_duplicado,
    firma_pedido,
    formatear_necesidad,
    formatear_solicita,
    normalizar_items,
    validar_pedido,
    ventana_duplicado,
)


def item(codigo="0101", subins=0, cantidad="2", descripcion="Guante de examen"):
    return {
        "codigo": codigo,
        "subins": subins,
        "cantidad": cantidad,
        "descripcion": descripcion,
    }


class NormalizarItemsTests(SimpleTestCase):
    def test_ordena_por_codigo_y_subinsumo(self):
        items = [
            item(codigo="0202", subins=1),
            item(codigo="0101", subins=2),
            item(codigo="0101", subins=1),
        ]
        normalizados = normalizar_items(items)
        self.assertEqual(
            [(codigo, subins) for codigo, subins, _ in normalizados],
            [("0101", 1), ("0101", 2), ("0202", 1)],
        )

    def test_limpia_espacios_del_codigo(self):
        self.assertEqual(normalizar_items([item(codigo=" 0101 ")])[0][0], "0101")

    def test_convierte_subinsumo_y_cantidad(self):
        codigo, subins, cantidad = normalizar_items(
            [item(subins="03", cantidad="2,5")]
        )[0]
        self.assertEqual(subins, 3)
        self.assertEqual(cantidad, Decimal("2.500"))

    def test_la_cantidad_queda_con_tres_decimales(self):
        self.assertEqual(normalizar_items([item(cantidad=2)])[0][2], Decimal("2.000"))

    def test_cantidad_invalida_falla(self):
        with self.assertRaises(ValueError):
            normalizar_items([item(cantidad="dos")])


class FirmaPedidoTests(SimpleTestCase):
    def test_es_un_hash_sha256(self):
        firma = firma_pedido(1, [item()])
        self.assertEqual(len(firma), 64)
        int(firma, 16)

    def test_el_orden_de_los_insumos_no_cambia_la_firma(self):
        uno = firma_pedido(1, [item(codigo="0101"), item(codigo="0202")])
        otro = firma_pedido(1, [item(codigo="0202"), item(codigo="0101")])
        self.assertEqual(uno, otro)

    def test_distinta_cantidad_da_distinta_firma(self):
        self.assertNotEqual(
            firma_pedido(1, [item(cantidad="2")]),
            firma_pedido(1, [item(cantidad="3")]),
        )

    def test_la_misma_cantidad_escrita_distinto_da_la_misma_firma(self):
        self.assertEqual(
            firma_pedido(1, [item(cantidad="2")]),
            firma_pedido(1, [item(cantidad="2.000")]),
        )

    def test_distinto_servicio_da_distinta_firma(self):
        self.assertNotEqual(firma_pedido(1, [item()]), firma_pedido(2, [item()]))

    def test_distinto_subinsumo_da_distinta_firma(self):
        self.assertNotEqual(
            firma_pedido(1, [item(subins=0)]),
            firma_pedido(1, [item(subins=1)]),
        )


class ValidarPedidoTests(SimpleTestCase):
    def datos(self, necesidad=Necesidad.URGENTE):
        return {"necesidad": necesidad}

    def test_pedido_valido_no_tiene_motivos(self):
        self.assertEqual(validar_pedido(self.datos(), [item()]), [])

    def test_pedido_sin_insumos(self):
        motivos = validar_pedido(self.datos(), [])
        self.assertEqual(len(motivos), 1)
        self.assertIn("al menos un insumo", motivos[0])

    def test_cantidad_cero(self):
        motivos = validar_pedido(self.datos(), [item(cantidad="0")])
        self.assertEqual(len(motivos), 1)
        self.assertIn("mayor que cero", motivos[0])

    def test_cantidad_negativa(self):
        motivos = validar_pedido(self.datos(), [item(cantidad="-1")])
        self.assertEqual(len(motivos), 1)
        self.assertIn("mayor que cero", motivos[0])

    def test_cantidad_vacia(self):
        motivos = validar_pedido(self.datos(), [item(cantidad="")])
        self.assertEqual(len(motivos), 1)
        self.assertIn("mayor que cero", motivos[0])

    def test_cantidad_no_numerica(self):
        motivos = validar_pedido(self.datos(), [item(cantidad="dos")])
        self.assertEqual(len(motivos), 1)
        self.assertIn("mayor que cero", motivos[0])

    def test_necesidad_sin_seleccionar(self):
        motivos = validar_pedido(self.datos(necesidad=""), [item()])
        self.assertEqual(len(motivos), 1)
        self.assertIn("necesidad", motivos[0].lower())

    def test_necesidad_invalida(self):
        motivos = validar_pedido(self.datos(necesidad="Lo que sea"), [item()])
        self.assertEqual(len(motivos), 1)
        self.assertIn("necesidad", motivos[0].lower())

    def test_devuelve_todos_los_motivos(self):
        motivos = validar_pedido(self.datos(necesidad=""), [item(cantidad="0")])
        self.assertEqual(len(motivos), 2)


class EsDuplicadoTests(SimpleTestCase):
    def test_encuentra_el_pedido_con_la_misma_firma(self):
        existente = SimpleNamespace(firma="abc")
        self.assertIs(es_duplicado("abc", [SimpleNamespace(firma="otra"), existente]), existente)

    def test_sin_coincidencias(self):
        self.assertIsNone(es_duplicado("abc", [SimpleNamespace(firma="otra")]))

    def test_lista_vacia(self):
        self.assertIsNone(es_duplicado("abc", []))


class VentanaDuplicadoTests(SimpleTestCase):
    def test_son_48_horas_antes(self):
        ahora = timezone.make_aware(datetime(2026, 11, 5, 10, 30))
        self.assertEqual(ventana_duplicado(ahora), ahora - timedelta(hours=48))

    def test_acepta_fecha_sin_zona_y_la_ubica_en_la_institucion(self):
        ahora = datetime(2026, 11, 5, 10, 30)
        ventana = ventana_duplicado(ahora)
        self.assertTrue(timezone.is_aware(ventana))
        self.assertEqual(ventana.tzinfo, ZoneInfo("America/Argentina/Buenos_Aires"))
        self.assertEqual(ventana, timezone.make_aware(ahora) - timedelta(hours=48))


class FormateoTests(SimpleTestCase):
    def test_necesidad_conocida_se_muestra_numerada(self):
        self.assertEqual(formatear_necesidad("Por Receta"), "5. Por Receta")

    def test_necesidad_vacia(self):
        self.assertEqual(formatear_necesidad(""), "")
        self.assertEqual(formatear_necesidad(None), "")

    def test_necesidad_desconocida_se_muestra_tal_cual(self):
        self.assertEqual(formatear_necesidad("Otra"), "Otra")

    def test_solicita_vacio_queda_en_blanco(self):
        self.assertEqual(formatear_solicita(None), "")
        self.assertEqual(formatear_solicita("   "), "")

    def test_solicita_con_texto_se_limpia(self):
        self.assertEqual(formatear_solicita("  Persona Prueba  "), "Persona Prueba")
