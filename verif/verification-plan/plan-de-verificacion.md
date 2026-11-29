# Plan de verificación, validación y aceptación — Q-umplidor (versión final)

| Dato | Valor |
|---|---|
| Producto | Q-umplidor (JobRunner) — gestor de trabajos para Linux con acceso por LAN o VPN |
| Versión del plan | 1.0 (entrega final, 29/11/2026) |
| Responsable del plan | Ruy Valle (rol: Verificación) |
| Línea base | Los seis documentos del cliente: brief, requisitos funcionales, requisitos no funcionales, estándares, plan de V&V y hitos |
| Documentos relacionados | [Matriz de trazabilidad](matriz-trazabilidad.md) · [Casos de prueba](../test-cases/casos-de-prueba.md) · [Integración](../test-cases/casos-integracion.md) · [Robustez](../test-cases/casos-robustez.md) · [Resultados finales](../results/resultados-finales.md) · [Defectos y limitaciones](../../docs/Versions/defectos-y-limitaciones.md) |

## 1. Propósito y alcance

Este plan define **qué** se verifica, **cómo**, **con qué criterio** se decide PASS o FAIL y
**dónde queda la evidencia**, para demostrar que la versión final cumple los requisitos y
puede presentarse a aceptación.

**Dentro del alcance:** ejecución local de trabajos, cola y límite de concurrencia, estados y
tiempos, cancelación y escalamiento, persistencia y recuperación, bitácora, liberación de
recursos, servicio de red, cliente remoto, protocolo versionado, mensajes fragmentados,
desconexiones, múltiples clientes, restricción de acceso, salud y cierre controlado.

**Fuera del alcance:** rendimiento con miles de clientes, cifrado del canal (lo hace la VPN),
Windows nativo (el entorno de referencia es Linux / WSL 2) y la seguridad ante un atacante que
ya tiene la clave dentro de la red permitida (ver ADR-0008, amenazas).

## 2. Niveles de prueba

| Nivel | Qué verifica | Cómo | Dónde |
|---|---|---|---|
| Unitarias | Reglas aisladas: protocolo, versión, validación, control de acceso, alcance de red, salud, cierre, configuración, bitácora | `unittest`, sin procesos ni red real (`socketpair`) | `verif/test-cases/test_*.py` |
| Integración (consola) | `main.py` completo con procesos reales: cola, límite, estados, señales, persistencia, recuperación | Scripts que escriben en la consola y revisan la salida, `ps`, `/proc` y `trabajos.json` | `test_avance1_completo.py`, `prueba_cola.sh`, `prueba_avance02_ruy.py` |
| Sistema (red) | `servidor.py` + clientes por TCP: protocolo, fragmentación, desconexiones, clientes simultáneos, acceso | Scripts que arrancan el servidor en una carpeta temporal y se conectan con sockets y con `cliente.py` | `prueba_red.py`, `prueba_protocolo_acceso.py` |
| Aceptación | Las demostraciones que pide el cliente, incluida la operación entre dos equipos | Guion manual (sección 8) más los resultados automáticos | Sección 8 de este plan y `verif/results/` |

## 3. Entorno de verificación

| Elemento | Requisito |
|---|---|
| Sistema | Linux o WSL 2 (Ubuntu). Se usan `/proc`, `ps`, grupos de procesos y señales POSIX |
| Python | 3.10 o posterior; solo biblioteca estándar (ADR-0001). `pyflakes` es opcional |
| Puertos libres | TCP 5000 (`prueba_red.py`), TCP 5100 (`prueba_protocolo_acceso.py`), UDP 5001 (búsqueda) |
| Estado inicial | Clon limpio o sin Q-umplidor corriendo. Las pruebas usan carpetas temporales y **no tocan `data/`** del repositorio |
| Red | Para la parte automática basta una computadora: TC-055 usa la IP de LAN de la misma máquina para simular otro equipo. La operación real entre dos equipos se verifica a mano (M-01) |

Cada evidencia registra fecha, commit, sistema, versión de Python y la configuración usada (`entorno.txt`).

