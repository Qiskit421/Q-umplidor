<p align="center">
  <img src="verif/results/img/q-umplidor-logo.png" alt="Logo de Q-umplidor" width="480">
</p>
 
*Proyecto de Qiskit Team*
 
## 🎯 Propósito

**Q-umplidor** es un gestor de trabajos para Linux. Permite ejecutar procesos en primer o segundo plano, administrar una cola de trabajos y consultar su estado, salida y errores. Se puede usar desde la consola local o mediante un cliente de red.

La cola admite un límite configurable de concurrencia y permite cancelar trabajos en espera o en ejecución. El sistema guarda los metadatos de los trabajos y una bitácora de eventos. Al reiniciar, retoma los trabajos en espera e identifica los que se interrumpieron durante la ejecución.

## 👥 Integrantes

| Nombre | Rol | Correo |
|--------|-----|--------|
| Diego Misael Camacho Nuño  | Responsable principal | diego.camacho8526@alumnos.udg.mx  |
| Marlene Ximena Sandoval Garcia | Ingeniería | marlene.sandoval5114@alumnos.udg.mx |
| Ruy Eleazar Valle Rojas | Verificación | ruy.valle6299@alumnos.udg.mx |
| Oscar Omar Aguilera De La Torre | Revisor de producto | oscar.aguilera7936@alumnos.udg.mx |

## 🏗️ Construcción, ejecución y prueba

- **Lenguaje:** Python 3.10 o posterior. Usa la biblioteca estándar de Python.
- **Sistema:** Linux o WSL 2 (Ubuntu).

```bash
git clone https://github.com/Qiskit421/Q-umplidor.git
cd Q-umplidor
./construir.sh
bash validar.sh
```

`./construir.sh` revisa el entorno y ejecuta las pruebas unitarias. `bash validar.sh` ejecuta **todas** las pruebas automatizadas (consola, cola, recuperación, red, protocolo, múltiples clientes y acceso) y deja el resultado PASS/FAIL de cada caso en `verif/results/FINAL-<fecha>/resumen.md`. Para usarlo, cierra Q-umplidor y deja libres los puertos TCP `5000` y `5100`. (`./construir.sh --completo` sigue disponible como comprobación intermedia.)

