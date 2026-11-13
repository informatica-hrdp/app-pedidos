"""IP de origen auditada detrás del proxy interno."""

from django.test import TestCase, override_settings
from django.urls import reverse

from cuentas.models import RegistroAcceso, Usuario
from cuentas.seguridad import ip_desde_encabezado


class IpDesdeEncabezadoTests(TestCase):
    def test_sin_proxy_confiable_usa_la_ip_remota(self):
        self.assertEqual(
            ip_desde_encabezado(
                "203.0.113.10, 10.0.0.5", "127.0.0.1", confiar_proxy=False
            ),
            "127.0.0.1",
        )

    def test_con_proxy_confiable_usa_la_primera_ip(self):
        self.assertEqual(
            ip_desde_encabezado(
                "203.0.113.10, 10.0.0.5", "127.0.0.1", confiar_proxy=True
            ),
            "203.0.113.10",
        )

    def test_encabezado_invalido_cae_a_la_ip_remota(self):
        self.assertEqual(
            ip_desde_encabezado("no-es-ip, 10.0.0.5", "127.0.0.1", confiar_proxy=True),
            "127.0.0.1",
        )

    def test_sin_encabezado_usa_la_ip_remota(self):
        self.assertEqual(
            ip_desde_encabezado(None, "127.0.0.1", confiar_proxy=True),
            "127.0.0.1",
        )

    def test_sin_direcciones_devuelve_none(self):
        self.assertIsNone(ip_desde_encabezado(None, None, confiar_proxy=True))


class AuditoriaIpProxyTests(TestCase):
    def setUp(self):
        self.persona = Usuario.objects.create_user(
            username="persona.proxy", password="clave-ficticia-01"
        )

    def ingresar(self, clave="clave-ficticia-01", **extra):
        return self.client.post(
            reverse("login"),
            {"username": "persona.proxy", "password": clave},
            **extra,
        )

    def test_por_defecto_audita_la_ip_remota(self):
        self.ingresar(HTTP_X_FORWARDED_FOR="203.0.113.10")

        registro = RegistroAcceso.objects.get(resultado=RegistroAcceso.Resultado.EXITOSO)
        self.assertEqual(registro.ip, "127.0.0.1")

    @override_settings(PEDIDOS_CONFIAR_PROXY=True)
    def test_con_proxy_audita_la_ip_de_origen(self):
        self.ingresar(HTTP_X_FORWARDED_FOR="203.0.113.10")

        registro = RegistroAcceso.objects.get(resultado=RegistroAcceso.Resultado.EXITOSO)
        self.assertEqual(registro.ip, "203.0.113.10")

    @override_settings(PEDIDOS_CONFIAR_PROXY=True)
    def test_con_proxy_audita_la_ip_de_un_fallo(self):
        self.ingresar(clave="incorrecta", HTTP_X_FORWARDED_FOR="203.0.113.11")

        registro = RegistroAcceso.objects.get(resultado=RegistroAcceso.Resultado.FALLIDO)
        self.assertEqual(registro.ip, "203.0.113.11")
