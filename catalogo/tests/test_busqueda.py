"""Búsqueda de insumos para el alta de pedidos."""

import time

from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

from catalogo.models import Insumo
from cuentas.models import Servicio, Usuario
from cuentas.roles import SERVICIO


class BusquedaInsumosTests(TestCase):
    def setUp(self):
        self.servicio = Servicio.objects.create(nombre="Servicio Prueba")
        self.persona = Usuario.objects.create_user(
            username="persona.servicio",
            password="clave-ficticia-01",
            servicio=self.servicio,
        )
        self.persona.groups.add(Group.objects.get(name=SERVICIO))
        self.client.force_login(self.persona)

    def buscar(self, texto):
        return self.client.get(reverse("buscar_insumos"), {"q": texto})

    def crear(self, insumo, descripcion, presentacion="Caja x 100", solicitado=""):
        return Insumo.objects.create(
            insumo=insumo,
            subins=0,
            descripcion=descripcion,
            presentacion=presentacion,
            solicitado=solicitado,
        )

    def test_anonimo_no_puede_buscar(self):
        self.client.logout()
        respuesta = self.buscar("guante")
        self.assertEqual(respuesta.status_code, 403)

    def test_persona_autenticada_recibe_resultados(self):
        self.crear("0101", "Guante de examen")
        self.crear("0102", "Venda de gasa")
        respuesta = self.buscar("guante")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(len(datos["resultados"]), 1)
        self.assertEqual(datos["resultados"][0]["descripcion"], "Guante de examen")
        self.assertEqual(datos["resultados"][0]["presentacion"], "Caja x 100")
        self.assertEqual(datos["resultados"][0]["insumo"], "0101")
        self.assertEqual(datos["resultados"][0]["subins"], 0)

    def test_busqueda_sin_distinguir_mayusculas(self):
        self.crear("0101", "Guante de examen")
        datos = self.buscar("GUANTE").json()
        self.assertEqual(len(datos["resultados"]), 1)

    def test_busca_tambien_por_el_nombre_solicitado(self):
        self.crear("0101", "Guante de látex", solicitado="Guante")
        datos = self.buscar("guante").json()
        self.assertEqual(len(datos["resultados"]), 1)

    def test_busca_por_codigo(self):
        self.crear("0101", "Guante de examen")
        self.crear("0102", "Venda de gasa")
        datos = self.buscar("0101").json()
        self.assertEqual(len(datos["resultados"]), 1)
        self.assertEqual(datos["resultados"][0]["insumo"], "0101")

    def test_busca_por_codigo_parcial(self):
        self.crear("0101", "Guante de examen")
        self.crear("0102", "Venda de gasa")
        datos = self.buscar("010").json()
        self.assertEqual(
            {resultado["insumo"] for resultado in datos["resultados"]},
            {"0101", "0102"},
        )

    def test_texto_vacio_no_busca(self):
        self.crear("0101", "Guante de examen")
        datos = self.buscar("").json()
        self.assertEqual(datos["resultados"], [])
        self.assertTrue(datos["mensaje"])

    def test_sin_resultados_avisa_sin_error(self):
        self.crear("0101", "Guante de examen")
        respuesta = self.buscar("jeringa")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.json()
        self.assertEqual(datos["resultados"], [])
        self.assertIn("No se encontraron", datos["mensaje"])

    def test_catalogo_vacio_avisa_que_no_hay_insumos(self):
        datos = self.buscar("guante").json()
        self.assertEqual(datos["resultados"], [])
        self.assertIn("No hay insumos disponibles", datos["mensaje"])

    def test_devuelve_como_maximo_40_resultados(self):
        Insumo.objects.bulk_create(
            [
                Insumo(insumo=f"{numero:04d}", subins=0, descripcion=f"Guante {numero}")
                for numero in range(45)
            ]
        )
        datos = self.buscar("guante").json()
        self.assertEqual(len(datos["resultados"]), 40)

    def test_responde_en_menos_de_un_segundo(self):
        Insumo.objects.bulk_create(
            [
                Insumo(insumo=f"{numero:04d}", subins=0, descripcion=f"Insumo de prueba {numero}")
                for numero in range(500)
            ]
        )
        inicio = time.perf_counter()
        respuesta = self.buscar("prueba")
        transcurrido = time.perf_counter() - inicio
        self.assertEqual(respuesta.status_code, 200)
        self.assertLess(transcurrido, 1.0)
