"""Visibilidad de pedidos según el rol y el servicio."""

from django.contrib.auth.models import AnonymousUser, Group
from django.test import TestCase

from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido


class VisiblesParaTests(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.pedido_a = Pedido.objects.create(
            servicio=self.servicio_a, necesidad=Necesidad.URGENTE, firma="a" * 64
        )
        self.pedido_b = Pedido.objects.create(
            servicio=self.servicio_b, necesidad=Necesidad.URGENTE, firma="b" * 64
        )

    def crear(self, username, rol=None, servicio=None):
        persona = Usuario.objects.create_user(
            username=username, password="clave-ficticia-01", servicio=servicio
        )
        if rol is not None:
            persona.groups.add(Group.objects.get(name=rol))
        return persona

    def test_compras_ve_todos_los_pedidos(self):
        compras = self.crear("persona.compras", COMPRAS)
        visibles = Pedido.objects.visibles_para(compras)
        self.assertEqual(set(visibles), {self.pedido_a, self.pedido_b})

    def test_servicio_ve_solo_los_pedidos_de_su_servicio(self):
        persona = self.crear("persona.alfa", SERVICIO, self.servicio_a)
        visibles = Pedido.objects.visibles_para(persona)
        self.assertEqual(list(visibles), [self.pedido_a])

    def test_persona_sin_servicio_no_ve_ningun_pedido(self):
        persona = self.crear("persona.sin.servicio", SERVICIO)
        self.assertFalse(Pedido.objects.visibles_para(persona).exists())

    def test_persona_anonima_no_ve_ningun_pedido(self):
        self.assertFalse(Pedido.objects.visibles_para(AnonymousUser()).exists())

    def test_persona_con_compras_y_servicio_ve_todos(self):
        persona = self.crear("persona.mixta", COMPRAS, self.servicio_a)
        persona.groups.add(Group.objects.get(name=SERVICIO))
        visibles = Pedido.objects.visibles_para(persona)
        self.assertEqual(visibles.count(), 2)

    def test_al_cambiar_de_servicio_no_ve_los_pedidos_anteriores(self):
        persona = self.crear("persona.alfa", SERVICIO, self.servicio_a)
        persona.servicio = self.servicio_b
        persona.save(update_fields=["servicio"])
        visibles = Pedido.objects.visibles_para(persona)
        self.assertEqual(list(visibles), [self.pedido_b])
