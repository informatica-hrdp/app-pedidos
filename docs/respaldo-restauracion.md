# Respaldo y restauración

## Respaldo diario

- Se ejecuta todos los días a las **03:00** de `America/Argentina/Buenos_Aires`.
- Lo programa `cron` dentro del contenedor (`/etc/cron.d/pedidos-respaldo`).
- Genera `/respaldos/pedidos-AAAA-MM-DD.sql.gz`.
- Conserva el respaldo del día y los **6 anteriores** (retención de 7 días).
- El registro queda en `/var/log/pedidos-respaldo.log`.
- Solo se respalda la base de datos. La aplicación no guarda archivos subidos: el Excel del SIDICO se procesa en memoria.

Verificación manual:

```sh
docker exec pedidos ls -lh /respaldos
docker exec pedidos tail -n 20 /var/log/pedidos-respaldo.log
docker exec pedidos sh -c 'gzip -t /respaldos/pedidos-$(date +%F).sql.gz && echo "respaldo válido"'
```

Ejecutar un respaldo fuera del horario habitual:

```sh
docker exec pedidos /app/scripts/respaldo.sh
```

## Restauración

> Los respaldos contienen datos institucionales y de usuarios. Guardarlos en un
> volumen con acceso restringido y no copiarlos a ubicaciones públicas.

1. Avisar a las personas usuarias y detener el contenedor:

   ```sh
   docker stop pedidos
   ```

2. Elegir el respaldo. Los nombres tienen el formato `pedidos-AAAA-MM-DD.sql.gz`.

3. Abrir un contenedor temporal con los mismos volúmenes, sin el arranque normal:

   ```sh
   docker run --rm -it --name pedidos-restauracion \
     -v pedidos_datos:/var/lib/mysql \
     -v pedidos_respaldos:/respaldos \
     --entrypoint sh pedidos:latest
   ```

   Reemplazar `pedidos_datos` y `pedidos_respaldos` por los nombres reales de los
   volúmenes configurados en Dokploy.

4. Dentro del contenedor temporal, iniciar MariaDB y restaurar:

   ```sh
   mysqld_safe --user=mysql --datadir=/var/lib/mysql --bind-address=127.0.0.1 &
   until mysqladmin ping --silent; do sleep 1; done
   gunzip -c /respaldos/pedidos-AAAA-MM-DD.sql.gz | mysql -uroot pedidos
   mysqladmin -uroot shutdown
   exit
   ```

   Si la base no existiera en el volumen:

   ```sh
   mysql -uroot -e "CREATE DATABASE pedidos CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
   ```

5. Iniciar el contenedor normal y verificar:

   ```sh
   docker start pedidos
   docker exec pedidos python manage.py showmigrations --plan | tail
   ```

   Ingresar al sistema, consultar los pedidos recientes y comprobar que el
   catálogo y los usuarios estén disponibles.

## Prueba de restauración realizada

- Fecha: 2026-11-06 (T22), con Docker local; no se desplegó.
- Se generó un respaldo con un insumo ficticio de prueba.
- Se eliminó el insumo y se restauró el respaldo.
- El insumo volvió a estar disponible y el contenedor conservó los datos tras
  reiniciarse y tras detenerse y volverse a iniciar.
- Se comprobó la ejecución automática de `cron` con una programación temporal
  cada minuto, que se retiró al terminar.
- Se comprobó la retención: un archivo con fecha de 8 días se eliminó y el
  respaldo del día se conservó.
- Se comprobó que un volcado con la base inaccesible termina con error y no
  reemplaza el respaldo válido.
