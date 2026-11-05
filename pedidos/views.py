"""Alta y consulta de pedidos."""

import json
import logging
import uuid
from datetime import datetime
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views import View

from cuentas.models import Servicio
from cuentas.permisos import RolRequeridoMixin, es_compras
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.models import Necesidad, Pedido, PedidoDetalle
from pedidos.services import firma_pedido, validar_pedido, ventana_duplicado

logger = logging.getLogger(__name__)


class NuevoPedidoView(RolRequeridoMixin, View):
    """Carga de un pedido. El servicio lo pone el sistema o lo elige Compras."""

    roles_requeridos = (SERVICIO, COMPRAS)

    def get(self, request):
        return render(request, "pedidos/nuevo.html", self._contexto(request))

    def post(self, request):
        items, error_items = self._leer_items(request.POST.get("items", ""))
        if error_items:
            messages.error(request, error_items)
            return self._volver(request)

        servicio, error_servicio = self._resolver_servicio(request)
        if error_servicio:
            messages.error(request, error_servicio)
            return self._volver(request)

        datos = {"necesidad": request.POST.get("necesidad", "").strip()}
        motivos = validar_pedido(datos, items)
        if motivos:
            for motivo in motivos:
                messages.error(request, motivo)
            return self._volver(request)

        firma = firma_pedido(servicio.pk, items)
        if not self._confirmado(request):
            duplicado = self._duplicado(servicio, firma)
            if duplicado is not None:
                return self._advertir(request, duplicado)

        token = self._token(request.POST.get("token"))
        try:
            with transaction.atomic():
                pedido, creado = Pedido.objects.get_or_create(
                    token=token,
                    defaults={
                        "servicio": servicio,
                        "solicita": request.POST.get("solicita", "").strip(),
                        "necesidad": datos["necesidad"],
                        "observacion": request.POST.get("observacion", "").strip(),
                        "firma": firma,
                    },
                )
                if creado:
                    PedidoDetalle.objects.bulk_create(
                        [self._detalle(pedido, item) for item in items]
                    )
        except Exception:
            logger.exception("No se pudo guardar el pedido")
            messages.error(request, "El pedido no se guardó. Intentá de nuevo.")
            return self._volver(request)

        messages.success(request, f"Pedido {pedido.pk} guardado.")
        return redirect("nuevo_pedido")

    def _contexto(self, request):
        compras = es_compras(request.user)
        return {
            "necesidades": Necesidad.choices,
            "es_compras": compras,
            "servicios": Servicio.objects.filter(activo=True) if compras else [],
            "servicio": request.user.servicio,
            "token": uuid.uuid4(),
        }

    def _volver(self, request):
        return redirect("nuevo_pedido")

    @staticmethod
    def _confirmado(request):
        return request.POST.get("confirmado", "").strip().lower() in {
            "1",
            "true",
            "on",
            "si",
            "sí",
        }

    @staticmethod
    def _duplicado(servicio, firma):
        return (
            Pedido.objects.filter(
                servicio=servicio,
                firma=firma,
                creado_en__gte=ventana_duplicado(timezone.now()),
            )
            .order_by("-creado_en")
            .first()
        )

    def _advertir(self, request, duplicado):
        contexto = self._contexto(request)
        contexto.update(
            {
                "duplicado": duplicado,
                "confirmado": True,
                "valores": {
                    "servicio": request.POST.get("servicio", ""),
                    "necesidad": request.POST.get("necesidad", ""),
                    "solicita": request.POST.get("solicita", ""),
                    "observacion": request.POST.get("observacion", ""),
                    "items": request.POST.get("items", "[]"),
                    "token": request.POST.get("token", ""),
                },
            }
        )
        return render(request, "pedidos/nuevo.html", contexto, status=409)

    @staticmethod
    def _leer_items(texto):
        if not texto.strip():
            return [], None
        try:
            items = json.loads(texto)
        except json.JSONDecodeError:
            return None, "No se pudieron leer los insumos del pedido."
        if not isinstance(items, list):
            return None, "No se pudieron leer los insumos del pedido."
        return items, None

    @staticmethod
    def _token(valor):
        try:
            return uuid.UUID(str(valor))
        except (ValueError, TypeError, AttributeError):
            return uuid.uuid4()

    @staticmethod
    def _resolver_servicio(request):
        if es_compras(request.user):
            servicio_id = request.POST.get("servicio", "").strip()
            if not servicio_id:
                return None, "Elegí el servicio destinatario del pedido."
            servicio = Servicio.objects.filter(pk=servicio_id, activo=True).first()
            if servicio is None:
                return None, "El servicio elegido no existe o está inactivo."
            return servicio, None
        if request.user.servicio_id is None:
            return (
                None,
                "No tenés un servicio asignado. Contactá a quien administra los usuarios.",
            )
        return request.user.servicio, None

    @staticmethod
    def _detalle(pedido, item):
        descripcion = str(item.get("descripcion", "")).strip()
        observacion = str(item.get("observacion", "")).strip()
        if observacion:
            descripcion = f"{descripcion} - {observacion}"
        return PedidoDetalle(
            pedido=pedido,
            codigo=str(item.get("codigo", "")).strip(),
            subins=int(item.get("subins", 0) or 0),
            descripcion=descripcion,
            unidad=str(item.get("unidad", "")).strip(),
            presentacion=str(item.get("presentacion", "")).strip(),
            cantidad=Decimal(str(item.get("cantidad", "0")).replace(",", ".")),
        )


def _fecha(valor):
    """Acepta fechas en formato argentino (dd/mm/aaaa) o ISO (aaaa-mm-dd)."""
    valor = (valor or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor, formato).date()
        except ValueError:
            continue
    return None


class ConsultaPedidosView(LoginRequiredMixin, View):
    """Listado de pedidos visibles para la persona, con filtros."""

    def get(self, request):
        compras = es_compras(request.user)
        servicio_elegido = ""
        if compras:
            valor = request.GET.get("servicio", "").strip()
            if valor.isdigit():
                servicio_elegido = valor
        necesidad = request.GET.get("necesidad", "").strip()
        filtros = {
            "desde": _fecha(request.GET.get("desde")),
            "hasta": _fecha(request.GET.get("hasta")),
            "servicio": servicio_elegido,
            "necesidad": necesidad if necesidad in Necesidad.values else "",
        }
        pedidos = Pedido.objects.visibles_para(request.user)
        if filtros["desde"]:
            pedidos = pedidos.filter(fecha__gte=filtros["desde"])
        if filtros["hasta"]:
            pedidos = pedidos.filter(fecha__lte=filtros["hasta"])
        if filtros["servicio"]:
            pedidos = pedidos.filter(servicio_id=filtros["servicio"])
        if filtros["necesidad"]:
            pedidos = pedidos.filter(necesidad=filtros["necesidad"])
        contexto = {
            "pedidos": pedidos,
            "filtros": filtros,
            "necesidades": Necesidad.choices,
            "es_compras": compras,
            "servicios": Servicio.objects.filter(activo=True) if compras else [],
        }
        return render(request, "pedidos/consulta.html", contexto)


class DetallePedidoView(LoginRequiredMixin, View):
    """Detalle de un pedido visible; 404 si es de otro servicio o no existe."""

    def get(self, request, pk):
        pedido = get_object_or_404(
            Pedido.objects.visibles_para(request.user).prefetch_related("detalles"),
            pk=pk,
        )
        return render(request, "pedidos/detalle.html", {"pedido": pedido})
