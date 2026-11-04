"""Modelos de servicios, usuarios y grupos."""

from django.contrib.auth.models import Group
from django.db import IntegrityError, transaction
from django.db.models import ProtectedError
from django.test import TestCase

from cuentas.models import Servicio, Usuario
from cuentas.roles import GRUPOS


class ServicioTests(TestCase):
    def test_nombre_unico(self):
        Servicio.objects.create(nombre="Servicio Prueba")
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                Servicio.objects.create(nombre="Servicio Prueba")

    def test_activo_por_defecto(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.assertTrue(servicio.activo)

    def test_orden_alfabetico(self):
        Servicio.objects.create(nombre="Servicio Zeta")
        Servicio.objects.create(nombre="Servicio Alfa")
        nombres = list(Servicio.objects.values_list("nombre", flat=True))
        self.assertEqual(nombres, ["Servicio Alfa", "Servicio Zeta"])

    def test_se_muestra_por_su_nombre(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.assertEqual(str(servicio), "Servicio Prueba")

    def test_no_se_elimina_si_tiene_usuarios(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01", servicio=servicio
        )
        with self.assertRaises(ProtectedError):
            servicio.delete()


class UsuarioTests(TestCase):
    def test_servicio_opcional(self):
        usuario = Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01"
        )
        self.assertIsNone(usuario.servicio)

    def test_servicio_asignado(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        usuario = Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01", servicio=servicio
        )
        self.assertEqual(usuario.servicio, servicio)

    def test_no_se_elimina_el_servicio_con_usuario(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01", servicio=servicio
        )
        with self.assertRaises(ProtectedError):
            Servicio.objects.get(pk=servicio.pk).delete()

    def test_es_un_usuario_de_django(self):
        usuario = Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01"
        )
        self.assertTrue(usuario.check_password("clave-ficticia-01"))
        self.assertTrue(usuario.is_active)


class GruposTests(TestCase):
    def test_existen_los_tres_grupos(self):
        for nombre in GRUPOS:
            self.assertTrue(Group.objects.filter(name=nombre).exists(), nombre)

    def test_no_hay_grupos_de_mas(self):
        self.assertEqual(Group.objects.count(), len(GRUPOS))
