#!/bin/sh
# Arranque del servicio web: espera la base, aplica migraciones y ejecuta Gunicorn.
set -eu

: "${DJANGO_SECRET_KEY:?Definí DJANGO_SECRET_KEY con una clave propia.}"
: "${PEDIDOS_DB_PASSWORD:?Definí PEDIDOS_DB_PASSWORD con una clave propia.}"

PEDIDOS_DB_NAME="${PEDIDOS_DB_NAME:-pedidos}"
PEDIDOS_DB_USER="${PEDIDOS_DB_USER:-pedidos}"
PEDIDOS_DB_HOST="${PEDIDOS_DB_HOST:-db}"
PEDIDOS_DB_PORT="${PEDIDOS_DB_PORT:-3306}"
PEDIDOS_DB_ENGINE=mysql
export PEDIDOS_DB_ENGINE PEDIDOS_DB_NAME PEDIDOS_DB_USER PEDIDOS_DB_HOST PEDIDOS_DB_PORT
export HOME=/home/pedidos USER=pedidos LOGNAME=pedidos

case "$PEDIDOS_DB_NAME" in
  *[!A-Za-z0-9_]*|"")
    echo "PEDIDOS_DB_NAME inválido: usá letras, números y guion bajo." >&2
    exit 1
    ;;
esac
case "$PEDIDOS_DB_USER" in
  *[!A-Za-z0-9_]*|"")
    echo "PEDIDOS_DB_USER inválido: usá letras, números y guion bajo." >&2
    exit 1
    ;;
esac
if printf '%s' "$PEDIDOS_DB_PASSWORD" | LC_ALL=C grep -q '[^A-Za-z0-9._~!@#%^&*()+=:-]'; then
  echo "PEDIDOS_DB_PASSWORD solo admite letras, números y ._~!@#%^&*()+=:-" >&2
  exit 1
fi

echo "Esperando la base de datos..."
intentos=0
until setpriv --reuid=pedidos --regid=pedidos --init-groups python -c 'import os, pymysql; pymysql.connect(host=os.environ["PEDIDOS_DB_HOST"], port=int(os.environ.get("PEDIDOS_DB_PORT", "3306")), user=os.environ["PEDIDOS_DB_USER"], password=os.environ["PEDIDOS_DB_PASSWORD"], database=os.environ["PEDIDOS_DB_NAME"], connect_timeout=3).close()' 2>/dev/null; do
  intentos=$((intentos + 1))
  if [ "$intentos" -ge 60 ]; then
    echo "La base de datos no respondió después de 60 segundos." >&2
    exit 1
  fi
  sleep 1
done

echo "Aplicando migraciones..."
setpriv --reuid=pedidos --regid=pedidos --init-groups python manage.py migrate --noinput

echo "Iniciando la aplicación..."
exec setpriv --reuid=pedidos --regid=pedidos --init-groups "$@"
