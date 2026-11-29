## CP-001 — Enviar un trabajo

- **Entrada:** `sleep 5`.
- **Resultado esperado:** aceptar el trabajo y correrlo en primer plano donde no deberia dejar ejecutar otro comando
- **Resultado obtenido** exactamente como el esperado

## CP-002 — Obtener un identificador único

- **Entrada:** escribir `sleep 200 &` 2 veces
- **Resultado esperado:** recibir un identificador diferente para cada trabajo.
- **Resultado obtenido:** aparece `ID: [1]` para el primero e `ID: [2]` para el segundo. La numeración es única dentro de la sesión; vuelve a comenzar al reiniciar.


## CP-003 — Ejecutar el trabajo como proceso separado


- **Entrada:** `sleep 200 &`.
- **Resultado esperado:** debe correr el trabajo permitiendo escribir nuevos comandos 
- **Resultado obtenido:** efectivamente despues de colocar el comando da una salida de ID y permite seguir escribiendo comandos  


## CP-004 — Consultar el estado

- **Entrada:** `estado 1`, con el trabajo `sleep 200 &` activo.
- **Resultado esperado:** mostrar el comando, el estado y el tiempo transcurrido del trabajo con ID 1.
- **Resultado obtenido:** apareció `[1] sleep 200 & -> En ejecución (5s)`.

## CP-005 — Listar trabajos

- **Entrada:** `listar`, después de crear un trabajo con `sleep 200 &`.
- **Resultado esperado:** mostrar los trabajos registrados con su ID, estado, tiempo transcurrido y comando.
- **Resultado obtenido:** se mostró el trabajo con ID 1, estado «En ejecución», tiempo transcurrido de 20 segundos y comando `sleep 200 &`.

## CP-006 — Solicitar la cancelación

- **Entrada:** `cancelar 1`, con el trabajo `sleep 200 &` activo.
- **Resultado esperado:** detener el trabajo con ID 1 y permitir seguir escribiendo comandos.
- **Resultado obtenido:** apareció `Trabajo [1] cancelado`. Al consultar `estado 1`, el trabajo apareció como «Cancelado» y el programa continuó funcionando.

## CP-007 — Obtener el código de salida

- **Entrada:** `codigo 1`, después de que el trabajo con ID 1 termine correctamente.
- **Resultado esperado:** mostrar el código de salida 0.
- **Resultado obtenido:** apareció `codigo: el trabajo [1] terminó con código de salida 0`.

## CP-008 — Manejar un comando inválido

- **Entrada:** `hola`.
- **Resultado esperado:** indicar que no existe dicho programa
- **Resultado obtenido:** apareció `hola: comando no reconocido` y el programa continuó esperando comandos.


---

# Avance 02 — Concurrencia, estados, escalamiento y recuperación (integración y robustez)

**Responsable:** Ruy Valle.

Todos los casos los ejecuta y verifica automáticamente `verif/scripts/prueba_avance02_ruy.py`. El script corre una copia de `src/` en una carpeta temporal, así que no toca `data/`. Cada caso deja su evidencia en `verif/results/<caso>-<fecha>/`:
- `entorno.txt`
- `salida_consola.txt`
- `verificacion.txt` (cada comprobación con PASS/FAIL)
- `trabajos.json`

```bash
python3 verif/scripts/prueba_avance02_ruy.py            # todos
python3 verif/scripts/prueba_avance02_ruy.py TC-025     # uno
```

> **Actualización (29/11/2026, entrega final).** Desde el PR #155 solo la cola (`queue`) aplica el límite de concurrencia, se guarda en `trabajos.json` y se recupera al reiniciar; `sleep N &` y `ejecutar ... &` quedaron fuera (matriz MT-10, MT-15). Los casos se reescribieron con `queue <comando>` y `queue cancelar <id>`, con el mismo objetivo y las mismas comprobaciones. Las entradas de abajo son las vigentes.

## TC-020 — Límite de concurrencia (RF-05)

