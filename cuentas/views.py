"""Vistas de ingreso y salida del sistema."""

from django.contrib.auth.views import LoginView
from django.utils import timezone

from cuentas.forms import IngresarForm
from cuentas.seguridad import bloqueo_para_ip, ip_cliente


class IngresarView(LoginView):
    """Ingreso con usuario y clave."""

    template_name = "cuentas/login.html"
    authentication_form = IngresarForm
    redirect_authenticated_user = True

    def post(self, request, *args, **kwargs):
        if bloqueo_para_ip(ip_cliente(request)):
            form = self.get_form_class()(request=request)
            return self.render_to_response(
                self.get_context_data(form=form, bloqueo=True), status=429
            )
        return super().post(request, *args, **kwargs)

    def form_valid(self, form):
        respuesta = super().form_valid(form)
        self.request.session["inicio_sesion"] = timezone.now().isoformat()
        return respuesta
