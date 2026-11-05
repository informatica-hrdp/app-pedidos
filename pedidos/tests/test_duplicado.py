"""Advertencia de pedido duplicado dentro de las 48 horas."""

import json
import uuid
from datetime import timedelta

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido
from pedidos.services import firma_pedido


class DuplicadoBase(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.persona = Usuario.objects.create_user(
            username="persona.servicio",
            password="clave-ficticia-01",
            servicio=self.servicio_a,
        )
        self.persona.groups.add(Group.objects.get(name=SERVICIO))
        self.compras = Usuario.objects.create_user(
            username="persona.compras", password="clave-ficticia-01"
        )
        self.compras.groups.add(Group.objects.get(name=COMPRAS))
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

    def enviar(self, items=None, **cambios):
        return self.client.post(
            reverse("nuevo_pedido"), self.datos(items=items, **cambios)
        )

    def pedido_anterior(self, horas, servicio=None, items=None):
        servicio = servicio or self.servicio_a
        items = items if items is not None else [self.item()]
        pedido = Pedido.objects.create(
            servicio=servicio,
            necesidad=Necesidad.URGENTE,
            firma=firma_pedido(servicio.pk, items),
        )
        Pedido.objects.filter(pk=pedido.pk).update(
            creado_en=timezone.now() - timedelta(hours=horas)
        )
        pedido.refresh_from_db()
        return pedido


class AdvertenciaDuplicadoTests(DuplicadoBase):
    def test_pedido_igual_a_las_47_horas_advierte(self):
        anterior = self.pedido_anterior(47)
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(Pedido.objects.count(), 1)
        self.assertContains(respuesta, "duplicado", status_code=409)
        self.assertContains(
            respuesta, timezone.localtime(anterior.creado_en).strftime("%d/%m/%Y"),
            status_code=409,
        )
        self.assertContains(respuesta, str(anterior.pk), status_code=409)

    def test_pedido_igual_a_las_49_horas_no_advierte(self):
        self.pedido_anterior(49)
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pedido.objects.count(), 2)

    def test_cancelar_tras_la_advertencia_no_guarda(self):
        self.pedido_anterior(47)
        self.enviar()
        self.assertEqual(Pedido.objects.count(), 1)
        self.client.get(reverse("nuevo_pedido"))
        self.assertEqual(Pedido.objects.count(), 1)

    def test_confirmar_tras_la_advertencia_guarda(self):
        self.pedido_anterior(47)
        respuesta = self.enviar(confirmado="1")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pedido.objects.count(), 2)

    def test_insumos_distintos_no_advierten(self):
        self.pedido_anterior(47, items=[self.item(cantidad="3")])
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Pedido.objects.count(), 2)

    def test_pedido_de_otro_servicio_no_advierten(self):
        self.pedido_anterior(47, servicio=self.servicio_b)
        respuesta = self.enviar()
        self.assertEqual(respuesta.status_code, 302)

    def test_compras_recibe_la_advertencia_del_servicio_elegido(self):
        self.pedido_anterior(47, servicio=self.servicio_b)
        self.client.force_login(self.compras)
        respuesta = self.enviar(servicio=self.servicio_b.pk)
        self.assertEqual(respuesta.status_code, 409)
        self.assertEqual(Pedido.objects.count(), 1)

    def test_compras_no_recibe_advertencia_de_otro_servicio(self):
        self.pedido_anterior(47, servicio=self.servicio_a)
        self.client.force_login(self.compras)
        respuesta = self.enviar(servicio=self.servicio_b.pk)
        self.assertEqual(respuesta.status_code, 302)

    def test_la_advertencia_conserva_los_datos_cargados(self):
        self.pedido_anterior(47)
        respuesta = self.enviar()
        self.assertContains(respuesta, "Persona Prueba", status_code=409)
        self.assertContains(respuesta, "confirmado", status_code=409)
