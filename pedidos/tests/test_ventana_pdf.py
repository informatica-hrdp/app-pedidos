"""PDF en ventana nueva y formulario limpio al guardar (RF-45, RF-46)."""

import json
import uuid
from datetime import timedelta

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Servicio, Usuario
from cuentas.roles import SERVICIO
from pedidos.models import Necesidad, Pedido
from pedidos.services import firma_pedido

CABECERA_JS = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}


class VentanaPdfBase(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Alfa")
        self.persona = Usuario.objects.create_user(
            username="persona.servicio",
            password="clave-ficticia-01",
            servicio=self.servicio,
        )
        self.persona.groups.add(Group.objects.get(name=SERVICIO))
        self.client.force_login(self.persona)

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

    def enviar(self, **cambios):
        return self.client.post(
            reverse("nuevo_pedido"), self.datos(**cambios), **CABECERA_JS
        )

    def pedido_anterior(self, horas=47):
        pedido = Pedido.objects.create(
            servicio=self.servicio,
            necesidad=Necesidad.URGENTE,
            firma=firma_pedido(self.servicio.pk, [self.item()]),
        )
        Pedido.objects.filter(pk=pedido.pk).update(
            creado_en=timezone.now() - timedelta(hours=horas)
        )
        pedido.refresh_from_db()
        return pedido


class GuardadoConVentanaTests(VentanaPdfBase):
    def test_guardar_devuelve_la_url_del_pdf(self):
        respuesta = self.enviar()
        pedido = Pedido.objects.get()
        self.assertEqual(respuesta.status_code, 201)
        datos = respuesta.json()
        self.assertEqual(
            datos["pdf_url"], reverse("exportar_pedido_pdf", args=[pedido.pk])
        )
        self.assertEqual(datos["formulario_url"], reverse("nuevo_pedido") + "?guardado=1")

    def test_doble_envio_devuelve_el_mismo_pdf(self):
        datos = self.datos()
        primera = self.client.post(reverse("nuevo_pedido"), datos, **CABECERA_JS)
        segunda = self.client.post(reverse("nuevo_pedido"), datos, **CABECERA_JS)
        pedido = Pedido.objects.get()
        pdf = reverse("exportar_pedido_pdf", args=[pedido.pk])
        self.assertEqual(primera.json()["pdf_url"], pdf)
        self.assertEqual(segunda.json()["pdf_url"], pdf)
        self.assertEqual(Pedido.objects.count(), 1)


class SinVentanaTests(VentanaPdfBase):
    def test_error_de_validacion_no_abre_ventana(self):
        respuesta = self.enviar(items=[])
        self.assertEqual(respuesta.status_code, 400)
        datos = respuesta.json()
        self.assertNotIn("pdf_url", datos)
        self.assertTrue(datos["errores"])
        self.assertIn("al menos un insumo", " ".join(datos["errores"]))
        self.assertFalse(Pedido.objects.exists())

    def test_duplicado_sin_confirmar_no_abre_ventana(self):
        anterior = self.pedido_anterior()
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 409)
        datos = respuesta.json()
        self.assertNotIn("pdf_url", datos)
        self.assertEqual(datos["duplicado"]["pedido"], anterior.pk)
        self.assertIn("duplicado", datos["mensaje"])
        self.assertEqual(
            datos["duplicado"]["fecha"],
            timezone.localtime(anterior.creado_en).strftime("%d/%m/%Y"),
        )
        self.assertEqual(Pedido.objects.count(), 1)

    def test_duplicado_confirmado_abre_la_ventana(self):
        self.pedido_anterior()
        respuesta = self.enviar(confirmado="1")
        self.assertEqual(respuesta.status_code, 201)
        self.assertIn("pdf_url", respuesta.json())
        self.assertEqual(Pedido.objects.count(), 2)


class FormularioLimpioTests(VentanaPdfBase):
    def test_aviso_de_pedido_guardado(self):
        respuesta = self.client.get(reverse("nuevo_pedido") + "?guardado=1")
        self.assertContains(respuesta, "Pedido guardado")

    def test_sin_aviso_cuando_no_se_guardo(self):
        respuesta = self.client.get(reverse("nuevo_pedido"))
        self.assertNotContains(respuesta, "Pedido guardado")

    def test_el_formulario_vuelve_vacio_con_un_token_nuevo(self):
        respuesta = self.client.get(reverse("nuevo_pedido") + "?guardado=1")
        self.assertContains(respuesta, 'name="items" id="items" value="[]"')
        token = uuid.UUID(str(respuesta.context["token"]))
        self.assertEqual(str(token), str(respuesta.context["token"]))