- **Configuración:** `Q_LIMITE_CONCURRENCIA=2`
- **Entrada:** 5 × `queue sleep 2`; luego `limite 3`, `limite 0`, `limite x`
- **Resultado esperado:**
  - Nunca hay más de 2 procesos de trabajos a la vez, y sí hay 2 en paralelo; el script los cuenta con `ps` cada 50 ms.
  - Los 3 que no caben se muestran `QUEUED`.
  - Los encolados arrancan en orden de llegada cuando se libera un lugar.
  - Los 5 terminan `SUCCEEDED`.
  - `limite 3` cambia el límite en caliente.
  - `limite 0` y `limite x` se rechazan.

## TC-021 — Estados y tiempos coherentes (RF-06)

- **Configuración:** `Q_LIMITE_CONCURRENCIA=1`
- **Entrada:** `queue sleep 2` (éxito), `queue bash -c 'exit 3'` (falla), `queue sleep 30` (se cancela en cola con `queue cancelar 3`)
- **Resultado esperado:**
  - Se observan `RUNNING` y `QUEUED`.
  - Al final: `SUCCEEDED`, `FAILED` (`codigo` = 3) y `CANCELED` sin hora de inicio.
  - Para todos: envío ≤ inicio ≤ fin.
  - El trabajo que esperó registra espera ≥ 1 s.
  - Ningún trabajo queda en un estado no final.
  - `queue` muestra el tiempo de ejecución de los terminados.

## TC-022 — Escalamiento SIGTERM → SIGKILL sin huérfanos (RF-30, RF-10)

- **Configuración:** `Q_GRACIA_SIGTERM=1`
- **Entrada:**
  - `queue sleep 300` (obediente)
  - `queue` + un programa que ignora SIGTERM (terco)
  - `queue sleep 77; echo fin`
  - `queue bash -c 'sleep 88; echo x'`
  - Después se cancelan los cuatro con `queue cancelar <id>`.
- **Resultado esperado:**
  - El obediente termina con SIGTERM (`senal_final` = SIGTERM).
  - El terco espera la gracia (~1 s) y se fuerza con SIGKILL; se avisa "se forzó con SIGKILL".
  - Los 4 quedan `CANCELED`.
  - Ningún proceso de los trabajos (incluidos los `sleep` hijos de `bash`) sigue vivo.
  - `motivo_fin` y `senal_final` quedan guardados.

## TC-023 — Tiempo máximo por trabajo (RF-30)

- **Configuración:** `Q_TIEMPO_MAXIMO=2`, `Q_GRACIA_SIGTERM=1`
- **Entrada:** `queue` con el programa terco y `queue sleep 1`.
- **Resultado esperado:**
  - El terco se detiene solo, entre 2 y 4.5 s, con SIGKILL, y queda `FAILED (tiempo máximo excedido)`.
  - El `sleep 1` termina normal.
  - Se avisa en la consola.

## TC-024 — Proceso hijo terminado desde fuera (robustez)

- **Entrada:** `queue sleep 300` y `queue sleep 301`. Desde otra terminal, `kill -KILL` al primero y `kill -TERM` al segundo.
- **Resultado esperado:**
  - No quedan zombis, aunque nadie haya consultado los trabajos.
  - Ambos quedan `FAILED` con el código de su señal (`-9` y `-15` en `trabajos.json`).
  - No se reportan como `CANCELED`, porque nadie pidió cancelar.

## TC-025 — Caída abrupta (kill -9) y recuperación (RF-12, RF-13, RNF-10)

- **Configuración:** `Q_LIMITE_CONCURRENCIA=3`, `Q_GRACIA_SIGTERM=1`
- **Entrada:**
  - 3 trabajos corriendo (uno ignora SIGTERM) y 1 en cola.
  - `kill -9` a Q-umplidor; luego se vuelve a arrancar.