## 4. Criterios

**PASS / FAIL / SKIP por caso**
- **PASS:** todas las comprobaciones del caso se cumplen.
- **FAIL:** al menos una comprobación no se cumple, el script lanza una excepción o el servidor
  muestra un `Traceback`.
- **SKIP:** el caso no se puede ejecutar en ese equipo, por ejemplo sin IP privada además de
  localhost. Se reporta con el motivo y **no cuenta como PASS**.

**Entrada** (antes de correr la validación formal): el código compila sin advertencias
(`construir.sh`), los puertos están libres y el commit a verificar está identificado.

**Salida** (para declarar la versión lista para entregar):
1. `bash validar.sh` termina con `VALIDACIÓN: PASS` (0 FAIL) en un clon limpio del commit
   etiquetado.
2. Todo requisito de la matriz tiene al menos un caso PASS o una evidencia manual.
3. La demostración entre dos equipos (M-01) tiene evidencia.
4. Cada defecto abierto está en [defectos-y-limitaciones.md](../../docs/Versions/defectos-y-limitaciones.md)
   con su impacto y su forma de evitarlo.

**Regresión:** cada corrección de un defecto agrega o ajusta un caso que falla sin la
corrección. Por ejemplo, TC-025/026 para INC-002 y TC-043 para el corte con salidas grandes.
Antes de etiquetar se corre la validación completa, no solo la suite tocada.

## 5. Inventario de pruebas

| Suite (`validar.sh`) | Script | Casos | Requisitos principales | Evidencia |
|---|---|---|---|---|
| `construccion` | `construir.sh` | BUILD | Construcción reproducible (doc. 04), ADR-0001 | `FINAL-<fecha>/logs/construccion.log` |
| `unitarias` | `python3 -m unittest discover -s verif/test-cases` | 79 pruebas en 9 módulos | RF-02, RF-14, RF-15, RF-16, RF-20, RF-21, RF-24, RNF-13, RNF-32 | `logs/unitarias.log` |
| `avance01` | `test_avance1_completo.py` | CP-001 a CP-008 | MT-01 a MT-08 | `logs/avance01.log` |
| `cola` | `prueba_cola.sh` | TC-005, TC-016 | RF-10, RF-25, RNF-29 | `verif/results/TC-005-<fecha>/`, `TC-016-<fecha>/` |
| `avance02` | `prueba_avance02_ruy.py` | TC-020 a TC-027 | RF-05, RF-06, RF-10, RF-12, RF-13, RF-25, RF-30, RNF-10, RNF-29 | `verif/results/TC-02x-<fecha>/` |
| `red` | `prueba_red.py` | TC-028 a TC-037 | RF-15, RF-21, RF-22, RF-28 | `verif/results/TC-028-037-<fecha>/` |
| `acceso` | `prueba_protocolo_acceso.py` | TC-038 a TC-055 | RNF-32, RF-19, RF-20, RF-23, RNF-12, RNF-13, RNF-21, RNF-29 | `verif/results/TC-038-055-<fecha>/` |
| Manual | Guion M-01 (sección 8) | M-01 | MT-23 a MT-25, RF-20 en una red real | `verif/results/Evidencia-de-operacion-local-y-remota.md` |

Los casos CP-009 a CP-020 y los de integración y robustez (`casos-integracion.md`,
`casos-robustez.md`) se ejecutaron a mano en el Avance 02 y su evidencia está en las imágenes
de `verif/results/img/`.

## 6. Cómo ejecutar

```bash
git clone https://github.com/Qiskit421/Q-umplidor.git && cd Q-umplidor
git switch --detach v1.0.0          # el tag de la entrega
bash construir.sh                   # entorno, dependencias, compilación, unitarias (segundos)
bash validar.sh                     # todo, con resultado PASS/FAIL por caso (unos 2 minutos)
bash validar.sh red acceso          # solo algunas suites
python3 verif/scripts/prueba_protocolo_acceso.py TC-046   # un caso
```

`validar.sh` deja:
- `verif/results/FINAL-<fecha>/resumen.md`: veredicto, entorno, tabla por suite y tabla por
  caso con sus requisitos.
