"""Importación del catálogo SIDICO."""

from io import BytesIO
from unittest import mock

from django.contrib.auth.models import Group
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from openpyxl import Workbook

from catalogo.models import ImportacionCatalogo, Insumo
from catalogo.services import COLUMNAS_SIDICO
from cuentas.models import Servicio, Usuario
from cuentas.roles import COMPRAS, SERVICIO


def crear_xlsx(filas, encabezados=COLUMNAS_SIDICO):
    libro = Workbook()
    hoja = libro.active
    hoja.append(list(encabezados))
    for fila in filas:
        hoja.append([fila.get(columna) for columna in encabezados])
    buffer = BytesIO()
    libro.save(buffer)
    return buffer.getvalue()


def fila(insumo="0101", descripcion="Guante de examen", **cambios):
    datos = {
        "Insumo": insumo,
        "SubIns.": 0,
        "Descripción Insumo": descripcion,
        "Presentación": "Caja x 100",
        "Solicitado": "Guante",
        "Precio Ref.": 1500.5,
        "Estado": "Activo",
    }
    datos.update(cambios)
    return datos


class ImportarPermisosTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.compras = Usuario.objects.create_user(
            username="persona.compras", password="clave-ficticia-01"
        )
        self.compras.groups.add(Group.objects.get(name=COMPRAS))
        self.persona_servicio = Usuario.objects.create_user(
            username="persona.servicio",
            password="clave-ficticia-01",
            servicio=self.servicio,
        )
        self.persona_servicio.groups.add(Group.objects.get(name=SERVICIO))

    def test_compras_entra_a_la_pantalla(self):
        self.client.force_login(self.compras)
        respuesta = self.client.get(reverse("importar_catalogo"))
        self.assertEqual(respuesta.status_code, 200)

    def test_servicio_no_puede_importar(self):
        self.client.force_login(self.persona_servicio)
        respuesta = self.client.get(reverse("importar_catalogo"))
        self.assertEqual(respuesta.status_code, 403)

    def test_anonimo_va_al_login(self):
        respuesta = self.client.get(reverse("importar_catalogo"))
        self.assertEqual(respuesta.status_code, 302)
        self.assertIn(reverse("login"), respuesta["Location"])