- **Resultado esperado:**
  - Tras la caída, los procesos de los trabajos siguen vivos con padre 1. Esto confirma que el escenario es real.
  - Al reiniciar, Q-umplidor los reconoce por su huella (pid + inicio del proceso + `boot_id`) y los detiene con el escalamiento: el terco con SIGKILL.
  - Ninguno sigue vivo.
  - Los 3 quedan `INTERRUPTED` con el motivo "recuperación: proceso huérfano detenido".
  - El de la cola se retoma y termina.
  - Los ID no se repiten.
- **Regresión de:** [INC-002](../../docs/incidents/INC-002.md).

## TC-026 — Cierre por SIGTERM / SIGHUP sin huérfanos (RF-13)

- **Entrada:** 2 trabajos corriendo (uno terco); se envía `kill -TERM` y, en otra corrida, `kill -HUP` a Q-umplidor. SIGHUP es la señal que llega al cerrar la terminal.
- **Resultado esperado:**
  - Q-umplidor sale en orden con código 128 + señal (143 con SIGTERM, 129 con SIGHUP).
  - Ningún proceso de los trabajos sigue vivo.
  - Ambos quedan `INTERRUPTED` con el motivo "cierre de Q-umplidor".
- **Regresión de:** [INC-002](../../docs/incidents/INC-002.md).

## TC-027 — Saturación de la cola con el límite lleno (RF-25, RF-05, RNF-29)

- **Configuración:** `Q_LIMITE_CONCURRENCIA=1`, `Q_CAPACIDAD_COLA=2`
- **Entrada:** 5 × `queue sleep 30` (1 corre, 2 esperan)
- **Resultado esperado:**
  - Los dos envíos que no caben se rechazan con "cola llena (2/2 en espera)".
  - Cada rechazo queda en la bitácora como `JOB_REJECTED` con el motivo.
  - Los rechazados no se registran ni consumen ID.

## CP-009 — Registrar el arranque y cierre del sistema

- **Entrada:** iniciar `python src/main.py` y salir con Ctrl+C.
- **Resultado esperado:** la bitácora registra `SYSTEM_STARTED` al arrancar y `SYSTEM_STOPPED` al cerrar, en ese orden.
- **Resultado obtenido:** `data/events.jsonl` contiene `SYSTEM_STARTED` (con el número de trabajos previos) seguido de `SYSTEM_STOPPED`.

## CP-010 — Registrar un trabajo en segundo plano

- **Entrada:** `sleep 10 &`, esperar a que termine y consultar con `listar`.
- **Resultado esperado:** la bitácora registra `JOB_STARTED` con el pid y `JOB_FINISHED` con el código de salida, ambos con el mismo ID.
- **Resultado obtenido:** aparecen `JOB_STARTED` (job_id 5, con pid) y `JOB_FINISHED` (job_id 5, estado «Terminado», exit_code 0).

## CP-011 — Ejecutar trabajos en cola uno por uno

- **Entrada:** `queue sleep 3`, `queue sleep 2` y `queue sleep` (sin segundos), luego `queue`.
- **Resultado esperado:** los trabajos se ejecutan en orden, de uno en uno (con `Q_LIMITE_CONCURRENCIA=1`; con un límite mayor se ejecutan en paralelo, ver TC-020), y cada uno deja `JOB_SUBMITTED`, `JOB_STARTED` y `JOB_FINISHED` en la bitácora.
- **Resultado obtenido:** cada `JOB_STARTED` aparece después del `JOB_FINISHED` del trabajo anterior. `queue` mostró los IDs 6 y 7 con código 0 (3.05 s y 2.05 s). El `queue sleep` sin segundos (ID 8) terminó con «Falló (código 1)», quedó registrado con exit_code 1 y la cola continuó.

## CP-012 — Cancelar un trabajo en ejecución con registro

- **Entrada:** `sleep 30 &` y después `cancelar 9`.
- **Resultado esperado:** el trabajo se detiene y la bitácora registra la petición y la cancelación.
- **Resultado obtenido:** apareció `Trabajo [9] cancelado`. La bitácora muestra `JOB_STARTED`, `JOB_CANCEL_REQUESTED` y `JOB_CANCELLED` (estado «Cancelado», exit_code 1).

