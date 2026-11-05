"""Variables de rol disponibles en todas las plantillas."""

from cuentas.permisos import es_administrador, es_compras, es_servicio


def roles(request):
    """Expone los roles de la persona para armar los menús."""
    usuario = request.user
    return {
        "es_administrador": es_administrador(usuario),
        "es_compras": es_compras(usuario),
        "es_servicio": es_servicio(usuario),
    }
