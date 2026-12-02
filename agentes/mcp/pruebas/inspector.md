# Evidencias de MCP Inspector — servidor `votoepis`

> **Estado: PENDIENTE de las 3 capturas.** MCP Inspector es una herramienta visual (necesita Node.js 18+ y un navegador), por lo que las capturas las toma una persona del grupo. Guárdelas en `capturas/` con los nombres indicados y complete cada «Comentario» con lo que vea. Este archivo ya trae qué hacer, qué debe observarse y qué comprobar en cada una.

## Cómo abrir el servidor en el Inspector
Desde la raíz del repositorio:
```bash
npx @modelcontextprotocol/inspector python agentes/mcp/servidor_mcp/votoepis_mcp.py
```
El comando abre la interfaz en el navegador (la dirección aparece en la terminal). Pulse **Connect**; el transporte es **stdio** y el comando es el que se escribió arriba. (Los nombres exactos de las pestañas pueden variar un poco según la versión del Inspector.)

---

## Captura 1 — El catálogo
**Qué hacer:** pestaña **Tools** → **List Tools**.
**Archivo:** `capturas/01-catalogo.png`

![Captura 1: catálogo de herramientas](capturas/01-catalogo.png)

**Qué debe observarse:** 4 herramientas, en este orden: `estado_eleccion`, `resultados_parciales`, `ejecutar_pruebas` y `registrar_observacion`; cada una con su descripción y su esquema de entrada. Al abrir `estado_eleccion` y `resultados_parciales` debe verse también un esquema de salida.
**Comentario (complete):** Se logran ver las 4 herramientas, cada una con su descripcion y su esquema de salida.

---

## Captura 2 — Una llamada correcta
**Qué hacer:** seleccione `estado_eleccion`, escriba `EL-2026-A` en `eleccion_id` y pulse **Run Tool**.
**Archivo:** `capturas/02-llamada-correcta.png`

![Captura 2: llamada correcta a estado_eleccion](capturas/02-llamada-correcta.png)

**Qué debe observarse:** resultado sin error, con contenido estructurado: `estado` = `CERRADA`, `apertura` = `2026-11-12T08:00`, `cierre` = `2026-11-12T18:30`, `abierta_ahora` = `false`, `participantes` = `100`, `total_padron` = `120` y las dos listas. No aparece ningún correo ni nombre de estudiante.
**Comentario (complete):** Se logra ver todo los resultados previamente escritos.

---

## Captura 3 — Una llamada con error
**Qué hacer:** seleccione `resultados_parciales`, escriba `EL-2026-B` y pulse **Run Tool**.
**Archivo:** `capturas/03-llamada-con-error.png`

![Captura 3: llamada con error a resultados_parciales](capturas/03-llamada-con-error.png)

**Qué debe observarse:** resultado con `isError: true` (error de negocio, no de protocolo). El mensaje dice que la elección `EL-2026-B` está `ABIERTA`, que aún no se publican conteos para proteger el secreto del voto y sugiere una elección cerrada (`EL-2026-A`).
**Comentario (complete):** Se muestra el mensaje correctamente: La elección EL-2026-B está ABIERTA: aún no se publican conteos para proteger el secreto del voto. Consulte una elección cerrada (con conteo disponible: EL-2026-A).
---

## Verificaciones adicionales (Paso 5 de la guía)
Marque cuando las haya comprobado en el Inspector:

| ☐ | Qué comprobar | Cómo | Resultado esperado |
|---|---|---|---|
| ✓ | Cada descripción se entiende sin leer el código | Leer el catálogo (captura 1) | Dice qué hace, formato de cada parámetro, valores válidos y qué devuelve |
| ✓ | Un argumento inválido devuelve un error útil | `estado_eleccion` con `el-2026-a` | Error que indica el formato `EL-AAAA-X` |
| ✓ | El recurso plantilla acepta `002` | Pestaña **Resources** → plantilla `votoepis://adr/{numero}` con `002` | Se muestra el ADR-002 |
| ✓ | El recurso plantilla rechaza rutas | Mismo recurso con `../../secretos` | Error; no se lee ningún archivo |
| ✓ | Los prompts aparecen | Pestaña **Prompts** | `redactar_acta` y `revisar_codigo` |

## Lista de verificación del checkpoint
- ✓ Las pruebas de contrato pasan **sin LLM ni red**: `python -m pytest -q agentes/mcp/pruebas` (25 pruebas).
- ✓ Cada descripción se entiende sin leer el código.
- ✓ La escritura (`registrar_observacion`) está anotada (`readOnlyHint = false`, `destructiveHint = false`).
- ✓ Las 3 capturas están en `capturas/` y comentadas arriba.
