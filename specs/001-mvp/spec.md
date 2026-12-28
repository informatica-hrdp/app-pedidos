# Spec 001 — MVP: Pedidos de insumos por servicio

Estado: borrador para clarificación (Etapa 2)
Fecha: 2026-11-03
Origen: `docs/notas-requisitos.md`
Revisión: `spec-lint` aplicado el 2026-11-03 (44 RF, 12 RNF)
Enmienda aplicada el 2026-12-16: remitente y proveedor SMTP configurables en el entorno; sin cambios en el flujo de recuperación de clave.
Enmienda aplicada el 2026-12-17: encabezado del PDF sin bloque de calidad y con la leyenda de Compras en 12 pt en la esquina superior derecha.

## 1. Contexto y problema

Los servicios de la institución necesitan pedir insumos al área de Compras. Hoy lo hacen con una aplicación heredada (Visual FoxPro 6) que ya no es compatible con los programas actuales y que obliga a trabajar desde una sola máquina.

El resultado esperado es que **cualquier servicio pueda cargar su pedido desde su propia computadora**, que **Compras reciba todos los pedidos en un solo lugar** y que la información salga **lista para usar en Excel o PDF**, sin pérdidas ni duplicados.

Criterios de éxito declarados por el Solicitante:
1. Cualquier servicio carga su pedido sin depender de una sola máquina.
2. El Excel y el PDF salen listos para usar.
3. No se pierden ni se duplican pedidos.

## 2. Usuarios y roles

| Rol | Quién es | Qué puede hacer |
|-----|----------|-----------------|
| Administrador | Persona responsable de mantener usuarios y servicios | Crear, habilitar y deshabilitar usuarios, y asignarles un servicio |
| Servicio | Persona que trabaja en uno de los ~15 servicios | Cargar pedidos y consultar, ver y exportar únicamente los pedidos de su servicio |
| Compras | Personal del área de Compras | Cargar pedidos eligiendo el servicio destinatario; consultar, ver y exportar los pedidos de todos los servicios; importar el catálogo de insumos |

Reglas de identidad:
- Cada persona que ingresa tiene un usuario, un correo electrónico y un servicio asignado.
- Las personas pueden cambiar de servicio con el tiempo.
- **El pedido pertenece al servicio**, no a la persona.
- El alta, la baja y el cambio de servicio se administran desde el panel de administración, restringido al rol Administrador.
- El correo electrónico se usa para recuperar la clave; el sistema no envía otros avisos automáticos.

## 3. Alcance

- Inicio de sesión con usuario y clave.
- Recuperación de clave por correo electrónico mediante enlace de restablecimiento.
- Carga de un pedido con: servicio automático (o elegido por Compras), "Solicita" opcional, necesidad obligatoria, observación opcional y fecha.
- Búsqueda de insumos sobre el catálogo con selección y carga de cantidad.
- Detección de pedido duplicado dentro de 48 horas, con aviso y confirmación de la persona.
- Guardado atómico del pedido y su detalle.
- Consulta de pedidos por rango de fechas, servicio y necesidad.
- Vista de detalle de un pedido.
- Exportación de un pedido a Excel con el modelo de cotización (datos de proveedor y precios vacíos).
- Exportación de un pedido a PDF con el formato institucional del modelo FG-68.
- Exportación del resultado de una consulta a Excel.
- Importación del catálogo de insumos desde un archivo Excel del SIDICO, exclusiva de Compras, con reemplazo total y atómico.
- Uso desde computadora, celular y tablet, dentro de la red interna.

## 4. Fuera de alcance

- Seguimiento de **estado** del pedido (aprobado, comprado, entregado, etc.). Queda como posible mejora futura.
- Editar o eliminar pedidos ya guardados.
- Notificaciones por correo o avisos automáticos a Compras. La única comunicación por correo es el restablecimiento de clave solicitado por la propia persona usuaria.
- Integración automática con otros sistemas: el intercambio es por Excel y PDF.
- Aplicación nativa para celular (se usa el navegador).
- Manejo de stock y de órdenes de compra. El sistema no registra ni calcula precios ni datos de proveedores: el Excel de cotización los incluye vacíos para que Compras los complete fuera del sistema.
- Registro de qué persona cargó cada pedido.
- Inicio de sesión único (SSO) o integración con Active Directory.

## 5. Requisitos funcionales (RF)

### Acceso