## CP-013 — Cancelar un trabajo que está en cola

- **Entrada:** varios `queue sleep 30` seguidos y `cancelar 30` sobre uno que todavía no empezó.
- **Resultado esperado:** el trabajo se cancela sin iniciar ningún proceso, `listar` no falla y la cola continúa con los siguientes.
- **Resultado obtenido:** la bitácora muestra `JOB_SUBMITTED`, `JOB_CANCEL_REQUESTED` y `JOB_CANCELLED` (antes: «En cola») sin `JOB_STARTED`. `listar` lo mostró como «Cancelado» con 0 s, y los trabajos 27 y 28 se ejecutaron después.

## CP-014 — Repetir una cancelación sin efecto

- **Entrada:** `cancelar 23` dos veces y `cancelar 25` sobre un trabajo ya terminado.
- **Resultado esperado:** repetir la cancelación no cambia el trabajo ni genera eventos nuevos.
- **Resultado obtenido:** la primera vez apareció `Trabajo [23] cancelado`. La segunda, `cancelar: el trabajo [23] ya estaba cancelado`, sin eventos nuevos. `cancelar 25` respondió `ya terminó (Terminado)`.

## CP-015 — Rechazar un programa inexistente

- **Entrada:** `ejecutar programa_que_no_existe &`.
- **Resultado esperado:** informar que no se pudo iniciar, no crear ningún trabajo y registrar el rechazo.
- **Resultado obtenido:** apareció `ejecutar: no se pudo iniciar 'programa_que_no_existe': El sistema no puede encontrar el archivo especificado`. La bitácora registró `JOB_REJECTED` sin job_id, con el comando y el motivo, y el programa continuó.

## CP-016 — Interrumpir trabajos al salir

- **Entrada:** `sleep 60 &` y salir de inmediato con Ctrl+C. Se repitió con `queue sleep 30`.
- **Resultado esperado:** el trabajo activo se termina y la bitácora registra una sola interrupción antes del cierre del sistema.
- **Resultado obtenido:** con `sleep 60 &` (ID 10) apareció `JOB_INTERRUPTED` (exit_code 1) seguido de `SYSTEM_STOPPED`. Con `queue sleep 30` (ID 33) hubo un solo `JOB_INTERRUPTED` y ningún `JOB_FINISHED`.

## CP-017 — Cerrar cada trabajo una sola vez

- **Entrada:** varios `queue sleep 2` consecutivos (IDs 14 a 20).
- **Resultado esperado:** cada trabajo se cierra una sola vez, aunque la consola y el hilo de la cola detecten su fin a la vez.
- **Resultado obtenido:** cada trabajo tiene exactamente un `JOB_SUBMITTED`, un `JOB_STARTED` y un `JOB_FINISHED`, todos con su job_id.

## CP-018 — Avisar de un comando duplicado

- **Entrada:** `queue sleep 20` dos veces, `queue sleep    20` (con espacios de más), `sleep 5 &` dos veces y `queue sleep 3`.
- **Resultado esperado:** un comando igual al de un trabajo activo se acepta y muestra un aviso con el ID del trabajo existente. Un comando distinto no avisa. La bitácora registra `duplicado_de`.
- **Resultado obtenido:** los IDs 35 y 36 avisaron `ya hay un trabajo activo con el mismo comando ([34])` y el ID 38 avisó con `([37])`. Los IDs 34, 37 y 39 no mostraron aviso.

## CP-019 — Consultar la bitácora

- **Entrada:** `eventos`, `eventos 11`, `eventos abc` y `eventos 5` (trabajo sin eventos registrados).
- **Resultado esperado:** `eventos` lista los últimos eventos, `eventos <id>` solo los de ese trabajo, y las entradas inválidas muestran un mensaje sin cerrar el programa.
- **Resultado obtenido:** `eventos` mostró los eventos con fecha, número, tipo y datos. `eventos 11` mostró solo `JOB_STARTED` y `JOB_FINISHED` del trabajo 11. `eventos abc` respondió `eventos: el ID debe ser un número` y `eventos 5` respondió `No hay eventos registrados`.

