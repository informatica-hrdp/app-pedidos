# Sistema Hospitalario - Gestión de Pedidos de Insumos

Este documento describe los requerimientos, la arquitectura, el estado actual del proyecto y las reglas de negocio implementadas para la aplicación de Pedidos del Hospital Diego Paroissien.

## 1. Descripción General del Proyecto

Aplicación web para gestionar pedidos de insumos médicos en un entorno hospitalario. Permite a los usuarios autenticarse, crear pedidos de insumos con autocompletado en tiempo real, consultar pedidos por período y servicio, importar catálogos de insumos desde Excel (SIDICO) y exportar pedidos individuales o masivos a Excel y PDF.

## 2. Stack Tecnológico y Arquitectura

- **Backend:** Python con **Flask**.
- **Base de Datos:** MySQL (`mysql-connector-python`).
- **Procesamiento de Datos:** `pandas`, `openpyxl`.
- **Generación de PDFs:** `reportlab` con orientación horizontal (`landscape`), membrete hospitalario, header con logo del hospital, tabla de insumos con estilos de colores y pie de página con fecha de impresión.
- **Frontend:** HTML5, Tailwind CSS (vía CDN), Vanilla JavaScript (Fetch API, eventos reactivos en tiempo real).
- **Configuración:** Variables de entorno (`.env`).

## 3. Módulos Implementados

### A. Autenticación y Control de Acceso
- **Login:** `/login` (vista) y `/api/login` (API). Valida usuario/contraseña contra `t_usuarios` (soporta contraseñas con hash y migración paulatina).
- **Logout:** `/logout` — limpia la sesión del usuario.
- **Protección de rutas:** Función `login_required()` que verifica `session["user_id"]`.
- **Roles y permisos:** Se basa en la columna `APLICACIONES` (debe contener "PEDIDOS") y en el nombre de usuario (`NOMBRE == "COMPRAS"` vs usuarios de servicios normales).

### B. Menú Principal
- `/` — Redirige a `menu_compras.html` o `menu_usuario.html` según el rol.
- `/menu_compras` — Menú específico para usuarios con rol COMPRAS (hacer pedido, consultar pedidos, importar catálogo SIDICO).

> [!SECURITY]
> Todas las rutas requieren autenticación. El login es obligatorio para acceder a cualquier funcionalidad del sistema. Las rutas que manejan datos sensibles (pedidos, exportaciones, consultas) verifican la sesión del usuario y devuelven `401 No autorizado` o redirigen a `/login` si no hay sesión activa.

### C. Pedidos de Insumos (`/pedido`)
- **Datos generales del pedido:**
  - `Servicio`: Solo lectura, asignado automáticamente al usuario en sesión.
  - `Solicita`: Nombre del solicitante.
  - `Necesidad`: Prioridad (Prioridad Baja, Prioridad Media, Urgente, Inmediatamente, Por Receta, Por Licitación).
  - `Fecha`: Fecha del pedido (por defecto hoy).
  - `Observación`: Observaciones generales del encabezado.
- **Búsqueda interactiva con autocompletado en lista desplegable:**
   - Búsqueda en tiempo real mediante el evento `input` con debounce de 300 ms para evitar peticiones excesivas.
   - La lista desplegable muestra la **Descripción** y la **Presentación** en cada línea.
   - El **código** y **subins** no se muestran en la lista pero se guardan en el pedido al seleccionar.
- **Ventana modal de cantidad:**
   - Al seleccionar un insumo de la lista, se abre una **ventana modal con estilos hospitalarios** que muestra: **Código**, **Descripción**, **Presentación** y un campo para ingresar la **Cantidad**.
   - Atajos de teclado: `Escape` para cancelar, `Enter` para confirmar.
- **Detalle del pedido:**
  - Tabla dinámica con Código, SubInsumo, Descripción (con observación si aplica), Presentación, Cantidad y botón para eliminar ítem.
- **Acciones:**
  - `Guardar Pedido`: Envía encabezado y detalle a la base de datos vía `/guardar_pedido`.
  - `Excel`: Descarga el pedido en formato `.xlsx`.
  - `PDF`: Descarga el pedido en formato `.pdf` con membrete hospitalario.
  - `Nuevo Pedido`: Limpia el formulario para un nuevo registro.

### D. Consulta de Pedidos (`/consulta_pedidos`)
- Filtros por rango de fechas (desde / hasta), servicio y nivel de necesidad.
- Si el usuario es de COMPRAS, puede consultar cualquier servicio.
- Si es un usuario normal, la consulta restringe automáticamente los resultados a su propio servicio.
- Endpoint `/api/consulta_pedidos` devuelve los registros filtrados en JSON.
- Exportación de la consulta a Excel (`/exportar_consulta_excel`).

### E. Listado y Detalle General de Pedidos
- `/pedidos`: Muestra el historial completo de pedidos registrados (`templates/pedidos.html`).
- `/pedido/<id>`: Permite ver el detalle individual de un pedido existente (`templates/ver_pedido.html`).

