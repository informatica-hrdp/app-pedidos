"""Modelo de insumos del catálogo SIDICO."""

from decimal import Decimal

from django.db import IntegrityError, transaction
from django.test import TestCase

from catalogo.models import Insumo


class InsumoTests(TestCase):
    def crear(self, **cambios):
        datos = {
            "insumo": "0101",
            "subins": 0,
            "descripcion": "Guante de examen",
            "presentacion": "Caja x 100",
            "solicitado": "Guante",
            "precio_ref": Decimal("1500.50"),
            "estado": "Activo",
        }
        datos.update(cambios)
        return Insumo.objects.create(**datos)

    def test_insumo_y_subinsumo_son_unicos(self):
        self.crear()
        with self.assertRaises(IntegrityError):
            with transaction.atomic():
                self.crear(descripcion="Otro texto")

    def test_mismo_insumo_con_otro_subinsumo_se_permite(self):
        self.crear(subins=0)
        self.crear(subins=1, descripcion="Guante de examen (chico)")
        self.assertEqual(Insumo.objects.count(), 2)

    def test_otro_insumo_con_el_mismo_subinsumo_se_permite(self):
        self.crear(insumo="0101")
        self.crear(insumo="0102")
        self.assertEqual(Insumo.objects.count(), 2)

    def test_se_muestra_por_su_descripcion(self):
        self.assertEqual(str(self.crear()), "Guante de examen")

    def test_orden_por_descripcion(self):
        self.crear(insumo="0102", descripcion="Venda")
        self.crear(insumo="0101", descripcion="Alcohol")
        descripciones = list(Insumo.objects.values_list("descripcion", flat=True))
        self.assertEqual(descripciones, ["Alcohol", "Venda"])

    def test_busqueda_por_texto_sin_distinguir_mayusculas(self):
        self.crear(descripcion="Guante de examen")
        self.crear(insumo="0102", descripcion="Venda de gasa")
        encontrados = Insumo.objects.filter(descripcion__icontains="GUANTE")
        self.assertEqual(encontrados.count(), 1)
        self.assertEqual(encontrados.first().descripcion, "Guante de examen")

    def test_busqueda_sin_resultados(self):
        self.crear()
        self.assertFalse(Insumo.objects.filter(descripcion__icontains="jeringa").exists())

    def test_campos_opcionales_quedan_vacios(self):
        insumo = Insumo.objects.create(insumo="0202", subins=0, descripcion="Insumo sin datos")
        self.assertEqual(insumo.presentacion, "")
        self.assertEqual(insumo.solicitado, "")
        self.assertEqual(insumo.estado, "")
        self.assertEqual(insumo.precio_ref, Decimal("0"))
