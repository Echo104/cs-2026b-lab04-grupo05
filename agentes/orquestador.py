"""Orquestador: gestor (planificador) + bucle actor-crítico (ejecutor y revisor de solo lectura).

El planificador (sin herramientas) escribe un plan; el ejecutor lo aplica sobre la copia del repositorio;
el revisor, con permisos de SOLO LECTURA, aprueba o pide cambios (máximo 2 rondas). La decisión final
es siempre de una persona: el sistema no fusiona nada.

Uso (desde la raíz del repositorio o desde agentes/):
    python agentes/orquestador.py 2                  # reproduce las trayectorias grabadas del issue 2
    python agentes/orquestador.py 2 --interactivo    # usted pega las respuestas de su asistente, agente por agente
"""
from __future__ import annotations

import argparse
import pathlib
import sys

AGENTES = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(AGENTES))

from agente import traza as tz                                   # noqa: E402
from agente.herramientas import Herramientas                     # noqa: E402
from agente.modelos import ModeloGrabado, ModeloInteractivo      # noqa: E402
from agente.nucleo import Agente                                 # noqa: E402
from agente.politica import Politica                             # noqa: E402
from agente.protocolo import PROTOCOLO                           # noqa: E402
from correr_issue import preparar_copia                          # noqa: E402

MAX_RONDAS = 2
HERRAMIENTAS_REVISOR = {"ver_cambios", "leer_archivo", "buscar", "ejecutar_pruebas"}   # sin editar_archivo: mínimo privilegio


def _catalogo(h: Herramientas, permitidas) -> str:
    return "\n".join(f"  - {d}" for nombre, d in h.catalogo().items() if nombre in permitidas)


def nombre_agente(issue: int, rol: str, ronda: int = 1) -> str:
    """Nombre base de la trayectoria y de la traza: issue02_ejecutor, issue02_ejecutor_r2, ..."""
    return f"issue{issue:02d}_{rol}" + (f"_r{ronda}" if ronda > 1 else "")


def orquestar(issue: int, h: Herramientas, crear_modelo, trazas: pathlib.Path, max_rondas: int = MAX_RONDAS,
              preparacion: str = "") -> dict:
    """``crear_modelo(nombre)`` devuelve el Modelo de cada agente. Devuelve eventos, veredicto y rondas."""
    ejecutor_politica = Politica(max_pasos=12)
    revisor_politica = Politica(herramientas_permitidas=set(HERRAMIENTAS_REVISOR), max_pasos=8)
    texto_issue = h.leer_archivo(f"issues/ISSUE-{issue:02d}.md")
    agentes: list[Agente] = []

    def agente(rol, ronda, politica, objetivo):
        nombre = nombre_agente(issue, rol, ronda)
        a = Agente(rol.capitalize(), crear_modelo(nombre), h, politica, objetivo, trazas / f"{nombre}.jsonl")
        agentes.append(a)
        return a

    planificador = agente("planificador", 1, Politica(herramientas_permitidas=set(), max_pasos=3),
                          f"{PROTOCOLO}\n\nEres el PLANIFICADOR (gestor): no tienes herramientas, solo razonas. Lee el issue y "
                          f"responde con 'final': un plan numerado de 3 a 6 pasos para el ejecutor.\n\nIssue:\n{texto_issue}")
    if preparacion:
        planificador.registrar_preparacion(preparacion)
    plan = planificador.ejecutar()

    retro, veredicto, rondas = "", "", 0
    extra: list[tuple[int, dict]] = []                        # marcas de ronda para el diagrama
    for ronda in range(1, max_rondas + 1):
        rondas = ronda
        ejecutor = agente("ejecutor", ronda, ejecutor_politica,
                          f"{PROTOCOLO}\n\nEres el EJECUTOR. Objetivo: resuelve issues/ISSUE-{issue:02d}.md siguiendo este plan:\n"
                          f"{plan}\n{retro}Herramientas:\n{_catalogo(h, ejecutor_politica.herramientas_permitidas)}")
        if ronda > 1:
            extra.append((len(agentes) - 1, {"agente": "Ejecutor", "tipo": "ronda", "estado": "RONDA",
                                             "texto": f"Ronda {ronda} del bucle actor-crítico", "contexto": 0}))
        resumen = ejecutor.ejecutar()
        revisor = agente("revisor", ronda, revisor_politica,
                         f"{PROTOCOLO}\n\nEres el REVISOR (crítico) con permisos de SOLO LECTURA: no edites nada. Revisa el cambio del "
                         f"ejecutor y responde con 'final' que empiece por APROBADO o por CAMBIOS SOLICITADOS (y numera lo que debe "
                         f"corregir).\nResumen del ejecutor:\n{resumen}\nHerramientas:\n"
                         f"{_catalogo(h, revisor_politica.herramientas_permitidas)}")
        veredicto = revisor.ejecutar()
        if not veredicto.startswith("CAMBIOS SOLICITADOS"):   # el crítico acepta: pasa al humano
            break
        retro = f"El revisor solicitó cambios:\n{veredicto}\n"  # el crítico rechaza: nueva ronda
    eventos: list[dict] = []
    for i, a in enumerate(agentes):
        eventos += [m for pos, m in extra if pos == i]
        eventos += a.eventos
    return {"eventos": eventos, "agentes": agentes, "plan": plan, "veredicto": veredicto, "rondas": rondas}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("issue", type=int)
    ap.add_argument("--interactivo", action="store_true", help="usar ModeloInteractivo para cada agente")
    args = ap.parse_args()

    trazas, trayectorias = AGENTES / "trazas", AGENTES / "trayectorias"
    copia = preparar_copia()
    h = Herramientas(copia)

    def crear_modelo(nombre):
        archivo = trayectorias / f"{nombre}.json"
        return ModeloInteractivo(archivo) if args.interactivo else ModeloGrabado.desde_archivo(archivo)

    r = orquestar(args.issue, h, crear_modelo, trazas, preparacion=f"copia del repositorio en {copia}")
    for a in r["agentes"]:
        print(f"--- {a.nombre}: {a.eventos[-1].get('texto', '(sin respuesta final)')[:300]}")
    base = f"issue{args.issue:02d}"
    (trazas / f"{base}-cambio.diff").write_text(h.ver_cambios(), encoding="utf-8")
    mmd = trazas / f"{base}_multiagente.mmd"
    mmd.write_text(tz.a_mermaid(r["eventos"]), encoding="utf-8")
    tz.renderizar_png(mmd, r["eventos"])
    print(f"\nRondas actor-crítico: {r['rondas']} de {MAX_RONDAS}. Decisión final: HUMANO (aprobar o rechazar el cambio).")
    print(f"Traza combinada: agentes/trazas/{base}_multiagente.png; cambio propuesto: agentes/trazas/{base}-cambio.diff")


if __name__ == "__main__":
    main()
