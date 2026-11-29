# Defectos y limitaciones conocidos — Q-umplidor (versión final)

Estado al 29/11/2026, verificado con `bash validar.sh` (ver
[resultados finales](../../verif/results/resultados-finales.md)). Este documento dice qué **no**
hace bien o **no** hace la versión entregada, cuánto afecta y cómo evitarlo.

- **Defecto:** algo que no funciona como se espera.
- **Limitación:** algo que funciona como se decidió, pero tiene un alcance acotado.

**Severidad:** Alta (impide una función o pone en riesgo datos) · Media (hay que rodearla) ·
Baja (molestia o mejora).

## 1. Defectos abiertos

| ID | Severidad | Descripción | Cómo se observa | Impacto | Cómo evitarlo | Responsable sugerido |
|---|---|---|---|---|---|---|
| D-01 | Media | La guía de usuario está desactualizada en la sección de la cola: dice que `cancelar ID` cancela trabajos de la cola y que la cola corre de uno en uno. Desde el PR #155 se usa `queue cancelar ID` y la cola respeta `limite`. También conserva la sección "Pendiente para el Avance 02". | `limite 1`, dos `queue sleep 5`, `cancelar 2` → `cancelar: no existe el trabajo [2]` | Un usuario que sigue la guía no logra cancelar | Usar `queue cancelar ID` (así lo dicen `help`, el README y la guía técnica) | Dueño de la guía de usuario |
| D-02 | Baja | La columna **E-Level** de `queue` muestra `-1` para cualquier código de salida distinto de 0 (por ejemplo, `exit 3`, `SIGTERM` o `SIGKILL`). | `queue bash -c 'exit 3'` → `FAILED` con E-Level `-1` | Desde `queue` no se ve el código real | El código real se guarda en `data/trabajos.json` (`codigo`) y aparece en `eventos <id>` (`exit_code=3`) | Dueño de `mostrar_cola` |

No hay defectos abiertos de severidad alta. Todos los casos automáticos pasan (resultados finales).

## 2. Limitaciones

### Red y seguridad

| ID | Limitación | Por qué / riesgo | Cómo vivir con ella | Referencia |
|---|---|---|---|---|
| L-01 | Sin cifrado: TCP en texto plano (clave y comandos) | Se asume localhost, LAN de confianza o VPN, como pide el alcance | Entre redes distintas, usar una VPN (Tailscale o WireGuard cifran) | ADR-0008, ADR-0011 |
| L-02 | Autenticación con una clave compartida de 6 dígitos, nueva en cada arranque; 3 intentos por conexión, sin bloqueo por IP entre conexiones | Alguien **dentro de la red permitida** podría probar claves reconectando: con 5 conexiones a la vez, unas 5 claves por segundo, y en promedio más de un día para dar con ella | Acotar `Q_REDES_PERMITIDAS` al equipo o la red exactos y reiniciar el servidor (cambia la clave). `ACCESS_DENIED motivo=CLAVE_INCORRECTA` en `eventos` muestra los intentos | ADR-0008 (amenazas) |
| L-03 | Una conexión sin autenticar ocupa un lugar de `Q_MAX_CLIENTES` hasta 30 s | Un equipo de la red permitida puede llenar los lugares con conexiones vacías mientras lo siga haciendo | Filtro por red; subir `Q_MAX_CLIENTES` | ADR-0012 |
| L-04 | Sin usuarios ni permisos: todos los clientes autenticados ven y pueden cancelar todos los trabajos | Así lo pide RF-19 (misma cola local y remota) | Compartir la clave solo con quien deba operar | ADR-0012 |
| L-05 | `queue` ejecuta cualquier comando con `/bin/bash` y los permisos del usuario que corre el servidor | Es el propósito del sistema | **No correr Q-umplidor como root** | Guía técnica, sección 10 |
| L-06 | El rango de VPN `100.64.0.0/10` también lo usan algunos proveedores para CGNAT | Autorizar el rango completo podría dejar entrar a otros clientes del mismo proveedor (siguen necesitando la clave) | Autorizar solo la IP del otro equipo: `100.101.102.7/32` | ADR-0013 |
| L-07 | El servidor solo escucha en IPv4; `Q_INTERFAZ` debe ser IPv4 | No lo pide ningún requisito | Usar la IPv4 de la LAN o de la VPN | ADR-0013 |
| L-08 | Con `Q_INTERFAZ` en una IP concreta, la búsqueda automática (UDP 5001) no recibe la difusión de la LAN | Linux no entrega la difusión a un socket ligado a una IP concreta | `python3 src/cliente.py <IP>[:<PUERTO>]`, o `Q_INTERFAZ=0.0.0.0` (el filtro por red sigue aplicando) | Protocolo.md §7 |
| L-09 | En WSL 2, otra computadora no llega al servidor por la LAN sin configurar algo (NAT) | Así funciona la red de WSL 2 | `networkingMode=mirrored` o Tailscale dentro de WSL | ADR-0013, guía de usuario |
| L-10 | El puerto UDP de búsqueda (5001) es fijo | No se configuró | Si está ocupado, la búsqueda se desactiva sola y el cliente usa la IP | `servidor.py` |

