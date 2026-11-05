"""Vistas de ingreso y salida del sistema."""

from django.contrib.auth.views import LoginView

from cuentas.forms import IngresarForm


class IngresarView(LoginView):
    """Ingreso con usuario y clave."""

    template_name = "cuentas/login.html"
    authentication_form = IngresarForm
    redirect_authenticated_user = True