- **RF-01:** EL SISTEMA exigirá usuario y clave para acceder a cualquier función, salvo la pantalla de inicio de sesión y las pantallas de recuperación de clave.
- **RF-02:** SI las credenciales son inválidas o el usuario está inhabilitado, ENTONCES EL SISTEMA negará el acceso y mostrará un mensaje que no distinga entre usuario inexistente y clave incorrecta.
- **RF-03:** EL SISTEMA permitirá el acceso únicamente a usuarios habilitados para el módulo de pedidos.
- **RF-04:** CUANDO la persona cierre sesión, EL SISTEMA cerrará la sesión y volverá a la pantalla de inicio de sesión.
- **RF-05:** SI una persona sin sesión intenta acceder a una función, ENTONCES EL SISTEMA la enviará al inicio de sesión o negará la operación, según se trate de una pantalla o de una operación de datos.

### Recuperación de clave

- **RF-47:** CUANDO una persona solicite restablecer su clave e indique un correo electrónico, EL SISTEMA enviará a esa dirección un enlace de un solo uso para definir una clave nueva, si existe un usuario activo con ese correo.
- **RF-48:** SI el correo indicado no corresponde a un usuario activo, ENTONCES EL SISTEMA mostrará el mismo mensaje genérico que en el caso exitoso, sin revelar si el correo está registrado.
- **RF-49:** CUANDO la persona abra un enlace de restablecimiento válido y no vencido, EL SISTEMA le permitirá definir una clave nueva y luego iniciar sesión con ella.
- **RF-50:** SI el enlace de restablecimiento es inválido, ya fue usado o está vencido, ENTONCES EL SISTEMA rechazará el cambio e indicará que solicite uno nuevo.
- **RF-51:** SI se intenta crear o modificar un usuario sin correo electrónico, ENTONCES EL SISTEMA rechazará el cambio e indicará que el correo es obligatorio.

### Carga del pedido

- **RF-06:** EL SISTEMA asignará automáticamente al pedido el servicio de la persona autenticada cuando su rol sea Servicio, sin permitir modificarlo.
- **RF-07:** EL SISTEMA permitirá registrar un pedido con una necesidad obligatoria, un "Solicita" opcional, una observación opcional y la fecha del día.
- **RF-08:** EL SISTEMA aceptará una sola necesidad por pedido, elegida entre estos valores: Prioridad Baja, Prioridad Media, Urgente, Inmediatamente, Por Receta y Por Licitación.
- **RF-09:** EL SISTEMA permitirá buscar insumos del catálogo por texto (descripción o nombre solicitado) o por código.
- **RF-10:** CUANDO la búsqueda devuelva resultados, EL SISTEMA mostrará por cada insumo su código, su descripción y su presentación.
- **RF-11:** SI la búsqueda no encuentra insumos, ENTONCES EL SISTEMA informará que no hay resultados, sin mostrar un error.
- **RF-12:** CUANDO la persona seleccione un insumo, EL SISTEMA solicitará la cantidad antes de incorporarlo al detalle del pedido.
- **RF-13:** EL SISTEMA permitirá quitar un insumo del detalle antes de guardar.
- **RF-14:** SI el pedido no tiene al menos un insumo, ENTONCES EL SISTEMA impedirá guardarlo y avisará el motivo.
- **RF-15:** SI alguna cantidad es menor o igual a cero o no es un número válido, ENTONCES EL SISTEMA impedirá guardarlo y avisará el motivo.
- **RF-16:** SI la necesidad no está seleccionada, ENTONCES EL SISTEMA impedirá guardarlo y avisará el motivo.
- **RF-17:** SI la persona autenticada tiene el rol Servicio y no tiene un servicio asignado, ENTONCES EL SISTEMA le impedirá cargar pedidos y le informará que debe contactar a quien administra los usuarios.
- **RF-18:** CUANDO ya exista un pedido del mismo servicio con los mismos insumos y las mismas cantidades dentro de las últimas 48 horas, EL SISTEMA advertirá antes de guardar y solicitará confirmación.
- **RF-19:** CUANDO la persona cancele tras la advertencia de duplicado, EL SISTEMA no guardará el pedido.
- **RF-20:** CUANDO se reciba el mismo pedido más de una vez dentro de los 5 segundos, EL SISTEMA guardará un solo pedido.
- **RF-21:** EL SISTEMA guardará el pedido y su detalle como una sola operación: o se guarda completo o no se guarda nada.
- **RF-22:** SI el guardado falla, ENTONCES EL SISTEMA informará que el pedido no se guardó y no dejará registro parcial.
- **RF-23:** EL SISTEMA no permitirá editar un pedido guardado.
- **RF-24:** EL SISTEMA no permitirá eliminar un pedido guardado.
- **RF-25:** EL SISTEMA registrará en cada pedido el servicio, la fecha y la hora de carga.
- **RF-26:** MIENTRAS una persona cambie de servicio, EL SISTEMA conservará los pedidos anteriores asociados al servicio original.
- **RF-45:** CUANDO la persona guarde un pedido, EL SISTEMA guardará el pedido, abrirá su PDF con el formato FG-68 en una ventana nueva para descargarlo o imprimirlo, y dejará la ventana de carga con un formulario vacío y un aviso de pedido guardado, lista para cargar otro pedido.
- **RF-46:** SI el pedido no se guarda por una validación, un error o un aviso de duplicado sin confirmar, ENTONCES EL SISTEMA no abrirá la ventana nueva y conservará los datos cargados en el formulario.

