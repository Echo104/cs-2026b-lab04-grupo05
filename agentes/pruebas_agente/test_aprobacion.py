"""Humano en el circuito: aprobar o rechazar cada edición (validando la respuesta). Sin LLM."""
import pathlib
import tempfile

from agente.aprobacion import aprobador_con_respuestas, aprobar_por_consola
from agente.herramientas import Herramientas
from agente.modelos import ModeloGrabado
from agente.nucleo import Agente
from agente.politica import Politica

AGENTES = pathlib.Path(__file__).resolve().parents[1]
ARGS = {"ruta": "src/x.py", "antes": "x = 1", "despues": "x = 2"}
EDITAR = {"pensamiento": "edito", "accion": "editar_archivo", "args": ARGS}
LEER = {"pensamiento": "leo", "accion": "leer_archivo", "args": {"ruta": "src/x.py"}}
EDITAR_TEST = {"pensamiento": "arreglo la prueba", "accion": "editar_archivo",
               "args": {"ruta": "tests/test_x.py", "antes": "a", "despues": "b"}}
FINAL = {"pensamiento": "listo", "final": "Resuelto"}


def entradas(*respuestas):
    cola = list(respuestas)
    return lambda pregunta: cola.pop(0), cola


# ---------------------------------------------------------------- validación de la entrada humana
def test_solo_se_aceptan_s_o_n_sin_importar_mayusculas_ni_espacios():
    for respuesta, esperado in (("s", True), (" S ", True), ("n", False), ("N", False)):
        entrada, _ = entradas(respuesta)
        assert aprobar_por_consola(ARGS, entrada, lambda t: None) is esperado


def test_una_respuesta_invalida_se_repregunta():
    entrada, _ = entradas("x", "", "s")
    salida = []
    assert aprobar_por_consola(ARGS, entrada, salida.append) is True
    assert sum("Respuesta no válida" in t for t in salida) == 2


def test_tras_tres_respuestas_invalidas_se_rechaza_y_no_se_pregunta_mas():
    entrada, restantes = entradas("quizás", "ok", "sí", "s")
    salida = []
    assert aprobar_por_consola(ARGS, entrada, salida.append) is False
    assert restantes == ["s"]                                   # la cuarta respuesta no se consumió
    assert any("se rechaza por seguridad" in t for t in salida)


def test_la_persona_ve_que_se_le_pide_aprobar():
    entrada, _ = entradas("n")
    salida = []
    aprobar_por_consola(ARGS, entrada, salida.append)
    texto = "\n".join(salida)
    assert "src/x.py" in texto and "x = 1" in texto and "x = 2" in texto


# ---------------------------------------------------------------- integración con el agente
def correr(decisiones, aprobador, politica=None):
    with tempfile.TemporaryDirectory() as carpeta:
        raiz = pathlib.Path(carpeta)
        (raiz / "src").mkdir()
        (raiz / "src" / "x.py").write_text("x = 1\n", encoding="utf-8")
        politica = politica or Politica(max_pasos=6)
        politica.aprobar_edicion = aprobador
        agente = Agente("Ejecutor", ModeloGrabado(decisiones), Herramientas(raiz), politica, "objetivo", raiz / "t.jsonl")
        agente.ejecutar()
        return agente, (raiz / "src" / "x.py").read_text(encoding="utf-8")


def estados(agente):
    return [e["estado"] for e in agente.eventos]


def test_la_edicion_aprobada_se_ejecuta():
    agente, texto = correr([EDITAR, FINAL], aprobador_con_respuestas(["s"], lambda t: None))
    assert estados(agente) == ["INICIO", "ESPERANDO_APROBACION", "OBSERVANDO", "FINALIZADO"]
    assert agente.eventos[1]["aprobada"] is True and texto == "x = 2\n"


def test_la_edicion_rechazada_no_se_ejecuta_y_el_agente_continua():
    agente, texto = correr([EDITAR, FINAL], aprobador_con_respuestas(["n"], lambda t: None))
    assert estados(agente) == ["INICIO", "ESPERANDO_APROBACION", "BLOQUEADO", "FINALIZADO"]
    assert agente.eventos[1]["aprobada"] is False and texto == "x = 1\n"
    assert "El revisor humano rechazó la edición" in agente.historial[2]["content"]


def test_una_respuesta_invalida_no_aprueba_la_edicion():
    agente, texto = correr([EDITAR, FINAL], aprobador_con_respuestas(["quizás", "ok", "dale"], lambda t: None))
    assert agente.eventos[1]["aprobada"] is False and texto == "x = 1\n"


def test_solo_las_ediciones_piden_aprobacion():
    llamadas = []
    agente, _ = correr([LEER, FINAL], lambda args: llamadas.append(args) or True)
    assert llamadas == [] and "ESPERANDO_APROBACION" not in estados(agente)


def test_una_ruta_protegida_se_bloquea_antes_de_preguntar_al_humano():
    llamadas = []
    agente, _ = correr([EDITAR_TEST, FINAL], lambda args: llamadas.append(args) or True)
    assert llamadas == [] and estados(agente)[1] == "BLOQUEADO"


def test_sin_aprobador_las_ediciones_funcionan_como_antes():
    agente, texto = correr([EDITAR, FINAL], None)
    assert estados(agente) == ["INICIO", "OBSERVANDO", "FINALIZADO"] and texto == "x = 2\n"


def test_la_politica_solo_exige_aprobacion_si_hay_aprobador():
    p = Politica()
    assert p.evaluar("editar_archivo", ARGS, 1).requiere_aprobacion is False
    p.aprobar_edicion = lambda args: True
    assert p.evaluar("editar_archivo", ARGS, 1).requiere_aprobacion is True
    assert p.evaluar("leer_archivo", {"ruta": "a.py"}, 1).requiere_aprobacion is False


def test_el_estado_esperando_aprobacion_esta_en_el_diagrama_y_en_el_codigo():
    puml = (AGENTES / "diseno" / "estados.puml").read_text(encoding="utf-8")
    nucleo = (AGENTES / "agente" / "nucleo.py").read_text(encoding="utf-8")
    assert "EsperandoAprobacion" in puml and "ESPERANDO_APROBACION" in nucleo
