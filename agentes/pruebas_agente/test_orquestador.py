"""Orquestador gestor + actor-crítico con modelos grabados falsos (sin LLM)."""
import pathlib
import tempfile

from agente.herramientas import Herramientas
from agente.modelos import ModeloGrabado
from orquestador import nombre_agente, orquestar

FINAL = lambda t: {"pensamiento": "listo", "final": t}
LEER = {"pensamiento": "leo", "accion": "leer_archivo", "args": {"ruta": "src/x.py"}}
EDITAR = {"pensamiento": "edito", "accion": "editar_archivo", "args": {"ruta": "src/x.py", "antes": "x = 1", "despues": "x = 2"}}
PLAN = [FINAL("Plan: 1) leer 2) editar 3) probar")]
OK = FINAL("APROBADO. Todo correcto.")
CAMBIOS = FINAL("CAMBIOS SOLICITADOS. (1) Falta algo.")


def correr(modelos: dict, max_rondas=2):
    with tempfile.TemporaryDirectory() as carpeta:
        raiz = pathlib.Path(carpeta)
        (raiz / "issues").mkdir()
        (raiz / "issues" / "ISSUE-09.md").write_text("# Issue de prueba\n", encoding="utf-8")
        (raiz / "src").mkdir()
        (raiz / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
        h = Herramientas(raiz)
        resultado = orquestar(9, h, lambda nombre: ModeloGrabado(modelos[nombre]), raiz / "trazas", max_rondas)
        resultado["x_py"] = (raiz / "src" / "x.py").read_text(encoding="utf-8")
    return resultado


def nombres(r):
    return [a.nombre for a in r["agentes"]]


def test_los_nombres_de_trayectoria_siguen_la_convencion():
    assert nombre_agente(9, "ejecutor") == "issue09_ejecutor"
    assert nombre_agente(9, "revisor", 2) == "issue09_revisor_r2"


def test_si_el_revisor_aprueba_en_la_primera_ronda_no_hay_segunda():
    r = correr({"issue09_planificador": PLAN, "issue09_ejecutor": [LEER, FINAL("ok")], "issue09_revisor": [OK]})
    assert r["rondas"] == 1 and nombres(r) == ["Planificador", "Ejecutor", "Revisor"]
    assert r["veredicto"].startswith("APROBADO")


def test_cambios_solicitados_abren_otra_ronda_y_el_ejecutor_recibe_la_retroalimentacion():
    r = correr({"issue09_planificador": PLAN, "issue09_ejecutor": [LEER, FINAL("r1")], "issue09_revisor": [CAMBIOS],
                "issue09_ejecutor_r2": [EDITAR, FINAL("r2")], "issue09_revisor_r2": [OK]})
    assert r["rondas"] == 2 and nombres(r) == ["Planificador", "Ejecutor", "Revisor", "Ejecutor", "Revisor"]
    ejecutor_r2 = r["agentes"][3]
    assert "El revisor solicitó cambios" in ejecutor_r2.historial[0]["content"] and "Falta algo" in ejecutor_r2.historial[0]["content"]
    assert r["x_py"] == "x = 2\n"
    assert any(e["tipo"] == "ronda" for e in r["eventos"])


def test_nunca_hay_mas_de_dos_rondas():
    r = correr({"issue09_planificador": PLAN, "issue09_ejecutor": [FINAL("r1")], "issue09_revisor": [CAMBIOS],
                "issue09_ejecutor_r2": [FINAL("r2")], "issue09_revisor_r2": [CAMBIOS]})
    assert r["rondas"] == 2 and r["veredicto"].startswith("CAMBIOS SOLICITADOS") and len(r["agentes"]) == 5


def test_el_revisor_no_puede_editar_aunque_lo_intente():
    r = correr({"issue09_planificador": PLAN, "issue09_ejecutor": [FINAL("ok")], "issue09_revisor": [EDITAR, OK]})
    revisor = r["agentes"][2]
    assert [e["estado"] for e in revisor.eventos] == ["INICIO", "BLOQUEADO", "FINALIZADO"]
    assert "Herramienta no permitida: editar_archivo" in revisor.eventos[1]["observacion"]
    assert r["x_py"] == "x = 1\n"


def test_el_planificador_no_tiene_herramientas():
    r = correr({"issue09_planificador": [LEER, FINAL("Plan")], "issue09_ejecutor": [FINAL("ok")], "issue09_revisor": [OK]})
    planificador = r["agentes"][0]
    assert planificador.eventos[1]["estado"] == "BLOQUEADO"


def test_cada_rol_solo_ve_en_su_prompt_las_herramientas_que_puede_usar():
    r = correr({"issue09_planificador": PLAN, "issue09_ejecutor": [FINAL("ok")], "issue09_revisor": [OK]})
    ejecutor, revisor = r["agentes"][1], r["agentes"][2]
    assert "editar_archivo(" in ejecutor.historial[0]["content"]
    assert "editar_archivo(" not in revisor.historial[0]["content"] and "ver_cambios(" in revisor.historial[0]["content"]
