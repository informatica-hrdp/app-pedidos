"""Rutas del catálogo."""

from django.urls import path

from catalogo.views import BuscarInsumosView, ImportarCatalogoView

urlpatterns = [
    path("catalogo/importar", ImportarCatalogoView.as_view(), name="importar_catalogo"),
    path("api/insumos", BuscarInsumosView.as_view(), name="buscar_insumos"),
]
