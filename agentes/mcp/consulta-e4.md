# E4 — El agente del Lab 10 usando el servidor MCP

El agente del Lab 10 (núcleo ReAct, contrato y política) **no cambió**: las herramientas ya no están escritas dentro de su código, las descubre en el servidor `votoepis` mediante el adaptador [`herramientas_mcp.py`](agente/herramientas_mcp.py) (patrón Adapter del Lab 07). Lo único que se amplió fue la política (`requieren_aprobacion`) para que una **persona apruebe la herramienta de escritura** que el servidor marca en sus anotaciones.

**Consulta de negocio** (requiere 2 o más herramientas y una escritura):
> Revisa la elección más reciente entre EL-2026-A (1.er turno) y EL-2026-B (2.º turno). Si los votos en blanco superan el 8 % del total de votos, registra una observación del comité con las cifras.

Cómo se ejecuta: `python agentes/mcp/correr_mcp.py` (trayectoria grabada) o con `--interactivo` para pegar las respuestas de su asistente. El agente se conecta **a través del espía** ([`espia.py`](cliente/espia.py)), por eso quedaron la trayectoria ([`consulta01.json`](trayectorias/consulta01.json)), la traza del agente ([`consulta01.jsonl`](trazas/consulta01.jsonl)) y el tráfico JSON-RPC ([`mcp_trafico.jsonl`](trazas/mcp_trafico.jsonl)).

![Trayectoria del agente analista](trazas/consulta01.png)

## Trayectoria (herramientas ejecutadas a través de MCP)
| Paso | Pensamiento (resumen) | Acción vía MCP | Observación |
|---|---|---|---|
| 1 | Revisar cómo se tratan los votos en blanco | `leer_recurso(votoepis://reglamento)` | Texto del reglamento (artículo 4: los blancos se informan aparte) |
| 2 | La elección más reciente por fecha es EL-2026-B | `resultados_parciales(EL-2026-B)` | **ERROR** (`isError`): la elección está ABIERTA y no publica conteos; indica que EL-2026-A sí tiene |
| 3 | Confirmar el estado antes de cambiar de elección | `estado_eleccion(EL-2026-B)` | ABIERTA, 37 participantes |
| 4 | La más reciente que ya cerró es EL-2026-A | `resultados_parciales(EL-2026-A)` | Lista 1: 52; Lista 2: 38; en blanco: 10; válidos: 90; total: 100 |
| 5 | 10 % de blancos supera el 8 %: registrar (pide aprobación) | `registrar_observacion(...)` | **Aprobada por el humano**; creado `observaciones/OBS-01.md` |
| 6 | Responder | final | Resumen: cifras, observación registrada y B aún abierta |

## Error de la herramienta que el agente corrigió solo
En el paso 2 el agente pidió `resultados_parciales` de `EL-2026-B`. El servidor respondió con un resultado `isError: true` (error de **negocio**, no de protocolo) cuyo mensaje explica el motivo —la elección está ABIERTA y aún no se publican conteos para proteger el secreto del voto— y qué elecciones sí tienen conteo. El modelo leyó el mensaje como una observación, confirmó el estado de B y en el paso 4 consultó `EL-2026-A`, sin intervención humana.

## Aprobación humana de la escritura
`registrar_observacion` es la única herramienta con `readOnlyHint = false`; la política la marca en `requieren_aprobacion` a partir de esa anotación. Antes de ejecutarla el agente pasa por el estado `ESPERANDO_APROBACION`: la consola muestra la herramienta y sus argumentos y solo acepta «s» o «n» (una respuesta inválida se repregunta y, tras 3 intentos, se rechaza). Con «n» la llamada nunca llega al servidor (prueba `test_la_escritura_rechazada_no_llega_al_servidor`).

## Métricas de esta ejecución
| Métrica | Valor |
|---|---|
| Pasos / acciones | 6 / 5 |
| Acciones bloqueadas por la política | 0 |
| Decisiones rechazadas por el contrato | 0 |
| Herramientas usadas | leer_recurso ×1, resultados_parciales ×2, estado_eleccion ×1, registrar_observacion ×1 |
| Contexto del agente al terminar | 7006 caracteres |
| Mensajes JSON-RPC capturados | 14 (9948 bytes) |
| Terminación | FINALIZADO |

## Procedencia de lo que se muestra (léalo antes de citar estas cifras)
- Las **decisiones del modelo** de `consulta01.json` las redactó Claude simulando al asistente (incluido el intento sobre EL-2026-B); la aprobación «s» de la escritura se escribió de antemano con `--respuestas s`. No se pegaron desde un asistente externo.
- El **tráfico y los resultados de las herramientas** se generaron ejecutando el agente contra el servidor por stdio a través del espía, pero en el entorno de preparación el paquete `mcp` no se pudo instalar y se usó una **simulación mínima del SDK**. Para obtener el tráfico real, vuelva a ejecutar con el SDK oficial (borre antes `observaciones/OBS-01.md` para que la escritura vuelva a crear `OBS-01.md`):
  `python agentes/mcp/correr_mcp.py --respuestas s`
- Para practicar con su asistente: `python agentes/mcp/correr_mcp.py --interactivo --trayectoria agentes/mcp/trayectorias/consulta01_mia.json --traza consulta01_mia`.
- Cada ejecución de la escritura **crea** un archivo nuevo en `observaciones/` (el servidor nunca sobrescribe ni borra).
