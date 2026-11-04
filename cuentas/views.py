"""Vistas de ingreso y salida del sistema."""

from django.contrib.auth.views import LoginView


class IngresarView(LoginView):
    """Ingreso con usuario y clave."""

    template_name = "cuentas/login.html"
    redirect_authenticated_user = True