## CP-020 — Pruebas unitarias de la bitácora

- **Entrada:** `python -m unittest discover -s verif/test-cases -v`.
- **Resultado esperado:** pasan las pruebas de orden de eventos, filtro por trabajo, continuidad de la secuencia, línea corrupta y escritura desde varios hilos.
- **Resultado obtenido:** `Ran 5 tests` con resultado `OK`.

# Avance 03 — Red: mensajes fragmentados y desconexiones

**Responsable:** Oscar Aguilera.

Todos los casos los ejecuta y verifica automáticamente `verif/scripts/prueba_red.py`. El script corre una copia de `src/` en una carpeta temporal (no toca `data/`), arranca `src/servidor.py` con `Q_INACTIVIDAD=3` y se conecta como cliente con sockets. Necesita el puerto 5000 libre. Al final revisa que el servidor siga vivo, que no haya `Traceback` en su pantalla y muestra los eventos `CLIENT_DISCONNECTED` con su motivo. La evidencia está en `verif/results/TC-028-037-<fecha>/`.

```bash
python3 verif/scripts/prueba_red.py            # todos (unos 5 s)
python3 verif/scripts/prueba_red.py TC-036     # uno
```

Formato de los mensajes: un objeto JSON en UTF-8 terminado en `\n`, máximo 64 KiB por petición ([Protocolo.md](../../docs/technical-guide/Protocolo.md)). Desde el protocolo 1.0 el script lee el saludo del servidor y manda `{"version": "1.0", "clave": ...}` antes de cada caso.

## TC-028 — Mensaje normal (RF-21)

- **Entrada:** `{"comando": "limite"}\n` en un solo envío.
- **Resultado esperado:** una respuesta `{"salida": "Límite de concurrencia: ..."}`.

## TC-029 — Mensaje fragmentado byte a byte (RF-21)

- **Entrada:** el mismo mensaje enviado en 22 `send()` de 1 byte, con 10 ms entre cada uno.
- **Resultado esperado:** el servidor junta los pedazos y responde una sola vez, con la respuesta completa.

## TC-030 — Dos mensajes en un solo envío (RF-21)

- **Entrada:** `{"comando": "limite"}\n{"comando": "politica"}\n` en un solo `send()`.
- **Resultado esperado:** dos respuestas separadas, en el mismo orden.

## TC-031 — JSON inválido (RF-21)

- **Entrada:** `esto no es json\n` y después `{"comando": "limite"}\n` por la misma conexión.
- **Resultado esperado:** `error: petición no válida (el mensaje no es JSON válido)` y la conexión sigue sirviendo.

## TC-032 — Mensaje que no es UTF-8 (RF-21)

- **Entrada:** `{"comando": "\xff\xfe"}\n` (bytes inválidos en UTF-8) y después `limite`.
- **Resultado esperado:** `error: petición no válida (el mensaje no está en UTF-8)`; la conexión sigue y no aparece `Traceback`.
- **Antes de la corrección:** el hilo del cliente moría con `UnicodeDecodeError` y dejaba un `Traceback` en la pantalla del servidor.

## TC-033 — Mensaje demasiado grande (RF-21, RF-22)

- **Entrada:** bloques de 64 KiB sin `\n`, hasta 10 MB.
- **Resultado esperado:** al pasar de 64 KiB el servidor manda `{"codigo": "MENSAJE_GRANDE", "error": "mensaje demasiado grande ...", "cerrar": true}`, cierra esa conexión y sigue atendiendo a los demás.
- **Antes de la corrección:** el servidor guardaba en memoria los 10 MB sin cortar.

## TC-034 — Desconexión a mitad de un comando (RF-22, RF-28)

