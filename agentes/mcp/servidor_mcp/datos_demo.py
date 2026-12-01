"""Datos FICTICIOS del servidor MCP: tres elecciones y la urna de la elección cerrada.

Se construyen con el dominio de VotoEPIS (`Eleccion.reconstruir`). Los votos de la urna no
tienen ninguna referencia a estudiantes (ADR-002); solo guardan el identificador de la lista
(`None` = voto en blanco).
"""
import pathlib
import sys
from datetime import datetime

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[3]))

from src.votacion.dominio import Eleccion, Lista  # noqa: E402

AHORA_DEMO = datetime(2026, 11, 21, 9, 0)        # «hoy» del servidor de demostración (reproducible)


def _eleccion(estado, id_, nombre, apertura, cierre, padron, listas):
    return Eleccion.reconstruir(estado, id=id_, nombre=nombre, apertura=apertura, cierre=cierre,
                                total_padron=padron, listas=[Lista(n, id=i) for i, n in listas])


ELECCIONES = {e.id: e for e in (
    _eleccion("CERRADA", "EL-2026-A", "Delegados de ciclo 2026-B (1.er turno)",
              datetime(2026, 11, 12, 8, 0), datetime(2026, 11, 12, 18, 30), 120,
              [("L1", "Lista 1 - Avanzar"), ("L2", "Lista 2 - Unidos")]),
    _eleccion("ABIERTA", "EL-2026-B", "Delegados de ciclo 2026-B (2.º turno)",
              datetime(2026, 11, 21, 8, 0), datetime(2026, 11, 21, 18, 30), 118,
              [("L1", "Lista 1 - Avanzar"), ("L2", "Lista 2 - Unidos")]),
    _eleccion("CONFIGURADA", "EL-2026-C", "Delegado de escuela 2026",
              datetime(2026, 12, 5, 8, 0), datetime(2026, 12, 5, 18, 30), 340,
              [("L1", "Lista Única")]),
)}

# Cantidad de estudiantes que ya participaron (solo el número, nunca quiénes).
PARTICIPANTES = {"EL-2026-A": 100, "EL-2026-B": 37, "EL-2026-C": 0}

# Urna de la elección cerrada: 52 + 38 votos a listas y 10 en blanco = 100 (igual a los participantes).
URNAS = {"EL-2026-A": ["L1"] * 52 + ["L2"] * 38 + [None] * 10}
