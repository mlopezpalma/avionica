"""Pruebas del capítulo 4: árboles de fallos, cortes mínimos, latentes,
importancia, FMEA, laboratorio, cálculos, ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import arboles as F  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def arbol_repetido():
    a = {x: {"tipo": "BASICO", "q": 0.1} for x in "ABC"}
    a["G1"] = {"tipo": "O", "hijos": ["A", "B"]}
    a["G2"] = {"tipo": "O", "hijos": ["A", "C"]}
    a["T"] = {"tipo": "Y", "hijos": ["G1", "G2"]}
    return a


def test_cortes_y_exacta():
    a = arbol_repetido()
    assert F.cortes_minimos(a, "T") == [frozenset("A"), frozenset("BC")]
    # exacta: P(A) + P(no A)·P(B)·P(C)
    assert math.isclose(F.p_exacta(a, "T", 1), 0.1 + 0.9 * 0.01)


def test_kdn():
    a = {f"C{i}": {"tipo": "BASICO", "q": 0.01} for i in range(3)}
    a["T"] = {"tipo": "KDN", "k": 2, "hijos": ["C0", "C1", "C2"]}
    q = 0.01
    assert math.isclose(F.p_exacta(a, "T", 1), 3 * q * q - 2 * q ** 3)
    assert len(F.cortes_minimos(a, "T")) == 3


def test_latente():
    q = F.q_basico({"lam": 1e-5, "tau": 500}, 2)
    assert math.isclose(q, 1e-5 * 500 / 2, rel_tol=2e-3)
    assert F.q_basico({"lam": 1e-4}, 2) == 1 - math.exp(-2e-4)


def test_importancia():
    a = arbol_repetido()
    imp = F.importancia(a, "T", 1)
    assert imp["A"]["birnbaum"] > imp["B"]["birnbaum"]
    assert math.isclose(imp["A"]["birnbaum"], 1 - 0.01)


def test_fmea():
    filas, ef = F.fmea([{"nombre": "x", "lam": 1e-4, "modos": [
        {"modo": "a", "fraccion": 0.25, "efecto": "e", "detectado": False},
        {"modo": "b", "fraccion": 0.75, "efecto": "p", "detectado": True}]}])
    assert len(filas) == 2
    assert math.isclose(ef[("e", False)], 2.5e-5)


def test_laboratorio():
    lab = cargar("laboratorios/04_arbol_datos_aire.py", "lab04")
    r = lab.ejecutar()
    assert r["cumple"]
    assert ["HIELO", "MON"] in r["cortes"]
    assert math.isclose(r["p_vuelo"], r["p_vuelo_aprox"], rel_tol=1e-3)
    assert not lab.ejecutar(monitor=False)["cumple"]
    assert not lab.ejecutar(tau=5000)["cumple"]
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap04.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["lab_cumple"] == "sí" and d["e4_cortes"] == "{A}; {B, C}"
    assert all(isinstance(v, str) for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap04.py", "ej04")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    d = a[0]["datos"]
    assert d["o"] >= d["q"] >= d["y"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap04.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap04.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
