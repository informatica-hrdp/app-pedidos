# Puesta en marcha en Dokploy

Guía operativa para el Responsable técnico. El agente no ejecuta el despliegue ni toca producción.

Para el caso concreto de un servidor interno con repositorio Git privado, ver [`despliegue-servidor-interno.md`](despliegue-servidor-interno.md).

## 1. Prerrequisitos

- Dokploy con soporte para desplegar **Docker Compose**.
- Repositorio Git privado accesible desde el servidor.
- Definir el nombre interno del servicio. El despliegue definido el 2026-11-12 no usa TLS: solo red interna/VPN, sin exposición a Internet.
- Confirmar el volumen persistente de MariaDB y la carpeta del host para respaldos.
- No usar el `.env` heredado de la aplicación anterior ni copiar secretos al repositorio.

## 2. Variables de entorno

| Variable | Obligatoria | Valor |
|----------|-------------|-------|
| `DJANGO_SECRET_KEY` | Sí | Clave larga y única; guardarla como secreto en Dokploy |
| `PEDIDOS_DB_PASSWORD` | Sí | Clave del usuario de la base; solo letras, números y `._~!@#%^&*()+=:-` |
| `PEDIDOS_DB_ROOT_PASSWORD` | Sí | Clave de root de MariaDB; solo se usa al inicializar y restaurar |
| `DJANGO_ALLOWED_HOSTS` | Sí | Host interno y `localhost,127.0.0.1` para el healthcheck |
| `PEDIDOS_HTTPS` | No | `1` si Dokploy publica con TLS; `0` en red interna sin TLS |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | No | Origen `https://...` si hay proxy o TLS |
| `PEDIDOS_CONFIAR_PROXY` | No | `1` detrás del proxy inverso interno de Dokploy; `0` si `web` se publica directo |
| `PEDIDOS_DB_ENGINE` | No | `mysql` (el servicio `web` ya lo define) |
| `PEDIDOS_DB_NAME` | No | `pedidos` |
| `PEDIDOS_DB_USER` | No | `pedidos` |
| `PEDIDOS_DB_HOST` | No | `db` (el servicio `web` ya lo define) |
| `PEDIDOS_DB_PORT` | No | `3306` |
| `PEDIDOS_PUERTO` | No | `8000`; puerto del host que publica `web` |
| `DJANGO_DEBUG` | No | `0` (el servicio `web` ya lo define) |
| `EMAIL_HOST` | No | `smtp.gmail.com` |
| `EMAIL_PORT` | No | `587` |
| `EMAIL_HOST_USER` | No | `<REMITENTE_CONFIGURADO>`; cargar la dirección del buzón |
| `EMAIL_HOST_PASSWORD` | Sí (recuperación) | Contraseña de aplicación de Gmail (secreto) |
| `EMAIL_USE_TLS` | No | `1` |
| `DEFAULT_FROM_EMAIL` | No | `<REMITENTE_CONFIGURADO>`; cargar la dirección del buzón |

Generar claves de prueba o producción sin reutilizar las de desarrollo:

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

No guardar las claves en este documento ni en el repositorio.

## 3. Volúmenes, puertos y salud

| Recurso | Dónde | Uso |
|---------|-------|-----|
| Volumen de datos | `pedidos_datos_mariadb` → `/var/lib/mysql` | Base MariaDB persistente; lo define `docker-compose.yml` |
| Carpeta de respaldos | `respaldos/` en el host | Respaldos diarios comprimidos |
| Puerto web | `8000` interno | Gunicorn; Dokploy publica solo en la red interna |
| Puerto de base | Sin publicar | `db` solo existe en la red interna de Compose |
| Healthcheck de `web` | `/login` | Debe responder 200 |
| Healthcheck de `db` | `healthcheck.sh` | Debe quedar healthy antes de arrancar `web` |

No borrar ni recrear los volúmenes durante una actualización. **No ejecutar `docker compose down -v` con datos reales.**

## 4. Despliegue

1. Crear en Dokploy un servicio de tipo **Docker Compose** apuntando al repositorio privado.
2. Usar como archivo `docker-compose.yml`; no desplegar solo el `Dockerfile`.
3. Cargar las variables y secretos de la sección 2.
4. Publicar solo en la red interna; no exponer el puerto a Internet.
5. Iniciar y revisar los logs de los dos servicios:
   - `db` inicializa MariaDB y queda healthy;
   - `web` espera la base, aplica migraciones y levanta Gunicorn en `0.0.0.0:8000`;
   - el healthcheck de `web` queda saludable.

