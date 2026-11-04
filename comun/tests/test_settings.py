"""Configuración del proyecto y valores de seguridad."""

from django.conf import settings
from django.test import SimpleTestCase


class ConfiguracionTests(SimpleTestCase):
    def test_zona_horaria_de_la_institucion(self):
        self.assertEqual(settings.TIME_ZONE, "America/Argentina/Buenos_Aires")

    def test_usa_zona_horaria(self):
        self.assertTrue(settings.USE_TZ)

    def test_idioma_espanol_argentina(self):
        self.assertEqual(settings.LANGUAGE_CODE, "es-ar")

    def test_cookies_de_sesion_protegidas(self):
        self.assertTrue(settings.SESSION_COOKIE_HTTPONLY)
        self.assertEqual(settings.SESSION_COOKIE_SAMESITE, "Lax")

    def test_cookies_csrf_protegidas(self):
        self.assertTrue(settings.CSRF_COOKIE_HTTPONLY)
        self.assertEqual(settings.CSRF_COOKIE_SAMESITE, "Lax")

    def test_cabeceras_de_seguridad(self):
        self.assertTrue(settings.SECURE_CONTENT_TYPE_NOSNIFF)
        self.assertEqual(settings.X_FRAME_OPTIONS, "DENY")

    def test_allowed_hosts_configurado(self):
        self.assertTrue(settings.ALLOWED_HOSTS)

    def test_clave_secreta_configurada(self):
        self.assertTrue(settings.SECRET_KEY)
        self.assertGreaterEqual(len(settings.SECRET_KEY), 20)
