"""Exportación a PDF con el formato institucional FG-68."""

import json
import re
import uuid
from datetime import date, time
from unittest.mock import MagicMock, call

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from reportlab.lib.pagesizes import A4, landscape

from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido, PedidoDetalle
from reportes.pdf import SISTEMA, _pagina, datos_pdf

TIPO_PDF = "application/pdf"


class PdfBase(TestCase):
    def setUp(self):
        self.servicio_a = Servicio.objects.create(nombre="Servicio Alfa")
        self.servicio_b = Servicio.objects.create(nombre="Servicio Beta")
        self.persona_a = self.crear("persona.alfa", SERVICIO, self.servicio_a)
        self.persona_b = self.crear("persona.beta", SERVICIO, self.servicio_b)
        self.compras = self.crear("persona.compras", COMPRAS)
        self.pedido = self.crear_pedido(
            self.servicio_a,
            solicita="Persona Prueba",
            observacion="Observación general",
        )
        PedidoDetalle.objects.create(
            pedido=self.pedido,
            codigo="0202",
            subins=3,
            descripcion="Gasas estériles - usar las de 10 x 10",
            unidad="paquete",
            presentacion="Paquete x 50",
            cantidad="4",
        )

    def crear(self, username, rol, servicio=None):
        persona = Usuario.objects.create_user(
            username=username,
            password="clave-ficticia-01",
            servicio=servicio,
        )
        persona.groups.add(Group.objects.get(name=rol))
        return persona

    def crear_pedido(self, servicio, **cambios):
        datos = {
            "servicio": servicio,
            "necesidad": Necesidad.URGENTE,
            "fecha": date(2026, 11, 1),
            "hora": time(9, 30),
            "solicita": "Persona Prueba",
            "observacion": "",
            "firma": "0" * 64,
        }
        datos.update(cambios)
        pedido = Pedido.objects.create(**datos)
        PedidoDetalle.objects.create(
            pedido=pedido,
            codigo="0101",
            subins=0,
            descripcion="Guante de examen",
            unidad="caja",
            presentacion="Caja x 100",
            cantidad="2",
        )
        return pedido

    def exportar(self, pedido=None):
        return self.client.get(
            reverse("exportar_pedido_pdf", args=[(pedido or self.pedido).pk])
        )

    def contenido(self, respuesta):
        texto = respuesta.content.decode("latin-1")
        return re.sub(r"\\([0-7]{3})", lambda m: chr(int(m.group(1), 8)), texto)


