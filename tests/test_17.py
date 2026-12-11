"""Pruebas del capítulo 17: pantallas, laboratorio, cálculos, ejercicios
y piezas de IA (incluido el diagnóstico de la parte V)."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import pantallas as P  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_angulo_visual():
    # 1 mm a 1 m ≈ 1 mrad ≈ 3,44 minutos de arco
    assert math.isclose(P.angulo_visual(1, 1000), 3.4377, rel_tol=1e-3)
    h = P.altura_minima(16, 750)
    assert math.isclose(P.angulo_visual(h, 750), 16, rel_tol=1e-9)


def test_contraste():
    assert P.contraste(500, 2, 0, 0.02) == 250
    # al crecer la luz ambiente el contraste tiende a 1
    assert P.contraste(500, 2, 1e9, 0.02) < 1.001
    assert math.isclose(P.luminancia_reflejada(math.pi, 1.0), 1.0)


def test_latencia():
    lat = P.latencia([("a", "muestreo", 0.02), ("b", "fijo", 0.01)])
    assert math.isclose(lat["media"], 0.02)
    assert math.isclose(lat["peor"], 0.03)


def test_paralaje():
    assert P.paralaje(0.05, math.inf, math.inf) == 0
    assert math.isclose(P.paralaje(0.05, 0.8), 0.0625)
    assert math.isclose(P.mm_por_grado(1000), 17.4551, rel_tol=1e-4)


def test_laboratorio():
    lab = cargar("laboratorios/17_pfd.py", "lab17")
    r = lab.ejecutar()
    # el error de actitud simulado coincide con q·τ (señal casi lineal)
    assert math.isclose(r["err_max"], r["err_formula"], rel_tol=0.05)
    # la cinta presenta la calibrada, menor que la verdadera en altura
    c = r["cuadros"][2]
    assert c["V_kt"] < c["Vv_kt"]
    assert lab.ejecutar() == r


def test_cas_nivel_del_mar():
    lab = cargar("laboratorios/17_pfd.py", "lab17b")
    assert math.isclose(lab.cas(100.0, 0.0), 100.0, rel_tol=1e-9)


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap17.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["min_arc"] == "16 minutos de arco"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap17.py", "ej17")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]


def test_diagnostico_parte5():
    dg = cargar("ia/diagnostico.py", "diag5")
    d = dg.cargar(5)
    assert 8 <= len(d["preguntas"]) <= 12
    bien = ["ABCD"[q["clave"]] for q in d["preguntas"]]
    assert dg.corregir(5, bien)["itinerario"] == "ampliacion"
    assert dg.corregir(5, ["-"] * len(bien))["itinerario"] == "refuerzo"
    ids = [q["id"] for q in d["preguntas"]]
    assert len(ids) == len(set(ids))


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap17.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap17.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
