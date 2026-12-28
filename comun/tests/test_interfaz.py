"""Pruebas de la interfaz base, el inicio y los menús por rol."""

import re
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group
from django.contrib.staticfiles import finders
from django.test import TestCase
from django.urls import reverse

from cuentas.models import Servicio, Usuario
from cuentas.roles import ADMINISTRADOR, COMPRAS, SERVICIO


class InterfazBase(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Alfa")
        self.personas = {
            "servicio": self.crear("persona.servicio", SERVICIO, self.servicio),
            "compras": self.crear("persona.compras", COMPRAS),
            "administrador": self.crear(
                "persona.admin", ADMINISTRADOR, is_staff=True
            ),
        }

    def crear(self, username, rol, servicio=None, **extra):
        persona = Usuario.objects.create_user(
            username=username,
            password="clave-ficticia-01",
            servicio=servicio,
            **extra,
        )
        persona.groups.add(Group.objects.get(name=rol))
        return persona

    def inicio(self, persona):
        self.client.force_login(persona)
        return self.client.get(reverse("inicio"))

    def test_el_inicio_requiere_sesion(self):
        respuesta = self.client.get(reverse("inicio"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_el_inicio_saluda_y_muestra_el_servicio(self):
        respuesta = self.inicio(self.personas["servicio"])
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "Hola, persona.servicio")
        self.assertContains(respuesta, "Servicio Alfa")
        self.assertTemplateUsed(respuesta, "base.html")

    def test_el_inicio_avisa_si_falta_el_servicio(self):
        persona = self.crear("persona.sin.servicio", SERVICIO)
        respuesta = self.inicio(persona)
        self.assertContains(respuesta, "No tenés un servicio asignado")
        self.assertContains(respuesta, "administra los usuarios")

    def test_menu_de_servicio(self):
        respuesta = self.inicio(self.personas["servicio"])
        self.assertContains(respuesta, reverse("nuevo_pedido"))
        self.assertContains(respuesta, reverse("consulta_pedidos"))
        self.assertNotContains(respuesta, reverse("importar_catalogo"))
        self.assertNotContains(respuesta, reverse("admin:index"))

    def test_menu_de_compras(self):
        respuesta = self.inicio(self.personas["compras"])
        self.assertContains(respuesta, reverse("nuevo_pedido"))
        self.assertContains(respuesta, reverse("consulta_pedidos"))
        self.assertContains(respuesta, reverse("importar_catalogo"))
        self.assertNotContains(respuesta, reverse("admin:index"))

    def test_menu_de_administrador(self):
        respuesta = self.inicio(self.personas["administrador"])
        self.assertContains(respuesta, reverse("admin:index"))
        self.assertNotContains(respuesta, reverse("nuevo_pedido"))
        self.assertNotContains(respuesta, reverse("importar_catalogo"))

    def test_administrador_sin_permiso_de_admin_no_ve_el_enlace(self):
        persona = self.crear("persona.admin.sin.staff", ADMINISTRADOR)
        respuesta = self.inicio(persona)
        self.assertNotContains(respuesta, reverse("admin:index"))

    def test_persona_sin_rol_recibe_una_indicacion(self):
        persona = self.crear("persona.sin.rol", SERVICIO)
        persona.groups.clear()
        respuesta = self.inicio(persona)
        self.assertContains(respuesta, "no tiene un rol asignado")

    def test_las_pantallas_usan_la_base_y_el_css_compilado(self):
        respuesta = self.inicio(self.personas["servicio"])
        self.assertContains(respuesta, "/static/css/app.css")
        self.assertContains(respuesta, "Saltar al contenido")
        self.assertContains(respuesta, 'id="contenido"')
        self.assertNotContains(respuesta, "cdn.tailwindcss.com")

    def test_el_pie_muestra_manual_de_uso_en_lugar_de_pedidos_de_insumos(self):
        ruta = "/static/manual/manual-usuario-pedidos.pdf"
        for persona in self.personas.values():
            respuesta = self.inicio(persona)
            self.assertContains(respuesta, f'<a href="{ruta}"')
            self.assertContains(respuesta, ">Manual de uso</a>")
            self.assertNotContains(respuesta, "<span>Pedidos de insumos</span>")
            self.assertGreaterEqual(respuesta.content.count(b">Manual de uso</a>"), 2)


class LoginInterfazTests(TestCase):
    def test_el_login_es_publico_y_usa_el_css_compilado(self):
        respuesta = self.client.get(reverse("login"))
        self.assertEqual(respuesta.status_code, 200)
        self.assertContains(respuesta, "/static/css/app.css")
        self.assertContains(respuesta, "/static/images/logo.png")
        self.assertContains(respuesta, "Hospital Regional Diego Paroissien")
        self.assertNotContains(respuesta, "cdn.tailwindcss.com")

    def test_el_login_tiene_los_campos_accesibles(self):
        respuesta = self.client.get(reverse("login"))
        self.assertContains(respuesta, 'autocomplete="username"')
        self.assertContains(respuesta, 'autocomplete="current-password"')
        self.assertContains(respuesta, 'name="csrfmiddlewaretoken"')

    def test_el_login_no_muestra_el_menu(self):
        respuesta = self.client.get(reverse("login"))
        self.assertNotContains(respuesta, reverse("nuevo_pedido"))
        self.assertNotContains(respuesta, reverse("consulta_pedidos"))
        self.assertNotContains(respuesta, reverse("logout"))

    def test_el_login_es_adaptable(self):
        respuesta = self.client.get(reverse("login"))
        self.assertContains(
            respuesta, 'name="viewport" content="width=device-width, initial-scale=1"'
        )


class CssCompiladoTests(TestCase):
    def test_el_css_compilado_esta_versionado(self):
        ruta = Path(settings.BASE_DIR) / "static" / "css" / "app.css"
        self.assertTrue(ruta.exists(), "Falta static/css/app.css compilado")
        self.assertGreater(ruta.stat().st_size, 5000)

    def test_el_css_incluye_la_paleta_y_los_tamanos(self):
        ruta = Path(settings.BASE_DIR) / "static" / "css" / "app.css"
        css = ruta.read_text(encoding="utf-8")
        self.assertIn(".bg-marca-800", css)
        self.assertIn(".lg\\:flex", css)
        self.assertIn("min-width:1024px", css)
        self.assertNotIn("cdn.tailwindcss.com", css)

    def test_la_url_de_estaticos_es_absoluta(self):
        self.assertEqual(settings.STATIC_URL, "/static/")


class ManualDeUsoArchivosTests(TestCase):
    def test_el_pdf_del_enlace_esta_versionado_y_es_valido(self):
        ruta = finders.find("manual/manual-usuario-pedidos.pdf")
        self.assertIsNotNone(ruta)
        datos = Path(ruta).read_bytes()
        self.assertEqual(datos[:5], b"%PDF-")
        self.assertIn(b"%%EOF", datos)
        self.assertGreater(len(datos), 10000)
        self.assertGreaterEqual(len(re.findall(rb"/Type\s*/Page\b", datos)), 5)
