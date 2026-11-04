"""Ingreso, salida y registro de accesos."""

from django.test import TestCase
from django.urls import reverse

from cuentas.models import RegistroAcceso, Servicio, Usuario


class RegistroAccesoModeloTests(TestCase):
    def test_orden_por_fecha_descendente(self):
        primero = RegistroAcceso.objects.create(
            usuario_intentado="persona.uno", resultado=RegistroAcceso.Resultado.FALLIDO
        )
        segundo = RegistroAcceso.objects.create(
            usuario_intentado="persona.dos", resultado=RegistroAcceso.Resultado.FALLIDO
        )
        registros = list(RegistroAcceso.objects.all())
        self.assertEqual(registros, [segundo, primero])

    def test_se_muestra_con_usuario_y_resultado(self):
        registro = RegistroAcceso.objects.create(
            usuario_intentado="persona.prueba", resultado=RegistroAcceso.Resultado.EXITOSO
        )
        self.assertIn("persona.prueba", str(registro))
        self.assertIn("Exitoso", str(registro))


class LoginTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.persona = Usuario.objects.create_user(
            username="persona.prueba",
            password="clave-ficticia-01",
            servicio=self.servicio,
        )

    def test_pantalla_de_login_es_publica(self):
        respuesta = self.client.get(reverse("login"))
        self.assertEqual(respuesta.status_code, 200)

    def test_login_exitoso_redirige_y_registra_el_acceso(self):
        respuesta = self.client.post(
            reverse("login"),
            {"username": "persona.prueba", "password": "clave-ficticia-01"},
        )
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], "/")
        self.assertIn("_auth_user_id", self.client.session)
        registro = RegistroAcceso.objects.get(resultado=RegistroAcceso.Resultado.EXITOSO)
        self.assertEqual(registro.usuario, self.persona)
        self.assertEqual(registro.usuario_intentado, "persona.prueba")
        self.assertEqual(registro.ip, "127.0.0.1")

    def test_clave_incorrecta_no_entra_y_registra_el_fallo(self):
        respuesta = self.client.post(
            reverse("login"), {"username": "persona.prueba", "password": "incorrecta"}
        )
        self.assertEqual(respuesta.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        registro = RegistroAcceso.objects.get(resultado=RegistroAcceso.Resultado.FALLIDO)
        self.assertIsNone(registro.usuario)
        self.assertEqual(registro.usuario_intentado, "persona.prueba")
        self.assertEqual(registro.ip, "127.0.0.1")

    def test_usuario_inexistente_y_clave_incorrecta_dan_el_mismo_mensaje(self):
        clave_mala = self.client.post(
            reverse("login"), {"username": "persona.prueba", "password": "incorrecta"}
        )
        inexistente = self.client.post(
            reverse("login"), {"username": "no.existe", "password": "incorrecta"}
        )
        mensaje_clave_mala = list(clave_mala.context["form"].non_field_errors())
        mensaje_inexistente = list(inexistente.context["form"].non_field_errors())
        self.assertEqual(mensaje_clave_mala, mensaje_inexistente)
        self.assertEqual(len(mensaje_clave_mala), 1)
        self.assertNotIn("no existe", mensaje_clave_mala[0].lower())

    def test_usuario_inhabilitado_no_entra_y_el_mensaje_es_generico(self):
        Usuario.objects.create_user(
            username="persona.inactiva",
            password="clave-ficticia-01",
            is_active=False,
        )
        inactiva = self.client.post(
            reverse("login"), {"username": "persona.inactiva", "password": "clave-ficticia-01"}
        )
        clave_mala = self.client.post(
            reverse("login"), {"username": "persona.prueba", "password": "incorrecta"}
        )
        self.assertEqual(inactiva.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(
            list(inactiva.context["form"].non_field_errors()),
            list(clave_mala.context["form"].non_field_errors()),
        )
        self.assertTrue(
            RegistroAcceso.objects.filter(
                usuario_intentado="persona.inactiva",
                resultado=RegistroAcceso.Resultado.FALLIDO,
            ).exists()
        )

    def test_la_clave_se_guarda_con_hash(self):
        self.persona.refresh_from_db()
        self.assertNotEqual(self.persona.password, "clave-ficticia-01")
        self.assertTrue(self.persona.password.startswith("pbkdf2_"))
        self.assertNotIn("clave-ficticia-01", self.persona.password)


class LogoutTests(TestCase):
    def setUp(self):
        self.persona = Usuario.objects.create_user(
            username="persona.prueba", password="clave-ficticia-01"
        )

    def test_logout_cierra_la_sesion_y_vuelve_al_login(self):
        self.client.force_login(self.persona)
        respuesta = self.client.post(reverse("logout"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], "/login")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_no_se_hace_por_get(self):
        self.client.force_login(self.persona)
        respuesta = self.client.get(reverse("logout"))
        self.assertEqual(respuesta.status_code, 405)
