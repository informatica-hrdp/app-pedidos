"""Modelos del catálogo de insumos."""

from django.conf import settings
from django.db import models


class Insumo(models.Model):
    """Insumo del catálogo SIDICO.

    Se identifica por la combinación de código de insumo y subinsumo, que es
    única en el archivo del SIDICO.
    """

    insumo = models.CharField(max_length=50, verbose_name="insumo")
    subins = models.IntegerField(default=0, verbose_name="subinsumo")
    descripcion = models.CharField(max_length=300, db_index=True)
    presentacion = models.CharField(max_length=150, blank=True)
    solicitado = models.CharField(max_length=150, blank=True)
    precio_ref = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    estado = models.CharField(max_length=50, blank=True)

    class Meta:
        ordering = ["descripcion", "insumo", "subins"]
        constraints = [
            models.UniqueConstraint(
                fields=["insumo", "subins"], name="insumo_subins_unico"
            )
        ]
        verbose_name = "insumo"
        verbose_name_plural = "insumos"

    def __str__(self):
        return self.descripcion


class ImportacionCatalogo(models.Model):
    """Auditoría de las importaciones del catálogo."""

    class Resultado(models.TextChoices):
        EXITOSO = "exitoso", "Exitoso"
        RECHAZADO = "rechazado", "Rechazado"

    usuario = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="importaciones",
        verbose_name="usuario",
    )
    fecha_hora = models.DateTimeField(auto_now_add=True)
    archivo = models.CharField(max_length=255)
    filas = models.IntegerField(default=0)
    resultado = models.CharField(max_length=10, choices=Resultado.choices)
    detalle = models.TextField(blank=True)

    class Meta:
        ordering = ["-fecha_hora"]
        verbose_name = "importación de catálogo"
        verbose_name_plural = "importaciones de catálogo"

    def __str__(self):
        return f"{self.archivo} - {self.get_resultado_display()}"