- **Entrada:** `{"comando": "queue sleep 2"}\n` y cerrar el socket sin leer la respuesta; luego `queue` desde otra conexión.
- **Resultado esperado:** el trabajo quedó registrado y aparece en `queue`; el servidor sigue vivo. Si el servidor alcanza a intentar responder, la bitácora registra `RESPONSE_NOT_DELIVERED`.

## TC-035 — Desconexión a mitad de un mensaje (RF-21, RF-22)

- **Entrada:** `{"comando": "queue sleep 7` (sin cerrar ni `\n`) y cerrar el socket.
- **Resultado esperado:** el mensaje incompleto se descarta: no se ejecuta nada y la bitácora registra `CLIENT_DISCONNECTED` con `el cliente cerró la conexión a mitad de un mensaje (N bytes descartados)`.

## TC-036 — Cliente inactivo (RF-22)

- **Configuración:** `Q_INACTIVIDAD=3` (por defecto son 300 s).
- **Entrada:** conectarse, autenticarse y no mandar nada. (Antes de autenticarse el límite es otro: 30 s y `SIN_AUTENTICAR`.)
- **Resultado esperado:** a los 3 s el servidor manda `{"codigo": "INACTIVIDAD", "error": "desconectado por inactividad (3 s sin mensajes)", "cerrar": true}` y cierra.
- **Antes de la corrección:** la conexión y su hilo se quedaban abiertos para siempre.

## TC-037 — Reinicio con clientes conectados (RF-22)

- **Entrada:** cliente conectado; se detiene el servidor y se vuelve a arrancar de inmediato.
- **Resultado esperado:** el cliente recibe el aviso `SERVICIO_CERRANDO` (`cerrar: true`) o el cierre de la conexión, y el servidor vuelve a abrir el puerto 5000 sin esperar.
- **Antes de la corrección:** fallaba con `No se pudo abrir el puerto 5000 para la red: Address already in use` durante cerca de un minuto (puerto en `TIME_WAIT`).

# Avance final — Protocolo versionado, múltiples clientes y restricción de acceso

**Responsable:** Ruy Valle.

Todos los casos los ejecuta y verifica automáticamente `verif/scripts/prueba_protocolo_acceso.py`. Cada caso arranca su propio servidor con una copia de `src/` en una carpeta temporal (no toca `data/`), en el puerto `Q_PUERTO=5100`. Revisa las respuestas del protocolo, la bitácora (`events.jsonl`), los sockets abiertos (`/proc/net/tcp` y `/proc/net/udp`) y la salida de `cliente.py`. La evidencia está en `verif/results/TC-038-055-<fecha>/`. Un caso que el equipo no puede ejecutar (por ejemplo, sin IP privada además de localhost) se marca SKIP con el motivo.

```bash
python3 verif/scripts/prueba_protocolo_acceso.py            # todos (unos 30 s)
python3 verif/scripts/prueba_protocolo_acceso.py TC-046     # uno
```

Especificación: [Protocolo.md](../../docs/technical-guide/Protocolo.md). Decisiones: ADR-0011, ADR-0012, ADR-0013.

## Protocolo versionado (RNF-32)

### TC-038 — El servidor saluda primero con protocolo y versión (RNF-32)

- **Entrada:** abrir la conexión y leer sin escribir nada.
- **Resultado esperado:** `{"protocolo": "q-umplidor", "version": "1.0", "servidor": "<host>"}`.

### TC-039 — Versión compatible: misma MAYOR, otra MENOR (RNF-32)

- **Entrada:** `{"version": "1.7", "clave": <correcta>}`, después `limite`.
- **Resultado esperado:** `{"ok": true, "version": "1.0", ...}` y `limite` responde normal.

### TC-040 — Versión incompatible: otra MAYOR (RNF-32, RF-02)

- **Entrada:** `{"version": "2.0", "clave": <correcta>}`.
- **Resultado esperado:**
  - `{"codigo": "VERSION_INCOMPATIBLE", "cerrar": true}` y el servidor cierra.
  - La bitácora registra `ACCESS_DENIED motivo=VERSION_INCOMPATIBLE` y **no** `CLIENT_CONNECTED`: la clave correcta no sirve con otra versión.

