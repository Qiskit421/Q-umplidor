# Decisiones de arquitectura (ADR)

Cada ADR registra un problema, las alternativas, la decisión, sus consecuencias y la evidencia
que la respalda. Un ADR aceptado no se borra: si una decisión cambia, se escribe uno nuevo que
lo **reemplaza** o lo **complementa**, y el anterior queda como historial.

**Estados:** *Propuesto* (en discusión o sin evidencia) · *Aceptado* (implementado y verificado) · *Reemplazado* / *Resuelto por* (otro ADR tomó la decisión).

| ADR | Decisión | Estado | Responsable | Requisitos | Evidencia principal |
|---|---|---|---|---|---|
| [0001](ADR-0001.md) | Python 3, solo biblioteca estándar | Aceptado | Ruy (Hito 0) | — | `construir.sh` paso 2 (sin dependencias externas) |
| [0002](ADR-0002.md) | Pool fijo de hilos | Reemplazado por 0004 | Ruy (Hito 0) | RF-04 | — |
| [0003](ADR-0003.md) | Persistencia (propuesta abierta: archivos o SQLite) | Resuelto por 0005 | Ruy (Hito 0) | RF-12 | — |
| [0004](ADR-0004.md) | Despachador con límite de concurrencia configurable | Aceptado | Ruy | RF-03, RF-05, RF-06 | TC-020, TC-027 |
| [0005](ADR-0005.md) | Persistencia en JSON con escritura atómica | Aceptado | Ruy | RF-12, RNF-11, RNF-28 | TC-025, MT-15 |
| [0006](ADR-0006.md) | Recuperación al reiniciar y cierre ordenado | Aceptado | Ruy | RF-13, RNF-10 | TC-025, TC-026, INC-002 |
| [0007](ADR-0007.md) | Cancelación con escalamiento SIGTERM → SIGKILL | Aceptado | Ruy | RF-10, RF-30 | TC-022, TC-023 |
| [0008](ADR-0008.md) | Control de acceso por red permitida y validación de solicitudes | Aceptado (complementado por 0011 y 0013) | Marlene | RF-02, RF-20, RF-23, RNF-12..16 | TC-047, TC-051, `test_control_acceso.py` |
| [0009](ADR-0009.md) | Resumen de salud del servicio (`salud`) | Aceptado | Marlene | RF-24 | `test_salud.py`, TC-044 |
| [0010](ADR-0010.md) | Cierre controlado y liberación de recursos | Aceptado | Marlene | RF-15, RNF-25, RNF-30 | `test_cierre.py`, TC-026, TC-037 |
| [0011](ADR-0011.md) | Protocolo de red documentado y versionado (`q-umplidor` 1.0) | Aceptado | Ruy | RNF-32, RF-19, RF-21, RNF-21 | TC-038 a TC-045, [Protocolo.md](../technical-guide/Protocolo.md) |
| [0012](ADR-0012.md) | Atención de múltiples clientes (hilo por cliente, `Q_MAX_CLIENTES`) | Aceptado | Ruy | RF-23, RNF-29, RF-19 | TC-046 a TC-049 |
| [0013](ADR-0013.md) | Alcance de red: localhost, LAN autorizada o VPN | Aceptado | Ruy | RF-20, RNF-12, RNF-13 | TC-050 a TC-055 |

## Decisiones técnicas que pide el cliente y dónde están

| Tema del brief | ADR |
|---|---|
| Lenguaje y herramientas | 0001 |
| Arquitectura | 0001, 0004, [guía técnica](../technical-guide/Arquitectura.md) |
| Procesos, concurrencia e IPC | 0002 → 0004, 0012 |
| Persistencia y recuperación | 0003 → 0005, 0006 |
| Protocolo de red | 0011 |
| Cancelación de trabajos | 0007 |
| Saturación y manejo de recursos | 0004 (cola llena), 0010, 0012 (límite de clientes) |
| Acceso mediante LAN o VPN | 0008, 0013 |

## Cómo escribir uno nuevo

Copia la estructura de ADR-0011: datos (estado, fecha, responsable, requisitos), contexto y
problema, alternativas con pros y contras, decisión, consecuencias positivas y negativas, y
requisitos con su evidencia (caso de prueba, commit o incidente). Agrega la fila a esta tabla.
