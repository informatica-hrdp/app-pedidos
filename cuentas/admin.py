"""Registro de servicios, usuarios y grupos en la administración."""

from django.contrib import admin
from django.contrib.auth.admin import GroupAdmin, UserAdmin
from django.contrib.auth.forms import UserChangeForm, UserCreationForm
from django.contrib.auth.models import Group

from config.admin_site import admin_site
from cuentas.models import Servicio, Usuario


@admin.register(Servicio, site=admin_site)
class ServicioAdmin(admin.ModelAdmin):
    list_display = ("nombre", "activo")
    list_filter = ("activo",)
    search_fields = ("nombre",)


class FormularioCrearUsuario(UserCreationForm):
    class Meta(UserCreationForm.Meta):
        model = Usuario
        fields = ("username", "email")

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True


class FormularioCambiarUsuario(UserChangeForm):
    class Meta(UserChangeForm.Meta):
        model = Usuario
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["email"].required = True


@admin.register(Usuario, site=admin_site)
class UsuarioAdmin(UserAdmin):
    add_form = FormularioCrearUsuario
    form = FormularioCambiarUsuario
    list_display = (
        "username",
        "first_name",
        "last_name",
        "email",
        "servicio",
        "is_active",
        "is_staff",
    )
    list_filter = ("is_active", "is_staff", "servicio", "groups")
    search_fields = ("username", "first_name", "last_name", "email")
    fieldsets = UserAdmin.fieldsets + (("Servicio", {"fields": ("servicio",)}),)
    add_fieldsets = (
        (None, {"classes": ("wide",), "fields": ("username", "email", "password1", "password2")}),
        ("Servicio", {"fields": ("servicio",)}),
    )


admin_site.register(Group, GroupAdmin)
