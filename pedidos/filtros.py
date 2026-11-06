"""Filtros compartidos por la consulta y su exportación."""

from datetime import datetime

from cuentas.models import Servicio
from cuentas.permisos import es_compras
from pedidos.models import Necesidad, Pedido


def fecha(valor):
    """Acepta fechas en formato argentino (dd/mm/aaaa) o ISO (aaaa-mm-dd)."""
    valor = (valor or "").strip()
    for formato in ("%Y-%m-%d", "%d/%m/%Y"):
        try:
            return datetime.strptime(valor, formato).date()
        except ValueError:
            continue
    return None


def filtrar_pedidos(usuario, parametros):
    """Pedidos visibles para la persona y contexto de filtros de la consulta."""
    compras = es_compras(usuario)
    servicio_elegido = ""
    if compras:
        valor = parametros.get("servicio", "").strip()
        if valor.isdigit():
            servicio_elegido = valor
    necesidad = parametros.get("necesidad", "").strip()
    filtros = {
        "desde": fecha(parametros.get("desde")),
        "hasta": fecha(parametros.get("hasta")),
        "servicio": servicio_elegido,
        "necesidad": necesidad if necesidad in Necesidad.values else "",
    }
    pedidos = (
        Pedido.objects.visibles_para(usuario)
        .select_related("servicio")
        .prefetch_related("detalles")
    )
    if filtros["desde"]:
        pedidos = pedidos.filter(fecha__gte=filtros["desde"])
    if filtros["hasta"]:
        pedidos = pedidos.filter(fecha__lte=filtros["hasta"])
    if filtros["servicio"]:
        pedidos = pedidos.filter(servicio_id=filtros["servicio"])
    if filtros["necesidad"]:
        pedidos = pedidos.filter(necesidad=filtros["necesidad"])
    return {
        "pedidos": pedidos,
        "filtros": filtros,
        "necesidades": Necesidad.choices,
        "es_compras": compras,
        "servicios": Servicio.objects.filter(activo=True) if compras else [],
    }
