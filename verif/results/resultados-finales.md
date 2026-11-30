# Resultados finales de verificación — Q-umplidor

**Veredicto: PASS** — 56 PASS, 0 FAIL, 0 SKIP (56 casos, 1.5 min).

Generado por `verif/scripts/validar.py` (plan: [plan-de-verificacion.md](../verification-plan/plan-de-verificacion.md)). Criterio: un caso es PASS solo si todas sus comprobaciones pasan; SKIP = no se pudo ejecutar en este equipo, con el motivo.

## Entorno

| Dato | Valor |
|---|---|
| Fecha | 2026-11-29T22:22:15 |
| Commit | `7a7892b` (7a7892b) |
| Rama | `Ruy` |
| Sistema | Linux 6.18.58.1-microsoft-standard-WSL2 (x86_64) |
| Python | 3.14.4 |
| Comando | `python3 verif/scripts/validar.py ` |

## Resumen por suite

| Suite | Script | PASS | FAIL | SKIP | Tiempo | Registro |
|---|---|---|---|---|---|---|
| Construcción | `construccion` | 1 | 0 | 0 | 1 s | [log](FINAL-20261129/logs/construccion.log) |
| Pruebas unitarias | `unitarias` | 9 | 0 | 0 | 0 s | [log](FINAL-20261129/logs/unitarias.log) |
| Avance 01: operación local básica | `avance01` | 8 | 0 | 0 | 7 s | [log](FINAL-20261129/logs/avance01.log) |
| Cola: cancelación y saturación | `cola` | 2 | 0 | 0 | 10 s | [log](FINAL-20261129/logs/cola.log) |
| Avance 02: concurrencia, estados, escalamiento y recuperación | `avance02` | 8 | 0 | 0 | 40 s | [log](FINAL-20261129/logs/avance02.log) |
| Red: mensajes fragmentados y desconexiones | `red` | 10 | 0 | 0 | 5 s | [log](FINAL-20261129/logs/red.log) |
| Protocolo versionado, múltiples clientes y acceso | `acceso` | 18 | 0 | 0 | 31 s | [log](FINAL-20261129/logs/acceso.log) |

## Resultado por caso

