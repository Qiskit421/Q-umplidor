# Protocolo de red de Q-umplidor — versión 1.0

| Dato | Valor |
|---|---|
| Nombre | `q-umplidor` |
| Versión vigente | **1.0** (`protocolo.VERSION` en `src/protocolo.py`) |
| Requisitos | RNF-32 (versión del protocolo), RF-21 (mensajes fragmentados), RF-22 (desconexiones), RF-19 (misma semántica local y remota), RF-20/RF-23 (acceso y límite de clientes) |
| Decisión | [ADR-0011](../decisions/ADR-0011.md); clientes simultáneos en [ADR-0012](../decisions/ADR-0012.md); alcance de red en [ADR-0008](../decisions/ADR-0008.md) y [ADR-0013](../decisions/ADR-0013.md) |
| Implementación | `src/protocolo.py` (formato, versión, códigos y límites), `src/servidor.py`, `src/cliente.py` |
| Pruebas | TC-028 a TC-037 (`prueba_red.py`), TC-038 a TC-055 (`prueba_protocolo_acceso.py`), `test_protocolo.py`, `test_protocolo_version.py` |

Este documento es la especificación: cualquier cliente que la siga puede usar Q-umplidor, aunque no use `cliente.py`.

## 1. Transporte

| Puerto | Transporte | Uso |
|---|---|---|
| `Q_PUERTO` (5000 por defecto) | TCP | Conexión de los clientes: todo lo de este documento |
| 5001 | UDP | Búsqueda en la LAN (opcional, sección 7) |

- El servidor escucha en `Q_INTERFAZ` (por defecto `127.0.0.1`). No se expone a Internet: ver la sección 8.
- Texto plano, sin cifrado: se usa solo dentro de localhost, una LAN de confianza o una VPN (que ya cifra).

## 2. Formato de los mensajes (enmarcado)

- Cada mensaje es **un objeto JSON codificado en UTF-8 y terminado en un salto de línea** (`\n`, byte `0x0A`). Se tolera `\r\n`.
- JSON escapa los saltos de línea dentro de los textos (`"a\nb"`), así que el único `\n` real es el final del mensaje.
- Un mensaje puede llegar partido en varios `recv()` o pegado con el siguiente: el receptor junta bytes hasta encontrar `\n` y guarda lo que sobra para el siguiente mensaje (`LectorMensajes`, RF-21).
- Los campos que un lado no conoce se **ignoran** (así funcionan las versiones menores, sección 6).

| Límite | Valor | Si se excede |
|---|---|---|
| Petición (cliente → servidor) | 64 KiB (`MAX_PETICION`) | El servidor responde `MENSAJE_GRANDE` y cierra la conexión |
| Respuesta (servidor → cliente) | 1 MiB (`MAX_RESPUESTA`) | El servidor recorta `salida` antes de enviarla y marca `"recortada": true` |
| Comando dentro de la petición | 1024 caracteres, sin caracteres de control (`validacion.py`) | Respuesta `rechazado: ...` y la conexión sigue |

## 3. Flujo de una conexión

```mermaid
sequenceDiagram
    participant C as Cliente
    participant S as Servidor
    C->>S: conexión TCP
    alt IP fuera de Q_REDES_PERMITIDAS o servidor lleno
        S-->>C: {"codigo": "IP_NO_PERMITIDA" | "MAX_CLIENTES", "error": "...", "cerrar": true}
        S--xC: cierra
    else aceptada
        S-->>C: {"protocolo": "q-umplidor", "version": "1.0", "servidor": "<host>"}
        Note over C: si la versión MAYOR no coincide, el cliente cierra sin mandar la clave
        C->>S: {"version": "1.0", "clave": "123456"}
        alt versión incompatible
            S-->>C: {"codigo": "VERSION_INCOMPATIBLE", ..., "cerrar": true}
        else clave incorrecta (hasta 3 intentos)
            S-->>C: {"ok": false, "codigo": "CLAVE_INCORRECTA", "intentos_restantes": 2}
        else clave correcta
            S-->>C: {"ok": true, "version": "1.0", "servidor": "<host>"}
            loop un comando a la vez
                C->>S: {"comando": "queue sleep 5"}
                S-->>C: {"salida": "ID: [1] agregado a la cola\n"}
            end
        end
    end
```

