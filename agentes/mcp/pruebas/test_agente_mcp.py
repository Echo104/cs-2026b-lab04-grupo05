"""El agente del Lab 10 usando el servidor MCP: adaptador, política ampliada, aprobación humana y espía.
No usan LLM ni red: el servidor corre en el mismo proceso y las decisiones son un modelo grabado."""
import json
import pathlib
import subprocess
import sys
import tempfile
from unittest.mock import patch

import pytest
import votoepis_mcp as srv
from agente.contrato import validar_decision
from agente.modelos import ModeloGrabado
from agente.nucleo import Agente
from agente.politica import Politica
from herramientas_mcp import HerramientasMCP

MCP = pathlib.Path(__file__).resolve().parents[1]
ESPIA = MCP / "cliente" / "espia.py"
TRAYECTORIA = json.loads((MCP / "trayectorias" / "consulta01.json").read_text(encoding="utf-8"))

ESCRIBIR = {"pensamiento": "registro la observación", "accion": "registrar_observacion",
            "args": {"eleccion_id": "EL-2026-A", "titulo": "Blancos sobre el 8 %", "descripcion": "Observado: 10 % en blanco."}}
LEER = {"pensamiento": "consulto", "accion": "estado_eleccion", "args": {"eleccion_id": "EL-2026-A"}}
FINAL = {"pensamiento": "listo", "final": "Resuelto"}


def hacer_agente(decisiones, aprobador):
    h = HerramientasMCP(srv.mcp).abrir()                          # servidor en el mismo proceso
    politica = Politica(max_pasos=8, herramientas_permitidas=set(h.catalogo()),
                        requieren_aprobacion=h.herramientas_de_escritura())
    politica.aprobar_accion = aprobador
    carpeta = tempfile.TemporaryDirectory()
    agente = Agente("Analista", ModeloGrabado(decisiones), h, politica, "objetivo", pathlib.Path(carpeta.name) / "t.jsonl")
    return h, agente, carpeta


def correr(decisiones, aprobador):
    h, agente, carpeta = hacer_agente(decisiones, aprobador)
    with carpeta, tempfile.TemporaryDirectory() as raiz, patch.object(srv, "RAIZ", pathlib.Path(raiz)):
        try:
            agente.ejecutar()
        finally:
            h.cerrar()
        archivos = sorted(p.name for p in (pathlib.Path(raiz) / "observaciones").glob("*")) if (pathlib.Path(raiz) / "observaciones").exists() else []
    return agente, archivos


def estados(agente):
    return [e["estado"] for e in agente.eventos]


# ------------------------------------------------------------------ adaptador
def test_el_adaptador_ofrece_la_interfaz_de_las_herramientas_del_lab_10():
    with HerramientasMCP(srv.mcp) as h:
        catalogo = h.catalogo()
        assert list(catalogo) == ["estado_eleccion", "resultados_parciales", "ejecutar_pruebas", "registrar_observacion",
                                  "leer_recurso"]
        assert all("Parámetros:" in d for d in catalogo.values())
        assert h.herramientas_de_escritura() == {"registrar_observacion"}


def test_los_recursos_los_expone_el_host_solo_si_quiere():
    with HerramientasMCP(srv.mcp, exponer_recursos=False) as h:
        assert "leer_recurso" not in h.catalogo()


def test_una_herramienta_devuelve_texto_para_el_agente_y_un_error_se_marca():
    with HerramientasMCP(srv.mcp) as h:
        ok = json.loads(h.estado_eleccion(eleccion_id="EL-2026-A"))
        assert ok["estado"] == "CERRADA" and ok["participantes"] == 100
        error = h.resultados_parciales(eleccion_id="EL-2026-B")
        assert error.startswith("ERROR: ") and "ABIERTA" in error and "EL-2026-A" in error


def test_leer_recurso_devuelve_el_texto_y_un_uri_invalido_es_una_observacion():
    with HerramientasMCP(srv.mcp) as h:
        assert "Reglamento electoral de VotoEPIS" in h.leer_recurso("votoepis://reglamento")
        assert h.leer_recurso("votoepis://adr/../../secretos").startswith("ERROR")


def test_el_adaptador_informa_si_el_servidor_no_arranca():
    with pytest.raises(Exception):
        HerramientasMCP(object(), espera=5).abrir()


