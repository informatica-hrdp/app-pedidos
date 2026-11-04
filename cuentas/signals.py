"""Señales de la aplicación de cuentas."""

from django.contrib.auth.models import Group, Permission

from cuentas.roles import ADMINISTRADOR


def asignar_permisos_administrador(sender, **kwargs):
    """Da al grupo Administrador todos los permisos del sistema.

    Los permisos los crea Django al migrar, no en las migraciones, por eso se
    asignan acá. Es idempotente y se repite en cada `migrate`.
    """
    grupo, _ = Group.objects.get_or_create(name=ADMINISTRADOR)
    grupo.permissions.set(Permission.objects.all())