1. **Saludo (servidor → cliente).** Es lo primero que se manda, antes de que el cliente escriba nada. Si el servidor no acepta la conexión, en lugar del saludo manda el error y cierra. Como el cliente todavía no ha escrito, el aviso siempre llega completo: no hay un RST que lo borre.
2. **Autenticación (cliente → servidor).** `{"version": "1.0", "clave": "<6 dígitos>"}`. La versión es **obligatoria** y se revisa antes de la clave. Hay 30 s para mandarla y 3 intentos, con 1 s de espera tras cada error.
3. **Comandos.** `{"comando": "<texto>"}`: los mismos comandos y con el mismo efecto que en la consola del servidor (RF-19; `help` los lista). Cada petición recibe exactamente una respuesta, en orden.
4. **Fin.** El cliente cierra cuando quiere. El servidor cierra por inactividad (`Q_INACTIVIDAD`, 300 s), por un mensaje demasiado grande o porque se está apagando, y siempre avisa antes con `"cerrar": true`.

## 4. Mensajes

### Servidor → cliente

| Mensaje | Campos | Cuándo |
|---|---|---|
| Saludo | `protocolo` (`"q-umplidor"`), `version`, `servidor` (nombre del equipo) | Al aceptar la conexión |
| Autenticación correcta | `ok: true`, `version`, `servidor` | Clave correcta |
| Clave incorrecta | `ok: false`, `codigo: "CLAVE_INCORRECTA"`, `error`, `intentos_restantes` | Intentos 1 y 2 |
| Respuesta a un comando | `salida` (texto que imprimió el comando); opcionales: `recortada: true`, `codigo: "PETICION_INVALIDA"` | Después de cada `{"comando": ...}` |
| Error con cierre | `codigo`, `error` (texto para la persona), `cerrar: true`; en la autenticación también `ok: false` | Justo antes de que el servidor cierre |

### Cliente → servidor

| Mensaje | Campos |
|---|---|
| Autenticación | `version` (obligatorio, `"MAYOR.MENOR"`), `clave` |
| Comando | `comando` (texto) |

### Ejemplo completo (lo que viaja por el socket)

```text
S: {"protocolo": "q-umplidor", "version": "1.0", "servidor": "laptop-ruy"}
C: {"version": "1.0", "clave": "000000"}
S: {"ok": false, "codigo": "CLAVE_INCORRECTA", "error": "clave incorrecta", "intentos_restantes": 2}
C: {"version": "1.0", "clave": "482913"}
S: {"ok": true, "version": "1.0", "servidor": "laptop-ruy"}
C: {"comando": "queue sleep 5"}
S: {"salida": "ID: [1] agregado a la cola\n"}
C: {"comando": "salud"}
S: {"salida": "Servicio ................... ACTIVO desde ...\n..."}
S: {"codigo": "INACTIVIDAD", "error": "desconectado por inactividad (300 s sin mensajes)", "cerrar": true}
```

Prueba a mano, sin `cliente.py` (sustituye la clave):

```bash
{ sleep 0.5; echo '{"version": "1.0", "clave": "482913"}'; sleep 0.5; echo '{"comando": "salud"}'; sleep 1; } | nc 127.0.0.1 5000
```

## 5. Códigos de error

El campo `codigo` es para programas y no cambia de significado dentro de una versión MAYOR. El texto de `error` es para la persona y puede cambiar.

| Código | Cierra | Significado | Evento en la bitácora |
|---|---|---|---|
| `IP_NO_PERMITIDA` | Sí | La IP del cliente no está en `Q_REDES_PERMITIDAS` (RF-20) | `ACCESS_DENIED motivo=IP_NO_PERMITIDA` |
| `MAX_CLIENTES` | Sí | Ya hay `Q_MAX_CLIENTES` conectados (RF-23) | `ACCESS_DENIED motivo=MAX_CLIENTES` |
| `VERSION_INCOMPATIBLE` | Sí | La versión del cliente falta, está mal escrita o tiene otra MAYOR (RNF-32) | `ACCESS_DENIED motivo=VERSION_INCOMPATIBLE version_cliente=...` |
| `CLAVE_INCORRECTA` | No | Clave equivocada; trae `intentos_restantes` | — |
| `DEMASIADOS_INTENTOS` | Sí | Tercera clave equivocada | `ACCESS_DENIED motivo=CLAVE_INCORRECTA` |
| `SIN_AUTENTICAR` | Sí | No mandó la clave en 30 s | `ACCESS_DENIED motivo=SIN_AUTENTICAR` |
| `PETICION_INVALIDA` | Solo en la autenticación | El mensaje no es UTF-8, no es JSON, no es un objeto o le falta `comando` | En la autenticación: `ACCESS_DENIED motivo=PETICION_INVALIDA` |
| `MENSAJE_GRANDE` | Sí | Más de 64 KiB sin `\n` | `CLIENT_DISCONNECTED` con el motivo |
| `INACTIVIDAD` | Sí | `Q_INACTIVIDAD` segundos sin mensajes | `CLIENT_DISCONNECTED` con el motivo |
| `SERVICIO_CERRANDO` | Sí | El servidor se está apagando (RF-15) | `SYSTEM_STOPPING` y `CLIENT_DISCONNECTED` |

