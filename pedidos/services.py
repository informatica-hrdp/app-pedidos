"""Lógica pura de pedidos: normalización, firma, validaciones y formatos.

No accede a la base de datos ni al request: se prueba de forma unitaria.
"""

import hashlib
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.utils import timezone

from pedidos.models import Necesidad

TRES_DECIMALES = Decimal("0.001")


def _decimal(valor):
    if valor is None or str(valor).strip() == "":
        raise ValueError("Falta la cantidad")
    try:
        return Decimal(str(valor).replace(",", "."))
    except InvalidOperation:
        raise ValueError(f"La cantidad no es un número: {valor}") from None


def normalizar_items(items):
    """Devuelve `(codigo, subins, cantidad)` ordenados y normalizados."""
    normalizados = []
    for item in items:
        normalizados.append(
            (
                str(item.get("codigo", "")).strip(),
                int(item.get("subins", 0) or 0),
                _decimal(item.get("cantidad")).quantize(TRES_DECIMALES),
            )
        )
    return sorted(normalizados, key=lambda normalizado: (normalizado[0], normalizado[1]))


def firma_pedido(servicio_id, items):
    """Hash del contenido del pedido, para detectar duplicados."""
    partes = [str(servicio_id)]
    for codigo, subins, cantidad in normalizar_items(items):
        partes.append(f"{codigo}|{subins}|{cantidad}")
    return hashlib.sha256(";".join(partes).encode("utf-8")).hexdigest()


def validar_pedido(datos, items):
    """Devuelve todos los motivos por los que el pedido no se puede guardar."""
    motivos = []
    if not items:
        motivos.append("El pedido debe tener al menos un insumo.")
    for item in items:
        try:
            cantidad = _decimal(item.get("cantidad"))
        except ValueError:
            cantidad = None
        if cantidad is None or cantidad <= 0:
            nombre = str(
                item.get("descripcion") or item.get("codigo") or ""
            ).strip()
            motivos.append(f"La cantidad de «{nombre}» debe ser mayor que cero.")
    necesidad = str(datos.get("necesidad") or "").strip()
    if necesidad not in Necesidad.values:
        motivos.append("Seleccioná la necesidad del pedido.")
    return motivos


def ventana_duplicado(ahora):
    """Momento a partir del cual un pedido cuenta como duplicado (48 horas antes)."""
    if timezone.is_naive(ahora):
        ahora = timezone.make_aware(ahora, timezone.get_default_timezone())
    return ahora - timedelta(hours=48)


def es_duplicado(firma, pedidos_recientes):
    """Devuelve el pedido con la misma firma, o None si no hay duplicado."""
    for pedido in pedidos_recientes:
        if pedido.firma == firma:
            return pedido
    return None


def formatear_necesidad(valor):
    """Muestra la necesidad con su número ("5. Por Receta")."""
    if not valor:
        return ""
    return dict(Necesidad.choices).get(valor, valor)


def formatear_solicita(valor):
    """Devuelve el texto de "Solicita" o cadena vacía si no se cargó."""
    return str(valor or "").strip()
