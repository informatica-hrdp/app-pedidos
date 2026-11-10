"""Exportaciones de pedidos."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views import View

from pedidos.filtros import filtrar_pedidos
from pedidos.models import Pedido
from reportes.excel import generar_excel_consulta, generar_excel_pedido
from reportes.pdf import generar_pdf_pedido

TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
TIPO_PDF = "application/pdf"


def _respuesta(contenido, nombre, tipo, disposicion="attachment"):
    respuesta = HttpResponse(contenido, content_type=tipo)
    respuesta["Content-Disposition"] = f'{disposicion}; filename="{nombre}"'
    return respuesta


class ExportarPedidoExcelView(LoginRequiredMixin, View):
    """Cotización en Excel de un pedido visible para la persona."""

    def get(self, request, pk):
        pedido = get_object_or_404(
            Pedido.objects.visibles_para(request.user).prefetch_related("detalles"),
            pk=pk,
        )
        return _respuesta(
            generar_excel_pedido(pedido), f"pedido_{pedido.pk}.xlsx", TIPO_XLSX
        )


class ExportarPedidoPdfView(LoginRequiredMixin, View):
    """Pedido en PDF con el formato institucional FG-68."""

    def get(self, request, pk):
        pedido = get_object_or_404(
            Pedido.objects.visibles_para(request.user).prefetch_related("detalles"),
            pk=pk,
        )
        return _respuesta(
            generar_pdf_pedido(pedido),
            f"pedido_{pedido.pk}.pdf",
            TIPO_PDF,
            disposicion="inline",
        )


class ExportarConsultaExcelView(LoginRequiredMixin, View):
    """Listado en Excel con los mismos filtros y datos que la consulta."""

    def get(self, request):
        contexto = filtrar_pedidos(request.user, request.GET)
        return _respuesta(
            generar_excel_consulta(contexto["pedidos"]),
            "consulta_pedidos.xlsx",
            TIPO_XLSX,
        )
