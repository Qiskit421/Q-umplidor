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
2. Desde la raíz del repositorio, ejecuta `bash construir.sh --completo` con Q-umplidor cerrado y el puerto TCP 5000 libre. La comprobación incluye pruebas unitarias, de consola y de red. Para conservar la evidencia formal, ejecuta la prueba en un clon limpio, ya que el script de red reemplaza los resultados del mismo día.
3. Para probar la consola local, ejecuta `python3 src/main.py`. Usa `queue sleep 10` y luego `queue` para consultar el trabajo. Ejecuta `salir` antes de arrancar el servidor en ese mismo clon.
4. Para probar la operación remota, ejecuta `python3 src/servidor.py` en una terminal dentro de una red de confianza. Desde otra terminal, ejecuta `python3 src/cliente.py` para descubrir el servidor o `python3 src/cliente.py <IP-del-servidor>` para conectarte directamente. Introduce la clave que muestra el servidor, envía `queue sleep 30` desde el cliente y ejecuta `queue` en el servidor. Comprueba que se muestra el ID devuelto al cliente.

## Limitaciones y defectos conocidos

- En la copia revisada, el servidor escucha en todas las interfaces IPv4 y usa una clave compartida. Están pendientes el filtro por IP o red y el cifrado. El protocolo está descrito en la guía técnica y aún carece de negociación de versión.
- La copia revisada todavía carece del comando `salud` y de un cierre de red coordinado con aviso a los clientes. El núcleo cuenta con liberación de recursos de los trabajos al salir.
- La cola es compartida por todos los clientes autenticados. El servidor usa un hilo por cliente y no establece un máximo de conexiones simultáneas.
- Linux o WSL 2 es el entorno de referencia para señales, grupos de procesos y comprobaciones con `/proc`.
- Algunos scripts antiguos de la cola quedaron desactualizados. `prueba_cola.sh` usa la forma anterior de cancelar trabajos de la cola y `prueba_avance02_ruy.py` se detiene con un `KeyError` en TC-020. Ambos quedan fuera de la comprobación `--completo`.

## Documentación y evidencia

- [Construcción y pruebas](../technical-guide/Construccion.md)
- [Arquitectura y protocolo](../technical-guide/Arquitectura.md)
- [Matriz de trazabilidad](../../verif/verification-plan/matriz-trazabilidad.md)
- [Evidencia de operación local y remota](../../verif/results/Evidencia-de-operacion-local-y-remota.md)
- [Resultados de las pruebas de red TC-028 a TC-037](../../verif/results/TC-028-037-20261125/salida_consola.txt)
