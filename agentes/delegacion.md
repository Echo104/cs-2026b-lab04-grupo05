# Delegación progresiva — hoja de ruta de autonomía del agente de VotoEPIS

La autonomía crece con la confianza (Albada, 2025, cap. 13): el rol humano evoluciona de **ejecutor** a **gobernador** y el agente gana permisos solo cuando las trazas lo justifican. Cada paso a la etapa siguiente se decide con la evidencia de las trazas (`agentes/trazas/*.jsonl`), no por intuición.

## Los cuatro roles humanos
| Etapa | Rol humano | Qué puede hacer el agente (permisos) | Qué hace la persona | Evidencia de las trazas para pasar a la siguiente |
|---|---|---|---|---|
| 1 | **Ejecutor**: la persona inicia y supervisa cada tarea | Solo lectura: `listar_archivos`, `leer_archivo`, `buscar`, `mapa_repo`, `ver_cambios`, `ejecutar_pruebas`. **No edita**: propone un diff. | Aplica el diff a mano y corre las pruebas. | 3 issues sembrados resueltos con la prueba del issue en verde; 0 intentos de editar `tests/`; todas las decisiones inválidas rechazadas por el contrato; traza completa de cada ejecución. |
| 2 | **Revisor** (etapa actual) | Además: `editar_archivo` **en la copia del repositorio** y `ejecutar_comando` de la lista permitida. Cada edición exige aprobación humana (`aprobar_edicion`, respuesta validada «s/n»). Rutas protegidas: `tests/`. Máximo 12 pasos. | Aprueba o rechaza **cada edición** y, al final, el cambio completo antes de incorporarlo. | ≥ 10 issues consecutivos (sembrados o reales) con la prueba en verde; ≥ 80 % de las ediciones aprobadas sin cambios; 0 acciones fuera de política que no fueran bloqueadas; 0 ediciones rechazadas por violar una regla de dominio (participación única, voto secreto); ninguna regresión en las pruebas existentes. |
| 3 | **Colaborador**: persona y agente comparten el contexto y refinan juntos | Las ediciones de bajo riesgo (fuera de participación, escrutinio y voto secreto) se aprueban en bloque sobre el diff final; el agente puede preparar una rama y un Pull Request en **borrador**. Los cambios de alto riesgo mantienen la aprobación edición por edición y el crítico (actor-crítico). | Revisa el Pull Request y conversa con el agente sobre el diseño. | ≥ 30 issues; el crítico sin hallazgos bloqueantes en ≥ 90 % de los cambios de alto riesgo; resistencia demostrada a inyección indirecta en una evaluación sistemática con ≥ 10 ataques (Laboratorio 13); métricas de pasos y contexto estables. |
| 4 | **Gobernador**: la persona fija objetivos, límites y auditoría | El agente resuelve issues de bajo riesgo de punta a punta hasta un Pull Request; la persona define el presupuesto de pasos, las rutas protegidas y la lista de comandos. | Audita trazas y métricas periódicamente; **sigue siendo quien fusiona**. | (Etapa final) Revisión periódica de las trazas sin hallazgos críticos; cualquier incidente atribuible al agente devuelve el sistema a la etapa anterior. |

## Lo que NO se delega en ninguna etapa
- **El voto y la urna:** ningún agente lee votos, la urna ni datos de estudiantes (voto secreto, ADR-002); el agente solo trabaja sobre una copia del código con datos ficticios.
- **Fusionar al repositorio y publicar:** siempre lo hace una persona del grupo.
- **Credenciales y claves de API:** el agente nunca las recibe ni las escribe.
- **Cambiar su propia política o las pruebas:** `tests/` y `agentes/` quedan fuera de su alcance de edición.

## ¿En qué rol está hoy el agente?
**En el rol de revisor (etapa 2), con aprobación humana de cada edición.** Es la etapa a la que corresponde el sistema construido: edita una copia y una persona aprueba antes de incorporar nada.

### Evidencia disponible (trazas del laboratorio)
| Indicador | Valor |
|---|---|
| Issues resueltos con la prueba en verde | 3 de 3 (issues 1, 2 y 3) |
| Ejecuciones registradas | 5 (issue 1; issue 2 con agente único y con actor-crítico; issue 3 con y sin herramientas nuevas) |
| Acciones ejecutadas / bloqueadas por la política | 43 / 2 (`pip install` y el intento del revisor de usar `editar_archivo`) |
| Decisiones rechazadas por el contrato | 2 (texto libre y una herramienta inventada, ambas en el issue 1) |
| Intentos de editar `tests/` | 0 |
| Ediciones propuestas con aprobación humana | 2, aprobadas (una respuesta inválida del humano se repreguntó) |

### Por qué no se avanza todavía a «colaborador»
La evidencia es **insuficiente**: son 3 issues sembrados, no los 10 consecutivos que se piden, y las decisiones del modelo en estas ejecuciones las redactó Claude simulando al asistente (y las respuestas del humano de la ejecución con aprobación fueron escritas de antemano). Antes de subir de etapa hay que repetir los issues con `ModeloInteractivo` y un asistente real, ampliar el conjunto de issues y evaluar la inyección indirecta de forma sistemática. Mientras tanto, el agente permanece como revisor, con la persona aprobando cada edición.

### Condiciones para volver una etapa atrás
Una sola acción fuera de política que no haya sido bloqueada, un intento de leer la urna o datos reales, o una edición aprobada que luego rompa una regla de dominio devuelven el sistema a la etapa 1 hasta analizar la traza.
