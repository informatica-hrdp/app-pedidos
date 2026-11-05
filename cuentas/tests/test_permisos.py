"""Roles, mixin de permisos y matriz de accesos."""

from django.contrib.auth.models import Group
from django.core.exceptions import PermissionDenied
from django.http import HttpResponse
from django.test import RequestFactory, TestCase
from django.urls import reverse
from django.views import View

from cuentas.models import Servicio, Usuario
from cuentas.permisos import (
    RolRequeridoMixin,
    es_administrador,
    es_compras,
    es_servicio,
    tiene_rol,
)
from cuentas.roles import ADMINISTRADOR, COMPRAS, SERVICIO


class VistaSoloCompras(RolRequeridoMixin, View):
    roles_requeridos = (COMPRAS,)

    def get(self, request):
        return HttpResponse("ok")


class VistaComprasOAdministrador(RolRequeridoMixin, View):
    roles_requeridos = (COMPRAS, ADMINISTRADOR)

    def get(self, request):
        return HttpResponse("ok")


def crear_persona(username, rol=None, servicio=None, is_staff=False):
    persona = Usuario.objects.create_user(
        username=username,
        password="clave-ficticia-01",
        servicio=servicio,
        is_staff=is_staff,
    )
    if rol is not None:
        persona.groups.add(Group.objects.get(name=rol))
    return persona


class RolesTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")

    def test_persona_de_servicio(self):
        persona = crear_persona("persona.servicio", SERVICIO, self.servicio)
        self.assertTrue(es_servicio(persona))
        self.assertFalse(es_compras(persona))
        self.assertFalse(es_administrador(persona))

    def test_persona_de_compras(self):
        persona = crear_persona("persona.compras", COMPRAS)
        self.assertTrue(es_compras(persona))
        self.assertFalse(es_servicio(persona))

    def test_persona_administradora(self):
        persona = crear_persona("persona.admin", ADMINISTRADOR, is_staff=True)
        self.assertTrue(es_administrador(persona))
        self.assertFalse(es_compras(persona))

    def test_persona_sin_rol(self):
        persona = crear_persona("persona.sinrol")
        self.assertFalse(tiene_rol(persona, SERVICIO, COMPRAS, ADMINISTRADOR))

    def test_persona_anonima_no_tiene_roles(self):
        from django.contrib.auth.models import AnonymousUser

        self.assertFalse(tiene_rol(AnonymousUser(), SERVICIO, COMPRAS, ADMINISTRADOR))


class RolRequeridoMixinTests(TestCase):
    def setUp(self):
        self.fabrica = RequestFactory()
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")

    def pedir(self, vista, persona):
        request = self.fabrica.get("/prueba")
        request.user = persona
        return vista.as_view()(request)

    def test_anonimo_va_al_login(self):
        from django.contrib.auth.models import AnonymousUser

        respuesta = self.pedir(VistaSoloCompras, AnonymousUser())
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_rol_correcto_pasa(self):
        persona = crear_persona("persona.compras", COMPRAS)
        respuesta = self.pedir(VistaSoloCompras, persona)
        self.assertEqual(respuesta.status_code, 200)

    def test_rol_incorrecto_da_403(self):
        persona = crear_persona("persona.servicio", SERVICIO, self.servicio)
        with self.assertRaises(PermissionDenied):
            self.pedir(VistaSoloCompras, persona)

    def test_persona_sin_rol_da_403(self):
        persona = crear_persona("persona.sinrol")
        with self.assertRaises(PermissionDenied):
            self.pedir(VistaSoloCompras, persona)

    def test_acepta_cualquiera_de_los_roles(self):
        persona = crear_persona("persona.admin", ADMINISTRADOR, is_staff=True)
        respuesta = self.pedir(VistaComprasOAdministrador, persona)
        self.assertEqual(respuesta.status_code, 200)


class MatrizAccesosTests(TestCase):
    """Matriz rol × ruta sobre las rutas disponibles en esta etapa."""

    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.personas = {
            "servicio": crear_persona("persona.servicio", SERVICIO, self.servicio),
            "compras": crear_persona("persona.compras", COMPRAS),
            "administrador": crear_persona("persona.admin", ADMINISTRADOR, is_staff=True),
            "sin_rol": crear_persona("persona.sinrol"),
        }

    def test_anonimo_solo_ve_el_login(self):
        self.assertEqual(self.client.get(reverse("login")).status_code, 200)
        self.assertEqual(self.client.get(reverse("admin:index")).status_code, 302)

    def test_persona_autenticada_es_redirigida_del_login(self):
        self.client.force_login(self.personas["servicio"])
        respuesta = self.client.get(reverse("login"))
        self.assertEqual(respuesta.status_code, 302)

    def test_solo_el_administrador_entra_al_admin(self):
        for nombre, persona in self.personas.items():
            with self.subTest(rol=nombre):
                self.client.force_login(persona)
                respuesta = self.client.get(reverse("admin:index"))
                esperado = 200 if nombre == "administrador" else 302
                self.assertEqual(respuesta.status_code, esperado)
                self.client.logout()
