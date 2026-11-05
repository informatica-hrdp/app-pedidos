"""Rutas de pedidos."""

from django.urls import path

from pedidos.views import NuevoPedidoView

urlpatterns = [
    path("pedidos/nuevo", NuevoPedidoView.as_view(), name="nuevo_pedido"),
]