La clave nunca se escribe en la bitácora (RNF-15).

## 6. Versiones y compatibilidad (RNF-32)

La versión tiene la forma `MAYOR.MENOR`.

| Cambio | Ejemplos | Versión nueva |
|---|---|---|
| Compatible: solo agrega cosas opcionales | Un campo nuevo en una respuesta, un código de error nuevo para algo que antes no se reportaba, un comando nuevo | Sube MENOR (1.0 → 1.1) |
| Incompatible: un cliente anterior dejaría de funcionar | Cambiar el enmarcado, quitar o renombrar un campo, cambiar el orden del saludo, que un campo opcional pase a ser obligatorio | Sube MAYOR (1.x → 2.0) |

Reglas:

1. Cliente y servidor son compatibles si tienen **la misma MAYOR**. Ejemplo: un cliente 1.7 funciona con un servidor 1.0 (TC-039), porque cada lado ignora los campos que no conoce.
2. El **servidor** rechaza con `VERSION_INCOMPATIBLE` cuando la versión falta, está mal escrita o tiene otra MAYOR (TC-040, TC-041). Rechaza antes de revisar la clave, así que la clave no se gasta.
3. El **cliente** lee el saludo y, si la MAYOR no coincide, cierra sin mandar la clave y avisa al usuario.
4. Cada cambio de versión se anota en el historial de abajo y en las [notas de versión](../Versions/release-notes.md).

### Historial

| Versión | Fecha | Cambios |
|---|---|---|
| (sin versión) | 2026-11-25 | Primera red (PR #157, #158, #165): primero el cliente manda la clave; no hay saludo, versión ni códigos de error. No es compatible con 1.0. |
| **1.0** | 2026-11-29 | Saludo del servidor con `protocolo` y `version`; `version` obligatoria en la autenticación; campo `codigo`; `cerrar: true` en todo cierre; límites separados para peticiones (64 KiB) y respuestas (1 MiB) con `recortada`. |

## 7. Búsqueda en la LAN (UDP 5001)

- El cliente sin IP envía `Q-UMPLIDOR?` por difusión a `255.255.255.255`, a la difusión de su red y a `127.0.0.1`.
- El servidor contesta `{"puerto": 5000, "nombre": "<host>", "version": "1.0"}`, pero solo a las IP de `Q_REDES_PERMITIDAS`.
- La búsqueda escucha en la misma interfaz que el servidor TCP (ADR-0013). Con `Q_INTERFAZ=0.0.0.0` recibe la difusión de la LAN. Con una IP concreta, Linux no entrega la difusión y el cliente debe usar la IP: `python3 src/cliente.py <IP>[:<PUERTO>]`.

## 8. Seguridad del canal

Detalle en ADR-0008 y ADR-0013.

- Antes de leer nada se revisa la IP del cliente contra `Q_REDES_PERMITIDAS`. Solo se admiten localhost, redes privadas y el rango de VPN `100.64.0.0/10`; una red pública impide arrancar.
- `Q_INTERFAZ` no puede ser una IP pública.
- Clave de 6 dígitos al azar, nueva en cada arranque, con 3 intentos por conexión.
- Sin cifrado. Para usarlo entre dos redes, la VPN (por ejemplo, Tailscale o WireGuard) es la que cifra.

## 9. Cómo implementar un cliente en otro lenguaje

1. Abre TCP a `IP:PUERTO` y lee una línea: el saludo o un error con `cerrar`.
2. Si `version` no empieza con tu MAYOR (`1.`), cierra.
3. Manda `{"version": "1.0", "clave": "..."}\n` y lee una línea. Si trae `ok: true`, entraste. Si trae `cerrar`, termina.
4. Por cada comando, manda `{"comando": "..."}\n` y lee una línea. Muestra `salida`. Si trae `cerrar`, termina.
5. Al leer, junta bytes hasta encontrar `\n` y acepta líneas de hasta 1 MiB.