- `resultados.json`: lo mismo, para programas.
- `logs/<suite>.log`: la salida completa de cada suite.
- Una copia del último resumen en `verif/results/resultados-finales.md`.

Termina con código 0 solo si no hay FAIL.

## 7. Evidencia

- **No se edita a mano.** La genera el script; si algo cambia, se vuelve a correr.
- **Estructura:** `verif/results/<caso>-<fecha>/` con `entorno.txt`, `salida_consola.txt`,
  `verificacion.txt` (cada comprobación) y `trabajos.json` cuando aplica. Para la red:
  `TC-028-037-<fecha>/` y `TC-038-055-<fecha>/`.
- **La evidencia formal** de la entrega es la de `FINAL-<fecha>` generada en un clon limpio del
  commit etiquetado. Las carpetas de fechas anteriores se conservan como historial de cada avance.
- **Evidencia manual** (dos equipos, capturas): en
  `verif/results/Evidencia-de-operacion-local-y-remota.md`, con fecha, IP de cada equipo,
  configuración y capturas en `verif/results/img/`.

## 8. Validación y aceptación: demostraciones finales

| Demostración que pide el cliente | Cómo se demuestra | Respaldo |
|---|---|---|
| Instalación o construcción desde un clon limpio | `git clone` → `git switch --detach v1.0.0` → `bash construir.sh` → `bash validar.sh` | BUILD + resumen FINAL |
| Operación local | `python3 src/main.py`: `queue sleep 20`, `queue`, `salida <id>`, `estado`/`listar` | CP-001 a CP-008, TC-020, TC-021 |
| Operación entre dos equipos (LAN o VPN) | Guion M-01 | M-01, TC-055, MT-23 a MT-25 |
| Concurrencia y saturación | `limite 1` + 4 × `queue sleep 30` con `Q_CAPACIDAD_COLA=2` → `cola llena`; 6 clientes con `Q_MAX_CLIENTES=5` → `servidor ocupado` | TC-020, TC-027, TC-016, TC-046, TC-047 |
| Cancelación | `queue cancelar <id>` local y desde el cliente, con un trabajo que ignora SIGTERM | TC-005, TC-022, CP-013 |
| Recuperación después de reinicio | `kill -9` al servidor con trabajos corriendo y en cola → arrancar de nuevo → `queue` | TC-025, INC-002 |
| Manejo de una falla | Cualquiera de: `kill -9` (TC-025), cliente que se cae con RST (TC-049), cliente a medio mensaje (TC-035), mensaje de 10 MB (TC-033) | Esos casos + INC-001/INC-002 |
| Trazabilidad de un requisito al azar | Procedimiento T-01 | Matriz + resumen FINAL |

### M-01 — Operación entre dos equipos (manual)

**Objetivo:** demostrar el envío, la consulta, el listado, la salida y la cancelación remotos
entre dos computadoras, y el rechazo de una tercera red no autorizada.

1. **Servidor (equipo A).** Con LAN: `Q_INTERFAZ=<IP-LAN-de-A> Q_REDES_PERMITIDAS=<red-LAN>/24,127.0.0.1/32 python3 src/servidor.py`.
   Con Tailscale: `Q_INTERFAZ=<IP-100.x-de-A> Q_REDES_PERMITIDAS=<IP-100.x-de-B>/32,127.0.0.1/32 python3 src/servidor.py`.
   En WSL 2 para la LAN, activa antes `networkingMode=mirrored` (ADR-0013).
