"""Seguridad del acceso: IP de origen y bloqueo por intentos."""

from datetime import timedelta
from ipaddress import ip_address

from django.conf import settings
from django.utils import timezone

from cuentas.models import RegistroAcceso


def _ip_valida(valor):
    if not valor:
        return None
    try:
        return str(ip_address(valor.strip()))
    except ValueError:
        return None


def ip_desde_encabezado(x_forwarded_for, remote_addr, confiar_proxy):
    """Devuelve la IP de origen, confiando en el proxy solo si corresponde.

    El proxy interno de Dokploy agrega ``X-Forwarded-For``. Si el proxy no está
    declarado como confiable, o el encabezado no tiene una IP válida, se usa la
    dirección remota de la conexión.
    """
    if confiar_proxy and x_forwarded_for:
        primera = x_forwarded_for.split(",")[0]
        ip = _ip_valida(primera)
        if ip:
            return ip
    return _ip_valida(remote_addr)


def ip_cliente(request):
    """IP de origen de la solicitud para la auditoría."""
    if request is None:
        return None
    return ip_desde_encabezado(
        request.META.get("HTTP_X_FORWARDED_FOR"),
        request.META.get("REMOTE_ADDR"),
        settings.PEDIDOS_CONFIAR_PROXY,
    )


def calcular_bloqueo(fechas_fallos, ahora, limite=10, ventana_min=15):
    """Devuelve hasta cuándo bloquea una IP, o None si no corresponde.

    Busca diez fallos consecutivos dentro de la ventana y bloquea quince
    minutos desde el último de esos diez.
    """
    fechas = sorted(fecha for fecha in fechas_fallos if fecha <= ahora)
    if len(fechas) < limite:
        return None

    ventana = timedelta(minutes=ventana_min)
    bloqueos = []
    for inicio in range(len(fechas) - limite + 1):
        grupo = fechas[inicio : inicio + limite]
        if grupo[-1] - grupo[0] <= ventana:
            hasta = grupo[-1] + ventana
            if ahora < hasta:
                bloqueos.append(hasta)
    return max(bloqueos) if bloqueos else None


def bloqueo_para_ip(ip, ahora=None):
    """Bloqueo vigente para una IP, contando desde el último ingreso exitoso."""
    if not ip:
        return None
    ahora = ahora or timezone.now()
    ultimo_exito = (
        RegistroAcceso.objects.filter(
            ip=ip, resultado=RegistroAcceso.Resultado.EXITOSO
        )
        .order_by("-fecha_hora")
        .values_list("fecha_hora", flat=True)
        .first()
    )
    fallos = RegistroAcceso.objects.filter(
        ip=ip, resultado=RegistroAcceso.Resultado.FALLIDO
    )
    if ultimo_exito is not None:
        fallos = fallos.filter(fecha_hora__gt=ultimo_exito)
    return calcular_bloqueo(
        list(fallos.values_list("fecha_hora", flat=True)),
        ahora,
    )
