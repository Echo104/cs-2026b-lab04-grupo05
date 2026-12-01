# Catálogo del servidor MCP `votoepis` (Lab 11)

**Objetivo:** el sistema VotoEPIS publica una sola vez, mediante MCP, la información y las acciones que necesitan el comité electoral, los auditores y el agente del Lab 10, en lugar de reescribirlas dentro de cada agente (Lab 10 usaba *function calling* dentro del propio agente: N × M). Servidor local con transporte **stdio**, SDK oficial `mcp>=2,<3` (especificación 2026-07-28) y **datos ficticios**.

**Regla de oro del diseño:** exponga lo mínimo; describa con precisión; valide toda entrada; marque la escritura y pida aprobación humana. Y una restricción propia de VotoEPIS: **ninguna capacidad puede revelar quién participó ni por quién votó** (ADR-002, R-06).

## 1. Qué se expone y con qué primitiva
| Capacidad | Primitiva | ¿Escribe? | Justificación |
|---|---|---|---|
| Estado de una elección | Herramienta `estado_eleccion` | No | Consulta con un parámetro que el modelo debe elegir (qué elección). Devuelve datos agregados, nunca identidades. |
| Conteo provisional de la urna | Herramienta `resultados_parciales` | No | Reutiliza `escrutinio.contar`. Solo se permite con la elección cerrada: antes, publicar conteos podría influir en la votación y erosiona el secreto. |
| Estado de las pruebas | Herramienta `ejecutar_pruebas` | No | Verificación rápida para el equipo y el agente; no modifica archivos. |
| Registrar una observación del comité | Herramienta `registrar_observacion` | **Sí, solo crea** | Única escritura: crea un archivo **nuevo** `observaciones/OBS-NN.md`; nunca edita ni borra. |
| Reglamento electoral | Recurso `votoepis://reglamento` | No | Contexto estable que decide el host, no el modelo. |
| Estados y operaciones de la elección | Recurso `votoepis://elecciones/estados` | No | Se deriva del patrón STATE del dominio (`estados.py`), así no se duplica la regla. |
| Decisiones de arquitectura | Recurso plantilla `votoepis://adr/{numero}` | No | Contexto estable identificado por URI (por ejemplo `001`, `002`). |
| Redactar el acta de una elección | Prompt `redactar_acta(eleccion_id, resultados)` | No | Plantilla del equipo que invoca el usuario. |
| Revisar código con la lista de seguridad | Prompt `revisar_codigo(archivo, codigo)` | No | Plantilla del Lab 09 (tarea B: reglas S1–S6) que invoca el usuario. |

**Total:** 4 herramientas (3 de solo lectura y **1** de escritura), 3 recursos (2 fijos y 1 plantilla) y 2 prompts.

## 2. Descripciones de las herramientas (escritas antes de programarlas)
Cada descripción es la que leerá el modelo para elegir la herramienta y sus argumentos; por eso incluye qué hace, el formato de cada parámetro, los valores válidos y qué devuelve.

### `estado_eleccion(eleccion_id)` — solo lectura
> Estado actual de una elección: nombre, estado (CONFIGURADA, ABIERTA, CERRADA, ESCRUTADA o PUBLICADA), horario de apertura y cierre (AAAA-MM-DDTHH:MM), si la ventana de votación está abierta en este instante, cantidad de estudiantes que ya participaron y tamaño del padrón. `eleccion_id`: identificador con el formato EL-AAAA-X, por ejemplo EL-2026-A. No revela quién participó ni por quién votó.

- **Parámetro:** `eleccion_id` (texto, formato `EL-AAAA-X`; si no existe, el error lista los identificadores válidos).
- **Devuelve:** objeto estructurado (`outputSchema`) con `id`, `nombre`, `estado`, `apertura`, `cierre`, `abierta_ahora`, `participantes`, `total_padron` y `listas`.

### `resultados_parciales(eleccion_id)` — solo lectura
> Conteo provisional de la urna de una elección CERRADA, ESCRUTADA o PUBLICADA: votos por lista, votos en blanco, votos válidos (sin contar los blancos) y total. Mientras la elección esté CONFIGURADA o ABIERTA se rechaza, para proteger el secreto del voto y no influir en la votación. `eleccion_id`: por ejemplo EL-2026-A. Es «parcial» porque aún falta la proclamación del comité.