### F. Importación de Insumos SIDICO (`/importar_insumos`)
- Carga masiva del catálogo de insumos hospitalarios desde archivos Excel exportados del sistema SIDICO (`/api/importar_insumos`).

## 4. Esquema de Base de Datos

### Tablas Principales

| Tabla | Campos Principales | Descripción |
|-------|--------------------|-------------|
| `t_usuarios` | `ID_USUARIO`, `USUARIO`, `PASSWORD`, `NOMBRE`, `ID_SERVICIO`, `APLICACIONES`, `ESTADO` | Usuarios y permisos del sistema hospitalario |
| `pedido` | `ID_PEDIDO`, `FECHA`, `HORA`, `SERVICIO`, `SOLICITA`, `NECESIDAD`, `OBSERVACION` | Encabezado de cada pedido |
| `pedido_detalle` | `ID_PEDIDO_DETA`, `ID_PEDIDO`, `CODIGO`, `SUBINS`, `DESCRIPCION`, `UNIDAD`, `PRESENTACION`, `CANTIDAD` | Ítems y cantidades solicitadas por pedido |
| `t_insumos_todo` | `ID_INSUMOS`, `INSUMO`, `SUBINS`, `DESCRIPCI`, `PRESENTACI`, `SOLICITADO`, `PRECIO_REF`, `ESTADO` | Catálogo maestro de insumos SIDICO |

## 5. Endpoints de la API

> [!NOTE]
> Todos los endpoints requieren autenticacion (sesion activa) excepto `/login` y `/api/login`. Las rutas que requieren rol especifico verifican la columna `APLICACIONES` o el nombre de usuario `COMPRAS`.

| Metodo | Ruta | Descripcion | Auth |
|--------|------|-------------|------|
| GET | `/login` | Vista de inicio de sesion | Publica |
| POST | `/api/login` | Autenticacion con verificacion de credenciales | Publica |
| GET | `/logout` | Cierre de sesion del usuario | Requerida |
| GET | `/` | Enrutamiento inicial segun rol de usuario | Requerida |
| GET | `/menu_compras` | Menu principal de Compras | Requerida |
| GET | `/pedido` | Formulario de nuevo pedido de insumos | Requerida |
| GET | `/buscar_insumos?q={texto}` | Busqueda optimizada de insumos con autocompletado | Requerida |
| POST | `/guardar_pedido` | Inserta encabezado y detalle del pedido en la base de datos | Requerida |
| GET | `/pedidos` | Listado general de todos los pedidos | Requerida |
| GET | `/pedido/<id>` | Visualizacion detallada de un pedido | Requerida |
| GET | `/consulta_pedidos` | Vista de consulta con filtros | Requerida |
| GET | `/api/consulta_pedidos` | API de consulta de pedidos filtrada | Requerida |
| GET | `/exportar_consulta_excel` | Exporta la consulta filtrada a Excel | Requerida |
| GET | `/exportar_excel/<id>` | Exporta pedido individual a Excel | Requerida |
| GET | `/exportar_pdf/<id>` | Exporta pedido individual a PDF | Requerida |
| GET | `/importar_insumos` | Vista para importacion de insumos SIDICO | Requerida |
| POST | `/api/importar_insumos` | Procesa y carga el archivo Excel de insumos en la base de datos | Requerida |

## 6. Variables de Entorno (`.env`)

| Variable | Propósito |
|----------|-----------|
| `DB_HOST` | Dirección IP o host del servidor MySQL |
| `DB_USER` | Usuario de la base de datos MySQL |
| `DB_PASS` | Contraseña de la base de datos MySQL |
| `DB_NAME` | Nombre de la base de datos (`hospital1`) |
| `DB_PORT` | Puerto de conexión MySQL (habitualmente 3306) |

> [!CAUTION]
> El archivo `.env` contiene credenciales confidenciales de la base de datos y se encuentra excluido del control de versiones mediante `.gitignore`.

## 7. Dependencias del Proyecto (`requirements.txt`)

```txt
flask==3.1.3
mysql-connector-python==26.7.0
pandas==3.0.5
openpyxl==3.1.5
reportlab==5.0.1
python-dotenv==1.2.3
Werkzeug==3.1.8
```

Para instalar las dependencias en un nuevo entorno:
```bash
pip install -r requirements.txt
```

## 8. Historial de Cambios

### v1.1 - 2026-09-23 - Proteccion de rutas y correcciones
- Agregada proteccion `login_required()` a 9 rutas que la tenian ausente:
  `/menu_compras`, `/buscar_insumos`, `/guardar_pedido`, `/pedidos`,
  `/pedido/<id>`, `/exportar_excel/<id>`, `/exportar_pdf/<id>`,
  `/api/consulta_pedidos`, `/exportar_consulta_excel`
- Corregida indentacion en funcion `exportar_pdf`
- Tabla de endpoints actualizada con columna de autenticacion
- `requirements.txt` actualizado con versiones exactas

---
*Hospital Interzonal General de Agudos "Dr. Diego Paroissien" - Módulo de Pedidos.*
