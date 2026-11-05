"""Pantalla de inicio."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class InicioView(LoginRequiredMixin, TemplateView):
    """Punto de entrada después del login, con accesos según el rol."""

    template_name = "comun/inicio.html"