2. **Captura 1:** la pantalla del servidor con la dirección, `Protocolo: q-umplidor 1.0`, las redes admitidas y el máximo de clientes.
3. **Cliente (equipo B):** `python3 src/cliente.py <IP-de-A>`, con la clave → **captura 2:** "Conectado ... protocolo 1.0".
4. Desde B: `queue sleep 60`, `queue echo hola-desde-B`, `queue`, `salida 2`, `queue cancelar 1`, `queue`, `salud` → **captura 3**.
5. En A: `queue` y `eventos` → **captura 4:** el mismo trabajo y los eventos `CLIENT_CONNECTED` con la IP de B.
6. **Rechazo:** reinicia A con `Q_REDES_PERMITIDAS=127.0.0.1/32` y conéctate desde B → **captura 5:** "acceso denegado" en B y `ACCESS_DENIED motivo=IP_NO_PERMITIDA ip=<IP-de-B>` en A (`eventos`).
7. Anota la fecha, las IP, el tipo de red (LAN o VPN) y el commit en `Evidencia-de-operacion-local-y-remota.md`.

**PASS** si los pasos 3 a 6 muestran lo esperado y en el paso 6 el acceso se rechaza con el motivo.

### T-01 — Trazabilidad de un requisito elegido al azar

1. Elegir un ID de la matriz (por ejemplo, RNF-32 o RF-23).
2. Matriz → fila MT-xx: requisito, ubicación en el código y caso asociado.
3. Abrir el código señalado y mostrar la función.
4. `casos-de-prueba.md` → el caso: entrada y resultado esperado.
5. `resultados-finales.md` → el mismo caso con su resultado y la carpeta de evidencia.
6. Si aplica: el ADR que explica la decisión y el commit o PR que la implementó.

## 9. Manejo de fallas durante la verificación

1. Un FAIL se reproduce corriendo solo ese caso (por ejemplo, `prueba_protocolo_acceso.py TC-047`).
2. Si es un error del producto: se abre un Issue con la plantilla de defecto y se corrige con
   un caso de regresión. Si afectó a una funcionalidad ya entregada, se documenta como
   incidente (`docs/incidents/INC-xxx.md`).
3. Si es un error de la prueba (por ejemplo, una prueba que quedó desactualizada al integrar
   otra rama), se corrige la prueba y se explica en el commit qué cambió y por qué.
4. Lo que no se corrige para la entrega se registra en
   [defectos-y-limitaciones.md](../../docs/Versions/defectos-y-limitaciones.md).

**Hallazgos de la integración final (29/11/2026)**, todos corregidos y verificados:
- TC-036 y TC-037 fallaban en `main` porque las pruebas de red eran anteriores a la
  autenticación con tiempo límite y al aviso de cierre. Se corrigieron las pruebas.
- `prueba_avance02_ruy.py` se detenía con `KeyError`: los casos usaban `sleep N &`, que desde el
  PR #155 ya no pasa por la cola. Se reescribieron con `queue`.
- `prueba_cola.sh` usaba `cancelar` para trabajos de la cola y borraba `data/`. Ahora usa
  `queue cancelar` y datos temporales.
- **Defecto del producto:** `queue` tumbaba la consola local si `Q_DIRECTORIO_DATOS` estaba fuera
  del repositorio. Corregido en `main.py` (`ruta_visible`) y cubierto por TC-005/TC-016.
- **Defectos del producto (red):** el cliente perdía la conexión con salidas de más de 64 KiB y
  mostraba "Clave incorrecta" al ser rechazado por límite de clientes. Corregidos con el
  protocolo 1.0 y cubiertos por TC-043 y TC-045.
- **Defecto del producto (acceso):** el rango de VPN `100.64.0.0/10` (Tailscale) impedía
  arrancar. Corregido (ADR-0013) y cubierto por TC-054.

## 10. Riesgos de la verificación

| Riesgo | Mitigación |
|---|---|
| Pruebas con tiempos (`sleep`, gracia, inactividad) que fallan en una máquina lenta | Márgenes amplios (por ejemplo, el tiempo máximo se acepta entre 2 y 4.5 s); se repite el caso solo antes de declarar FAIL |
| Puertos 5000/5100 ocupados por un servidor abierto | `validar.sh` revisa los puertos al inicio y se detiene con un mensaje |
| WSL 2 con NAT impide la demo entre dos equipos | Modo `mirrored` o Tailscale dentro de WSL (ADR-0013) |
| Evidencia de fechas distintas mezclada | El resumen FINAL indica el commit y la fecha; solo cuenta la corrida en el clon limpio del tag |
