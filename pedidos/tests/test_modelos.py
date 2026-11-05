"""Modelos de pedidos y su detalle."""

from decimal import Decimal

from django.core.exceptions import ValidationError
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase
from django.utils import timezone

from cuentas.models import Servicio
from pedidos.models import Necesidad, Pedido, PedidoDetalle


class PedidoTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")

    def crear(self, **cambios):
        datos = {
            "servicio": self.servicio,
            "necesidad": Necesidad.PRIORIDAD_BAJA,
            "firma": "a" * 64,
        }
        datos.update(cambios)
        return Pedido.objects.create(**datos)

    def test_registra_fecha_y_hora_del_servidor(self):
        hoy = timezone.localdate()
        pedido = self.crear()
        self.assertEqual(pedido.fecha, hoy)
        self.assertIsNotNone(pedido.hora)
        self.assertIsNotNone(pedido.creado_en)

    def test_token_unico_por_pedido(self):
        primero = self.crear()
        segundo = self.crear()
        self.assertNotEqual(primero.token, segundo.token)

    def test_solicita_y_observacion_son_opcionales(self):
        pedido = self.crear()
        self.assertEqual(pedido.solicita, "")
        self.assertEqual(pedido.observacion, "")

    def test_numero_visible_es_el_id(self):
        pedido = self.crear()
        self.assertIsNotNone(pedido.pk)
        self.assertIn(str(pedido.pk), str(pedido))

    def test_necesidad_se_muestra_numerada(self):
        pedido = self.crear(necesidad=Necesidad.POR_RECETA)
        self.assertEqual(pedido.get_necesidad_display(), "5. Por Receta")

    def test_hay_seis_necesidades(self):
        self.assertEqual(len(Necesidad.choices), 6)

    def test_el_servicio_no_se_elimina_si_tiene_pedidos(self):
        self.crear()
        with self.assertRaises(ProtectedError):
            self.servicio.delete()

    def test_la_firma_es_obligatoria(self):
        pedido = Pedido(
            servicio=self.servicio, necesidad=Necesidad.URGENTE, firma=""
        )
        with self.assertRaises(ValidationError):
            pedido.full_clean()

    def test_la_necesidad_es_obligatoria(self):
        pedido = Pedido(servicio=self.servicio, necesidad="", firma="a" * 64)
        with self.assertRaises(ValidationError):
            pedido.full_clean()


class PedidoDetalleTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.pedido = Pedido.objects.create(
            servicio=self.servicio,
            necesidad=Necesidad.URGENTE,
            firma="b" * 64,
        )

    def detalle(self, **cambios):
        datos = {
            "pedido": self.pedido,
            "codigo": "0101",
            "subins": 0,
            "descripcion": "Guante de examen",
            "cantidad": Decimal("2"),
        }
        datos.update(cambios)
        return PedidoDetalle.objects.create(**datos)

    def test_cantidad_positiva_es_valida(self):
        detalle = self.detalle(cantidad=Decimal("0.5"))
        detalle.full_clean()
        self.assertEqual(detalle.cantidad, Decimal("0.5"))

    def test_cantidad_cero_es_invalida(self):
        detalle = PedidoDetalle(
            pedido=self.pedido,
            codigo="0101",
            descripcion="Guante",
            cantidad=Decimal("0"),
        )
        with self.assertRaises(ValidationError):
            detalle.full_clean()

    def test_cantidad_negativa_es_invalida(self):
        detalle = PedidoDetalle(
            pedido=self.pedido,
            codigo="0101",
            descripcion="Guante",
            cantidad=Decimal("-1"),
        )
        with self.assertRaises(ValidationError):
            detalle.full_clean()

    def test_la_base_rechaza_cantidad_cero(self):
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.detalle(cantidad=Decimal("0"))

    def test_unidad_y_presentacion_son_opcionales(self):
        detalle = self.detalle()
        self.assertEqual(detalle.unidad, "")
        self.assertEqual(detalle.presentacion, "")

    def test_los_detalles_se_eliminan_con_el_pedido(self):
        self.detalle()
        self.pedido.delete()
        self.assertEqual(PedidoDetalle.objects.count(), 0)

    def test_se_muestra_con_descripcion_y_cantidad(self):
        detalle = self.detalle()
        self.assertIn("Guante de examen", str(detalle))
        self.assertIn("2", str(detalle))
