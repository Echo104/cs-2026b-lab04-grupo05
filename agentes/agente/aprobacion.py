"""Humano en el circuito (Tabla 8): aprobar o rechazar una acción ANTES de ejecutarla.

La respuesta de la persona también se valida (patrón «validar la entrada humana»): solo «s» o «n».
Ante una respuesta inválida se vuelve a preguntar; tras 3 intentos sin una respuesta válida la
acción se RECHAZA (ante la duda, no se ejecuta).
Lab 10: `aprobar_por_consola` (edición de archivos). Lab 11: `aprobar_accion_por_consola` (cualquier herramienta).
"""
from __future__ import annotations

import json
from collections.abc import Callable, Iterable

INTENTOS = 3


def _preguntar(entrada: Callable[[str], str], salida: Callable[[str], None]) -> bool:
    for _ in range(INTENTOS):
        respuesta = entrada("¿Aprueba esta acción? (s/n): ").strip().lower()
        if respuesta == "s":
            return True
        if respuesta == "n":
            return False
        salida("Respuesta no válida: escriba solo 's' o 'n'.")
    salida("Sin una respuesta válida: la acción se rechaza por seguridad.")
    return False


def aprobar_por_consola(args: dict, entrada: Callable[[str], str] = input, salida: Callable[[str], None] = print) -> bool:
    salida("\n" + "=" * 70 + f"\nEDICIÓN PROPUESTA POR EL AGENTE en {args.get('ruta')}\n" + "=" * 70)
    salida("--- antes ---\n" + str(args.get("antes", ""))[:600])
    salida("--- después ---\n" + str(args.get("despues", ""))[:600])
    return _preguntar(lambda _: entrada("¿Aprueba esta edición? (s/n): "), salida)


def aprobar_accion_por_consola(accion: str, args: dict, entrada: Callable[[str], str] = input,
                               salida: Callable[[str], None] = print) -> bool:
    salida("\n" + "=" * 70 + f"\nACCIÓN DE ESCRITURA PROPUESTA POR EL AGENTE: {accion}\n" + "=" * 70)
    for nombre, valor in args.items():
        salida(f"  {nombre}: {json.dumps(valor, ensure_ascii=False)[:600]}")
    return _preguntar(entrada, salida)


def _con_respuestas(respuestas: Iterable[str], salida) -> Callable[[str], str]:
    cola = iter(respuestas)

    def entrada(pregunta: str) -> str:
        respuesta = next(cola, "")
        salida(f"{pregunta}{respuesta}")
        return respuesta
    return entrada


def aprobador_con_respuestas(respuestas: Iterable[str], salida: Callable[[str], None] = print) -> Callable[[dict], bool]:
    """Aprobador de ediciones con respuestas escritas de antemano (pruebas y demostraciones reproducibles)."""
    entrada = _con_respuestas(respuestas, salida)
    return lambda args: aprobar_por_consola(args, entrada, salida)


def aprobador_accion_con_respuestas(respuestas: Iterable[str], salida: Callable[[str], None] = print) -> Callable[[str, dict], bool]:
    """Igual que el anterior, para cualquier herramienta de escritura (Lab 11)."""
    entrada = _con_respuestas(respuestas, salida)
    return lambda accion, args: aprobar_accion_por_consola(accion, args, entrada, salida)
