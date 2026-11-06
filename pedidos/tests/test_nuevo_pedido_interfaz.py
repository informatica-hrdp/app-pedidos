"""Interfaz del alta de pedidos: buscador, modal, detalle y validaciones."""

import json
import uuid
from datetime import timedelta
from pathlib import Path

from django.conf import settings
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido
from pedidos.services import firma_pedido


class NuevoPedidoInterfazBase(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.servicio_inactivo = Servicio.objects.create(
            nombre="Servicio Inactivo", activo=False
        )
        self.persona = self.crear("persona.servicio", SERVICIO, self.servicio_a)
        self.compras = self.crear("persona.compras", COMPRAS)
        self.sin_servicio = self.crear("persona.sin.servicio", SERVICIO)

    def crear(self, username, rol, servicio=None):
        persona = Usuario.objects.create_user(
            username=username,
            password="clave-ficticia-01",
            servicio=servicio,
        )
        persona.groups.add(Group.objects.get(name=rol))
        return persona

    def pantalla(self, persona):
        self.client.force_login(persona)
        return self.client.get(reverse("nuevo_pedido"))

    def item(self, **cambios):
        datos = {
            "codigo": "0101",
            "subins": 0,
            "descripcion": "Guante de examen",
            "unidad": "",
            "presentacion": "Caja x 100",
            "cantidad": "2",
        }
        datos.update(cambios)
        return datos

    def datos(self, items=None, **cambios):
        datos = {
            "necesidad": Necesidad.URGENTE,
            "solicita": "Persona Prueba",
            "observacion": "",
            "items": json.dumps(items if items is not None else [self.item()]),
            "token": str(uuid.uuid4()),
        }
        datos.update(cambios)
        return datos

    def pedido_anterior(self, horas=47):
        pedido = Pedido.objects.create(
            servicio=self.servicio_a,
            necesidad=Necesidad.URGENTE,
            firma=firma_pedido(self.servicio_a.pk, [self.item()]),
        )
        Pedido.objects.filter(pk=pedido.pk).update(
            creado_en=timezone.now() - timedelta(hours=horas)
        )
        return pedido


class BuscadorYDetalleTests(NuevoPedidoInterfazBase):
    def test_la_pantalla_incluye_el_buscador_el_modal_y_la_tabla(self):
        respuesta = self.pantalla(self.persona)
        self.assertEqual(respuesta.status_code, 200)
        for fragmento in (
            'id="buscador"',
            'data-url-buscar="/api/insumos"',
            'id="buscar-insumos"',
            'id="panel-resultados"',
            'id="resultados-insumos"',
            'role="listbox"',
            'id="modal-insumo"',
            'role="dialog"',
            'aria-modal="true"',
            'id="detalle-cuerpo"',
            'id="detalle-movil-items"',
            'id="total-insumos"',
            'id="items"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)

    def test_la_tabla_tiene_las_columnas_del_plan(self):
        respuesta = self.pantalla(self.persona)
        for columna in (
            "Código",
            "Subinsumo",
            "Descripción",
            "Presentación",
            "Cantidad",
            "Quitar",
        ):
            with self.subTest(columna=columna):
                self.assertContains(respuesta, columna)

    def test_el_buscador_es_accesible(self):
        respuesta = self.pantalla(self.persona)
        for fragmento in (
            'role="combobox"',
            'aria-controls="resultados-insumos"',
            'aria-expanded="false"',
            'aria-autocomplete="list"',
            'for="buscar-insumos"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)

    def test_las_plantillas_de_resultados_y_detalle_existen(self):
        respuesta = self.pantalla(self.persona)
        for plantilla in (
            'id="plantilla-resultado"',
            'id="plantilla-fila"',
            'id="plantilla-tarjeta"',
        ):
            with self.subTest(plantilla=plantilla):
                self.assertContains(respuesta, plantilla)

    def test_los_textos_del_buscador_son_los_acordados(self):
        respuesta = self.pantalla(self.persona)
        self.assertContains(respuesta, "Agregar insumo")
        self.assertContains(respuesta, "Buscar insumo")
        self.assertNotContains(respuesta, "Descripción del insumo")

    def test_el_javascript_esta_versionado_y_se_carga_diferido(self):
        respuesta = self.pantalla(self.persona)
        self.assertContains(respuesta, "js/nuevo_pedido.js")
        self.assertContains(respuesta, "defer")
        ruta = Path(settings.BASE_DIR) / "static" / "js" / "nuevo_pedido.js"
        self.assertTrue(ruta.exists(), "Falta static/js/nuevo_pedido.js")
        javascript = ruta.read_text(encoding="utf-8")
        for fragmento in ("setTimeout", "AbortController", "JSON.stringify", "300"):
            with self.subTest(fragmento=fragmento):
                self.assertIn(fragmento, javascript)


class ValidacionesVisiblesTests(NuevoPedidoInterfazBase):
    def test_los_errores_estan_junto_a_los_campos(self):
        respuesta = self.pantalla(self.persona)
        for fragmento in (
            'id="resumen-errores"',
            'id="error-necesidad"',
            'id="error-items"',
            'id="error-cantidad"',
            'novalidate',
            'aria-describedby="error-necesidad"',
            'aria-describedby="error-items"',
            'aria-describedby="error-cantidad"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(respuesta, fragmento)

    def test_compras_ve_el_selector_y_el_error_del_servicio(self):
        respuesta = self.pantalla(self.compras)
        self.assertContains(respuesta, 'name="servicio"')
        self.assertContains(respuesta, 'id="error-servicio"')
        self.assertContains(respuesta, 'aria-describedby="error-servicio"')
        self.assertContains(respuesta, "Servicio Alfa")
        self.assertContains(respuesta, "Servicio Beta")
        self.assertNotContains(respuesta, "Servicio Inactivo")
        self.assertContains(respuesta, 'data-es-compras="1"')

    def test_servicio_muestra_su_servicio_y_no_el_selector(self):
        respuesta = self.pantalla(self.persona)
        self.assertContains(respuesta, "Servicio Alfa")
        self.assertNotContains(respuesta, 'name="servicio"')
        self.assertContains(respuesta, 'data-es-compras="0"')

    def test_sin_servicio_avisa_y_deshabilita_el_guardado(self):
        respuesta = self.pantalla(self.sin_servicio)
        self.assertContains(respuesta, "No tenés un servicio asignado")
        self.assertContains(respuesta, "administra los usuarios")
        self.assertContains(respuesta, 'data-tiene-servicio="0"')
        self.assertContains(respuesta, 'id="guardar-pedido"')
        self.assertRegex(
            respuesta.content.decode(),
            r'id="guardar-pedido"[^>]*disabled',
        )


class DuplicadoEnLaPantallaTests(NuevoPedidoInterfazBase):
    def test_la_advertencia_conserva_los_insumos_para_la_tabla(self):
        self.pedido_anterior()
        self.client.force_login(self.persona)
        respuesta = self.client.post(reverse("nuevo_pedido"), self.datos())
        self.assertEqual(respuesta.status_code, 409)
        self.assertContains(respuesta, 'id="modal-insumo"', status_code=409)
        self.assertContains(respuesta, "js/nuevo_pedido.js", status_code=409)
        self.assertContains(respuesta, 'name="items"', status_code=409)
        self.assertContains(respuesta, "0101", status_code=409)
        self.assertContains(respuesta, "Confirmar y guardar", status_code=409)
        self.assertContains(respuesta, 'name="confirmado"', status_code=409)


class CssDelBuscadorTests(TestCase):
    def test_el_css_incluye_las_clases_dinamicas_del_buscador(self):
        ruta = Path(settings.BASE_DIR) / "static" / "css" / "app.css"
        css = ruta.read_text(encoding="utf-8")
        for clase in (".animate-spin", ".max-h-80", ".ring-marca-300", ".lg\\:block"):
            with self.subTest(clase=clase):
                self.assertIn(clase, css)
