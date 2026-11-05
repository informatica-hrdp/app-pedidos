"""Rutas de pedidos."""

from django.urls import path

from pedidos.views import ConsultaPedidosView, DetallePedidoView, NuevoPedidoView

urlpatterns = [
    path("pedidos/nuevo", NuevoPedidoView.as_view(), name="nuevo_pedido"),
    path("pedidos", ConsultaPedidosView.as_view(), name="consulta_pedidos"),
    path("pedidos/<int:pk>", DetallePedidoView.as_view(), name="detalle_pedido"),
]
