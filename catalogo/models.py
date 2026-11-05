"""Modelos del catálogo de insumos."""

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
