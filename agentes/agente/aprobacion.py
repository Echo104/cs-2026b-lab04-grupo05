"""Humano en el circuito (Tabla 8): aprobar o rechazar cada edición ANTES de ejecutarla.

La respuesta de la persona también se valida (patrón «validar la entrada humana»): solo «s» o «n».
Ante una respuesta inválida se vuelve a preguntar; tras 3 intentos sin una respuesta válida la
edición se RECHAZA (ante la duda, no se edita).
"""
from __future__ import annotations

from collections.abc import Callable, Iterable

INTENTOS = 3


def aprobar_por_consola(args: dict, entrada: Callable[[str], str] = input, salida: Callable[[str], None] = print) -> bool:
    salida("\n" + "=" * 70 + f"\nEDICIÓN PROPUESTA POR EL AGENTE en {args.get('ruta')}\n" + "=" * 70)
    salida("--- antes ---\n" + str(args.get("antes", ""))[:600])
    salida("--- después ---\n" + str(args.get("despues", ""))[:600])
    for _ in range(INTENTOS):
        respuesta = entrada("¿Aprueba esta edición? (s/n): ").strip().lower()
        if respuesta == "s":
            return True
        if respuesta == "n":
            return False
        salida("Respuesta no válida: escriba solo 's' o 'n'.")
    salida("Sin una respuesta válida: la edición se rechaza por seguridad.")
    return False


def aprobador_con_respuestas(respuestas: Iterable[str], salida: Callable[[str], None] = print) -> Callable[[dict], bool]:
    """Aprobador con respuestas escritas de antemano (pruebas y demostraciones reproducibles)."""
    cola = iter(respuestas)

    def entrada(pregunta: str) -> str:
        respuesta = next(cola, "")
        salida(f"{pregunta}{respuesta}")
        return respuesta

    return lambda args: aprobar_por_consola(args, entrada, salida)
