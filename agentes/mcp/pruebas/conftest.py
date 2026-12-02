import pathlib
import sys

# Permite `python -m pytest agentes/mcp/pruebas` desde la raíz del repositorio.
AQUI = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(AQUI.parents[1] / "servidor_mcp"))   # votoepis_mcp, datos_demo
sys.path.insert(0, str(AQUI.parents[1] / "agente"))         # herramientas_mcp (adaptador)
sys.path.insert(0, str(AQUI.parents[2]))                    # agentes/: núcleo del Lab 10 (paquete `agente`)
sys.path.insert(0, str(AQUI.parents[3]))                    # raíz: src.votacion
