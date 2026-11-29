# Evidencia de operación local y remota

**Producto:** Q-umplidor  
**Versión:** Avance 03 — Network Edition

## Operación local

La operación local consiste en gestionar los trabajos desde la consola de Q-umplidor, como en el Avance 02. Los casos de cola, estados, cancelación y recuperación de salida se documentan en la [matriz de trazabilidad](../verification-plan/matriz-trazabilidad.md#avance-02).

El prompt `Q-umplidor>` de la primera captura muestra que la consola local del servidor quedó disponible. En la prueba de abajo también se usó esa consola para consultar la cola con `queue`.

## Operación remota

![Arranque del servidor](img/operacion-arranque-servidor.png)

**Captura 1. Arranque del servidor.** Al ejecutar `python servidor.py`, Q-umplidor anunció su dirección de red y el puerto TCP 5000. La consola local quedó disponible en el prompt `Q-umplidor>`.

![Descubrimiento del servidor desde el cliente](img/operacion-descubrimiento-cliente.png)

**Captura 2. Descubrimiento del servidor.** Al ejecutar `python cliente.py` sin indicar una IP, el cliente localizó automáticamente el servidor y solicitó la clave de acceso.

![Envío de un trabajo desde el cliente remoto](img/operacion-envio-remoto.png)

**Captura 3. Envío desde el cliente remoto.** Desde la sesión del cliente se ejecutó `queue sleep 200`. El servidor aceptó el trabajo y respondió `ID: [1] agregado a la cola`.

![Consulta de la cola en la consola local del servidor](img/operacion-consulta-local.png)

**Captura 4. Consulta desde la consola local.** Al ejecutar `queue` en el servidor, se mostró el mismo trabajo con ID `1`, comando `sleep 200`, estado `RUNNING` y 185 segundos restantes.
