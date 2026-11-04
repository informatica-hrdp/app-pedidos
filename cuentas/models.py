"""Modelos de cuentas: servicios y usuarios."""

from django.contrib.auth.models import AbstractUser
from django.db import models


class Servicio(models.Model):
    """Servicio del hospital que carga pedidos de insumos."""

    nombre = models.CharField(max_length=100, unique=True)
    activo = models.BooleanField(default=True)

    class Meta:
        ordering = ["nombre"]
        verbose_name = "servicio"
        verbose_name_plural = "servicios"

    def __str__(self):
        return self.nombre


class Usuario(AbstractUser):
    """Persona que usa el sistema, asignada a un servicio.

    Los pedidos pertenecen al servicio, no a la persona: si alguien cambia de
    servicio, los pedidos anteriores siguen asociados al servicio original.
    """

    servicio = models.ForeignKey(
        Servicio,
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="usuarios",
        verbose_name="servicio",
    )

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return self.get_full_name() or self.username
