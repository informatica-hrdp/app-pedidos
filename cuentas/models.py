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


class RegistroAcceso(models.Model):
    """Auditoría de ingresos exitosos y fallidos."""

    class Resultado(models.TextChoices):
        EXITOSO = "exitoso", "Exitoso"
        FALLIDO = "fallido", "Fallido"

    usuario = models.ForeignKey(
        Usuario,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="accesos",
        verbose_name="usuario",
    )
    usuario_intentado = models.CharField(max_length=150, blank=True)
    resultado = models.CharField(max_length=10, choices=Resultado.choices)
    fecha_hora = models.DateTimeField(auto_now_add=True)
    ip = models.GenericIPAddressField(null=True, blank=True)

    class Meta:
        ordering = ["-fecha_hora"]
        verbose_name = "registro de acceso"
        verbose_name_plural = "registros de acceso"

    def __str__(self):
        return f"{self.usuario_intentado or self.usuario} - {self.get_resultado_display()}"
