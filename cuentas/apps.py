"""Configuración de la aplicación de cuentas."""

from django.apps import AppConfig
from django.db.models.signals import post_migrate


class CuentasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "cuentas"

    def ready(self):
        from cuentas.signals import asignar_permisos_administrador

        post_migrate.connect(asignar_permisos_administrador)
