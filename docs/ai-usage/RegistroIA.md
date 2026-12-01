# 🤖 Registro de uso de IA

Aquí anotamos cada vez que usamos IA para generar, revisar o modificar algo del proyecto ***Q-umplidor***. La tabla es el resumen; el detalle de cada entrada (objetivo, resultado, revisión, cambios, prueba y aprendizaje) está en [detalle-uso-ia.md](detalle-uso-ia.md).

El estándar del cliente (doc. 04) pide que en el registro haya, como mínimo:

- un resultado **aceptado** después de verificarlo,
- un resultado **modificado** porque tenía una deficiencia,
- un resultado **rechazado**, con el motivo técnico.

La columna **Decisión** marca cuál de los tres fue cada uso.

---

| ID | Fecha | Integrante | Herramienta | Archivo(s) | Propósito | Decisión |
|----|-------|------------|-------------|------------|-----------|----------|
| IA-001 | 01/10/2026 | Marlene | Claude AI | `docs/ai-usage/` | Plantilla para registrar el uso de IA | Modificado |
| IA-002 | 01/10/2026 | Ruy Valle | Claude AI | `src/main.py` | Implementar RF-04, RF-09 y RF-07 (`sleep N &`, `listar`, `codigo`) | Modificado |
| IA-003 | 01/10/2026 | Ruy Valle | Claude AI | `verif/scripts/test_funcional_avance1.py` | Script de verificación del Avance 1 | Modificado |
| IA-004 | 07/02/2026 | Misael | ChatGPT | `src/main.py` | Ejemplo de cómo se ve en terminal enviar un trabajo y mostrar el ID | Aceptado |
| IA-005 | 10/02/2026 | Misael | ChatGPT | `casos-de-prueba.md`, `matriz-trazabilidad.md` | Ejemplos de casos de prueba y matriz de trazabilidad | Aceptado |
| IA-006 | 25/10/2026 | Oscar | Claude AI | `src/main.py` | Captura separada de stdout y stderr (RF-11) | Modificado |
| IA-007 | 25/10/2026 | Oscar | Claude AI | `docs/technical-guide/Arquitectura.md`, `docs/user-guide/guia-de-usuario.md` | Actualizar las guías técnica y de usuario al código real | Aceptado |
| IA-008 | 25/10/2026 | Oscar | Claude AI | — (comando de terminal, no se integró) | Consultar desde la terminal el estado y los issues ligados del PR #129 | Rechazado |
| IA-009 | 28/10/2026 | Oscar | Claude AI | `src/main.py`, `verif/scripts/prueba_cola.sh` | Cancelación en cola (RF-10) y rechazo con cola llena (RF-25) sobre la cola del PR #130 | Modificado |
| IA-010 | 28/10/2026 | Oscar | Claude AI | `docs/incidents/INC-001.md`, guías | Redactar el incidente INC-001 y actualizar las guías con la cola | Aceptado |
| IA-011 | 29/10/2026 | Oscar | Claude AI | `src/main.py`, `verif/scripts/prueba_cola.sh` | Alias `queue cancelar <id>` | Aceptado |
| IA-012 | 30/10/2026 | Ruy Valle | Claude AI | `src/concurrencia.py`, `src/estados.py`, `src/escalamiento.py`, `src/main.py` | Límite de concurrencia (RF-05), estados y tiempos (RF-06) y escalamiento (RF-30) | Modificado |
| IA-013 | 30/10/2026 | Ruy Valle | Claude AI | `docs/decisions/ADR-0004..0007.md`, `docs/technical-guide/ArquitecturaSistema.md` | ADR de concurrencia, persistencia, recuperación y cancelación; documento de arquitectura | Modificado |
| IA-014 | 01/11/2026 | Ruy Valle | Claude AI | `src/recuperacion.py`, `verif/scripts/prueba_avance02_ruy.py`, `docs/incidents/INC-002.md` | Recuperar huérfanos tras `kill -9`, script de verificación TC-020..027 e incidente INC-002 | Modificado |
| IA-015 | 06/11/2026 | Misael | Claude AI | `src/main.py` | Como ajustar el comando para que `queue` muestra la cola con referencias | Modificado |
| IA-016 | 06/11/2026 | Misael | Claude AI | `src/main.py` | Revision para que `queue` y sus comandos (`queue`, `queue clear`, y sus comandos siguientes ) | Modificado |
| IA-017 | 25/11/2026 | Oscar | Claude AI | `src/protocolo.py`, `src/servidor.py`, `src/cliente.py`, `verif/scripts/prueba_red.py`, guía técnica (sección 10), casos de prueba, matriz | Manejo de mensajes fragmentados y de desconexiones en la red (RF-21, RF-22, RF-28) | Modificado |
| IA-018 | 25/11/2026 | Oscar | Claude AI | `docs/technical-guide/Arquitectura.md`, `Construccion.md`, `construir.sh`, `verif/test-cases/test_protocolo.py`, `README.md` | Guía técnica final y mecanismo de construcción reproducible | Modificado |
| IA-019 | 29/11/2026 | Ruy Valle | Claude AI | `src/protocolo.py`, `src/servidor.py`, `src/cliente.py`, `src/control_acceso.py`, `src/main.py` (`ruta_visible`), `verif/scripts/` (`prueba_protocolo_acceso.py`, `validar.py`, ajustes a `prueba_avance02_ruy.py`, `prueba_red.py`, `prueba_cola.sh`), `validar.sh`, ADR-0011..0013, plan de verificación, defectos y limitaciones | Protocolo versionado, múltiples clientes, restricción de acceso, script de validación y documentación de verificación de la entrega final | Modificado |
| IA-020 | 30/11/2026 | Oscar | Claude AI | `docs/change-requests/CR-001.md`, `docs/change-requests/README.md` | Change Request CR-001 y su análisis de impacto | Modificado |

> Para agregar una entrada: añade la fila aquí y su sección en `detalle-uso-ia.md` con el mismo ID.
