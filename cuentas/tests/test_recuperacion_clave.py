"""Pruebas de recuperación de clave (T39/T41/T44)."""

import os
import re
from pathlib import Path

from django.conf import settings
from django.core import mail
from django.test import TestCase, override_settings
from django.urls import reverse

from cuentas.models import Servicio, Usuario


class ConfiguracionCorreoTests(TestCase):
    def test_timeout_de_restablecimiento_es_una_hora(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 3600)

    def test_configuracion_smtp_usa_variables_de_entorno(self):
        # Defaults del proyecto: Gmail y marcador; la dirección real va por entorno.
        self.assertEqual(settings.EMAIL_HOST, "smtp.gmail.com")
        self.assertEqual(settings.EMAIL_PORT, 587)
        self.assertTrue(settings.EMAIL_USE_TLS)
        self.assertFalse(settings.EMAIL_USE_SSL)
        self.assertEqual(settings.DEFAULT_FROM_EMAIL, "<REMITENTE_CONFIGURADO>")
        self.assertEqual(settings.EMAIL_HOST_USER, "<REMITENTE_CONFIGURADO>")

    @override_settings(
        DEFAULT_FROM_EMAIL="remitente@example.com",
        EMAIL_HOST_USER="remitente@example.com",
    )
    def test_el_remitente_configurado_se_usa_en_el_correo(self):
        servicio = Servicio.objects.create(nombre="Servicio Prueba")
        Usuario.objects.create_user(
            username="persona.remitente",
            email="persona.remitente@example.com",
            password="clave-ficticia-01",
            servicio=servicio,
        )
        self.client.post(
            reverse("password_reset"), {"email": "persona.remitente@example.com"}
        )
        self.assertEqual(len(mail.outbox), 1)
        self.assertEqual(mail.outbox[0].from_email, "remitente@example.com")

    def test_no_queda_remitente_real_en_archivos_versionados(self):
        raiz = Path(settings.BASE_DIR)
        extensiones = {".py", ".md", ".yml", ".yaml", ".txt"}
        excluidos = {".git", ".venv", "node_modules", "staticfiles", "__pycache__"}
        # Se arman por partes para no versionar la dirección anterior completa.
        patrones = ("hdp" + "_usuarios", "hotmail", "outlook")
        encontrados = []
        for directorio, subdirectorios, archivos in os.walk(raiz):
            subdirectorios[:] = [d for d in subdirectorios if d not in excluidos]
            for nombre in archivos:
                ruta = Path(directorio) / nombre
                if ruta.resolve() == Path(__file__).resolve():
                    continue
                if ruta.suffix not in extensiones and ruta.name != ".env.example":
                    continue
                texto = ruta.read_text(encoding="utf-8", errors="ignore")
                for patron in patrones:
                    if patron in texto:
                        encontrados.append(f"{ruta.relative_to(raiz)}: {patron}")
        self.assertEqual(encontrados, [])

    def test_backend_de_correo_por_defecto_en_desarrollo_no_usa_smtp(self):
        # En desarrollo/tests no debe usar SMTP real (consola o locmem de tests).
        self.assertIn(
            settings.EMAIL_BACKEND,
            [
                "django.core.mail.backends.console.EmailBackend",
                "django.core.mail.backends.locmem.EmailBackend",
            ],
        )


class RutasRecuperacionClaveTests(TestCase):
    def test_pantalla_de_solicitud_de_recuperacion_es_publica(self):
        respuesta = self.client.get(reverse("password_reset"))
        self.assertEqual(respuesta.status_code, 200)

    def test_pantalla_de_confirmacion_enviada_es_publica(self):
        respuesta = self.client.get(reverse("password_reset_done"))
        self.assertEqual(respuesta.status_code, 200)

    def test_pantalla_de_restablecimiento_completo_es_publica(self):
        respuesta = self.client.get(reverse("password_reset_complete"))
        self.assertEqual(respuesta.status_code, 200)


class FlujoRecuperacionClaveTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.persona = Usuario.objects.create_user(
            username="persona.prueba",
            email="persona.prueba@example.com",
            password="clave-ficticia-01",
            servicio=self.servicio,
        )

    def test_solicitud_con_correo_activo_envia_enlace_y_redirige(self):
        respuesta = self.client.post(
            reverse("password_reset"), {"email": "persona.prueba@example.com"}
        )
        self.assertRedirects(respuesta, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 1)
        mensaje = mail.outbox[0]
        self.assertIn("persona.prueba@example.com", mensaje.to)
        self.assertIn("/reset/", mensaje.body)

    def test_solicitud_con_correo_inexistente_muestra_mismo_mensaje_y_no_envia(self):
        respuesta = self.client.post(
            reverse("password_reset"), {"email": "nadie@example.com"}
        )
        self.assertRedirects(respuesta, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def test_solicitud_con_usuario_inactivo_no_envia_correo(self):
        Usuario.objects.create_user(
            username="persona.inactiva",
            email="inactiva@example.com",
            password="clave-ficticia-01",
            is_active=False,
        )
        respuesta = self.client.post(
            reverse("password_reset"), {"email": "inactiva@example.com"}
        )
        self.assertRedirects(respuesta, reverse("password_reset_done"))
        self.assertEqual(len(mail.outbox), 0)

    def _obtener_url_restablecimiento(self):
        self.client.post(reverse("password_reset"), {"email": "persona.prueba@example.com"})
        cuerpo = mail.outbox[0].body
        coincidencia = re.search(r"http://testserver(/reset/[^\s]+)", cuerpo)
        self.assertIsNotNone(coincidencia)
        return coincidencia.group(1)

    def test_enlace_valido_permite_definir_clave_nueva_e_iniciar_sesion(self):
        url = self._obtener_url_restablecimiento()
        respuesta = self.client.get(url)
        # Django redirige al formulario con token en sesión
        self.assertEqual(respuesta.status_code, 302)
        url_confirmacion = respuesta["Location"]
        respuesta = self.client.post(
            url_confirmacion,
            {
                "new_password1": "clave-nueva-ficticia-02",
                "new_password2": "clave-nueva-ficticia-02",
            },
        )
        self.assertRedirects(respuesta, reverse("password_reset_complete"))
        self.client.logout()
        ingreso = self.client.post(
            reverse("login"),
            {"username": "persona.prueba", "password": "clave-nueva-ficticia-02"},
        )
        self.assertEqual(ingreso.status_code, 302)
        self.assertIn("_auth_user_id", self.client.session)

    def test_enlace_invalido_muestra_mensaje_y_no_permite_cambiar_clave(self):
        respuesta = self.client.get("/reset/Mg/token-invalido/")
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "no es válido")
        self.assertContains(respuesta, reverse("password_reset"))

    def test_login_muestra_enlace_para_olvidar_clave(self):
        respuesta = self.client.get(reverse("login"))
        self.assertContains(respuesta, reverse("password_reset"))
        self.assertContains(respuesta, "Olvidé mi clave")
