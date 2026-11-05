"""Rutas del proyecto."""

from django.urls import include, path

from config.admin_site import admin_site

urlpatterns = [
    path("admin/", admin_site.urls),
    path("", include("comun.urls")),
    path("", include("cuentas.urls")),
    path("", include("catalogo.urls")),
    path("", include("pedidos.urls")),
    path("", include("reportes.urls")),
]
