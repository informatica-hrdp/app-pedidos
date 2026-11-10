"""Alta y consulta de pedidos."""

import json
import logging
import uuid
from decimal import Decimal

from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.db import transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse
from django.utils import timezone
from django.views import View

from cuentas.models import Servicio
from cuentas.permisos import RolRequeridoMixin, es_compras
from cuentas.roles import COMPRAS, SERVICIO
from pedidos.filtros import filtrar_pedidos
from pedidos.models import Necesidad, Pedido, PedidoDetalle
from pedidos.services import firma_pedido, validar_pedido, ventana_duplicado

logger = logging.getLogger(__name__)


class NuevoPedidoView(RolRequeridoMixin, View):
    """Carga de un pedido. El servicio lo pone el sistema o lo elige Compras."""

    roles_requeridos = (SERVICIO, COMPRAS)

    def get(self, request):
        return render(request, "pedidos/nuevo.html", self._contexto(request))

    def post(self, request):
        pide_json = self._pide_json(request)
        token = self._token(request.POST.get("token"))
        repetido = Pedido.objects.filter(token=token).first()
        if repetido is not None:
            return self._mostrar_pdf(repetido, pide_json, creado=False)

        items, error_items = self._leer_items(request.POST.get("items", ""))
        if error_items:
            return self._error(request, [error_items], pide_json)

        servicio, error_servicio = self._resolver_servicio(request)
        if error_servicio:
            return self._error(request, [error_servicio], pide_json)

        datos = {"necesidad": request.POST.get("necesidad", "").strip()}
        motivos = validar_pedido(datos, items)
        if motivos:
            return self._error(request, motivos, pide_json)

        firma = firma_pedido(servicio.pk, items)
        if not self._confirmado(request):
            duplicado = self._duplicado(servicio, firma)
            if duplicado is not None:
                return self._advertir(request, duplicado, pide_json)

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
            return self._error(
                request,
                ["El pedido no se guardó. Intentá de nuevo."],
                pide_json,
                status=500,
            )

        return self._mostrar_pdf(pedido, pide_json, creado=creado)

    @staticmethod
    def _pide_json(request):
        return request.headers.get("x-requested-with") == "XMLHttpRequest"

    def _mostrar_pdf(self, pedido, pide_json, creado=True):
        if pide_json:
            return JsonResponse(
                {
                    "pdf_url": reverse("exportar_pedido_pdf", args=[pedido.pk]),
                    "formulario_url": reverse("nuevo_pedido") + "?guardado=1",
                },
                status=201 if creado else 200,
            )
        return redirect("exportar_pedido_pdf", pk=pedido.pk)

    def _error(self, request, motivos, pide_json, status=400):
        if pide_json:
            return JsonResponse({"errores": list(motivos)}, status=status)
        for motivo in motivos:
            messages.error(request, motivo)
        return self._volver(request)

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

    def _advertir(self, request, duplicado, pide_json=False):
        if pide_json:
            local = timezone.localtime(duplicado.creado_en)
            return JsonResponse(
                {
                    "duplicado": {
                        "pedido": duplicado.pk,
                        "servicio": str(duplicado.servicio),
                        "fecha": local.strftime("%d/%m/%Y"),
                        "hora": local.strftime("%H:%M"),
                    },
                    "mensaje": (
                        f"Ya existe un pedido duplicado del {duplicado.servicio} "
                        f"(pedido {duplicado.pk}) del {local:%d/%m/%Y} "
                        f"a las {local:%H:%M}."
                    ),
                },
                status=409,
            )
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


class ConsultaPedidosView(LoginRequiredMixin, View):
    """Listado de pedidos visibles para la persona, con filtros."""

    def get(self, request):
        contexto = filtrar_pedidos(request.user, request.GET)
        return render(request, "pedidos/consulta.html", contexto)


class DetallePedidoView(LoginRequiredMixin, View):
    """Detalle de un pedido visible; 404 si es de otro servicio o no existe."""

    def get(self, request, pk):
        pedido = get_object_or_404(
            Pedido.objects.visibles_para(request.user)
            .select_related("servicio")
            .prefetch_related("detalles"),
            pk=pk,
        )
        return render(request, "pedidos/detalle.html", {"pedido": pedido})
