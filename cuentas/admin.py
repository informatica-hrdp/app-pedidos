"""Registro de servicios, usuarios y grupos en la administración."""

from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.models import Group

from config.admin_site import admin_site
from cuentas.models import Servicio, Usuario


@admin.register(Servicio, site=admin_site)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre",)


@admin.register(Usuario, site=admin_site)
class UsuarioAdmin(UserAdmin):
    list_display = ("username", "first_name", "last_name", "servicio", "is_active", "is_staff")
    list_filter = ("is_active", "is_staff", "servicio", "groups")
    search_fields = ("username", "first_name", "last_name", "email")
    fieldsets = UserAdmin.fieldsets + (("Servicio", {"fields": ("servicio",)}),)
    add_fieldsets = UserAdmin.add_fieldsets + (("Servicio", {"fields": ("servicio",)}),)


admin_site.register(Group, GroupAdmin)
