"""Exportación a Excel: cotización de un pedido y listado de la consulta."""

from datetime import date, time
from io import BytesIO

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse
from openpyxl import load_workbook

from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido, PedidoDetalle

TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


class ExcelBase(TestCase):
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
        self.detalle_con_observacion = PedidoDetalle.objects.create(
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

    def abrir(self, respuesta):
        return load_workbook(BytesIO(respuesta.content)).active

    def exportar_pedido(self, pedido=None):
        return self.client.get(
            reverse("exportar_pedido_excel", args=[(pedido or self.pedido).pk])
        )

    def exportar_consulta(self, **parametros):
        return self.client.get(reverse("exportar_consulta_excel"), parametros)

    def fila(self, hoja, numero):
        return [hoja.cell(row=numero, column=columna).value for columna in range(2, 10)]

    def etiquetas(self, hoja):
        return {
            celda.value
            for fila in hoja.iter_rows()
            for celda in fila
            if isinstance(celda.value, str)
        }


class ExcelPedidoTests(ExcelBase):
    def test_servicio_exporta_su_pedido(self):
        self.client.force_login(self.persona_a)
        respuesta = self.exportar_pedido()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], TIPO_XLSX)
        self.assertIn("pedido_", respuesta["Content-Disposition"])
        self.assertIn(".xlsx", respuesta["Content-Disposition"])

    def test_servicio_no_exporta_el_pedido_de_otro_servicio(self):
        self.client.force_login(self.persona_b)
        self.assertEqual(self.exportar_pedido().status_code, 404)

    def test_compras_exporta_cualquier_pedido(self):
        self.client.force_login(self.compras)
        self.assertEqual(self.exportar_pedido().status_code, 200)

    def test_anonimo_va_al_login(self):
        respuesta = self.exportar_pedido()
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])

    def test_pedido_inexistente_da_404(self):
        self.client.force_login(self.compras)
        respuesta = self.client.get(reverse("exportar_pedido_excel", args=[9999]))
        self.assertEqual(respuesta.status_code, 404)

    def test_el_archivo_tiene_el_encabezado_del_modelo(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        self.assertIn("HOSPITAL REGIONAL DIEGO PAROISSIEN", hoja["B1"].value)
        self.assertEqual(hoja["D1"].value, "PEDIDO DE COTIZACIÓN")
        self.assertIn("Fecha:", hoja["H1"].value)
        etiquetas = self.etiquetas(hoja)
        for etiqueta in ("PROVEEDOR", "CUIT", "DOMICILIO", "TELÉFONO", "EMAIL"):
            self.assertIn(etiqueta, etiquetas)

    def test_los_datos_del_pedido_van_en_el_encabezado(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        self.assertEqual(hoja["D7"].value, self.pedido.pk)
        self.assertEqual(hoja["G7"].value, "01/11/2026")
        self.assertEqual(hoja["I7"].value, "3. Urgente")
        self.assertEqual(hoja["D8"].value, "Observación general")
        self.assertEqual(hoja["I8"].value, "Servicio Alfa")
        self.assertEqual(hoja["D9"].value, "Persona Prueba")

    def test_solicita_vacio_queda_en_blanco(self):
        pedido = self.crear_pedido(self.servicio_a, solicita="")
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido(pedido))
        self.assertIn(hoja["D9"].value, (None, ""))

    def test_los_campos_del_proveedor_quedan_vacios(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        for celda in ("C4", "C5", "C6", "I4", "I5"):
            self.assertIn(hoja[celda].value, (None, ""))

    def test_la_tabla_tiene_las_columnas_del_modelo(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        self.assertEqual(
            self.fila(hoja, 10),
            [
                "RENGLÓN",
                "CÓDIGO-SUB",
                "INSUMOS",
                "PRESENTACIÓN / UNIDAD DE MEDIDA",
                "MARCA",
                "CANTIDAD",
                "PRECIO UNITARIO",
                "PRECIO TOTAL",
            ],
        )

    def test_el_detalle_replica_renglon_codigo_y_presentacion(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        self.assertEqual(hoja["B11"].value, 1)
        self.assertEqual(hoja["C11"].value, "0101/0")
        self.assertEqual(hoja["D11"].value, "Guante de examen")
        self.assertEqual(hoja["E11"].value, "Caja x 100 - caja")
        self.assertEqual(hoja["G11"].value, 2)
        self.assertEqual(hoja["B12"].value, 2)
        self.assertEqual(hoja["C12"].value, "0202/3")
        self.assertIn("usar las de 10 x 10", hoja["D12"].value)
        self.assertEqual(hoja["G12"].value, 4)

    def test_marca_y_precios_quedan_vacios(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        for celda in ("F11", "H11", "I11", "F12", "H12", "I12"):
            self.assertIn(hoja[celda].value, (None, ""))

    def test_el_total_queda_vacio(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        etiquetas = self.etiquetas(hoja)
        self.assertIn("TOTAL", etiquetas)
        for fila in hoja.iter_rows():
            for celda in fila:
                if celda.value == "TOTAL":
                    self.assertIn(
                        hoja.cell(row=celda.row, column=celda.column + 1).value,
                        (None, ""),
                    )

    def test_el_pie_del_modelo_esta_presente(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_pedido())
        etiquetas = self.etiquetas(hoja)
        self.assertTrue(any("ENTREGA:" in texto for texto in etiquetas))
        self.assertTrue(any("OFICINA DE COMPRAS" in texto for texto in etiquetas))


class ExcelConsultaTests(ExcelBase):
    def setUp(self):
        super().setUp()
        self.pedido_b = self.crear_pedido(
            self.servicio_b,
            necesidad=Necesidad.POR_RECETA,
            fecha=date(2026, 11, 3),
            hora=time(14, 5),
        )

    def test_servicio_exporta_solo_sus_pedidos(self):
        self.client.force_login(self.persona_a)
        respuesta = self.exportar_consulta()
        self.assertEqual(respuesta.status_code, 200)
        self.assertEqual(respuesta["Content-Type"], TIPO_XLSX)
        hoja = self.abrir(respuesta)
        numeros = [hoja.cell(row=fila, column=1).value for fila in range(2, 4)]
        self.assertIn(self.pedido.pk, numeros)
        self.assertNotIn(self.pedido_b.pk, numeros)

    def test_compras_exporta_todos_los_pedidos(self):
        self.client.force_login(self.compras)
        hoja = self.abrir(self.exportar_consulta())
        numeros = [hoja.cell(row=fila, column=1).value for fila in range(2, 4)]
        self.assertIn(self.pedido.pk, numeros)
        self.assertIn(self.pedido_b.pk, numeros)

    def test_la_consulta_exportada_tiene_los_datos_del_listado(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_consulta())
        self.assertEqual(
            [hoja.cell(row=1, column=columna).value for columna in range(1, 7)],
            ["Número", "Fecha", "Hora", "Servicio", "Necesidad", "Insumos"],
        )
        self.assertEqual(hoja["A2"].value, self.pedido.pk)
        self.assertEqual(hoja["B2"].value, "01/11/2026")
        self.assertEqual(hoja["C2"].value, "09:30")
        self.assertEqual(hoja["D2"].value, "Servicio Alfa")
        self.assertEqual(hoja["E2"].value, "3. Urgente")
        self.assertEqual(hoja["F2"].value, 2)

    def test_la_exportacion_respeta_los_filtros_de_la_consulta(self):
        self.client.force_login(self.compras)
        hoja = self.abrir(self.exportar_consulta(servicio=self.servicio_b.pk))
        self.assertEqual(hoja["A2"].value, self.pedido_b.pk)
        self.assertIsNone(hoja["A3"].value)

    def test_servicio_no_puede_filtrar_por_otro_servicio_al_exportar(self):
        self.client.force_login(self.persona_a)
        hoja = self.abrir(self.exportar_consulta(servicio=self.servicio_b.pk))
        self.assertEqual(hoja["A2"].value, self.pedido.pk)
        self.assertIsNone(hoja["A3"].value)

    def test_la_exportacion_respeta_el_filtro_de_necesidad(self):
        self.client.force_login(self.compras)
        hoja = self.abrir(self.exportar_consulta(necesidad=Necesidad.POR_RECETA))
        self.assertEqual(hoja["A2"].value, self.pedido_b.pk)
        self.assertIsNone(hoja["A3"].value)

    def test_anonimo_va_al_login(self):
        respuesta = self.exportar_consulta()
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])
