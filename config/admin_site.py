"""Sitio de administración restringido al rol Administrador."""

from django.contrib.admin import AdminSite

from cuentas.roles import ADMINISTRADOR


class AdminSitePedidos(AdminSite):
    site_header = "Pedidos de insumos"
    site_title = "Pedidos de insumos"
    index_title = "Administración"

    def has_permission(self, request):
        persona = request.user
        return (
            persona.is_active
            and persona.is_staff
            and persona.groups.filter(name=ADMINISTRADOR).exists()
        )


admin_site = AdminSitePedidos(name="admin")