- **Parámetro:** `eleccion_id` (igual que arriba).
- **Devuelve:** objeto estructurado con `eleccion_id`, `estado`, `por_lista`, `en_blanco`, `validos` y `total`.
- **Error útil:** con una elección abierta responde que aún no se publican conteos y cuál es el estado actual, para que el modelo elija otra elección.

### `ejecutar_pruebas()` — solo lectura
> Ejecuta la suite de pruebas (pytest) del proyecto y devuelve la línea de resumen, por ejemplo «74 passed in 2.1s». No modifica archivos.

- **Parámetros:** ninguno. **Devuelve:** una línea de texto.

### `registrar_observacion(eleccion_id, titulo, descripcion)` — **escritura (solo crea)**
> Crea un archivo observaciones/OBS-NN.md con una observación del comité sobre una elección; no modifica ni borra nada existente. `eleccion_id`: por ejemplo EL-2026-A. `titulo`: entre 5 y 80 caracteres. `descripcion`: entre 10 y 1000 caracteres (observado, esperado y evidencia). Devuelve la ruta del archivo creado.

- **Parámetros:** los tres son texto; las longitudes se validan y cada error explica cómo corregir.
- **Devuelve:** la ruta relativa del archivo creado (por ejemplo `observaciones/OBS-01.md`).

## 3. Anotaciones de las herramientas
| Herramienta | `readOnlyHint` | `destructiveHint` | `idempotentHint` | `openWorldHint` |
|---|---|---|---|---|
| `estado_eleccion`, `resultados_parciales`, `ejecutar_pruebas` | verdadero | — | — | falso |
| `registrar_observacion` | falso | falso | falso | falso |

Las anotaciones son **pistas** del servidor, no garantías: el host las usa para decidir qué pedir al usuario que apruebe y solo conviene confiar en ellas con servidores de confianza (como este, que es propio).

## 4. Por qué la herramienta de escritura no puede causar daño irreversible
1. **Solo crea:** escribe un archivo nuevo con nombre generado por el servidor (`OBS-NN`, con NN = mayor número existente + 1); no existe ninguna ruta de edición ni de borrado.
2. **No recibe rutas:** el modelo no controla el nombre ni la carpeta del archivo, por lo que no hay *path traversal* ni sobrescritura.
3. **Entradas acotadas:** `titulo` y `descripcion` tienen longitud máxima y `eleccion_id` debe existir; así tampoco puede llenarse el disco con una sola llamada.
4. **Aislada del flujo electoral:** la observación no cambia el estado de la elección, la urna ni el padrón; es un documento para que el comité lo revise.
5. **Reversible:** el archivo queda en el repositorio y Git permite descartarlo.
6. **Con aprobación humana:** el host pide permiso para ejecutarla y el agente del Lab 10 la somete a la aprobación de una persona (E4).

## 5. Lo que NO se expone (a propósito)
- El padrón y la lista de participantes (datos personales, Ley 29733).
- La urna cruda o cualquier voto individual: solo conteos agregados de elecciones cerradas.
- Cualquier herramienta que abra, cierre, escrute o publique una elección (esas transiciones siguen siendo un flujo fijo del dominio, no una decisión del modelo).
- Herramientas genéricas («ejecutar comando», «leer archivo») y cualquier acceso a credenciales.

## 6. Decisiones de diseño
- **Transporte:** stdio (desarrollo y servidor local); Streamable HTTP queda para el reto.
- **Protocolo:** especificación 2026-07-28 (sin `initialize` ni sesiones; el servidor anuncia versiones con `server/discover`).
- **Reglas de dominio:** el servidor llama a `src/votacion/` (`escrutinio.contar`, `ventana.esta_abierta`, `estados.py`, `dominio.py`); no duplica la lógica.
- **Orden del catálogo:** determinista (el orden de registro), para facilitar la caché del host.
- **Errores:** los errores de entrada se lanzan como `ToolError` con un mensaje que explica cómo corregir; así llegan al modelo como `isError: true` y no como error de protocolo.
