"""Exportaciones de pedidos."""

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpResponse
from django.shortcuts import get_object_or_404
from django.views import View

from pedidos.filtros import filtrar_pedidos
from pedidos.models import Pedido
from reportes.excel import generar_excel_consulta, generar_excel_pedido

TIPO_XLSX = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"


def _respuesta(contenido, nombre):
    respuesta = HttpResponse(contenido, content_type=TIPO_XLSX)
    respuesta["Content-Disposition"] = f'attachment; filename="{nombre}"'
    return respuesta


class ExportarPedidoExcelView(LoginRequiredMixin, View):
    """Cotización en Excel de un pedido visible para la persona."""

    def get(self, request, pk):
        pedido = get_object_or_404(
            Pedido.objects.visibles_para(request.user).prefetch_related("detalles"),
            pk=pk,
        )
        return _respuesta(generar_excel_pedido(pedido), f"pedido_{pedido.pk}.xlsx")


class ExportarConsultaExcelView(LoginRequiredMixin, View):
    """Listado en Excel con los mismos filtros y datos que la consulta."""

    def get(self, request):
        contexto = filtrar_pedidos(request.user, request.GET)
        return _respuesta(
            generar_excel_consulta(contexto["pedidos"]),
            "consulta_pedidos.xlsx",
        )