### TC-041 — Versión ausente o mal escrita (RNF-32, RF-02)

- **Entrada:** cuatro conexiones con `version` ausente, `"uno"`, `"1"` y `1.0` (número, no texto).
- **Resultado esperado:** las cuatro reciben `VERSION_INCOMPATIBLE` y se cierran.

### TC-042 — Clave incorrecta con códigos e intentos (RF-02, RNF-15)

- **Entrada:** tres claves incorrectas seguidas.
- **Resultado esperado:**
  - Intentos 1 y 2: `{"ok": false, "codigo": "CLAVE_INCORRECTA", "intentos_restantes": 2}` y luego `1`.
  - Intento 3: `DEMASIADOS_INTENTOS` con `cerrar: true`, y se cierra la conexión.
  - La clave no aparece en `events.jsonl`.

### TC-043 — Respuesta más grande que 1 MiB (RNF-32, RF-21)

- **Entrada:** `queue python3 -c "print('x' * 3000000)"`, después `salida 1` y `limite`.
- **Resultado esperado:**
  - El mensaje de respuesta mide como máximo 1 MiB, trae `"recortada": true` y el aviso `[salida recortada: ...]`.
  - La conexión sigue: `limite` responde normal.
- **Antes de la corrección:** `cliente.py` mostraba "Se perdió la conexión con el servidor" con cualquier salida de más de 64 KiB.

### TC-044 — Sesión completa con `cliente.py` (RF-19, RNF-32)

- **Entrada:** `cliente.py 127.0.0.1:5100` con la clave, `queue echo hola-remoto`, `sleep 1`, `salida 1`, `salud` y `salir`.
- **Resultado esperado:** código de salida 0; muestra "Conectado ... protocolo 1.0", `ID: [1] agregado a la cola`, `hola-remoto` y el resumen de salud con la versión del protocolo.

### TC-045 — `cliente.py` muestra el motivo real de un rechazo (RNF-21, RF-23)

- **Configuración:** `Q_MAX_CLIENTES=1`, con un cliente ya conectado.
- **Entrada:** `cliente.py` sin escribir nada.
- **Resultado esperado:** "El servidor cerró la conexión: servidor ocupado ..." y código distinto de 0. No pide clave ni dice "Clave incorrecta".
- **Antes de la corrección:** decía "Clave incorrecta." y luego "Se perdió la conexión".

## Múltiples clientes (RF-23, RNF-29)

### TC-046 — Cinco clientes enviando a la vez (RF-23, RF-19, RNF-29)

- **Configuración:** `Q_LIMITE_CONCURRENCIA=5`, `Q_CAPACIDAD_COLA=50`.
- **Entrada:** 5 clientes autenticados arrancan juntos (barrera) y cada uno envía 5 × `queue echo c<i>-t<k>`; luego cada uno pide `salida` de **sus** trabajos y uno pide `queue`.
- **Resultado esperado:**
  - 25 IDs distintos y ninguna petición sin respuesta.
  - Cada `salida` devuelve exactamente el texto de ese cliente: sin respuestas cruzadas.
  - `queue` muestra los 25 trabajos (cola compartida).
  - 5 eventos `CLIENT_CONNECTED`.

### TC-047 — Límite de clientes y lugar liberado (RF-23, RNF-29)

- **Configuración:** `Q_MAX_CLIENTES=3`.
- **Entrada:** 3 clientes conectados; un 4.º se conecta; sale uno; se conecta otro; `salud`.
- **Resultado esperado:**
  - El 4.º recibe `MAX_CLIENTES` con `cerrar` como saludo, y se registra un `ACCESS_DENIED motivo=MAX_CLIENTES`.
  - Tras salir uno, el siguiente sí entra.
  - `salud` muestra "máximo 3 clientes".

### TC-048 — Un cliente lento o en espera no bloquea a los demás (RF-23, RNF-29)

