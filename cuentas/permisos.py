"""Control de acceso por rol."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import PermissionDenied

from cuentas.roles import ADMINISTRADOR, COMPRAS, SERVICIO


def tiene_rol(usuario, *roles):
    """Indica si la persona tiene alguno de los roles indicados."""
    if not usuario.is_authenticated:
        return False
    return usuario.groups.filter(name__in=roles).exists()


def es_administrador(usuario):
    return tiene_rol(usuario, ADMINISTRADOR)


def es_compras(usuario):
    return tiene_rol(usuario, COMPRAS)


def es_servicio(usuario):
    return tiene_rol(usuario, SERVICIO)


class RolRequeridoMixin(LoginRequiredMixin):
    """Exige sesión iniciada y alguno de los roles de `roles_requeridos`.

    Sin sesión redirige al login; con sesión pero sin rol devuelve 403.
    """

    roles_requeridos = ()

    def dispatch(self, request, *args, **kwargs):
        if not request.user.is_authenticated:
            return self.handle_no_permission()
        if self.roles_requeridos and not tiene_rol(request.user, *self.roles_requeridos):
            raise PermissionDenied
        return super().dispatch(request, *args, **kwargs)
