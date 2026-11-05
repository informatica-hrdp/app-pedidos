"""Rutas del catálogo."""

from django.urls import path

from catalogo.views import ImportarCatalogoView

urlpatterns = [
    path("catalogo/importar", ImportarCatalogoView.as_view(), name="importar_catalogo"),
]
