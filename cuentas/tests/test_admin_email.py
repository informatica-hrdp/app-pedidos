"""Email obligatorio en administración de usuarios (T40)."""

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Servicio, Usuario
from cuentas.roles import ADMINISTRADOR


class EmailObligatorioAdminTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.admin = Usuario.objects.create_user(
            username="admin.prueba",
            password="clave-ficticia-01",
            email="admin.prueba@example.com",
            is_staff=True,
            servicio=self.servicio,
        )
        self.admin.groups.add(Group.objects.get(name=ADMINISTRADOR))
        self.client.force_login(self.admin)

    def test_crear_usuario_sin_email_falla(self):
        datos = {
            "username": "persona.nueva",
            "password1": "clave-ficticia-02",
            "password2": "clave-ficticia-02",
            "servicio": self.servicio.pk,
            "email": "",
        }
        respuesta = self.client.post(reverse("admin:cuentas_usuario_add"), datos)
        self.assertEqual(respuesta.status_code, 200)
        self.assertFalse(Usuario.objects.filter(username="persona.nueva").exists())
        self.assertContains(respuesta, "email")

    def test_crear_usuario_con_email_ficticio_guarda(self):
        datos = {
            "username": "persona.nueva",
            "password1": "clave-ficticia-02",
            "password2": "clave-ficticia-02",
            "servicio": self.servicio.pk,
            "email": "persona.nueva@example.com",
            "first_name": "Persona",
            "last_name": "Prueba",
        }
        respuesta = self.client.post(reverse("admin:cuentas_usuario_add"), datos)
        self.assertEqual(respuesta.status_code, 302)
        nuevo = Usuario.objects.get(username="persona.nueva")
        self.assertEqual(nuevo.email, "persona.nueva@example.com")

    def test_editar_usuario_sin_email_falla(self):
        existente = Usuario.objects.create_user(
            username="persona.existente",
            password="clave-ficticia-01",
            email="",
            servicio=self.servicio,
        )
        datos = {
            "username": "persona.existente",
            "first_name": "Persona",
            "last_name": "Existente",
            "email": "",
            "is_active": "on",
            "is_staff": "",
            "is_superuser": "",
            "servicio": self.servicio.pk,
            "last_login_0": "",
            "last_login_1": "",
            "date_joined_0": "01/01/2026",
            "date_joined_1": "00:00:00",
            "initial-date_joined_0": "01/01/2026",
            "initial-date_joined_1": "00:00:00",
        }
        respuesta = self.client.post(
            reverse("admin:cuentas_usuario_change", args=[existente.pk]),
            datos,
        )
        self.assertEqual(respuesta.status_code, 200)
        existente.refresh_from_db()
        self.assertEqual(existente.email, "")

    def test_usuario_existente_sin_email_puede_iniciar_sesion(self):
        Usuario.objects.create_user(
            username="sin.correo",
            password="clave-ficticia-01",
            email="",
            servicio=self.servicio,
        )
        self.client.logout()
        respuesta = self.client.post(
            reverse("login"),
            {"username": "sin.correo", "password": "clave-ficticia-01"},
        )
        self.assertEqual(respuesta.status_code, 302)