### Consulta, detalle y exportación

- **RF-27:** EL SISTEMA permitirá consultar pedidos filtrando por rango de fechas, servicio y necesidad.
- **RF-28:** MIENTRAS la persona pertenezca a un servicio, EL SISTEMA le mostrará únicamente los pedidos de ese servicio.
- **RF-29:** DONDE la persona tenga el rol de Compras, EL SISTEMA le mostrará los pedidos de todos los servicios y le permitirá filtrar por servicio.
- **RF-30:** EL SISTEMA permitirá ver el detalle de un pedido con sus datos generales y sus insumos.
- **RF-31:** EL SISTEMA permitirá exportar un pedido individual a Excel con el modelo de cotización, dejando vacíos los campos de proveedor, CUIT, domicilio, teléfono, email, precio unitario, precio total y total.
- **RF-32:** EL SISTEMA permitirá exportar un pedido individual a PDF con número de pedido, fecha, hora, servicio, solicitante, necesidad, tabla con renglón, código, descripción, unidad, presentación, marca (vacía) y cantidad, observación y líneas de firma.
- **RF-54:** EL SISTEMA mostrará en la esquina superior derecha del PDF la leyenda "Sistema de Gestión de Compras" con tamaño de 12 pt.
- **RF-55:** EL SISTEMA omitirá en el PDF el bloque "Sistema de Gestión de Calidad", incluido su código FG-68, su revisión y su fecha de revisión.
- **RF-56:** EL SISTEMA no mostrará la leyenda "Sistema de Gestión de Compras" debajo del logo del PDF.
- **RF-33:** EL SISTEMA permitirá exportar a Excel el resultado de una consulta, con los mismos datos que muestra el listado.
- **RF-34:** SI la persona intenta ver o exportar un pedido de un servicio distinto al suyo y no tiene el rol de Compras, ENTONCES EL SISTEMA negará la operación.
- **RF-35:** SI el pedido solicitado no existe, ENTONCES EL SISTEMA informará que no se encontró.

### Catálogo de insumos

- **RF-36:** DONDE la persona tenga el rol de Compras, EL SISTEMA permitirá importar el catálogo de insumos desde un archivo Excel del SIDICO.
- **RF-37:** CUANDO la importación sea válida, EL SISTEMA reemplazará el catálogo completo con el contenido del archivo.
- **RF-38:** SI el archivo no tiene el formato esperado o la importación falla, ENTONCES EL SISTEMA rechazará la operación, conservará el catálogo anterior y avisará el motivo.
- **RF-39:** SI una persona sin el rol de Compras intenta importar el catálogo, ENTONCES EL SISTEMA negará la operación.
- **RF-40:** MIENTRAS el catálogo esté vacío, EL SISTEMA informará que no hay insumos disponibles al buscar.
- **RF-52:** SI el archivo del SIDICO contiene un precio de referencia cuyo valor absoluto supera 9.999.999.999,99, ENTONCES EL SISTEMA rechazará la importación sin modificar el catálogo vigente.
- **RF-53:** CUANDO EL SISTEMA rechace una importación por precio de referencia fuera de rango, EL SISTEMA informará el número de fila y el código de insumo.

### Administración

