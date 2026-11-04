"""Rutas de cuentas."""

from django.contrib.auth.views import LogoutView
from django.urls import path

from cuentas.views import IngresarView

urlpatterns = [
    path("login", IngresarView.as_view(), name="login"),
    path("logout", LogoutView.as_view(), name="logout"),
]