### Protocolo

| ID | Limitación | Cómo vivir con ella | Referencia |
|---|---|---|---|
| L-11 | Una respuesta de más de 1 MiB (por ejemplo, `salida <id>` de un archivo grande) llega recortada, con aviso y `"recortada": true` | El archivo completo está en el servidor: `data/salidas/cola-<id>.out` | ADR-0011 |
| L-12 | El protocolo 1.0 no es compatible con los clientes de antes del 29/11, sin versión: reciben `VERSION_INCOMPATIBLE` | Usar el `cliente.py` de la misma versión que el servidor | Protocolo.md §6 |
| L-13 | Un comando a la vez sobre la cola (candado global); uno lento hace esperar milisegundos a los demás | Aceptable para pocos usuarios; `sleep` en primer plano no bloquea a nadie | ADR-0012 |

### Trabajos y sistema

| ID | Limitación | Cómo vivir con ella | Referencia |
|---|---|---|---|
| L-14 | Los trabajos de fuera de la cola (`sleep N &`, `ejecutar ... &`) no cuentan para el límite, no se guardan, no se recuperan al reiniciar y sus ID vuelven a 1. Si lanzan hijos, pueden dejarlos huérfanos al cancelarlos | Usar `queue` para todo lo que importe | Matriz MT-10, MT-15; guía técnica |
| L-15 | Los archivos `.out`/`.err` crecen sin límite | `queue clear` borra los de trabajos terminados | Guía técnica |
| L-16 | Tras un `kill -9` al servidor, los trabajos de la cola se detienen y se marcan `INTERRUPTED` al reiniciar (no se reanudan desde donde iban); los de fuera de la cola se pierden | Los trabajos en espera sí se retoman solos | ADR-0006, TC-025 |
| L-17 | El entorno de referencia es Linux / WSL 2. En Windows nativo arranca, pero sin señales POSIX ni `/proc` | Verificar y demostrar en Linux o WSL 2 | ADR-0001 |
| L-18 | La operación entre dos computadoras reales se verifica a mano (guion M-01). La parte automática simula el segundo equipo con la IP de LAN de la misma máquina (TC-055) | Ejecutar M-01 y guardar las capturas antes de la entrega | Plan de verificación §8 |

## 3. Defectos corregidos en la integración final

Para el historial. Cada uno tiene un caso que falla sin la corrección.

| Defecto | Causa | Corrección | Caso de regresión |
|---|---|---|---|
| El cliente perdía la conexión ("Se perdió la conexión") al pedir `salida` de más de 64 KiB | Cliente y servidor usaban el mismo límite de 64 KiB para peticiones y respuestas | Límites por sentido; la respuesta se recorta a 1 MiB con aviso | TC-043 |
| Al ser rechazado por límite de clientes o por IP, el cliente decía "Clave incorrecta" o "Se perdió la conexión" | El rechazo no traía `cerrar` y llegaba cuando el cliente ya había escrito (posible RST) | Protocolo 1.0: el rechazo va en lugar del saludo, con `codigo` | TC-045, TC-047, TC-051 |
| `Q_REDES_PERMITIDAS=100.64.0.0/10` (Tailscale) impedía arrancar | Python no marca el rango RFC 6598 como privado | Se acepta de forma explícita | TC-054 |
| Se podía escuchar en una IP pública; la búsqueda UDP escuchaba en todas las interfaces aunque el servidor estuviera en localhost | `Q_INTERFAZ` no se validaba; la búsqueda usaba `""` | `validar_interfaz()`; la búsqueda sigue a la interfaz | TC-050, TC-053 |
| `queue` tumbaba la consola local con `Q_DIRECTORIO_DATOS` fuera del repositorio | `Path.relative_to()` lanzaba `ValueError` | `ruta_visible()` muestra la ruta absoluta si no es relativa | TC-005, TC-016 (corren con datos temporales) |
| La versión del protocolo no existía (RNF-32 pendiente) | — | Protocolo `q-umplidor` 1.0 | TC-038 a TC-041 |
| Pruebas TC-020 a TC-027, TC-005, TC-036 y TC-037 en FAIL o detenidas sobre `main` | Las pruebas eran anteriores a cambios de otras ramas (cola desde el PR #155, autenticación con tiempo límite, aviso de cierre) | Pruebas actualizadas | Las mismas, en PASS |