- **Entrada:** el cliente A manda medio mensaje y se calla; el B manda `sleep 4` (primer plano); el C manda 5 × `limite` mientras tanto.
- **Resultado esperado:**
  - Cada respuesta a C tarda menos de 0.5 s.
  - B recibe su respuesta al terminar el `sleep`.
  - Cuando A completa su mensaje, se atiende normal.

### TC-049 — Caída abrupta de un cliente con RST (RF-22, RF-23)

- **Entrada:** A envía `queue sleep 2` y cierra con `SO_LINGER=0` (el sistema manda RST); B pide `queue`.
- **Resultado esperado:** el servidor sigue vivo y sin `Traceback`; B recibe la cola con el trabajo de A.

## Restricción de acceso (RF-20, RNF-12, RNF-13)

### TC-050 — Por defecto escucha solo en localhost (RNF-12, RF-20)

- **Configuración:** valores por defecto.
- **Resultado esperado:**
  - En `/proc/net/tcp` el puerto solo está en escucha en `127.0.0.1`.
  - La búsqueda UDP 5001 está solo en `127.0.0.1`.
  - Conectarse a la IP de LAN de la computadora se rechaza.
  - `salud` muestra `escuchando en 127.0.0.1:5100`.

### TC-051 — IP fuera de las redes permitidas (RF-20, RNF-13)

- **Configuración:** `Q_REDES_PERMITIDAS=10.0.0.0/8` (localhost queda fuera).
- **Entrada:** conectarse desde `127.0.0.1`.
- **Resultado esperado:**
  - El saludo es `{"codigo": "IP_NO_PERMITIDA", "error": "acceso denegado: ...", "cerrar": true}` y se cierra.
  - La bitácora registra `ACCESS_DENIED` con la IP y `motivo=IP_NO_PERMITIDA`.
  - El servidor sigue vivo.

### TC-052 — Una red pública en `Q_REDES_PERMITIDAS` impide arrancar (RNF-13)

- **Entrada:** arrancar con `8.8.8.0/24`, con `0.0.0.0/0` y con `127.0.0.1/32,1.1.1.1`.
- **Resultado esperado:** las tres veces el servidor no arranca (código distinto de 0) y el mensaje cita RNF-13.

### TC-053 — Una IP pública en `Q_INTERFAZ` impide arrancar (RNF-12, RNF-13)

- **Entrada:** arrancar con `Q_INTERFAZ=8.8.8.8` y con `100.128.0.1` (justo fuera del rango de VPN).
- **Resultado esperado:** no arranca; el mensaje dice que es una dirección pública.

### TC-054 — Redes de VPN y LAN privadas se aceptan (RF-20, RNF-13)

- **Entrada:** arrancar con `Q_REDES_PERMITIDAS=100.64.0.0/10,192.168.0.0/16,10.8.0.0/24,127.0.0.1/32`.
- **Resultado esperado:** arranca, muestra las redes admitidas y localhost sigue entrando.
- **Antes de la corrección:** `100.64.0.0/10` (Tailscale) impedía arrancar.

### TC-055 — La misma computadora vista desde su IP de LAN se filtra por red (RF-20, RNF-13)

- **Requiere:** una IPv4 privada además de localhost (si no hay, SKIP).
- **Entrada:**
  1. Servidor con `Q_INTERFAZ=0.0.0.0` y `Q_REDES_PERMITIDAS=127.0.0.1/32`; un cliente se conecta **saliendo** desde la IP de LAN (`bind` a esa IP).
  2. Servidor con `Q_INTERFAZ=<IP de LAN>` y `Q_REDES_PERMITIDAS=<red /24 de esa IP>`; el mismo cliente se conecta.
- **Resultado esperado:**
  1. Se rechaza con `IP_NO_PERMITIDA`; desde `127.0.0.1` sí entra.
  2. Entra; y `127.0.0.1` ya no llega (el servidor solo escucha en la IP de LAN).
- **Nota:** simula un segundo equipo de la LAN; la prueba con dos computadoras reales es la manual M-01 del plan de verificación.

