"""Rutas de exportaciones."""

from django.urls import path

from reportes.views import ExportarConsultaExcelView, ExportarPedidoExcelView

urlpatterns = [
    path(
        "pedidos/excel",
        ExportarConsultaExcelView.as_view(),
        name="exportar_consulta_excel",
    ),
    path(
        "pedidos/<int:pk>/excel",
        ExportarPedidoExcelView.as_view(),
        name="exportar_pedido_excel",
    ),
]
