"""Explora el servidor MCP de VotoEPIS como lo haría un host: descubre el catálogo en tiempo de ejecución.

Uso (desde la raíz del repositorio):   python agentes/mcp/cliente/explorar.py
Solo hace consultas: no ejecuta la herramienta de escritura ni las pruebas del proyecto.
"""
import asyncio
import pathlib
import sys

from mcp import Client, StdioServerParameters

SERVIDOR = pathlib.Path(__file__).resolve().parents[1] / "servidor_mcp" / "votoepis_mcp.py"


def _args(herramienta) -> str:
    return ", ".join(herramienta.input_schema.get("properties", {}))


def _es_solo_lectura(herramienta) -> bool:
    return bool(herramienta.annotations and herramienta.annotations.read_only_hint)


async def main() -> None:
    parametros = StdioServerParameters(command=sys.executable, args=[str(SERVIDOR)])
    async with Client(parametros) as c:
        print(f"Servidor: {c.server_info.name} | protocolo {c.protocol_version}")
        print("\nHERRAMIENTAS (las elige el modelo):")
        for t in (await c.list_tools()).tools:
            print(f"  - {t.name}({_args(t)}) [{'solo lectura' if _es_solo_lectura(t) else 'ESCRITURA'}]")
        print("\nRECURSOS (los elige la aplicación):")
        for r in (await c.list_resources()).resources:
            print(f"  - {r.uri}  {r.title or r.name}")
        for r in (await c.list_resource_templates()).resource_templates:
            print(f"  - {r.uri_template}  {r.title or r.name} (plantilla)")
        print("\nPROMPTS (los elige el usuario):")
        for p in (await c.list_prompts()).prompts:
            print(f"  - {p.name}({', '.join(a.name for a in p.arguments or [])})")

        print("\nPRUEBAS DE USO:")
        r = await c.call_tool("estado_eleccion", {"eleccion_id": "EL-2026-A"})
        print(f"  estado_eleccion(EL-2026-A) → {r.structured_content}")
        r = await c.call_tool("resultados_parciales", {"eleccion_id": "EL-2026-A"})
        print(f"  resultados_parciales(EL-2026-A) → {r.structured_content}")
        r = await c.call_tool("resultados_parciales", {"eleccion_id": "EL-2026-B"})
        print(f"  resultados_parciales(EL-2026-B) → is_error = {r.is_error} | {r.content[0].text[:150]}")
        r = await c.read_resource("votoepis://adr/002")
        print(f"  read_resource(adr/002) → {r.contents[0].text.splitlines()[0]}")
        r = await c.read_resource("votoepis://elecciones/estados")
        print("  read_resource(elecciones/estados) →\n" + "\n".join("      " + l for l in r.contents[0].text.splitlines()))
        r = await c.get_prompt("redactar_acta", {"eleccion_id": "EL-2026-A", "resultados": "L1: 52; L2: 38; blancos: 10"})
        print(f"  get_prompt(redactar_acta) → {r.messages[0].content.text[:70]} …")
    print("\nEl host descubre el catálogo en tiempo de ejecución: no conoce las herramientas de antemano. "
          "Observe que el error de resultados_parciales explica qué elecciones sí tienen conteo.")


if __name__ == "__main__":
    asyncio.run(main())
