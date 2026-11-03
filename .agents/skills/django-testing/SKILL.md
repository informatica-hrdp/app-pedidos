---
name: django-testing
description: Úsala siempre que escribas o revises pruebas de este proyecto Django (TDD, permisos por rol, validaciones del pedido, duplicados, importación de catálogo y exportaciones).
---

# Pruebas en Django

## Regla de oro
Tests primero: escribí la prueba, vela fallar, después el código. Ninguna tarea se cierra sin la suite en verde.

## Comandos
- Suite completa: `python manage.py test`
- Una app: `python manage.py test pedidos`
- Una prueba: `python manage.py test pedidos.tests.test_pedido.PedidoTests.test_sin_insumos`
- Migraciones pendientes: `python manage.py makemigrations --check`
- Lint: `ruff check .`

## Datos de prueba
- Solo datos ficticios: `Persona Prueba 01`, `Servicio Prueba`, `Insumo Prueba`. Nunca datos reales de personas ni de la institución.
- Usá `setUpTestData` para lo que no cambia y `setUp` para lo que cada prueba modifica.
- Creá usuarios con `User.objects.create_user` y asignalos a los grupos `Administrador`, `Compras` o `Servicio`.
- Archivos Excel de prueba: generarlos en la prueba con `openpyxl` en memoria, o guardar un fixture chico con datos ficticios.
- Nunca apuntar a la base de producción ni a la base de desarrollo: Django crea su propia base de test.

## Qué probar siempre
1. **Permisos por rol:** cada vista exige sesión y el rol correcto; un usuario de Servicio no entra al catálogo ni a la administración.
2. **Autorización por objeto:** un usuario de un servicio no puede ver, exportar ni consultar por id un pedido de otro servicio; Compras sí.
3. **Validaciones del pedido:** sin insumos, cantidad 0, cantidad negativa, cantidad no numérica, necesidad vacía. Cada caso devuelve error y no guarda.
4. **Duplicados:** mismo servicio con mismos insumos y cantidades a las 47 h advierte; a las 49 h guarda sin advertir; al cancelar no guarda; al confirmar guarda.
5. **Atomicidad:** si falla la inserción del detalle, no queda el encabezado guardado.
6. **Idempotencia del guardado:** un envío repetido dentro de 5 segundos produce un solo pedido.
7. **Catálogo:** archivo válido reemplaza todo; archivo inválido conserva el catálogo anterior; importación interrumpida no deja el catálogo vacío; sin rol Compras se rechaza.
8. **Exportaciones:** el Excel trae los campos del modelo con proveedor y precios vacíos; el PDF se genera sin error y respeta el formato; "Solicita" vacío sale en blanco.
9. **Fechas:** se respetan la zona horaria y el formato acordados.

## Buenas prácticas
- Una prueba, un comportamiento. Nombre descriptivo en español: `test_pedido_sin_insumos_no_se_guarda`.
- Usá el cliente de Django (`self.client`) para las vistas; no levantes servidores externos.
- No dependas del orden de ejecución ni de datos compartidos entre pruebas.
- Evitá `sleep`: para tiempos usá fechas construidas a mano o `unittest.mock.patch` sobre el reloj.
- La suite completa debería correr en menos de un minuto.

## Cierre de tarea
1. `python manage.py test` en verde.
2. `ruff check .` sin errores.
3. `python manage.py makemigrations --check` sin cambios pendientes.
4. Revisar que no haya datos reales en pruebas, fixtures ni capturas.