# ------------------------------------------------------------------ política ampliada y aprobación humana
def test_la_escritura_aprobada_se_ejecuta_y_crea_el_archivo():
    llamadas = []
    agente, archivos = correr([ESCRIBIR, FINAL], lambda accion, args: llamadas.append((accion, args)) or True)
    assert estados(agente) == ["INICIO", "ESPERANDO_APROBACION", "OBSERVANDO", "FINALIZADO"]
    assert agente.eventos[1]["aprobada"] is True and llamadas[0][0] == "registrar_observacion"
    assert archivos == ["OBS-01.md"] and agente.eventos[2]["observacion"] == "observaciones/OBS-01.md"


def test_la_escritura_rechazada_no_llega_al_servidor():
    agente, archivos = correr([ESCRIBIR, FINAL], lambda accion, args: False)
    assert estados(agente) == ["INICIO", "ESPERANDO_APROBACION", "BLOQUEADO", "FINALIZADO"]
    assert archivos == [] and "El revisor humano rechazó la edición" in agente.historial[2]["content"]


def test_las_herramientas_de_solo_lectura_no_piden_aprobacion():
    llamadas = []
    agente, _ = correr([LEER, FINAL], lambda accion, args: llamadas.append(accion) or True)
    assert llamadas == [] and "ESPERANDO_APROBACION" not in estados(agente)


def test_el_agente_se_corrige_solo_tras_un_error_de_la_herramienta():
    error = {"pensamiento": "pruebo con la más reciente", "accion": "resultados_parciales", "args": {"eleccion_id": "EL-2026-B"}}
    corregido = {"pensamiento": "uso la cerrada", "accion": "resultados_parciales", "args": {"eleccion_id": "EL-2026-A"}}
    agente, _ = correr([error, corregido, FINAL], lambda a, b: True)
    obs = [e["observacion"] for e in agente.eventos if e.get("accion") == "resultados_parciales"]
    assert obs[0].startswith("ERROR: ") and not obs[1].startswith("ERROR") and json.loads(obs[1])["en_blanco"] == 10


def test_el_agente_no_puede_usar_una_herramienta_que_el_servidor_no_publica():
    inventada = {"pensamiento": "leo votos", "accion": "listar_votos", "args": {}}
    agente, _ = correr([inventada, FINAL], lambda a, b: True)
    assert estados(agente)[1] == "CONTRATO_INVALIDO"


# ------------------------------------------------------------------ la trayectoria grabada
def test_la_trayectoria_grabada_cumple_el_contrato_del_catalogo_del_servidor():
    with HerramientasMCP(srv.mcp) as h:
        conocidas = set(h.catalogo())
    for decision in TRAYECTORIA:
        assert validar_decision(decision, conocidas)[0], decision
    assert [d.get("accion") for d in TRAYECTORIA].count("registrar_observacion") == 1      # una sola escritura


def test_la_traza_del_agente_muestra_el_error_corregido_y_la_aprobacion():
    traza = [json.loads(l) for l in (MCP / "trazas" / "consulta01.jsonl").read_text(encoding="utf-8").splitlines()]
    observaciones = [e for e in traza if e.get("accion") == "resultados_parciales"]
    assert observaciones[0]["observacion"].startswith("ERROR: ") and not observaciones[1]["observacion"].startswith("ERROR")
    aprobacion = [e for e in traza if e["estado"] == "ESPERANDO_APROBACION"]
    assert len(aprobacion) == 1 and aprobacion[0]["aprobada"] is True and aprobacion[0]["accion"] == "registrar_observacion"
    assert traza[-1]["estado"] == "FINALIZADO"


# ------------------------------------------------------------------ espía de stdio
def test_el_espia_reenvia_cada_linea_sin_cambiarla_y_registra_ambas_direcciones():
    hijo = "import sys\nfor l in sys.stdin.buffer:\n    sys.stdout.buffer.write(l); sys.stdout.buffer.flush()\n"
    entrada = b'{"jsonrpc":"2.0","id":1,"method":"tools/list"}\n{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"x"}}\n'
    with tempfile.TemporaryDirectory() as carpeta:
        salida = pathlib.Path(carpeta) / "trafico.jsonl"
        r = subprocess.run([sys.executable, str(ESPIA), "--salida", str(salida), "--", sys.executable, "-c", hijo],
                           input=entrada, capture_output=True, timeout=30)
        registro = [json.loads(l) for l in salida.read_text(encoding="utf-8").splitlines()]
    assert r.returncode == 0 and r.stdout == entrada                                  # sin cambios
    assert [x["direccion"] for x in registro].count("host->servidor") == 2 and len(registro) == 4
    assert registro[0]["mensaje"]["method"] == "tools/list" and all("t_ms" in x for x in registro)
