"""Importación del catálogo de insumos desde el archivo del SIDICO."""

import logging

from django.contrib import messages
from django.db import transaction
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views import View

from catalogo.lectores import TAMANO_MAXIMO, TAMANO_MAXIMO_MB, ArchivoInvalido, leer_filas
from catalogo.models import ImportacionCatalogo, Insumo
from catalogo.services import (
    COLUMNAS_SIDICO,
    parsear_filas,
    resumen_importacion,
    validar_columnas,
)
from cuentas.permisos import RolRequeridoMixin
from cuentas.roles import COMPRAS

logger = logging.getLogger(__name__)


class ImportarCatalogoView(RolRequeridoMixin, View):
    """Reemplaza todo el catálogo con el archivo del SIDICO, o no toca nada."""

    roles_requeridos = (COMPRAS,)

    def get(self, request):
        return render(
            request,
            "catalogo/importar.html",
            {
                "cantidad": Insumo.objects.count(),
                "ultima": ImportacionCatalogo.objects.select_related("usuario").first(),
                "columnas": COLUMNAS_SIDICO,
                "tamano_maximo_mb": TAMANO_MAXIMO_MB,
            },
        )

    def post(self, request):
        archivo = request.FILES.get("archivo")
        if archivo is None:
            messages.error(request, "Seleccioná un archivo para importar.")
            return redirect("importar_catalogo")
        if archivo.size > TAMANO_MAXIMO:
            return self._rechazar(
                request,
                archivo.name,
                0,
                f"El archivo supera los {TAMANO_MAXIMO_MB} MB.",
            )
        try:
            encabezados, filas = leer_filas(archivo.name, archivo.read())
        except ArchivoInvalido as error:
            return self._rechazar(request, archivo.name, 0, str(error))
        faltantes = validar_columnas(encabezados)
        if faltantes:
            detalle = "Faltan las columnas: " + ", ".join(faltantes) + "."
            return self._rechazar(request, archivo.name, len(filas), detalle)
        insumos, errores = parsear_filas(filas)
        if errores:
            return self._rechazar(
                request, archivo.name, len(filas), self._detalle_errores(errores)
            )
        if not insumos:
            return self._rechazar(
                request,
                archivo.name,
                len(filas),
                "El archivo no tiene insumos para importar.",
            )
        try:
            with transaction.atomic():
                Insumo.objects.all().delete()
                Insumo.objects.bulk_create([Insumo(**datos) for datos in insumos])
                ImportacionCatalogo.objects.create(
                    usuario=request.user,
                    archivo=archivo.name[:255],
                    filas=len(insumos),
                    resultado=ImportacionCatalogo.Resultado.EXITOSO,
                )
        except Exception:
            logger.exception("No se pudo importar el catálogo")
            return self._rechazar(
                request,
                archivo.name,
                len(filas),
                "No se pudo guardar el catálogo. No se modificó nada.",
            )
        messages.success(request, resumen_importacion(len(filas), len(insumos), [])["mensaje"])
        return redirect("importar_catalogo")

    def _rechazar(self, request, nombre, filas, detalle):
        ImportacionCatalogo.objects.create(
            usuario=request.user,
            archivo=nombre[:255],
            filas=filas,
            resultado=ImportacionCatalogo.Resultado.RECHAZADO,
            detalle=detalle,
        )
        messages.error(request, detalle)
        return redirect("importar_catalogo")

    @staticmethod
    def _detalle_errores(errores):
        primeros = "; ".join(
            f"fila {error['fila']}: {error['motivo']}" for error in errores[:5]
        )
        return f"No se importó: {len(errores)} filas con errores. {primeros}"


class BuscarInsumosView(View):
    """Busca insumos por texto o código y devuelve hasta 40 resultados en JSON."""

    MAXIMO_RESULTADOS = 40

    def get(self, request):
        if not request.user.is_authenticated:
            return JsonResponse(
                {"resultados": [], "mensaje": "No autorizado."}, status=403
            )
        texto = request.GET.get("q", "").strip()
        if not texto:
            return JsonResponse(
                {"resultados": [], "mensaje": "Escribí para buscar insumos."}
            )
        if not Insumo.objects.exists():
            return JsonResponse(
                {"resultados": [], "mensaje": "No hay insumos disponibles."}
            )
        insumos = Insumo.objects.filter(
            Q(insumo__icontains=texto)
            | Q(descripcion__icontains=texto)
            | Q(solicitado__icontains=texto)
        ).order_by("descripcion")[: self.MAXIMO_RESULTADOS]
        resultados = [
            {
                "insumo": insumo.insumo,
                "subins": insumo.subins,
                "descripcion": insumo.descripcion,
                "presentacion": insumo.presentacion,
            }
            for insumo in insumos
        ]
        if not resultados:
            return JsonResponse(
                {"resultados": [], "mensaje": "No se encontraron insumos."}
            )
        return JsonResponse({"resultados": resultados, "mensaje": ""})
