"""Middleware de duración absoluta de la sesión."""

from datetime import timedelta

from django.conf import settings
from django.contrib.auth import logout
from django.shortcuts import redirect
from django.utils import timezone
from django.utils.dateparse import parse_datetime


class SesionAbsolutaMiddleware:
    """Cierra la sesión a las 8 horas de su inicio.

    ``SESSION_COOKIE_AGE`` limita la cookie, pero puede renovarse al guardar la
    sesión. El instante de inicio permite cortar aunque la cookie siga vigente.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        if request.user.is_authenticated:
            inicio = parse_datetime(request.session.get("inicio_sesion", ""))
            if inicio is None:
                request.session["inicio_sesion"] = timezone.now().isoformat()
            elif timezone.now() - inicio >= timedelta(hours=8):
                logout(request)
                return redirect(settings.LOGIN_URL)
        return self.get_response(request)
