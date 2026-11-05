"""Rutas comunes."""

from django.urls import path

from comun.views import InicioView

urlpatterns = [
    path("", InicioView.as_view(), name="inicio"),
]
