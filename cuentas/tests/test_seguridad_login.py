"""IP de origen auditada detrás del proxy interno."""

from datetime import datetime, timedelta

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from cuentas.models import RegistroAcceso, Usuario
from cuentas.seguridad import calcular_bloqueo, ip_desde_encabezado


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


class SesionAbsolutaTests(TestCase):
    def setUp(self):
        self.persona = Usuario.objects.create_user(
            username="persona.sesion", password="clave-ficticia-01"
        )

    def test_la_sesion_dura_ocho_horas(self):
        self.assertEqual(settings.SESSION_COOKIE_AGE, 8 * 60 * 60)

    def test_el_login_guarda_el_inicio_de_sesion(self):
        self.client.post(
            reverse("login"),
            {"username": "persona.sesion", "password": "clave-ficticia-01"},
        )

        inicio = self.client.session.get("inicio_sesion")
        self.assertIsNotNone(inicio)
        self.assertLessEqual(
            abs((timezone.now() - datetime.fromisoformat(inicio)).total_seconds()),
            5,
        )

    def test_antes_de_ocho_horas_la_sesion_sigue_activa(self):
        self.client.force_login(self.persona)
        session = self.client.session
        session["inicio_sesion"] = (timezone.now() - timedelta(hours=7, minutes=59)).isoformat()
        session.save()

        respuesta = self.client.get(reverse("inicio"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertIn("_auth_user_id", self.client.session)

    def test_a_las_ocho_horas_la_sesion_se_cierra(self):
        self.client.force_login(self.persona)
        session = self.client.session
        session["inicio_sesion"] = (timezone.now() - timedelta(hours=8)).isoformat()
        session.save()

        respuesta = self.client.get(reverse("inicio"))

        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(respuesta["Location"], reverse("login"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_una_sesion_sin_inicio_registra_el_momento_actual(self):
        self.client.force_login(self.persona)

        respuesta = self.client.get(reverse("inicio"))

        self.assertEqual(respuesta.status_code, 200)
        self.assertIsNotNone(self.client.session.get("inicio_sesion"))


class BloqueoIntentosTests(TestCase):
    def setUp(self):
        self.persona = Usuario.objects.create_user(
            username="persona.bloqueo", password="clave-ficticia-01"
        )
        self.ahora = timezone.now()

    def crear_fallo(self, ip="127.0.0.1", cuando=None):
        registro = RegistroAcceso.objects.create(
            usuario_intentado="persona.ficticia",
            resultado=RegistroAcceso.Resultado.FALLIDO,
            ip=ip,
        )
        if cuando is not None:
            RegistroAcceso.objects.filter(pk=registro.pk).update(fecha_hora=cuando)
        return registro

    def crear_fallos(self, cantidad, ip="127.0.0.1", desde=None, intervalo=None):
        desde = desde or self.ahora - timedelta(minutes=5)
        intervalo = intervalo or timedelta(seconds=10)
        for indice in range(cantidad):
            self.crear_fallo(ip=ip, cuando=desde + intervalo * indice)

    def ingresar(self, clave="incorrecta", **extra):
        return self.client.post(
            reverse("login"),
            {"username": "persona.bloqueo", "password": clave},
            **extra,
        )

    def test_calcular_bloqueo_sin_diez_fallos_no_bloquea(self):
        self.assertIsNone(
            calcular_bloqueo(
                [self.ahora - timedelta(minutes=1)] * 9,
                self.ahora,
            )
        )

    def test_calcular_bloqueo_con_diez_fallos_en_quince_minutos_bloquea(self):
        fechas = [self.ahora - timedelta(minutes=10) + timedelta(seconds=i) for i in range(10)]

        hasta = calcular_bloqueo(fechas, self.ahora)

        self.assertEqual(hasta, fechas[-1] + timedelta(minutes=15))

    def test_calcular_bloqueo_con_fallos_fuera_de_la_ventana_no_bloquea(self):
        fechas = [self.ahora - timedelta(minutes=20) + timedelta(seconds=i) for i in range(10)]

        self.assertIsNone(calcular_bloqueo(fechas, self.ahora))

    def test_nueve_fallos_permiten_el_siguiente_intento(self):
        self.crear_fallos(9)

        respuesta = self.ingresar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(RegistroAcceso.objects.count(), 10)

    def test_diez_fallos_bloquean_el_siguiente_intento(self):
        self.crear_fallos(10)

        respuesta = self.ingresar()

        self.assertEqual(respuesta.status_code, 429)
        self.assertContains(respuesta, "Demasiados intentos", status_code=429)
        self.assertEqual(RegistroAcceso.objects.count(), 10)

    def test_el_bloqueo_termina_a_los_quince_minutos(self):
        self.crear_fallos(
            10,
            desde=self.ahora - timedelta(minutes=30),
            intervalo=timedelta(seconds=10),
        )

        respuesta = self.ingresar()

        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(RegistroAcceso.objects.count(), 11)

    def test_un_ingreso_exitoso_reinicia_el_conteo(self):
        self.crear_fallos(10, desde=self.ahora - timedelta(minutes=10))
        RegistroAcceso.objects.create(
            usuario=self.persona,
            usuario_intentado="persona.bloqueo",
            resultado=RegistroAcceso.Resultado.EXITOSO,
            ip="127.0.0.1",
        )

        respuesta = self.ingresar(clave="clave-ficticia-01")

        self.assertEqual(respuesta.status_code, 302)

    @override_settings(PEDIDOS_CONFIAR_PROXY=True)
    def test_el_bloqueo_es_por_ip(self):
        self.crear_fallos(10, ip="203.0.113.10")

        respuesta = self.ingresar(HTTP_X_FORWARDED_FOR="203.0.113.11")

        self.assertEqual(respuesta.status_code, 200)

    @override_settings(PEDIDOS_CONFIAR_PROXY=True)
    def test_el_bloqueo_usa_la_ip_del_proxy(self):
        self.crear_fallos(10, ip="203.0.113.10")

        respuesta = self.ingresar(HTTP_X_FORWARDED_FOR="203.0.113.10")

        self.assertEqual(respuesta.status_code, 429)
