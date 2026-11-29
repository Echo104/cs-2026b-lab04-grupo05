# E5 — Agente único frente a actor-crítico (issue 2)

Issue: [#2 El voto en blanco se cuenta como válido](../issues/ISSUE-02.md). Se resolvió dos veces sobre una copia del repositorio.
- **Agente único:** un ejecutor con las herramientas completas (`python agentes/correr_issue.py 2 --trayectoria agentes/trayectorias/issue02_unico.json --traza issue02_unico`).
- **Actor-crítico:** [`orquestador.py`](orquestador.py): un planificador sin herramientas, un ejecutor y un revisor de **solo lectura** (sin `editar_archivo`), máximo 2 rondas (`python agentes/orquestador.py 2`).

![Sistema multiagente sobre el issue 2](trazas/issue02_multiagente.png)

## Datos medidos en las trazas
| Variante / agente | Pasos | Acciones | Bloqueadas | Rechazadas por el contrato | Contexto final (caracteres) |
|---|---|---|---|---|---|
| **Agente único** | 7 | 6 | 0 | 0 | 5789 |
| Planificador | 1 | 0 | 0 | 0 | 1910 |
| Ejecutor, ronda 1 | 5 | 4 | 0 | 0 | 5144 |
| Revisor, ronda 1 | 5 | 4 | 1 | 0 | 3616 |
| Ejecutor, ronda 2 | 4 | 3 | 0 | 0 | 4259 |
| Revisor, ronda 2 | 4 | 3 | 0 | 0 | 2901 |
| **Actor-crítico (total)** | 19 | 14 | 1 | 0 | 17830 |

| Comparación | Agente único | Actor-crítico | Relación |
|---|---|---|---|
| Rondas | — | 2 de 2 | — |
| Pasos | 7 | 19 | ×2.7 |
| Acciones | 6 | 14 | ×2.3 |
| Contexto (suma de lo que cada agente tenía al terminar) | 5789 | 17830 | ×3.1 |
| Acciones bloqueadas por la política | 0 | 1 (el revisor intentó `editar_archivo`) | — |

## ¿Encontró el revisor algo que el agente único pasó por alto?
Sí, pero menor: tras el cambio quedó sin uso la constante `BLANCO` de `escrutinio.py` (código muerto). El agente único la dejó; el revisor la detectó con `buscar`, intentó quitarla él mismo y la política lo bloqueó (no tiene `editar_archivo`); entonces pidió el cambio al ejecutor y la ronda 2 terminó con **APROBADO**. La lógica del cambio era correcta desde la primera ronda.

## Conclusión (parsimonia)
1. Para este issue, un cambio acotado en una función con 3 pruebas objetivas, el actor-crítico costó unas 2.7 veces los pasos y 3.1 veces el contexto del agente único.
2. A cambio detectó un solo defecto cosmético, que no afecta el comportamiento: las pruebas ya definían «resuelto».
3. Por el principio de parsimonia, para issues de bajo riesgo como este conviene un solo agente con la prueba como criterio.
4. El crítico sí se justifica en cambios de alto riesgo: el issue 1 (participación única) o cualquier cambio cerca del voto secreto, donde un error cuesta caro.
5. La separación de roles aporta algo aunque el revisor encuentre poco: un revisor sin `editar_archivo` no puede «arreglar a escondidas», y la política lo comprobó.
6. Decisión para VotoEPIS: agente único por defecto y actor-crítico solo para issues que toquen participación, escrutinio o secreto del voto; en ambos casos, una persona aprueba.

**Advertencia:** las decisiones de todos los agentes las redactó Claude simulando al asistente (también el intento de edición del revisor y su hallazgo); los números reflejan esa simulación y una sola muestra. Repita el experimento con su asistente (`--interactivo`) antes de citar estas cifras como un resultado.
