# Constitución

## Principios base (no modificar)
1. Privacidad primero. Ningún dato real de personas (pacientes, personal, visitantes, proveedores) ni información sensible de la institución en prompts, specs, tests, fixtures ni capturas. Credenciales fuera del repositorio y del contexto del agente.
2. La spec manda. Los cambios se hacen primero en la spec, luego en el plan y las tareas, y al final en el código.
3. Tests primero. Ninguna tarea se da por hecha sin pruebas en verde.
4. Trazabilidad y auditoría. Todo requisito tiene tareas y tests, y las acciones sensibles quedan registradas (quién, qué y cuándo).
5. Simplicidad. Usar lo que ya trae el stack antes de escribir código propio. Ninguna dependencia nueva sin aprobación.
6. Aprobación humana. Una persona aprueba cada etapa y cada commit. El agente no despliega ni toca producción.

## Principios del proyecto
1. El pedido pertenece al servicio. La persona que lo carga no se registra: el pedido se identifica por servicio, fecha y hora.
2. Todo cambio se hace primero en la spec. Lo que no está en la spec vigente no se implementa.
3. Los pedidos guardados son inmutables: no se editan ni se eliminan.
4. El catálogo se reemplaza en forma atómica: una importación fallida nunca deja el catálogo vacío ni incompleto.
5. En pruebas, fixtures y capturas solo hay datos ficticios. El sistema no trata datos de salud ni datos de personas más allá del usuario, su nombre y su servicio.
6. Simplicidad operativa: servicios `web` y `db` separados con Docker Compose, respaldo diario desde el host y ninguna dependencia nueva sin aprobación.