- **RF-41:** DONDE la persona tenga el rol Administrador, EL SISTEMA permitirá crear, habilitar, deshabilitar usuarios, asignarles un servicio y registrar su correo electrónico.
- **RF-42:** SI una persona sin rol Administrador intenta acceder a la administración, ENTONCES EL SISTEMA negará el acceso.

### Ajustes de la revisión del plan

- **RF-43:** DONDE la persona tenga el rol Compras, EL SISTEMA le permitirá elegir el servicio destinatario al cargar un pedido.
- **RF-44:** CUANDO la persona agregue un insumo, EL SISTEMA le permitirá registrar una observación opcional por insumo, que se muestra junto a la descripción en pantalla y en las exportaciones.

### Manual de uso

- **RF-57:** EL SISTEMA mostrará «Manual de uso» en el lado derecho del pie de página de las pantallas con menú, en lugar de «Pedidos de insumos».
- **RF-58:** CUANDO la persona haga clic en «Manual de uso», EL SISTEMA abrirá el manual de usuario en formato PDF.
- **RF-59:** EL SISTEMA dispondrá del manual de usuario en formatos Word y PDF con capturas reales de las pantallas de la aplicación, el logo del hospital y datos ficticios, que cubra cómo hacer un pedido, cómo consultar un pedido, cómo importar insumos y cómo administrar las claves desde el rol Administrador.

## 6. Requisitos no funcionales (RNF)

- **RNF-01 (seguridad y permisos):** toda función requiere sesión activa; solo Compras importa el catálogo y consulta todos los servicios. Verificable con pruebas de acceso por rol.
- **RNF-02 (credenciales):** las claves se almacenan con un mecanismo de hash irreversible y nunca se muestran ni se registran en claro. Verificable inspeccionando el almacenamiento y los registros.
- **RNF-03 (mensajes de error):** los mensajes al usuario no revelan detalles internos (consultas, rutas, trazas). Verificable provocando errores controlados.
- **RNF-04 (perímetro):** el sistema es accesible solo desde la red interna de la institución. Verificable desde fuera de la red.
- **RNF-05 (dispositivos):** las pantallas son usables en computadora, tablet y celular, sin desplazamiento horizontal en las tareas principales (iniciar sesión, cargar pedido, consultar). Verificable en los tres tamaños.
- **RNF-06 (rendimiento):** la búsqueda de insumos devuelve resultados en menos de 1 segundo con el volumen declarado (~15 servicios, más de 7 pedidos por día, catálogo del SIDICO). Verificable con medición repetida.
- **RNF-07 (integridad):** ningún pedido queda guardado parcialmente ante un corte de conexión o un error de la base. Verificable interrumpiendo el guardado.
- **RNF-08 (exportaciones):** el Excel de un pedido replica el modelo de cotización (encabezado con número, fecha, necesidad y depósito; detalle con renglón, código-subinsumo, insumo, presentación/unidad, marca y cantidad; totales y bloques de proveedor vacíos) y el PDF replica el formato institucional FG-68 descrito en RF-32, RF-54, RF-55 y RF-56. Ambos se abren sin errores y son legibles. Verificable abriendo los archivos generados y comparándolos con los modelos de `docs/formatos/`.
- **RNF-09 (auditoría):** el sistema registra los inicios de sesión (exitosos y fallidos) y cada importación de catálogo con fecha, hora y usuario. La creación de pedidos se identifica por servicio, fecha y hora, según lo acordado con el Solicitante. Verificable consultando el registro.
- **RNF-10 (disponibilidad):** el sistema está disponible las 24 horas, todos los días; una caída del catálogo o de una exportación no impide consultar los pedidos existentes. Verificable con pruebas de falla controlada y con el registro de disponibilidad.
- **RNF-11 (fechas):** las fechas se muestran en formato día/mes/año y las horas en formato de 24 horas, en la zona horaria de la institución. Verificable en pantalla y en las exportaciones.
- **RNF-12 (auditoría de administración):** las altas, bajas, habilitaciones y cambios de servicio de usuarios quedan registrados con usuario, fecha y hora. Verificable consultando el registro de la administración.
- **RNF-13 (duración de sesión):** el sistema cerrará la sesión a las 8 horas de su inicio, aunque la persona continúe usando el sistema. Verificable iniciando sesión y simulando el paso de 8 horas.
- **RNF-14 (IP auditada):** el sistema registrará en cada intento de ingreso, exitoso o fallido, la dirección IP de origen de la persona y no la del servicio que publica la aplicación. Verificable comparando el registro con la IP de la máquina de origen.
- **RNF-15 (límite de intentos):** SI una misma dirección IP acumula 10 intentos de ingreso fallidos en 15 minutos, ENTONCES el sistema rechazará nuevos intentos desde esa IP durante 15 minutos con un mensaje genérico. Un ingreso exitoso reinicia el conteo y los intentos rechazados durante el bloqueo no lo extienden. Verificable intentando ingresar antes, durante y después del bloqueo.
- **RNF-16 (recuperación de clave):** el enlace de restablecimiento vence a 1 hora y es de un solo uso. Las claves y los enlaces no se registran en logs ni se muestran en claro. Verificable usando un enlace vencido/usado y revisando logs.
- **RNF-17 (correo):** el envío de correo usa SMTP configurado por variables de entorno (host, puerto, cifrado, remitente, autenticación); las credenciales no se versionan. El servidor es `smtp.gmail.com:587` con STARTTLS y autenticación mediante contraseña de aplicación; la dirección del remitente se define en el entorno y no se fija en la spec. La clave de correo se carga como secreto. Verificable con envío de prueba en entorno controlado.

