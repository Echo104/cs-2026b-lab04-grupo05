"""Conteo de votos al cierre de la elección (RF-04).

``contar`` recibe el identificador de lista de cada voto de la urna (``None`` = voto en blanco)
y devuelve un diccionario con:
  - ``por_lista``: votos de cada lista (sin incluir los votos en blanco),
  - ``en_blanco``: cantidad de votos en blanco,
  - ``validos``: votos que cuentan para una lista,
  - ``total``: todos los votos de la urna.
"""
from __future__ import annotations

from collections.abc import Iterable


def contar(votos: Iterable[str | None]) -> dict:
    por_lista: dict[str, int] = {}
    en_blanco = 0
    total = 0
    for voto in votos:
        total += 1
        if voto is None:
            en_blanco += 1
        else:
            por_lista[voto] = por_lista.get(voto, 0) + 1
    return {"por_lista": por_lista, "en_blanco": en_blanco, "validos": total - en_blanco, "total": total}
