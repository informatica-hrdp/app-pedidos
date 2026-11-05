"""Modelos de pedidos de insumos y su detalle."""

import uuid

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone

from cuentas.models import Servicio
from cuentas.permisos import es_compras


def hora_actual():
    """Hora actual de la institución, sin microsegundos."""
    return timezone.localtime().time().replace(microsecond=0)


def validar_cantidad_positiva(valor):
    if valor is None or valor <= 0:
        raise ValidationError("La cantidad debe ser mayor que cero.")


class Necesidad(models.TextChoices):
    PRIORIDAD_BAJA = "Prioridad Baja", "1. Prioridad Baja"
    PRIORIDAD_MEDIA = "Prioridad Media", "2. Prioridad Media"
    URGENTE = "Urgente", "3. Urgente"
    INMEDIATAMENTE = "Inmediatamente", "4. Inmediatamente"
    POR_RECETA = "Por Receta", "5. Por Receta"
    POR_LICITACION = "Por Licitación", "6. Por Licitación"


class PedidoQuerySet(models.QuerySet):
    def visibles_para(self, usuario):
        """Pedidos que puede ver la persona.

        Compras ve todos; el resto ve solo los de su servicio, y quien no
        tiene servicio no ve ninguno.
        """
        if not getattr(usuario, "is_authenticated", False):
            return self.none()
        if es_compras(usuario):
            return self
        if usuario.servicio_id:
            return self.filter(servicio_id=usuario.servicio_id)
        return self.none()


class Pedido(models.Model):
    """Pedido de insumos de un servicio.

    Una vez guardado no se edita ni se elimina: no hay vistas para eso.
    El número visible del pedido es su `id`.
    """

    fecha = models.DateField(default=timezone.localdate)
    hora = models.TimeField(default=hora_actual)
    servicio = models.ForeignKey(
        Servicio,
        on_delete=models.PROTECT,
        related_name="pedidos",
        verbose_name="servicio",
    )
    solicita = models.CharField(max_length=150, blank=True)
    necesidad = models.CharField(max_length=30, choices=Necesidad.choices)
    observacion = models.TextField(blank=True)
    firma = models.CharField(max_length=64)
    token = models.UUIDField(default=uuid.uuid4, unique=True, editable=False)
    creado_en = models.DateTimeField(auto_now_add=True)

    objects = PedidoQuerySet.as_manager()

    class Meta:
        ordering = ["-fecha", "-hora", "-id"]
        indexes = [
            models.Index(fields=["servicio", "fecha"], name="pedido_servicio_fecha"),
            models.Index(
                fields=["servicio", "firma", "fecha"],
                name="pedido_servicio_firma_fecha",
            ),
        ]
        verbose_name = "pedido"
        verbose_name_plural = "pedidos"

    def __str__(self):
        return f"Pedido {self.pk} - {self.servicio}"


class PedidoDetalle(models.Model):
    """Renglón de un pedido, con los datos del insumo copiados al momento de cargarlo."""

    pedido = models.ForeignKey(
        Pedido, on_delete=models.CASCADE, related_name="detalles"
    )
    codigo = models.CharField(max_length=50)
    subins = models.IntegerField(default=0)
    descripcion = models.CharField(max_length=300)
    unidad = models.CharField(max_length=50, blank=True)
    presentacion = models.CharField(max_length=150, blank=True)
    cantidad = models.DecimalField(
        max_digits=12,
        decimal_places=3,
        validators=[validar_cantidad_positiva],
    )

    class Meta:
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(cantidad__gt=0),
                name="pedido_detalle_cantidad_positiva",
            )
        ]
        verbose_name = "detalle de pedido"
        verbose_name_plural = "detalles de pedido"

    def __str__(self):
        return f"{self.descripcion} x {self.cantidad}"
