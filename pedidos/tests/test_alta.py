"""Alta de pedidos: servicio, transacción e idempotencia."""

import json
import uuid
from decimal import Decimal
from unittest import mock

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Servicio, Usuario
from cuentas.roles import ADMINISTRADOR, COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido, PedidoDetalle
from pedidos.services import firma_pedido


class NuevoPedidoBase(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.servicio_inactivo = Servicio.objects.create(
            nombre="Servicio Inactivo", activo=False
        )
        self.persona_servicio = self.crear("persona.servicio", SERVICIO, self.servicio_a)
        self.compras = self.crear("persona.compras", COMPRAS)
        self.sin_servicio = self.crear("persona.sin.servicio", SERVICIO)
        self.administrador = self.crear(
            "persona.admin", ADMINISTRADOR, is_staff=True
        )

    def crear(self, username, rol, servicio=None, is_staff=False):
        persona = Usuario.objects.create_user(
            username=username,
            password="clave-ficticia-01",
            servicio=servicio,
            is_staff=is_staff,
        )
        persona.groups.add(Group.objects.get(name=rol))
        return persona

    def item(self, **cambios):
        datos = {
            "codigo": "0101",
            "subins": 0,
            "descripcion": "Guante de examen",
            "unidad": "caja",
            "presentacion": "Caja x 100",
            "cantidad": "2",
        }
        datos.update(cambios)
        return datos

    def datos(self, items=None, **cambios):
        datos = {
            "necesidad": Necesidad.URGENTE,
            "solicita": "Persona Prueba",
            "observacion": "",
            "items": json.dumps(items if items is not None else [self.item()]),
            "token": str(uuid.uuid4()),
        }
        datos.update(cambios)
        return datos

    def enviar(self, follow=False, **cambios):
        return self.client.post(
            reverse("nuevo_pedido"), self.datos(**cambios), follow=follow
        )


class AccesoNuevoPedidoTests(NuevoPedidoBase):
    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(reverse("nuevo_pedido"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_servicio_y_compras_entran(self):
        for persona in (self.persona_servicio, self.compras):
            with self.subTest(persona=persona.username):
                self.client.force_login(persona)
                self.assertEqual(
                    self.client.get(reverse("nuevo_pedido")).status_code, 200
                )

    def test_administrador_no_entra(self):
        self.client.force_login(self.administrador)
        respuesta = self.client.get(reverse("nuevo_pedido"))
        self.assertEqual(respuesta.status_code, 403)


class AltaPedidoTests(NuevoPedidoBase):
    def test_servicio_crea_el_pedido_con_su_servicio(self):
        self.client.force_login(self.persona_servicio)
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 302)
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.servicio, self.servicio_a)
        self.assertEqual(pedido.necesidad, Necesidad.URGENTE)
        self.assertEqual(pedido.solicita, "Persona Prueba")
        self.assertIsNotNone(pedido.fecha)
        self.assertIsNotNone(pedido.hora)
        detalle = pedido.detalles.get()
        self.assertEqual(detalle.codigo, "0101")
        self.assertEqual(detalle.descripcion, "Guante de examen")
        self.assertEqual(detalle.unidad, "caja")
        self.assertEqual(detalle.cantidad, Decimal("2.000"))

    def test_guarda_la_firma_del_contenido(self):
        self.client.force_login(self.persona_servicio)
        self.enviar()
        pedido = Pedido.objects.get()
        self.assertEqual(
            pedido.firma, firma_pedido(self.servicio_a.pk, [self.item()])
        )
        self.assertEqual(len(pedido.firma), 64)

    def test_al_guardar_muestra_el_pdf_del_pedido(self):
        self.client.force_login(self.persona_servicio)
        respuesta = self.enviar()
        pedido = Pedido.objects.get()
        self.assertEqual(
            respuesta["Location"],
            reverse("exportar_pedido_pdf", args=[pedido.pk]),
        )

    def test_la_observacion_del_insumo_se_concatena_a_la_descripcion(self):
        self.client.force_login(self.persona_servicio)
        self.enviar(items=[self.item(observacion="color azul")])
        detalle = PedidoDetalle.objects.get()
        self.assertEqual(detalle.descripcion, "Guante de examen - color azul")

    def test_solicita_y_observacion_son_opcionales(self):
        self.client.force_login(self.persona_servicio)
        self.enviar(solicita="", observacion="")
        pedido = Pedido.objects.get()
        self.assertEqual(pedido.solicita, "")
        self.assertEqual(pedido.observacion, "")

    def test_compras_elige_el_servicio_destinatario(self):
        self.client.force_login(self.compras)
        self.enviar(servicio=self.servicio_b.pk)
        self.assertEqual(Pedido.objects.get().servicio, self.servicio_b)

    def test_compras_no_puede_elegir_un_servicio_inactivo(self):
        self.client.force_login(self.compras)
        respuesta = self.enviar(servicio=self.servicio_inactivo.pk, follow=True)
        self.assertContains(respuesta, "inactivo")
        self.assertFalse(Pedido.objects.exists())

    def test_compras_sin_servicio_no_guarda(self):
        self.client.force_login(self.compras)
        respuesta = self.enviar(follow=True)
        self.assertContains(respuesta, "servicio destinatario")
        self.assertFalse(Pedido.objects.exists())

    def test_servicio_ignora_el_servicio_enviado(self):
        self.client.force_login(self.persona_servicio)
        self.enviar(servicio=self.servicio_b.pk)
        self.assertEqual(Pedido.objects.get().servicio, self.servicio_a)

    def test_persona_sin_servicio_no_guarda_y_se_le_indica_contactar(self):
        self.client.force_login(self.sin_servicio)
        respuesta = self.enviar(follow=True)
        self.assertContains(respuesta, "administra los usuarios")
        self.assertFalse(Pedido.objects.exists())


class ValidacionesAltaTests(NuevoPedidoBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.persona_servicio)

    def test_sin_insumos_no_guarda(self):
        respuesta = self.enviar(items=[], follow=True)
        self.assertContains(respuesta, "al menos un insumo")
        self.assertFalse(Pedido.objects.exists())

    def test_cantidad_cero_no_guarda(self):
        respuesta = self.enviar(items=[self.item(cantidad="0")], follow=True)
        self.assertContains(respuesta, "mayor que cero")
        self.assertFalse(Pedido.objects.exists())

    def test_cantidad_no_numerica_no_guarda(self):
        respuesta = self.enviar(items=[self.item(cantidad="dos")], follow=True)
        self.assertContains(respuesta, "mayor que cero")
        self.assertFalse(Pedido.objects.exists())

    def test_sin_necesidad_no_guarda(self):
        respuesta = self.enviar(necesidad="", follow=True)
        self.assertContains(respuesta, "necesidad")
        self.assertFalse(Pedido.objects.exists())

    def test_items_ilegibles_no_guardan(self):
        respuesta = self.enviar(items="esto no es json", follow=True)
        self.assertContains(respuesta, "No se pudieron leer")
        self.assertFalse(Pedido.objects.exists())


class IdempotenciaYTransaccionTests(NuevoPedidoBase):
    def setUp(self):
        super().setUp()
        self.client.force_login(self.persona_servicio)

    def test_doble_envio_con_el_mismo_token_crea_un_solo_pedido(self):
        datos = self.datos()
        self.client.post(reverse("nuevo_pedido"), datos)
        self.client.post(reverse("nuevo_pedido"), datos)
        self.assertEqual(Pedido.objects.count(), 1)
        self.assertEqual(PedidoDetalle.objects.count(), 1)

    def test_doble_envio_muestra_el_mismo_pdf(self):
        datos = self.datos()
        primera = self.client.post(reverse("nuevo_pedido"), datos)
        segunda = self.client.post(reverse("nuevo_pedido"), datos)
        pedido = Pedido.objects.get()
        pdf = reverse("exportar_pedido_pdf", args=[pedido.pk])
        self.assertEqual(primera["Location"], pdf)
        self.assertEqual(segunda["Location"], pdf)

    def test_si_falla_el_detalle_no_queda_el_encabezado(self):
        with mock.patch.object(
            PedidoDetalle.objects, "bulk_create", side_effect=RuntimeError("falla")
        ):
            respuesta = self.enviar(follow=True)
        self.assertContains(respuesta, "no se guardó")
        self.assertFalse(Pedido.objects.exists())
        self.assertFalse(PedidoDetalle.objects.exists())

    def test_guarda_varios_insumos(self):
        self.enviar(
            items=[self.item(), self.item(codigo="0202", descripcion="Venda")]
        )
        self.assertEqual(Pedido.objects.get().detalles.count(), 2)