| Caso | Requisitos | Resultado | Detalle |
|---|---|---|---|
| BUILD construir.sh | Construcción desde un clon limpio (doc. 04), ADR-0001 | ✅ PASS | OK Python 3.14 (se necesita 3.10 o más nuev; OK solo biblioteca estándar de Python (ADR-; OK src/, verif/scripts/ y verif/test-cases/; OMITIDO pyflakes no está  |
| UT-test_alcance_red test_alcance_red.py | pruebas unitarias | ✅ PASS | 9/9 pruebas |
| UT-test_cierre test_cierre.py | pruebas unitarias | ✅ PASS | 7/7 pruebas |
| UT-test_configuracion test_configuracion.py | pruebas unitarias | ✅ PASS | 6/6 pruebas |
| UT-test_control_acceso test_control_acceso.py | pruebas unitarias | ✅ PASS | 6/6 pruebas |
| UT-test_event_log test_event_log.py | pruebas unitarias | ✅ PASS | 8/8 pruebas |
| UT-test_protocolo test_protocolo.py | pruebas unitarias | ✅ PASS | 12/12 pruebas |
| UT-test_protocolo_version test_protocolo_version.py | pruebas unitarias | ✅ PASS | 14/14 pruebas |
| UT-test_salud test_salud.py | pruebas unitarias | ✅ PASS | 9/9 pruebas |
| UT-test_validacion test_validacion.py | pruebas unitarias | ✅ PASS | 8/8 pruebas |
| CP-001 Enviar un trabajo | MT-01 Enviar un trabajo | ✅ PASS | 'sleep 3 &' fue aceptado y devolvió un ID |
| CP-002 Obtener un identificador único | MT-02 ID único | ✅ PASS | dos trabajos recibieron IDs distintos y consecutivos (1 y 2) |
| CP-003 Ejecutarlo como un proceso separado | MT-03 Proceso separado | ✅ PASS | 'sleep 3 &' devolvió el control en 0.30s (no bloqueó la consola) |
| CP-004 Consultar el estado | MT-04 Consultar estado | ✅ PASS | 'estado 1' devolvió un estado reconocible |
| CP-005 Listar trabajos | MT-05 Listar | ✅ PASS | 'listar' mostró ambos trabajos con encabezado y estado |
| CP-006 Solicitar su cancelación | MT-06 Cancelar | ✅ PASS |  |
| CP-007 Obtener su código de salida | MT-07 Código de salida | ✅ PASS | 'codigo 2' informó el código de salida final (0) |
| CP-008 Manejar comandos inválidos sin terminar el servicio | MT-08 Comando inválido | ✅ PASS | el comando inválido se reportó como error controlado y el servicio siguió respondiendo después |
| TC-005 Cancelar en cola y en ejecución | RF-10 | ✅ PASS |  |
| TC-016 Rechazo explícito con la cola llena | RF-25, RNF-29 | ✅ PASS |  |
| TC-020 Límite configurable de concurrencia | RF-05 | ✅ PASS | 11 comprobaciones |
| TC-021 Estados y tiempos coherentes | RF-06 | ✅ PASS | 14 comprobaciones |
| TC-022 Escalamiento SIGTERM -> SIGKILL sin huérfanos | RF-30, RF-10 | ✅ PASS | 10 comprobaciones |
| TC-023 Tiempo máximo por trabajo | RF-30 | ✅ PASS | 8 comprobaciones |
| TC-024 Proceso hijo terminado desde fuera | RF-06 (robustez) | ✅ PASS | 7 comprobaciones |
| TC-025 Caída abrupta (kill -9) y recuperación | RF-12, RF-13, RNF-10 | ✅ PASS | 10 comprobaciones |
| TC-026 Cierre por SIGTERM / SIGHUP sin huérfanos | RF-13 | ✅ PASS | 7 comprobaciones |
| TC-027 Saturación de la cola con el límite lleno | RF-25, RF-05, RNF-29 | ✅ PASS | 7 comprobaciones |
| TC-028 Mensaje normal | RF-21 | ✅ PASS | 'Límite de concurrencia: 2 (ocupados ahora: 0)\n' |
| TC-029 Mensaje fragmentado byte a byte | RF-21 | ✅ PASS | 22 envíos de 1 byte -> una respuesta completa |
| TC-030 Dos mensajes en un solo envío | RF-21 | ✅ PASS | dos respuestas separadas, en orden |
| TC-031 JSON inválido | RF-21 | ✅ PASS | 'error: petición no válida (el mensaje no es JSON válido)\n' |
| TC-032 Mensaje que no es UTF-8 | RF-21 | ✅ PASS | 'error: petición no válida (el mensaje no está en UTF-8)\n' |
| TC-033 Mensaje demasiado grande | RF-21, RF-22 | ✅ PASS | cortó la conexión tras 832 KB; aviso={"codigo": "MENSAJE_GRANDE", "error": "mensaje dem |
| TC-034 Desconexión a mitad de un comando | RF-22, RF-28 | ✅ PASS | servidor vivo y el trabajo aparece en queue |
| TC-035 Desconexión a mitad de un mensaje | RF-21, RF-22 | ✅ PASS | nada se ejecutó del mensaje partido |
| TC-036 Cliente inactivo | RF-22 | ✅ PASS | cerrada a los 3.0 s (Q_INACTIVIDAD=3); aviso={"codigo": "INACTIVIDAD", "error": "desconectado p |
| TC-037 Reinicio con clientes conectados | RF-22, RF-15 | ✅ PASS | el cliente detectó el cierre y el servidor reabrió el puerto de inmediato |
| TC-038 Saludo con protocolo y versión | RNF-32 | ✅ PASS | saludo={'protocolo': 'q-umplidor', 'version': '1.0', 'servidor': 'RuyPc'} |
| TC-039 Versión compatible (otra MENOR) | RNF-32 | ✅ PASS | cliente 1.7 -> {'ok': True, 'version': '1.0', 'servidor': 'RuyPc'}; luego 'limite' respondió: True |
| TC-040 Versión incompatible (otra MAYOR) | RNF-32, RF-02 | ✅ PASS | respuesta=VERSION_INCOMPATIBLE, cerrada=True, ACCESS_DENIED=1, sesiones abiertas=0 |
| TC-041 Versión ausente o mal escrita | RNF-32, RF-02 | ✅ PASS | None->VERSION_INCOMPATIBLE; 'uno'->VERSION_INCOMPATIBLE; '1'->VERSION_INCOMPATIBLE; 1.0->VERSION_INCOMPATIBLE |
| TC-042 Clave incorrecta con códigos e intentos | RF-02, RNF-15, RNF-32 | ✅ PASS | intentos restantes 2, 1; tercero=DEMASIADOS_INTENTOS; cerrada=True; clave en bitácora=False |
| TC-043 Respuesta grande recortada | RNF-32, RF-21 | ✅ PASS | mensaje de 1020 KiB (máximo 1024), recortada=True, la conexión sigue=True |
| TC-044 Sesión completa con cliente.py | RF-19, RNF-32 | ✅ PASS | código 0; Clave de acceso de RuyPc: Conectado a Q-umplidor en RuyPc (127.0.0.1), protocolo 1.0. \| Servidor de red ............. es |
| TC-045 cliente.py muestra el motivo del rechazo | RNF-21, RF-23 | ✅ PASS | El servidor cerró la conexión: servidor ocupado: ya hay 1 clientes conectados. Intente más tarde. |
| TC-046 Cinco clientes a la vez | RF-23, RF-19, RNF-29 | ✅ PASS | 25 trabajos de 5 clientes a la vez, IDs únicos=True, sin respuesta=0, respuestas cruzadas=0, cola compartida=True |
| TC-047 Límite de clientes y lugar liberado | RF-23, RNF-29 | ✅ PASS | 4.º cliente -> MAX_CLIENTES; tras salir uno, entra otro=True; ACCESS_DENIED MAX_CLIENTES=1 |
| TC-048 Cliente lento no bloquea a los demás | RF-23, RNF-29 | ✅ PASS | respuesta más lenta del tercer cliente: 0 ms (otro a medio mensaje y otro en sleep 4) |
| TC-049 Caída abrupta de un cliente | RF-22, RF-23 | ✅ PASS | servidor vivo=True, Traceback=False, el otro cliente sigue y ve el trabajo=True |
| TC-050 Por defecto solo localhost | RNF-12, RF-20 | ✅ PASS | TCP en ['127.0.0.1'], UDP 5001 en ['127.0.0.1']; conexión a 172.27.176.193:5100 rechazada=True |
| TC-051 IP fuera de las redes permitidas | RF-20, RNF-13 | ✅ PASS | saludo=IP_NO_PERMITIDA: acceso denegado: su dirección no está autorizada. ; ACCESS_DENIED ip=127.0.0.1 |
| TC-052 Red pública impide arrancar | RNF-13 | ✅ PASS | 8.8.8.0/24 -> código 1; 0.0.0.0/0 -> código 1; 127.0.0.1/32,1.1.1.1 -> código 1 |
| TC-053 Interfaz pública impide arrancar | RNF-12, RNF-13 | ✅ PASS | 8.8.8.8 -> código 1; 100.128.0.1 -> código 1 |
| TC-054 VPN y LAN privadas aceptadas | RF-20, RNF-13 | ✅ PASS | arrancó con 100.64.0.0/10,192.168.0.0/16,10.8.0.0/24,127.0.0.1/32; localhost sigue entrando=True |
| TC-055 Filtro por red desde la IP de LAN | RF-20, RNF-13 | ✅ PASS | desde 172.27.176.193 sin autorizar -> IP_NO_PERMITIDA; con Q_REDES_PERMITIDAS=172.27.176.0/24 y Q_INTERFAZ=172.27.176.193 -> entra; localhost ya no llega=True |

## Evidencia

- Registro completo de cada suite: `logs/`.
- Evidencia por caso: `verif/results/<caso>-<fecha>/` (entorno, salida de consola, verificación, `trabajos.json`) y `verif/results/TC-028-037-<fecha>/`, `TC-038-055-<fecha>/` para la red.
- Defectos y limitaciones conocidos: [defectos-y-limitaciones.md](../../docs/Versions/defectos-y-limitaciones.md).
