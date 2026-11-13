# Respaldo y restauración

## Respaldo diario

- Se ejecuta todos los días a las **03:00** de `America/Argentina/Buenos_Aires`.
- Lo programa el **cron del host**, no el contenedor: `bash scripts/respaldo-host.sh`.
- El script usa `docker compose exec -T db mariadb-dump`; las credenciales viven en el servicio `db` y no se escriben en el script.
- Genera `respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz` por defecto. La carpeta se puede cambiar con `PEDIDOS_RESPALDOS_DIR`.
- Conserva el respaldo del día y los **6 anteriores** (retención de 7 días). Se puede ajustar con `PEDIDOS_RETENCION_DIAS`.
- Si `docker compose` necesita un archivo de entorno distinto de `.env`, se indica con `PEDIDOS_COMPOSE_ENV_FILE`.
- El volcado se escribe primero en un archivo temporal, se comprime y recién entonces reemplaza al definitivo. Si falla la base o el volcado, no se guarda un archivo incompleto.
- Solo se respalda la base de datos. La aplicación no guarda archivos subidos: el Excel del SIDICO se procesa en memoria.
- Los respaldos contienen datos institucionales y de usuarios. La carpeta se crea con permisos `700` y los archivos con `600`; no se copian a ubicaciones públicas ni se incluyen en la imagen Docker.
- La copia fuera del servidor la administra **Dokploy** a partir de los `.sql.gz` ya verificados. No se copia el volumen de MariaDB en caliente.

Ejemplo de cron en el servidor:

```cron
0 3 * * * cd /ruta/a/pedidos && /usr/bin/bash scripts/respaldo-host.sh >> /var/log/pedidos-respaldo.log 2>&1
```

Verificación manual:

```sh
ls -lh respaldos
gzip -t respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz && echo "respaldo válido"
```

Ejecutar un respaldo fuera del horario habitual:

```sh
bash scripts/respaldo-host.sh
```

## Copia externa

- El host sigue generando y verificando el respaldo local; Dokploy no reemplaza ese paso.
- Dokploy administra la copia fuera del servidor de los `.sql.gz` ya verificados, con acceso a `respaldos/` o al almacenamiento intermedio que se configure.
- Definir frecuencia y retención de la copia externa antes de considerarla operativa.
- Probar una restauración desde la copia externa, no solo desde el archivo local.
- No copiar el volumen de MariaDB en caliente: la fuente debe ser el volcado verificado.

## Restauración

> **La restauración sobre la base real es destructiva.** Hacer primero una copia
> del estado actual si la base responde, avisar a las personas usuarias y probar
> el respaldo en una base descartable antes de tocar `pedidos`.

1. Detener el servicio web para que no haya escrituras:

   ```sh
   docker compose stop web
   ```

2. Elegir el respaldo. Los nombres tienen el formato `pedidos-AAAA-MM-DD_HHMMSS.sql.gz`.

3. Probar la restauración en una base descartable:

   ```sh
   docker compose exec -T db sh -c \
     'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root \
       -e "DROP DATABASE IF EXISTS pedidos_restauracion; \
           CREATE DATABASE pedidos_restauracion CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"'

   gunzip -c respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz | \
     docker compose exec -T db sh -c \
       'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root pedidos_restauracion'

   docker compose exec -T db sh -c \
     'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root \
       -e "SELECT COUNT(*) FROM pedidos_restauracion.pedidos_pedido;"'
   ```

4. Si la prueba es correcta, restaurar sobre la base real:

   ```sh
   docker compose exec -T db sh -c \
     'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root \
       -e "DROP DATABASE pedidos; \
           CREATE DATABASE pedidos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"'

   gunzip -c respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz | \
     docker compose exec -T db sh -c \
       'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root pedidos'
   ```

5. Iniciar el servicio web y verificar:

   ```sh
   docker compose start web
   docker compose logs --tail=30 web
   docker compose exec -T web python manage.py migrate --check
   ```

   Ingresar al sistema, consultar los pedidos recientes y comprobar que el
   catálogo y los usuarios estén disponibles.

6. Borrar la base descartable:

   ```sh
   docker compose exec -T db sh -c \
     'MYSQL_PWD="$MARIADB_ROOT_PASSWORD" mariadb --user=root \
       -e "DROP DATABASE IF EXISTS pedidos_restauracion;"'
   ```

## Prueba de restauración realizada

- Fecha: 2026-11-12 (T32), con Compose local; no se desplegó.
- Se creó un servicio ficticio `Servicio Respaldo Ficticio T32` en la base de prueba.
- Se generó un respaldo con `scripts/respaldo-host.sh`.
- Se restauró en la base descartable `pedidos_restauracion_t32` y se comprobó que el servicio ficticio volvió a estar disponible (16 tablas restauradas).
- Se comprobó que un archivo con fecha de 8 días se elimina y los respaldos del día se conservan.
- Se borraron la base descartable y el servicio ficticio al terminar. No se usaron datos reales.
- La copia externa la administra Dokploy; falta configurarla y verificarla en el servidor antes del cierre del despliegue.
