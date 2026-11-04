"""Rutas del proyecto."""

from django.urls import path

from config.admin_site import admin_site

urlpatterns = [
    path("admin/", admin_site.urls),
]