| Para | Comando |
|---|---|
| Consola local | `python3 src/main.py` |
| Servidor de red | `python3 src/servidor.py` |
| Cliente remoto | `python3 src/cliente.py`, `python3 src/cliente.py <ip>` o `python3 src/cliente.py <ip>:<puerto>` |
| Servidor para la LAN o la VPN | `Q_INTERFAZ=<ip-lan-o-vpn> Q_REDES_PERMITIDAS=<red>/24,127.0.0.1/32 python3 src/servidor.py` ([guía de usuario](docs/user-guide/guia-de-usuario.md#uso-por-red-servidor-cliente-y-acceso-lan-o-vpn)) |

**Prueba local.** Abre la consola, ejecuta `queue sleep 30` y usa `queue` para consultar el trabajo. Puedes cancelarlo con `queue cancelar <id>`.

**Prueba remota.** Inicia el servidor y abre el cliente en otra terminal. Introduce la clave que muestra el servidor y envía `queue sleep 30` desde el cliente. Ejecuta `queue` en la consola del servidor para comprobar que aparece el mismo trabajo.

Consulta la [guía de construcción](docs/technical-guide/Construccion.md), la [guía de usuario](docs/user-guide/guia-de-usuario.md) y las [notas de versión](docs/Versions/release-notes.md).

### 📁 Estructura del proyecto

```text
Q-umplidor/
├── README.md
├── src/                         # Código de producción
├── docs/
│   ├── user-guide/              # Instalación y operación
│   ├── technical-guide/          # Arquitectura, protocolo y persistencia
│   ├── decisions/               # Decisiones de arquitectura (ADR)
│   ├── ai-usage/                # Registro del uso de IA
│   ├── change-requests/         # Cambios y análisis de impacto
│   ├── incidents/               # Incidentes y correcciones
│   └── Versions/                # Notas de versión
├── verif/
│   ├── verification-plan/       # Plan y matriz de trazabilidad
│   ├── test-cases/              # Casos de prueba
│   ├── scripts/                 # Pruebas automatizadas
│   ├── test-data/               # Datos controlados
│   └── results/                 # Evidencia y resultados
├── project-management/          # Cronograma, roles, minutas y acuerdos
└── .github/
    └── ISSUE_TEMPLATE/          # Plantillas de trabajo y defectos
```

### ⌨️ Comandos principales

La lista completa está disponible con `help`.

| Comando | Qué hace |
|---|---|
| `sleep N` / `sleep N &` | Ejecuta un trabajo directo en primer o segundo plano |
| `listar`, `estado <id>`, `codigo <id>`, `cancelar <id>` | Lista, consulta o cancela trabajos directos |
| `queue <comando>` | Envía un trabajo a la cola y devuelve su ID |
| `queue` | Lista los trabajos de la cola con su estado, tiempo, ruta de salida y código de salida cuando está disponible |
| `queue cancelar <id>` | Cancela un trabajo de la cola en espera o en ejecución |
| `salida <id>` / `errores <id>` | Muestra la salida estándar o de error de un trabajo de la cola |
| `limite [N]` | Consulta o cambia el límite de concurrencia de la cola |
| `eventos [id]` | Consulta la bitácora general o la de un trabajo |

## Arquitectura

La consola local y el servidor de red usan el mismo intérprete de comandos. El gestor puede iniciar trabajos directos o despachar trabajos de la cola según el límite de concurrencia. Cada trabajo se ejecuta como un proceso hijo. Los metadatos de la cola, las salidas y la bitácora se guardan en `data/`.

```mermaid
flowchart TD
    L["Consola local"] --> I["Intérprete de comandos"]
    R["Cliente remoto"] --> S["Servidor TCP"]
    S --> I
    I --> G["Gestor de trabajos"]
    G -->|Ejecución directa| P["Procesos hijos"]
    G --> Q["Cola de espera"]
    Q -->|Según el límite de concurrencia| P
    G --> D["Metadatos, salidas y bitácora"]
```

Más detalles en la [guía técnica](docs/technical-guide/Arquitectura.md) y en las [decisiones de arquitectura](docs/decisions/).

## Modelo de estados

| Estado de la cola | Significado |
|---|---|
| `QUEUED` | Espera un turno de ejecución |
| `RUNNING` | Se está ejecutando como proceso hijo |
| `SUCCEEDED` | Terminó correctamente |
| `FAILED` | Terminó con error |
| `CANCELED` | Se canceló mientras esperaba o se ejecutaba |
| `INTERRUPTED` | La ejecución se interrumpió al detenerse el servicio |

Las transiciones se explican en el [modelo de estados](docs/technical-guide/ModeloDeEstados.md).

### 🔹 Planeación

El proyecto se desarrolló en tres etapas. Primero se implementó la ejecución y el control local de trabajos. Después se incorporaron la cola, la captura de salidas y la recuperación tras un reinicio. En la última etapa se integró el acceso por red al gestor de trabajos. La planificación de estas etapas se recoge en el [cronograma](project-management/cronograma.md).

### 🔸 Verificación

El [plan de verificación](verif/verification-plan/plan-de-verificacion.md) define los niveles de prueba, los criterios PASS/FAIL y las demostraciones finales. La [matriz de trazabilidad](verif/verification-plan/matriz-trazabilidad.md) relaciona los requisitos con su implementación y sus pruebas, y los [resultados finales](verif/results/resultados-finales.md) muestran el PASS/FAIL de cada caso. Los [defectos y limitaciones conocidos](docs/Versions/defectos-y-limitaciones.md) y el [índice de ADR](docs/decisions/README.md) completan la entrega. El protocolo de red está especificado en [Protocolo.md](docs/technical-guide/Protocolo.md) (versión 1.0). Los resultados de consola, cola y red se documentan en [verif/results/](verif/results/).

La [evidencia de operación local y remota](verif/results/Evidencia-de-operacion-local-y-remota.md) muestra el arranque del servidor, su descubrimiento desde el cliente, el envío de un trabajo por red y la consulta del mismo trabajo desde la consola local.

## 📊 Estado del proyecto

Q-umplidor está en su versión final. El gestor reúne la ejecución y supervisión de trabajos, la cola persistente y el acceso desde clientes de red. Las [notas de versión](docs/Versions/release-notes.md) detallan las funciones incluidas, las limitaciones conocidas y los pasos para reproducir la versión.
