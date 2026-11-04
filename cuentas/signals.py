"""Señales de la aplicación de cuentas."""

from django.contrib.auth.models import Group, Permission
from django.contrib.auth.signals import user_logged_in, user_login_failed

from cuentas.models import RegistroAcceso
from cuentas.roles import ADMINISTRADOR


def asignar_permisos_administrador(sender, **kwargs):
    """Da al grupo Administrador todos los permisos del sistema.

    Los permisos los crea Django al migrar, no en las migraciones, por eso se
    asignan acá. Es idempotente y se repite en cada `migrate`.
    """
    grupo, _ = Group.objects.get_or_create(name=ADMINISTRADOR)
    grupo.permissions.set(Permission.objects.all())


def _direccion_ip(request):
    if request is None:
        return None
    return request.META.get("REMOTE_ADDR") or None


def registrar_acceso_exitoso(sender, request, user, **kwargs):
    RegistroAcceso.objects.create(
        usuario=user,
        usuario_intentado=user.get_username()[:150],
        resultado=RegistroAcceso.Resultado.EXITOSO,
        ip=_direccion_ip(request),
    )


def registrar_acceso_fallido(sender, credentials, request=None, **kwargs):
    # Solo se guarda el nombre intentado; la clave nunca se registra.
    RegistroAcceso.objects.create(
        usuario=None,
        usuario_intentado=str(credentials.get("username", ""))[:150],
        resultado=RegistroAcceso.Resultado.FALLIDO,
        ip=_direccion_ip(request),
    )


user_logged_in.connect(registrar_acceso_exitoso)
user_login_failed.connect(registrar_acceso_fallido)
