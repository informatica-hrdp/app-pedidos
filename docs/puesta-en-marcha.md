# Puesta en marcha en Dokploy

Guía operativa para el Responsable técnico. El agente no ejecuta el despliegue ni toca producción.

Para el caso concreto de un servidor interno con repositorio Git privado, ver [`despliegue-servidor-interno.md`](despliegue-servidor-interno.md).

## 1. Prerrequisitos

- Confirmar cómo va a obtener Dokploy la imagen:
  - construyendo desde un repositorio accesible, o
  - usando una imagen publicada en un registro interno.
- Definir el nombre interno del servicio y si tendrá TLS.
- Tener a mano los volúmenes persistentes para la base y los respaldos.
- No usar el `.env` heredado de la aplicación anterior ni copiar secretos al repositorio.

## 2. Variables de entorno

| Variable | Obligatoria | Valor |
|----------|-------------|-------|
| `DJANGO_SECRET_KEY` | Sí | Clave larga y única; guardarla como secreto en Dokploy |
| `PEDIDOS_DB_PASSWORD` | Sí | Clave de la base; solo letras, números y `._~!@#%^&*()+=:-` |
| `DJANGO_ALLOWED_HOSTS` | Sí | Host interno y `localhost,127.0.0.1` para el healthcheck |
| `PEDIDOS_HTTPS` | No | `1` si Dokploy publica con TLS; `0` en red interna sin TLS |
| `PEDIDOS_CSRF_TRUSTED_ORIGINS` | No | Origen `https://...` si hay proxy o TLS |
| `PEDIDOS_DB_ENGINE` | No | `mysql` (la imagen ya lo define) |
| `PEDIDOS_DB_NAME` | No | `pedidos` |
| `PEDIDOS_DB_USER` | No | `pedidos` |
| `PEDIDOS_DB_HOST` | No | `127.0.0.1` |
| `PEDIDOS_DB_PORT` | No | `3306` |
| `DJANGO_DEBUG` | No | `0` (la imagen ya lo define) |

Generar claves de prueba o producción sin reutilizar las de desarrollo:

```sh
python -c "import secrets; print(secrets.token_urlsafe(50))"
```

No guardar las claves en este documento ni en el repositorio.

## 3. Volúmenes y puerto

| Recurso | Contenedor | Uso |
|---------|------------|-----|
| Volumen de datos | `/var/lib/mysql` | Base MariaDB persistente |
| Volumen de respaldos | `/respaldos` | Respaldos diarios comprimidos |
| Puerto | `8000` | Gunicorn; Dokploy publica solo en la red interna |
| Healthcheck | `/login` | Debe responder 200 |

No borrar ni recrear los volúmenes durante una actualización.

## 4. Despliegue

1. Crear el servicio en Dokploy con el `Dockerfile` del repositorio o con la imagen publicada.
2. Montar los dos volúmenes.
3. Cargar las variables y secretos de la sección 2.
4. Publicar solo en la red interna; no exponer el puerto a Internet.
5. Iniciar el servicio y revisar los logs de arranque:
   - inicialización de MariaDB;
   - migraciones aplicadas;
   - Gunicorn escuchando en `0.0.0.0:8000`;
   - healthcheck en estado saludable.

## 5. Primer administrador

Con el nombre real del contenedor o desde la terminal de Dokploy:

```sh
docker exec -u pedidos -it NOMBRE_CONTENEDOR python manage.py createsuperuser
docker exec -u pedidos -it NOMBRE_CONTENEDOR python manage.py shell -c "from django.contrib.auth.models import Group; from cuentas.models import Usuario; u = Usuario.objects.get(username='USUARIO'); u.groups.add(Group.objects.get(name='Administrador'))"
```

Después, desde `/admin/`:

- crear los servicios;
- crear los usuarios con su servicio asignado;
- asignar los grupos `Administrador`, `Compras` o `Servicio`;
- verificar que cada usuario tenga un solo servicio.

## 6. Datos iniciales

- Importar el catálogo SIDICO real desde `/catalogo/importar` con un usuario de Compras.
- Verificar que la importación haya reemplazado el catálogo y que el archivo inválido no lo modifique.
- No cargar datos reales en pruebas, fixtures ni capturas.

## 7. Verificación funcional

- [ ] `/login` responde 200.
- [ ] Ingresa un usuario de Servicio y carga un pedido con al menos un insumo.
- [ ] Al guardar, el PDF FG-68 se abre en una ventana nueva y la pestaña original queda con el formulario vacío y el aviso "Pedido guardado".
- [ ] Un error de validación o un duplicado sin confirmar no abre la ventana nueva y conserva los datos cargados.
- [ ] Se muestra el aviso de duplicado cuando corresponde.
- [ ] El pedido aparece en la consulta y en el detalle.
- [ ] La exportación Excel abre con el modelo de cotización.
- [ ] La exportación PDF muestra el logo, la leyenda de Compras debajo del logo, el bloque FG-68 y las firmas.
- [ ] Un usuario de Compras importa el catálogo y consulta pedidos de todos los servicios.
- [ ] Un usuario de Servicio no puede importar catálogo ni ver pedidos de otro servicio.
- [ ] Un administrador cambia el servicio de un usuario desde `/admin/`.

## 8. Respaldo y restauración

Ejecutar un respaldo manual después de la puesta en marcha:

```sh
docker exec NOMBRE_CONTENEDOR /app/scripts/respaldo.sh
docker exec NOMBRE_CONTENEDOR ls -lh /respaldos
docker exec NOMBRE_CONTENEDOR sh -c 'gzip -t /respaldos/pedidos-$(date +%F).sql.gz && echo "respaldo válido"'
docker exec NOMBRE_CONTENEDOR tail -n 20 /var/log/pedidos-respaldo.log
```

Verificar que `cron` tenga programada la tarea de las 03:00 y que el respaldo del día siguiente exista.

La restauración se prueba en una ventana controlada y con aprobación humana. No restaurar sobre producción sin respaldo previo y sin avisar a las personas usuarias.

## 9. Criterio de cierre

- [ ] Healthcheck saludable.
- [ ] Prueba funcional completa.
- [ ] Respaldo manual válido y tarea diaria verificada.
- [ ] Restauración probada en un entorno controlado.
- [ ] Datos iniciales cargados.
- [ ] Aceptación del Solicitante.
- [ ] Versión etiquetada, por ejemplo `v1.3.0`.

## 10. Rollback

- Mantener la imagen anterior disponible.
- No borrar los volúmenes.
- Ante un error de migración o datos, detener el servicio, restaurar el último respaldo válido y volver a la imagen anterior.
- Registrar qué se hizo, cuándo y quién lo autorizó.