```sh
docker compose ps
docker compose logs --tail=50 db
docker compose logs --tail=50 web
```

## 5. Primer administrador

Con el nombre real del servicio o desde la terminal de Dokploy:

```sh
docker compose exec -u pedidos web python manage.py createsuperuser
docker compose exec -u pedidos web python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Después, desde `/admin/`:

- crear los servicios;
- crear los usuarios con su servicio asignado y correo electrónico (obligatorio);
- asignar los grupos `Administrador`, `Compras` o `Servicio`;
- verificar que cada usuario tenga un solo servicio y un correo.

## 6. Datos iniciales

- Importar el catálogo SIDICO real desde `/catalogo/importar` con un usuario de Compras.
- Verificar que la importación haya reemplazado el catálogo y que un archivo inválido no lo modifique.
- No cargar datos reales en pruebas, fixtures ni capturas.

## 7. Verificación funcional

- [ ] `/login` responde 200.
- [ ] Ingresa un usuario de Servicio y carga un pedido con al menos un insumo.
- [ ] Al guardar, el PDF FG-68 se abre en una ventana nueva y la pestaña original queda con el formulario vacío y el aviso "Pedido guardado".
- [ ] Un error de validación o un duplicado sin confirmar no abre la ventana nueva y conserva los datos cargados.
- [ ] Se muestra el aviso de duplicado cuando corresponde.
- [ ] El pedido aparece en la consulta y en el detalle.
- [ ] La exportación Excel abre con el modelo de cotización.
- [ ] La exportación PDF muestra el logo, la leyenda de Compras en 12 pt en la esquina superior derecha y las firmas; no muestra el bloque de calidad ni leyenda debajo del logo.
- [ ] Un usuario de Compras importa el catálogo y consulta pedidos de todos los servicios.
- [ ] Un usuario de Servicio no puede importar catálogo ni ver pedidos de otro servicio.
- [ ] Un administrador cambia el servicio de un usuario desde `/admin/`.
- [ ] Reiniciar `web` no pierde datos y el volumen de `db` sigue montado.
- [ ] La auditoría registra la IP de origen del cliente.
- [ ] Diez fallos de ingreso desde una IP bloquean los intentos siguientes durante 15 minutos.
- [ ] Una sesión de prueba se cierra a las 8 horas de su inicio.

## 8. Respaldo y restauración

El respaldo local corre en el **host** a las 03:00, no dentro del contenedor. La copia fuera del servidor la administra Dokploy a partir de los `.sql.gz` verificados:

```sh
bash scripts/respaldo-host.sh
ls -lh respaldos
gzip -t respaldos/pedidos-AAAA-MM-DD_HHMMSS.sql.gz && echo "respaldo válido"
```

Programar el cron del host:

```cron
0 3 * * * cd /ruta/a/pedidos && /usr/bin/bash scripts/respaldo-host.sh >> /var/log/pedidos-respaldo.log 2>&1
```

Si `docker compose` no lee el `.env` del proyecto, definir `PEDIDOS_COMPOSE_ENV_FILE` con la ruta del archivo de entorno.

- [ ] Respaldo manual válido.
- [ ] Tarea de cron del host programada y respaldo del día siguiente presente.
- [ ] Copia externa configurada en Dokploy desde los `.sql.gz` verificados.
- [ ] Restauración probada desde la copia externa en un entorno controlado, nunca sobre producción.

La restauración se prueba en una ventana controlada y con aprobación humana. No restaurar sobre producción sin respaldo previo y sin avisar a las personas usuarias. El detalle está en [`respaldo-restauracion.md`](respaldo-restauracion.md).

## 9. Criterio de cierre

- [ ] `db` y `web` saludables.
- [ ] Prueba funcional completa.
- [ ] Respaldo manual válido, tarea diaria en el host y copia externa administrada por Dokploy.
- [ ] Restauración probada desde la copia externa en un entorno controlado.
- [ ] Datos iniciales cargados.
- [ ] Aceptación del Solicitante.
- [ ] Versión etiquetada, por ejemplo `v1.5.0`.

## 10. Rollback

- Mantener la imagen y el tag anterior disponibles.
- No borrar el volumen `pedidos_datos_mariadb`.
- Ante un error de migración o datos, detener `web`, restaurar el último respaldo válido y volver al tag anterior.
- Registrar qué se hizo, cuándo y quién lo autorizó.