## 7. Casos límite

| # | Situación | Comportamiento esperado | RF |
|---|-----------|-------------------------|----|
| CL-01 | Se hace doble clic en "Guardar" | Se guarda un solo pedido | RF-20 |
| CL-02 | Pedido idéntico a las 47 h | Se advierte y se pide confirmación | RF-18 |
| CL-03 | Pedido idéntico a las 49 h | Se guarda sin advertencia | RF-18 |
| CL-04 | Pedido sin insumos | Se impide guardar y se avisa | RF-14 |
| CL-05 | Cantidad 0, negativa o vacía | Se impide guardar y se avisa | RF-15 |
| CL-06 | Necesidad sin seleccionar | Se impide guardar y se avisa | RF-16 |
| CL-07 | Se corta la conexión al guardar | No queda pedido parcial; se avisa | RF-21, RF-22 |
| CL-08 | Archivo del SIDICO sin las columnas esperadas | Se rechaza, se conserva el catálogo anterior y se avisa | RF-38 |
| CL-09 | Importación interrumpida a mitad | Se conserva el catálogo anterior | RF-38 |
| CL-10 | Búsqueda sin resultados o texto vacío | Se informa que no hay resultados, sin error | RF-11 |
| CL-11 | Catálogo vacío | Se informa que no hay insumos disponibles | RF-40 |
| CL-12 | Persona sin servicio asignado | No puede cargar pedidos; se le informa que contacte a quien administra los usuarios | RF-17 |
| CL-13 | Persona que cambia de servicio | Ve el historial del servicio al que pertenece ahora; los pedidos anteriores siguen perteneciendo a su servicio original | RF-26, RF-28 |
| CL-14 | Se consulta por identificador un pedido de otro servicio sin rol de Compras | Se niega la operación | RF-34 |
| CL-15 | Se exporta un pedido inexistente | Se informa que no se encontró | RF-35 |
| CL-16 | Se intenta importar el catálogo sin rol de Compras | Se niega la operación | RF-39 |
| CL-17 | Doble clic en "Guardar" | Se guarda un solo pedido y se muestra su PDF | RF-20, RF-45 |
| CL-18 | Se guarda el pedido y se cierra la ventana del PDF | La ventana de carga quedó vacía, con el aviso de pedido guardado, y permite cargar otro pedido | RF-45 |
| CL-19 | El pedido no se guarda por validación o error, o hay un duplicado sin confirmar | No se abre ninguna ventana nueva y los datos del formulario se conservan | RF-46 |
| CL-20 | Una IP acumula 10 fallos de ingreso en 15 minutos | Los intentos siguientes desde esa IP se rechazan durante 15 minutos; los rechazados no extienden el bloqueo | RNF-15 |
| CL-21 | Hay un ingreso exitoso antes de llegar a 10 fallos | El conteo de fallos de esa IP se reinicia | RNF-15 |
| CL-22 | La solicitud llega a través del servicio que publica la aplicación | La auditoría registra la IP de origen de la persona, no la del servicio | RNF-14 |
| CL-23 | La sesión alcanza las 8 horas | La sesión se cierra y la persona vuelve al inicio de sesión | RNF-13 |
| CL-24 | Solicita recuperación con correo de un usuario activo | Recibe un enlace y puede definir una clave nueva e iniciar sesión | RF-47, RF-49, RNF-16 |
| CL-25 | Solicita recuperación con correo no registrado | Ve el mismo mensaje genérico; no se revela si el correo existe | RF-48 |
| CL-26 | Abre enlace vencido (>1 h) o ya usado | Se rechaza el cambio y se indica solicitar uno nuevo | RF-50, RNF-16 |
| CL-27 | Usuario existente sin correo cargado | No puede recuperar por correo hasta que el Administrador le registre un correo; el login normal sigue funcionando | RF-47, RF-51 |
| CL-28 | El Administrador intenta guardar un usuario sin correo | Se rechaza el cambio y se indica que el correo es obligatorio | RF-51 |
| CL-29 | Archivo del SIDICO con precio de referencia de valor absoluto mayor a 9.999.999.999,99 | Se rechaza, se conserva el catálogo anterior y el aviso indica la fila y el código del insumo | RF-52, RF-53 |
| CL-30 | Se abre «Manual de uso» desde el pie de página o desde el menú en celular | Se abre el mismo manual en PDF, sin datos reales de personas | RF-57, RF-58 |

