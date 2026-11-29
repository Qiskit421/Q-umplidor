# Q-umplidor — Release notes

Q-umplidor es un gestor de trabajos para Linux. Esta versión permite ejecutar procesos desde una consola local o un cliente de red, administrar una cola persistente y consultar el estado, la salida y los errores de los trabajos.

## Funciones incluidas

- **Ejecución local.** Ejecuta trabajos en primer y segundo plano. Asigna un ID a los trabajos en segundo plano y permite listarlos, consultar su estado y código de salida, y cancelarlos.
- **Cola de trabajos.** Limita la concurrencia según la configuración y rechaza nuevos trabajos cuando la cola se llena. Muestra estados y tiempos, guarda stdout y stderr por separado y permite cancelar trabajos en espera o en ejecución.
- **Persistencia y recuperación.** Guarda metadatos y eventos en disco. Al reiniciar, retoma los trabajos en espera y marca como interrumpidos los que estaban activos.
- **Operación por red.** El cliente se conecta por IP o descubre el servidor en la red local. Tras autenticarse, puede enviar, consultar, listar y cancelar trabajos, y recuperar su salida. El servidor atiende a varios clientes, reconstruye mensajes fragmentados y registra sus desconexiones tras la autenticación.

## Cómo ejecutar y verificar esta versión

Usa Linux o WSL 2 con Bash, Git y Python 3.10 o posterior. El programa usa la biblioteca estándar de Python.

1. Clona el [repositorio](https://github.com/Qiskit421/Q-umplidor) y selecciona el tag publicado con `git switch --detach <tag-de-la-version>`.
2. Desde la raíz del repositorio, ejecuta `bash validar.sh` con Q-umplidor cerrado y los puertos TCP 5000 y 5100 libres. Corre todas las pruebas y deja el resultado PASS/FAIL de cada caso en `verif/results/FINAL-<fecha>/resumen.md` ([plan de verificación](../../verif/verification-plan/plan-de-verificacion.md)). `bash construir.sh --completo` sigue disponible como comprobación rápida. La comprobación incluye pruebas unitarias, de consola y de red. Para conservar la evidencia formal, ejecuta la prueba en un clon limpio, ya que el script de red reemplaza los resultados del mismo día.
3. Para probar la consola local, ejecuta `python3 src/main.py`. Usa `queue sleep 10` y luego `queue` para consultar el trabajo. Ejecuta `salir` antes de arrancar el servidor en ese mismo clon.
4. Para probar la operación remota, ejecuta `python3 src/servidor.py` en una terminal dentro de una red de confianza. Desde otra terminal, ejecuta `python3 src/cliente.py` para descubrir el servidor o `python3 src/cliente.py <IP-del-servidor>` para conectarte directamente. Introduce la clave que muestra el servidor, envía `queue sleep 30` desde el cliente y ejecuta `queue` en el servidor. Comprueba que se muestra el ID devuelto al cliente.

## Limitaciones y defectos conocidos

La lista completa, con severidad, impacto y cómo evitar cada uno, está en
[defectos-y-limitaciones.md](defectos-y-limitaciones.md). Lo más importante:

- **Seguridad del canal.** TCP sin cifrar y una clave compartida por arranque, sin bloqueo por IP entre conexiones. Úsalo solo en localhost, una LAN de confianza o una VPN. El filtro `Q_REDES_PERMITIDAS` y la validación de `Q_INTERFAZ` impiden exponerlo a Internet.
- **Cola compartida.** Todos los clientes autenticados ven y pueden cancelar todos los trabajos; no hay usuarios.
- **Trabajos fuera de la cola** (`sleep N &`, `ejecutar ... &`). No cuentan para el límite, no se guardan y no se recuperan. Usa `queue` para lo que importe.
- **Salidas grandes por red.** Se recortan a 1 MiB con aviso; el archivo completo queda en el servidor.
- **Documentación.** La sección de la cola de la guía de usuario todavía dice `cancelar ID`; el comando correcto para la cola es `queue cancelar ID` (defecto D-01).
- **Entorno.** Linux o WSL 2. En WSL 2, la LAN necesita `networkingMode=mirrored` o Tailscale dentro de WSL.

## Protocolo de red

Esta versión usa el protocolo **`q-umplidor` 1.0** ([especificación](../technical-guide/Protocolo.md), ADR-0011): el servidor saluda con su versión, el cliente manda la suya con la clave y los errores llevan un código estable. No es compatible con los clientes de antes del 29/11/2026: usa el `cliente.py` de esta misma versión.

## Documentación y evidencia

- [Construcción y pruebas](../technical-guide/Construccion.md)
- [Arquitectura y protocolo](../technical-guide/Arquitectura.md)
- [Matriz de trazabilidad](../../verif/verification-plan/matriz-trazabilidad.md)
- [Evidencia de operación local y remota](../../verif/results/Evidencia-de-operacion-local-y-remota.md)
- [Resultados de las pruebas de red TC-028 a TC-037](../../verif/results/TC-028-037-20261125/salida_consola.txt)
- [Resultados finales PASS/FAIL](../../verif/results/resultados-finales.md)
- [Plan de verificación](../../verif/verification-plan/plan-de-verificacion.md)
- [Decisiones de arquitectura (ADR)](../decisions/README.md)
- [Defectos y limitaciones conocidos](defectos-y-limitaciones.md)
