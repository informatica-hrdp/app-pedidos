#!/bin/sh
# Arranque del contenedor único: MariaDB, migraciones, respaldo diario y Gunicorn.
set -eu

: "${DJANGO_SECRET_KEY:?Definí DJANGO_SECRET_KEY con una clave propia.}"
: "${PEDIDOS_DB_PASSWORD:?Definí PEDIDOS_DB_PASSWORD con una clave propia.}"

PEDIDOS_DB_NAME="${PEDIDOS_DB_NAME:-pedidos}"
PEDIDOS_DB_USER="${PEDIDOS_DB_USER:-pedidos}"
PEDIDOS_DB_HOST="${PEDIDOS_DB_HOST:-127.0.0.1}"
PEDIDOS_DB_PORT="${PEDIDOS_DB_PORT:-3306}"
PEDIDOS_DB_ENGINE=mysql
export PEDIDOS_DB_ENGINE PEDIDOS_DB_NAME PEDIDOS_DB_USER PEDIDOS_DB_HOST PEDIDOS_DB_PORT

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

DATADIR=/var/lib/mysql
mkdir -p "$DATADIR" /respaldos /run/mysqld
chown -R mysql:mysql "$DATADIR" /run/mysqld
chown -R pedidos:pedidos /respaldos

if [ ! -d "$DATADIR/mysql" ]; then
  echo "Inicializando la base de datos..."
  mariadb-install-db --user=mysql --datadir="$DATADIR" --skip-test-db >/dev/null
fi

echo "Iniciando MariaDB..."
mysqld_safe --user=mysql --datadir="$DATADIR" --bind-address=127.0.0.1 >/var/log/mariadb.log 2>&1 &

for _ in $(seq 1 60); do
  if mysqladmin ping --silent >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

if ! mysqladmin ping --silent >/dev/null 2>&1; then
  echo "MariaDB no respondió. Últimas líneas del registro:" >&2
  tail -n 20 /var/log/mariadb.log >&2 || true
  exit 1
fi

echo "Preparando la base y el usuario..."
mysql --protocol=socket -uroot <<SQL
CREATE DATABASE IF NOT EXISTS \`$PEDIDOS_DB_NAME\` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS '$PEDIDOS_DB_USER'@'localhost' IDENTIFIED BY '$PEDIDOS_DB_PASSWORD';
CREATE USER IF NOT EXISTS '$PEDIDOS_DB_USER'@'127.0.0.1' IDENTIFIED BY '$PEDIDOS_DB_PASSWORD';
ALTER USER '$PEDIDOS_DB_USER'@'localhost' IDENTIFIED BY '$PEDIDOS_DB_PASSWORD';
ALTER USER '$PEDIDOS_DB_USER'@'127.0.0.1' IDENTIFIED BY '$PEDIDOS_DB_PASSWORD';
GRANT ALL PRIVILEGES ON \`$PEDIDOS_DB_NAME\`.* TO '$PEDIDOS_DB_USER'@'localhost';
GRANT ALL PRIVILEGES ON \`$PEDIDOS_DB_NAME\`.* TO '$PEDIDOS_DB_USER'@'127.0.0.1';
FLUSH PRIVILEGES;
SQL

# Cron no hereda el entorno del contenedor: se guarda un archivo solo para root.
umask 077
cat > /etc/pedidos-respaldo.env <<EOF
PEDIDOS_DB_NAME='$PEDIDOS_DB_NAME'
PEDIDOS_DB_USER='$PEDIDOS_DB_USER'
PEDIDOS_DB_PASSWORD='$PEDIDOS_DB_PASSWORD'
PEDIDOS_DB_HOST='$PEDIDOS_DB_HOST'
PEDIDOS_DB_PORT='$PEDIDOS_DB_PORT'
EOF
chmod 600 /etc/pedidos-respaldo.env

cat > /etc/cron.d/pedidos-respaldo <<'EOF'
SHELL=/bin/sh
PATH=/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
0 3 * * * root /app/scripts/respaldo.sh >> /var/log/pedidos-respaldo.log 2>&1
EOF
chmod 644 /etc/cron.d/pedidos-respaldo
touch /var/log/pedidos-respaldo.log

cron

echo "Aplicando migraciones..."
runuser -u pedidos -- python manage.py migrate --noinput

echo "Iniciando la aplicación..."
runuser -u pedidos -- "$@" &
APP_PID=$!

terminar() {
  echo "Deteniendo la aplicación..."
  kill -TERM "$APP_PID" >/dev/null 2>&1 || true
  wait "$APP_PID" >/dev/null 2>&1 || true
  echo "Deteniendo MariaDB..."
  mysqladmin --protocol=socket -uroot shutdown >/dev/null 2>&1 || true
  exit 0
}
trap terminar TERM INT

set +e
wait "$APP_PID"
ESTADO=$?
set -e
mysqladmin --protocol=socket -uroot shutdown >/dev/null 2>&1 || true
exit "$ESTADO"
