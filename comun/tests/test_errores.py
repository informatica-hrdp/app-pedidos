"""Errores controlados y registros sin datos personales."""

import logging
import sys

from django.conf import settings
from django.test import Client, SimpleTestCase, TestCase, override_settings
from django.urls import path

from comun.logging import SinDatosPersonalesFilter


def vista_con_error(request):
    raise RuntimeError("detalle-interno-secreto")


urlpatterns = [path("error-controlado/", vista_con_error)]


@override_settings(DEBUG=False, ALLOWED_HOSTS=["testserver"], ROOT_URLCONF=__name__)
class Error500Tests(TestCase):
    def test_un_error_controlado_muestra_la_plantilla_generica(self):
        cliente = Client(raise_request_exception=False)
        respuesta = cliente.get("/error-controlado/")

        self.assertEqual(respuesta.status_code, 500)
        contenido = respuesta.content.decode()
        self.assertIn("No se pudo completar la operación", contenido)
        self.assertNotIn("detalle-interno-secreto", contenido)
        self.assertNotIn("RuntimeError", contenido)
        self.assertNotIn("Traceback", contenido)
        self.assertNotIn("settings.py", contenido)


class LoggingSeguroTests(SimpleTestCase):
    def test_el_filtro_quita_la_query_y_la_traza(self):
        filtro = SinDatosPersonalesFilter()
        try:
            raise RuntimeError("detalle-interno-secreto")
        except RuntimeError:
            registro = logging.LogRecord(
                name="django.request",
                level=logging.ERROR,
                pathname=__file__,
                lineno=1,
                msg="Error en %s",
                args=("/pedidos/1/?solicita=Persona%20Prueba",),
                exc_info=sys.exc_info(),
            )

        self.assertTrue(filtro.filter(registro))
        mensaje = registro.getMessage()
        self.assertIn("/pedidos/1/", mensaje)
        self.assertNotIn("Persona", mensaje)
        self.assertNotIn("detalle-interno-secreto", mensaje)
        self.assertIsNone(registro.exc_info)
        self.assertIsNone(registro.exc_text)


class ConfiguracionLoggingTests(SimpleTestCase):
    def test_el_handler_de_consola_usa_el_filtro_seguro(self):
        self.assertEqual(
            settings.LOGGING["handlers"]["consola"]["filters"],
            ["sin_datos_personales"],
        )