class PdfPedidoTests(PdfBase):
    def test_genera_un_pdf_valido(self):
        self.client.force_login(self.persona_a)
        respuesta = self.exportar()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], TIPO_PDF)
        self.assertIn("pedido_", respuesta["Content-Disposition"])
        self.assertIn(".pdf", respuesta["Content-Disposition"])
        self.assertTrue(respuesta.content.startswith(b"%PDF"))
        self.assertIn(b"%%EOF", respuesta.content[-20:])

    def test_se_sirve_para_verlo_o_imprimirlo_en_el_navegador(self):
        self.client.force_login(self.persona_a)
        respuesta = self.exportar()
        self.assertTrue(
            respuesta["Content-Disposition"].startswith("inline;"),
            respuesta["Content-Disposition"],
        )

    def test_el_pdf_no_muestra_el_bloque_de_calidad(self):
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        for texto in (
            "Sistema de Gestión de Calidad",
            "FG-68",
            "Rev. 0",
            "Fecha de revisión",
            "31/12/2006",
        ):
            self.assertNotIn(texto, contenido)
        self.assertNotIn("HOSPITAL REGIONAL DIEGO PAROISSIEN", contenido)

    def test_la_leyenda_de_compras_va_en_la_esquina_superior_derecha_con_12_pt(self):
        lienzo = MagicMock()
        _pagina(lienzo, None)
        ancho, alto = landscape(A4)
        llamadas = lienzo.mock_calls
        fuente = call("setFont", "Helvetica", 12)
        leyenda = call("drawRightString", ancho - 30, alto - 30, SISTEMA)
        self.assertIn(fuente, llamadas)
        self.assertIn(leyenda, llamadas)
        self.assertLess(llamadas.index(fuente), llamadas.index(leyenda))

    def test_la_leyenda_de_compras_no_va_debajo_del_logo(self):
        lienzo = MagicMock()
        _pagina(lienzo, None)
        textos = [llamada.args[2] for llamada in lienzo.drawString.call_args_list]
        self.assertNotIn(SISTEMA, textos)
        self.assertNotIn("HOSPITAL REGIONAL DIEGO PAROISSIEN", textos)

    def test_el_pdf_del_guardado_tiene_el_mismo_encabezado(self):
        self.client.force_login(self.persona_a)
        datos = {
            "necesidad": Necesidad.URGENTE,
            "solicita": "Persona Prueba",
            "observacion": "",
            "items": json.dumps(
                [
                    {
                        "codigo": "0101",
                        "subins": 0,
                        "descripcion": "Guante de examen",
                        "unidad": "caja",
                        "presentacion": "Caja x 100",
                        "cantidad": "2",
                    }
                ]
            ),
            "token": str(uuid.uuid4()),
        }
        respuesta = self.client.post(reverse("nuevo_pedido"), datos)
        contenido = self.contenido(self.client.get(respuesta["Location"]))
        self.assertIn(SISTEMA, contenido)
        for texto in ("Sistema de Gestión de Calidad", "FG-68", "31/12/2006"):
            self.assertNotIn(texto, contenido)

    def test_los_datos_del_pedido_van_en_el_encabezado(self):
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        self.assertIn(f"PEDIDO DE INSUMOS PARA COMPRAS N° {self.pedido.pk}", contenido)
        self.assertIn("01/11/2026", contenido)
        self.assertIn("09:30", contenido)
        self.assertIn("3. Urgente", contenido)
        self.assertIn("Servicio Alfa", contenido)
        self.assertIn("Persona Prueba", contenido)

    def test_la_tabla_tiene_las_columnas_del_formato(self):
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        for columna in (
            "Renglón",
            "Código",
            "Descripción",
            "Unidad",
            "Cantidad",
            "Presentación",
            "Marca",
        ):
            self.assertIn(columna, contenido)

    def test_el_detalle_replica_codigo_unidad_y_cantidad(self):
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        self.assertIn("0101 / 0", contenido)
        self.assertIn("Guante de examen", contenido)
        self.assertIn("Caja x 100", contenido)
        self.assertIn("2,000", contenido)
        self.assertIn("0202 / 3", contenido)
        self.assertIn("usar las de 10 x 10", contenido)
        self.assertIn("4,000", contenido)

    def test_observacion_y_firmas(self):
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        self.assertIn("Observación:", contenido)
        self.assertIn("Observación general", contenido)
        self.assertIn("Firma del Responsable", contenido)
        self.assertIn("Aclaración", contenido)

    def test_solicitante_vacio_queda_en_blanco(self):
        pedido = self.crear_pedido(self.servicio_a, solicita="")
        self.assertEqual(datos_pdf(pedido)["solicitante"], "")
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar(pedido))
        self.assertNotIn("(None)", contenido)

    def test_la_observacion_vacia_no_inventa_texto(self):
        pedido = self.crear_pedido(self.servicio_a, observacion="")
        self.assertEqual(datos_pdf(pedido)["observacion"], "")
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar(pedido))
        self.assertIn("Observación:", contenido)
        self.assertNotIn("(None)", contenido)

    def test_numeracion_de_paginas(self):
        for numero in range(80):
            PedidoDetalle.objects.create(
                pedido=self.pedido,
                codigo="0303",
                subins=numero,
                descripcion=f"Insumo de prueba {numero}",
                unidad="unidad",
                presentacion="Presentación de prueba",
                cantidad="1",
            )
        self.client.force_login(self.persona_a)
        contenido = self.contenido(self.exportar())
        paginas = re.findall(r"Pág\. (\d+) de (\d+)", contenido)
        self.assertGreaterEqual(len(paginas), 2)
        self.assertEqual(len({total for _, total in paginas}), 1)
        self.assertEqual(paginas[0][0], "1")
        self.assertEqual(paginas[-1][0], paginas[-1][1])
        self.assertEqual(int(paginas[-1][0]), len(paginas))


class PdfPermisosTests(PdfBase):
    def test_servicio_no_exporta_el_pedido_de_otro_servicio(self):
        self.client.force_login(self.persona_b)
        self.assertEqual(self.exportar().status_code, 404)

    def test_compras_exporta_cualquier_pedido(self):
        self.client.force_login(self.compras)
        self.assertEqual(self.exportar().status_code, 200)

    def test_anonimo_va_al_login(self):
        respuesta = self.exportar()
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_pedido_inexistente_da_404(self):
        self.client.force_login(self.compras)
        respuesta = self.client.get(reverse("exportar_pedido_pdf", args=[9999]))
        self.assertEqual(respuesta.status_code, 404)
