"""Pruebas de configuración y rutas de recuperación de clave (T39)."""

from django.conf import settings
from django.test import TestCase
from django.urls import reverse


class ConfiguracionCorreoTests(TestCase):
    def test_timeout_de_restablecimiento_es_una_hora(self):
        self.assertEqual(settings.PASSWORD_RESET_TIMEOUT, 3600)

    def test_configuracion_smtp_usa_variables_de_entorno(self):
        # Los valores por defecto del proyecto (sin secretos reales).
        self.assertEqual(settings.EMAIL_HOST, "smtp.gmail.com")
        self.assertEqual(settings.EMAIL_PORT, 587)
        self.assertTrue(settings.EMAIL_USE_TLS)
        self.assertFalse(settings.EMAIL_USE_SSL)
        self.assertEqual(settings.DEFAULT_FROM_EMAIL, "hospitaldhp@gmail.com")
        self.assertEqual(settings.EMAIL_HOST_USER, "hospitaldhp@gmail.com")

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
