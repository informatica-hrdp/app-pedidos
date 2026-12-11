"""Administración de usuarios, servicios y grupos."""

from django.contrib.admin.models import ADDITION, CHANGE, LogEntry
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Servicio, Usuario
from cuentas.roles import ADMINISTRADOR


class AdminBase(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.persona = Usuario.objects.create_user(
            username="admin.prueba",
            password="clave-ficticia-01",
            is_staff=True,
            servicio=self.servicio,
        )
        self.persona.groups.add(Group.objects.get(name=ADMINISTRADOR))

    def entrar(self):
        self.client.force_login(self.persona)


class AccesoAdminTests(AdminBase):
    def test_administrador_entra_al_admin(self):
        self.entrar()
        respuesta = self.client.get(reverse("admin:index"))
        self.assertEqual(respuesta.status_code, 200)

    def test_persona_sin_grupo_no_entra(self):
        sin_grupo = Usuario.objects.create_user(
            username="sin.grupo", password="clave-ficticia-01", is_staff=True
        )
        self.client.force_login(sin_grupo)
        respuesta = self.client.get(reverse("admin:index"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("admin:login"), respuesta["Location"])

    def test_persona_con_grupo_pero_sin_staff_no_entra(self):
        sin_staff = Usuario.objects.create_user(
            username="sin.staff", password="clave-ficticia-01"
        )
        sin_staff.groups.add(Group.objects.get(name=ADMINISTRADOR))
        self.client.force_login(sin_staff)
        respuesta = self.client.get(reverse("admin:index"))
        self.assertEqual(respuesta.status_code, 302)

    def test_persona_anonima_va_al_login_del_admin(self):
        respuesta = self.client.get(reverse("admin:index"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("admin:login"), respuesta["Location"])


class PermisosAdminTests(AdminBase):
    def test_administrador_puede_gestionar_usuarios_y_servicios(self):
        self.assertTrue(self.persona.has_perm("cuentas.add_usuario"))
        self.assertTrue(self.persona.has_perm("cuentas.change_usuario"))
        self.assertTrue(self.persona.has_perm("cuentas.add_servicio"))
        self.assertTrue(self.persona.has_perm("cuentas.change_servicio"))

    def test_los_grupos_se_gestionan_desde_el_admin(self):
        self.entrar()
        respuesta = self.client.get(reverse("admin:auth_group_changelist"))
        self.assertEqual(respuesta.status_code, 200)


class AltaUsuarioTests(AdminBase):
    def test_crear_usuario_con_servicio_queda_registrado(self):
        self.entrar()
        datos = {
            "username": "persona.nueva",
            "email": "persona.nueva@example.com",
            "password1": "clave-ficticia-02",
            "password2": "clave-ficticia-02",
            "servicio": self.servicio.pk,
        }
        respuesta = self.client.post(reverse("admin:cuentas_usuario_add"), datos)
        self.assertEqual(respuesta.status_code, 302)
        nuevo = Usuario.objects.get(username="persona.nueva")
        self.assertEqual(nuevo.servicio, self.servicio)
        self.assertEqual(nuevo.email, "persona.nueva@example.com")
        registro = LogEntry.objects.get(object_id=str(nuevo.pk), action_flag=ADDITION)
        self.assertEqual(registro.user, self.persona)


class EdicionAdminTests(AdminBase):
    def test_editar_servicio_queda_registrado(self):
        self.entrar()
        datos = {"nombre": "Servicio Prueba Editado", "activo": "on"}
        respuesta = self.client.post(
            reverse("admin:cuentas_servicio_change", args=[self.servicio.pk]), datos
        )
        self.assertEqual(respuesta.status_code, 302)
        self.servicio.refresh_from_db()
        self.assertEqual(self.servicio.nombre, "Servicio Prueba Editado")
        self.assertTrue(
            LogEntry.objects.filter(
                object_id=str(self.servicio.pk), action_flag=CHANGE
            ).exists()
        )

    def test_buscar_servicios_por_nombre(self):
        self.entrar()
        respuesta = self.client.get(
            reverse("admin:cuentas_servicio_changelist"), {"q": "Prueba"}
        )
        self.assertContains(respuesta, "Servicio Prueba")
