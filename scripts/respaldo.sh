#!/bin/sh
# Respaldo diario de la base de pedidos. Cron lo ejecuta a las 03:00 locales.
set -eu

# Cron no hereda el entorno del contenedor: el script lee el archivo que prepara
# el entrypoint. Si las variables ya vienen definidas, se respetan.
if [ -z "${PEDIDOS_DB_PASSWORD:-}" ] && [ -r /etc/pedidos-respaldo.env ]; then
  . /etc/pedidos-respaldo.env
fi

: "${PEDIDOS_DB_PASSWORD:?Falta PEDIDOS_DB_PASSWORD}"
PEDIDOS_DB_NAME="${PEDIDOS_DB_NAME:-pedidos}"
PEDIDOS_DB_USER="${PEDIDOS_DB_USER:-pedidos}"
PEDIDOS_DB_HOST="${PEDIDOS_DB_HOST:-127.0.0.1}"
PEDIDOS_DB_PORT="${PEDIDOS_DB_PORT:-3306}"
DESTINO="${RESPALDOS_DIR:-/respaldos}"

mkdir -p "$DESTINO"
umask 077
archivo="$DESTINO/pedidos-$(date +%F).sql.gz"
temporal_dump="$archivo.dump"
temporal_gz="$archivo.tmp"
trap 'rm -f "$temporal_dump" "$temporal_gz"' EXIT

DUMP="$(command -v mariadb-dump || command -v mysqldump || true)"
if [ -z "$DUMP" ]; then
  echo "No se encontró mariadb-dump ni mysqldump." >&2
  exit 1
fi

export MYSQL_PWD="$PEDIDOS_DB_PASSWORD"
"$DUMP" \
  --host="$PEDIDOS_DB_HOST" \
  --port="$PEDIDOS_DB_PORT" \
  --user="$PEDIDOS_DB_USER" \
  --single-transaction \
  --quick \
  --routines \
  --events \
  "$PEDIDOS_DB_NAME" > "$temporal_dump"

# Se comprime en un paso aparte para no dar por bueno un volcado fallido.
gzip -9 -c "$temporal_dump" > "$temporal_gz"
rm -f "$temporal_dump"
mv "$temporal_gz" "$archivo"
trap - EXIT

# Retención de 7 días: se conservan el respaldo de hoy y los 6 anteriores.
find "$DESTINO" -maxdepth 1 -type f -name 'pedidos-*.sql.gz' -mtime +6 -delete

echo "[$(date -Iseconds)] Respaldo generado: $archivo"
