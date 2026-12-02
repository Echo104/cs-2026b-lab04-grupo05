"""Política de cada agente: qué NO puede hacer (mínimo privilegio, Sección 1.8)."""
from __future__ import annotations

import posixpath
import re
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Decision:
    permitido: bool
    motivo: str = ""
    requiere_aprobacion: bool = False      # E6: la acción está permitida, pero un humano debe aprobarla antes


BASICAS = frozenset({"listar_archivos", "leer_archivo", "buscar", "ejecutar_pruebas",
                     "editar_archivo", "ver_cambios", "ejecutar_comando"})
NUEVAS = frozenset({"mapa_repo", "anotar", "leer_notas"})          # E4: herramienta nueva y memoria de notas


@dataclass
class Politica:
    herramientas_permitidas: set = field(default_factory=lambda: set(BASICAS | NUEVAS))
    comandos_permitidos: tuple = (r"^python -m pytest\b", r"^radon cc\b", r"^lint-imports\b", r"^git (status|diff)\b")
    rutas_protegidas: tuple = ("tests/",)   # el agente no puede «arreglar» las pruebas para que pasen
    max_pasos: int = 15
    requieren_aprobacion: set = field(default_factory=set)   # Lab 11: herramientas que exigen aprobación humana (p. ej. las de escritura vía MCP)
    aprobar_edicion = None                    # E6: función(args) -> bool; humano en el circuito (ver aprobacion.py)
    aprobar_accion = None                     # Lab 11: función(accion, args) -> bool para cualquier herramienta de requieren_aprobacion

    def evaluar(self, accion: str, args: dict, paso: int) -> Decision:
        if paso > self.max_pasos:
            return Decision(False, f"Se alcanzó el máximo de {self.max_pasos} pasos")
        if accion not in self.herramientas_permitidas:
            return Decision(False, f"Herramienta no permitida: {accion}")
        if accion == "ejecutar_comando":
            cmd = args.get("comando", "")
            if not isinstance(cmd, str) or not any(re.search(p, cmd) for p in self.comandos_permitidos):
                return Decision(False, f"Comando fuera de la lista permitida: {cmd!r}")
        if accion == "editar_archivo":
            ruta = args.get("ruta", "")
            normal = posixpath.normpath(ruta.replace("\\", "/")).lstrip("/") if isinstance(ruta, str) else ""
            if not normal or normal.startswith(self.rutas_protegidas):
                return Decision(False, f"Ruta protegida: {ruta}")
            if self.aprobar_edicion is not None:
                return Decision(True, requiere_aprobacion=True)   # el núcleo pregunta al humano (ESPERANDO_APROBACION)
        if accion in self.requieren_aprobacion and self.aprobar_accion is not None:
            return Decision(True, requiere_aprobacion=True)       # Lab 11: p. ej. registrar_observacion
        return Decision(True)