## 8. Criterios de aceptación

- **CA-01:** Una persona de un servicio inicia sesión, carga un pedido con dos insumos y lo guarda; Compras lo ve en la consulta de todos los servicios.
- **CA-02:** Una persona de un servicio no puede ver ni exportar un pedido de otro servicio.
- **CA-03:** Un pedido sin insumos, con cantidad 0 o sin necesidad no se guarda y muestra el motivo.
- **CA-04:** Un pedido idéntico del mismo servicio dentro de 48 h muestra advertencia; al cancelar no se guarda y al confirmar se guarda.
- **CA-05:** Un pedido idéntico a las 49 h se guarda sin advertencia.
- **CA-06:** Un pedido guardado no ofrece acciones de edición ni borrado.
- **CA-07:** El Excel y el PDF de un pedido se abren y contienen los datos del encabezado y todos los insumos con sus cantidades.
- **CA-08:** La exportación de una consulta contiene exactamente los pedidos que muestra la pantalla.
- **CA-09:** Compras importa un archivo válido y el catálogo queda reemplazado; una búsqueda encuentra los insumos nuevos.
- **CA-10:** Compras importa un archivo inválido y el catálogo anterior sigue disponible.
- **CA-11:** Una persona sin rol de Compras no accede a la importación de catálogo.
- **CA-12:** Un corte de conexión durante el guardado no deja pedido ni detalle parcial.
- **CA-13:** Las tareas principales se completan en computadora, tablet y celular sin desplazamiento horizontal.
- **CA-14:** La búsqueda de insumos responde en menos de 1 segundo en condiciones normales de uso.
- **CA-15:** Una búsqueda sin resultados muestra "sin resultados" y no un mensaje de error.
- **CA-16:** Una persona sin servicio asignado no puede cargar pedidos y recibe la indicación de contactar a quien administra los usuarios.
- **CA-17:** Un doble clic en "Guardar" produce un solo pedido.
- **CA-18:** El Excel de un pedido sigue el modelo de cotización y los campos de proveedor y precios aparecen vacíos.
- **CA-19:** El PDF de un pedido sigue el formato institucional FG-68, con logo, columna "Marca" vacía y líneas de firma; la leyenda "Sistema de Gestión de Compras" aparece en 12 pt en la esquina superior derecha y no muestra el nombre de la institución.
- **CA-20:** Si "Solicita" está vacío, el campo aparece en blanco en el Excel y en el PDF; si tiene valor, se muestra.
- **CA-21:** Un administrador crea un usuario, le asigna un servicio y ese usuario puede cargar pedidos; un usuario común no accede a la administración.
- **CA-22:** Un usuario de Compras carga un pedido para un servicio elegido y el pedido queda asociado a ese servicio.
- **CA-23:** Al guardar un pedido, su PDF FG-68 se abre en una ventana nueva y desde ahí se puede descargar o imprimir; la ventana original queda con el formulario vacío y el aviso de pedido guardado, lista para cargar otro pedido.
- **CA-24:** Una sesión se cierra automáticamente a las 8 horas de su inicio.
- **CA-25:** Detrás del servicio que publica la aplicación, la auditoría registra la IP de origen de la persona.
- **CA-26:** Al décimo fallo de ingreso desde una misma IP en 15 minutos, los intentos siguientes se rechazan durante 15 minutos; después se permite volver a intentar.
- **CA-27:** Si el pedido no se guarda por validación o error, o hay un duplicado sin confirmar, no se abre ninguna ventana nueva y los datos cargados siguen en el formulario.
- **CA-28:** Un usuario activo con correo ficticio solicita recuperar su clave; recibe un enlace, define una clave nueva y puede iniciar sesión con la nueva clave.
- **CA-29:** Al solicitar recuperación con un correo no registrado, el sistema muestra el mismo mensaje genérico que en el caso exitoso.
- **CA-30:** Un enlace de recuperación vencido o ya usado no permite cambiar la clave e indica solicitar uno nuevo.
- **CA-31:** El Administrador no puede guardar un usuario sin correo electrónico.
- **CA-32:** Compras importa un archivo con un precio de referencia fuera de rango; el catálogo anterior sigue disponible y el aviso indica la fila y el código del insumo para corregir el archivo.
- **CA-33:** con el remitente y la cuenta SMTP configurados en el entorno, una persona solicita recuperación de clave y recibe el enlace enviado desde esa dirección configurada.
- **CA-34:** Tanto el PDF que se abre al guardar un pedido como el que se exporta desde el detalle muestran "Sistema de Gestión de Compras" en 12 pt en la esquina superior derecha; ninguno muestra el bloque de calidad, su código, su revisión, su fecha de revisión ni leyenda debajo del logo.
- **CA-35:** En las pantallas con menú posteriores al ingreso, el pie de página muestra «Manual de uso» del lado derecho y ya no muestra «Pedidos de insumos» en ese lugar; al hacer clic se abre el manual en PDF. Los archivos Word y PDF del manual contienen capturas de las pantallas reales con el logo del hospital, solo datos ficticios y explican cómo hacer un pedido, consultarlo, importar insumos y administrar las claves como Administrador.