class ImportarCatalogoTests(TestCase):
    def setUp(self):
        self.compras = Usuario.objects.create_user(
            username="persona.compras", password="clave-ficticia-01"
        )
        self.compras.groups.add(Group.objects.get(name=COMPRAS))
        self.client.force_login(self.compras)
        self.anterior = Insumo.objects.create(
            insumo="9999", subins=0, descripcion="Insumo anterior"
        )

    def subir(self, contenido, nombre="sidico.xlsx"):
        archivo = SimpleUploadedFile(
            nombre,
            contenido,
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        return self.client.post(reverse("importar_catalogo"), {"archivo": archivo})

    def test_archivo_valido_reemplaza_el_catalogo(self):
        contenido = crear_xlsx(
            [
                fila(insumo="0101", descripcion="Guante de examen"),
                fila(insumo="0102", descripcion="Venda de gasa", **{"SubIns.": 1}),
            ]
        )
        respuesta = self.subir(contenido)
        self.assertEqual(respuesta.status_code, 302)
        self.assertFalse(Insumo.objects.filter(pk=self.anterior.pk).exists())
        self.assertEqual(Insumo.objects.count(), 2)
        self.assertEqual(
            Insumo.objects.get(insumo="0102").descripcion, "Venda de gasa"
        )
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.EXITOSO)
        self.assertEqual(registro.filas, 2)
        self.assertEqual(registro.usuario, self.compras)
        self.assertEqual(registro.archivo, "sidico.xlsx")

    def test_columnas_faltantes_conservan_el_catalogo(self):
        contenido = crear_xlsx([fila()], encabezados=["Insumo", "SubIns."])
        respuesta = self.subir(contenido, "incompleto.xlsx")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertIn("Presentación", registro.detalle)

    def test_fila_invalida_conserva_el_catalogo(self):
        contenido = crear_xlsx([fila(), fila(insumo="0102", descripcion="")])
        respuesta = self.subir(contenido)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertIn("fila 3", registro.detalle.lower())

    def test_precio_fuera_de_rango_conserva_el_catalogo_e_indica_fila_y_codigo(self):
        contenido = crear_xlsx(
            [
                fila(insumo="0101"),
                fila(
                    insumo="0103",
                    descripcion="Insumo Prueba Precio",
                    **{"Precio Ref.": 10000000000},
                ),
            ]
        )
        respuesta = self.subir(contenido, "sidico-precio.xlsx")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertIn("fila 3", registro.detalle.lower())
        self.assertIn("0103", registro.detalle)
        self.assertIn("rango", registro.detalle.lower())
        pantalla = self.client.get(respuesta["Location"])
        self.assertContains(pantalla, "fila 3")
        self.assertContains(pantalla, "0103")

    def test_la_importacion_rechazada_queda_con_usuario_y_fecha(self):
        contenido = crear_xlsx([fila()], encabezados=["Insumo", "SubIns."])
        self.subir(contenido, "incompleto.xlsx")

        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.usuario, self.compras)
        self.assertIsNotNone(registro.fecha_hora)

    def test_extension_invalida_se_rechaza(self):
        respuesta = self.subir(b"contenido", "sidico.txt")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)

    def test_archivo_sin_datos_conserva_el_catalogo(self):
        contenido = crear_xlsx([])
        respuesta = self.subir(contenido)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)

    def test_archivo_demasiado_grande_se_rechaza(self):
        contenido = b"0" * (20 * 1024 * 1024 + 1)
        respuesta = self.subir(contenido, "grande.xlsx")
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertIn("20 MB", registro.detalle)

    def test_archivo_de_20_mb_no_se_rechaza_por_tamano(self):
        contenido = b"0" * (20 * 1024 * 1024)
        respuesta = self.subir(contenido, "limite.xlsx")
        self.assertEqual(respuesta.status_code, 302)
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertNotIn("20 MB", registro.detalle)
        self.assertIn("no se pudo leer", registro.detalle.lower())

    def test_error_al_guardar_no_deja_el_catalogo_vacio(self):
        contenido = crear_xlsx([fila(insumo="0101"), fila(insumo="0102")])
        with mock.patch.object(
            Insumo.objects, "bulk_create", side_effect=RuntimeError("falla simulada")
        ):
            respuesta = self.subir(contenido)
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())
        registro = ImportacionCatalogo.objects.get()
        self.assertEqual(registro.resultado, ImportacionCatalogo.Resultado.RECHAZADO)
        self.assertNotIn("falla simulada", registro.detalle)

    def test_sin_archivo_avisa_y_no_registra(self):
        respuesta = self.client.post(reverse("importar_catalogo"), {})
        self.assertEqual(respuesta.status_code, 302)
        self.assertEqual(Insumo.objects.count(), 1)
        self.assertFalse(ImportacionCatalogo.objects.exists())

    def test_muestra_el_resumen_al_terminar(self):
        contenido = crear_xlsx([fila()])
        respuesta = self.subir(contenido)
        self.assertEqual(respuesta.status_code, 302)
        pantalla = self.client.get(reverse("importar_catalogo"))
        self.assertContains(pantalla, "Se importaron 1 insumos")

    def test_la_pantalla_incluye_el_formulario_y_el_estado_inicial(self):
        pantalla = self.client.get(reverse("importar_catalogo"))

        self.assertEqual(pantalla.status_code, 200)
        for fragmento in (
            'id="formulario-importacion"',
            'enctype="multipart/form-data"',
            'method="post"',
            'type="file"',
            'name="archivo"',
            'accept=".xlsx,.xls"',
            'id="boton-importar"',
            'id="catalogo-actual"',
            'id="sin-importaciones"',
            'id="columnas-esperadas"',
        ):
            with self.subTest(fragmento=fragmento):
                self.assertContains(pantalla, fragmento)
        self.assertContains(pantalla, "Importar")
        self.assertContains(pantalla, "20 MB")
        self.assertContains(pantalla, "reemplaza todo el catálogo")
        self.assertContains(pantalla, "Todavía no se importó")
        self.assertEqual(pantalla.context["cantidad"], 1)
        for columna in COLUMNAS_SIDICO:
            with self.subTest(columna=columna):
                self.assertContains(pantalla, columna)

    def test_la_pantalla_muestra_el_resumen_de_la_importacion_exitosa(self):
        contenido = crear_xlsx(
            [
                fila(insumo="0101", descripcion="Guante de examen"),
                fila(insumo="0102", descripcion="Venda de gasa", **{"SubIns.": 1}),
            ]
        )
        self.subir(contenido)
        pantalla = self.client.get(reverse("importar_catalogo"))

        self.assertContains(pantalla, "Se importaron 2 insumos")
        self.assertContains(pantalla, 'id="ultima-importacion"')
        self.assertContains(pantalla, "sidico.xlsx")
        self.assertContains(pantalla, 'id="resultado-importacion"')
        self.assertContains(pantalla, 'data-resultado="exitoso"')
        self.assertContains(pantalla, "Exitoso")
        self.assertContains(pantalla, 'id="filas-importadas"')
        self.assertContains(pantalla, "persona.compras")
        self.assertNotContains(pantalla, 'id="sin-importaciones"')
        self.assertEqual(pantalla.context["cantidad"], 2)
        self.assertEqual(Insumo.objects.count(), 2)

    def test_la_pantalla_muestra_el_error_de_la_importacion_rechazada(self):
        contenido = crear_xlsx([fila()], encabezados=["Insumo", "SubIns."])
        self.subir(contenido, "incompleto.xlsx")
        pantalla = self.client.get(reverse("importar_catalogo"))

        self.assertContains(pantalla, "Faltan las columnas")
        self.assertContains(pantalla, "Presentación")
        self.assertContains(pantalla, 'id="ultima-importacion"')
        self.assertContains(pantalla, "incompleto.xlsx")
        self.assertContains(pantalla, 'data-resultado="rechazado"')
        self.assertContains(pantalla, "Rechazado")
        self.assertContains(pantalla, 'id="detalle-importacion"')
        self.assertEqual(pantalla.context["cantidad"], 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())

    def test_la_pantalla_muestra_el_error_de_una_fila(self):
        contenido = crear_xlsx([fila(), fila(insumo="0102", descripcion="")])
        self.subir(contenido)
        pantalla = self.client.get(reverse("importar_catalogo"))

        self.assertContains(pantalla, "fila 3")
        self.assertContains(pantalla, 'data-resultado="rechazado"')
        self.assertContains(pantalla, 'id="detalle-importacion"')
        self.assertEqual(pantalla.context["cantidad"], 1)
        self.assertTrue(Insumo.objects.filter(pk=self.anterior.pk).exists())

    def test_la_pantalla_actualiza_el_conteo_del_catalogo(self):
        contenido = crear_xlsx([fila(insumo="0101"), fila(insumo="0102")])
        self.subir(contenido)
        pantalla = self.client.get(reverse("importar_catalogo"))

        self.assertEqual(pantalla.context["cantidad"], 2)
        self.assertContains(pantalla, "Catálogo actual")
