"""Utilidades para registrar errores sin datos personales."""

import logging
import re

_QUERY = re.compile(r"\?[^\s]*")


class SinDatosPersonalesFilter(logging.Filter):
    """Quita la query string y la traza de los registros.

    Las trazas pueden incluir valores de formularios y la query string puede
    contener búsquedas. Se conserva el mensaje general y la ruta, que alcanzan
    para diagnosticar sin exponer datos de personas.
    """

    def filter(self, record):
        record.msg = _QUERY.sub("", record.getMessage())
        record.args = ()
        record.exc_info = None
        record.exc_text = None
        record.stack_info = None
        return True