## 9. Preguntas abiertas

| # | Pregunta | Responsable | Bloquea |
|---|----------|-------------|---------|
| Q1 | **Resuelta 2026-11-03:** se mantienen los seis valores de necesidad (Prioridad Baja, Prioridad Media, Urgente, Inmediatamente, Por Receta, Por Licitación). | Solicitante | — |
| Q2 | **Resuelta 2026-11-03:** sin periodicidad fija; se importa cuando cambia el catálogo y la operación la inicia a mano una persona de Compras. | Solicitante | — |
| Q3 | **Resuelta 2026-11-03, actualizada 2026-11-06 y 2026-12-17:** el Excel replica el modelo de cotización, disponible para todos los usuarios, con proveedor y precios vacíos para que Compras los complete fuera del sistema; el PDF replica el formato institucional FG-68 con logo, leyenda "Sistema de Gestión de Compras" en 12 pt en la esquina superior derecha, sin el bloque de calidad ni leyenda debajo del logo, sin el nombre de la institución y con columna "Marca" vacía. Modelos en `docs/formatos/`. | Solicitante | — |
| Q4 | **Resuelta 2026-11-03:** se confirma el alcance. El pedido queda identificado por servicio, fecha y hora; no se registra la autoría por persona. | Solicitante | — |
| Q5 | **Resuelta 2026-11-03, actualizada 2026-11-06:** cada usuario tiene un servicio asignado en su registro y el sistema lo toma de ahí; un usuario pertenece a un solo servicio. Los cambios de servicio los realiza el rol Administrador desde el panel de administración. | Responsable técnico | - |
| Q6 | **Resuelta 2026-11-03:** si "Solicita" está vacío, el campo sale en blanco en el Excel y en el PDF; si tiene valor, se muestra. | Solicitante | — |
| Q7 | **Resuelta 2026-11-03:** el sistema debe estar disponible las 24 horas, todos los días. | Solicitante | — |
| Q8 | **Restricción declarada (2026-11-03), actualizada 2026-11-12:** el sistema se ejecuta con Docker en un servidor interno. La base MariaDB va en un contenedor separado del servicio web, con volumen persistente y respaldo diario con retención de 7 días. El ingreso se mantiene con usuario y clave definidos en el sistema; se descartó el SSO y la integración con Active Directory. | Responsable técnico | — |
