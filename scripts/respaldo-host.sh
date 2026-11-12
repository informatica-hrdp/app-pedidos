#!/usr/bin/env bash
# Respaldo diario de la base de pedidos. Se ejecuta desde el host con cron.
set -euo pipefail

BASE_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$BASE_DIR"

DESTINO="${PEDIDOS_RESPALDOS_DIR:-$BASE_DIR/respaldos}"
RETENCION_DIAS="${PEDIDOS_RETENCION_DIAS:-7}"

case "$RETENCION_DIAS" in
  ''|*[!0-9]*)
    echo "PEDIDOS_RETENCION_DIAS debe ser un número entero." >&2
    exit 1
    ;;
esac
if [ "$RETENCION_DIAS" -lt 1 ]; then
  echo "PEDIDOS_RETENCION_DIAS debe ser mayor que cero." >&2
  exit 1
fi

componer() {
  if [ -n "${PEDIDOS_COMPOSE_ENV_FILE:-}" ]; then
    docker compose --env-file "$PEDIDOS_COMPOSE_ENV_FILE" "$@"
  else
    docker compose "$@"
  fi
}

if ! docker compose version >/dev/null 2>&1; then
  echo "No se encontró 'docker compose'." >&2
  exit 1
fi

if ! componer ps --status running --services 2>/dev/null | grep -qx 'db'; then
  echo "El servicio 'db' no está en ejecución. No se genera el respaldo." >&2
  exit 1
fi

umask 077
mkdir -p "$DESTINO"
chmod 700 "$DESTINO" 2>/dev/null || true

archivo="$DESTINO/pedidos-$(date '+%Y-%m-%d_%H%M%S').sql.gz"
temporal_sql="$archivo.sql.tmp"
temporal_gz="$archivo.gz.tmp"
trap 'rm -f "$temporal_sql" "$temporal_gz"' EXIT

echo "Generando respaldo desde el servicio 'db'..."
if ! componer exec -T db sh -c 'MYSQL_PWD="$MARIADB_PASSWORD" mariadb-dump --user="$MARIADB_USER" --host=127.0.0.1 --single-transaction --quick --no-tablespaces --default-character-set=utf8mb4 "$MARIADB_DATABASE"' > "$temporal_sql"; then
  echo "Falló 'mariadb-dump'. No se reemplaza ningún respaldo anterior." >&2
  exit 1
fi

if [ ! -s "$temporal_sql" ] || ! grep -q 'CREATE TABLE' "$temporal_sql"; then
  echo "El volcado está vacío o no contiene tablas. No se guarda." >&2
  exit 1
fi

gzip -9 -c "$temporal_sql" > "$temporal_gz"
if ! gzip -t "$temporal_gz" 2>/dev/null; then
  echo "El archivo comprimido no es válido. No se guarda." >&2
  exit 1
fi

rm -f "$temporal_sql"
mv "$temporal_gz" "$archivo"
chmod 600 "$archivo"
trap - EXIT

# Se conservan el respaldo de hoy y los días anteriores que entren en la ventana.
find "$DESTINO" -maxdepth 1 -type f -name 'pedidos-*.sql.gz' \
  -mtime "+$((RETENCION_DIAS - 1))" -delete

echo "[$(date '+%Y-%m-%d %H:%M:%S')] Respaldo generado: $archivo"
echo "Retención aplicada: $RETENCION_DIAS días en $DESTINO"
