"""Pruebas del capítulo 22: biblioteca de ciberseguridad, laboratorio,
cálculos, ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import ciber as C  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_adsb():
    assert C.DURACION_US == 120
    assert C.mensajes_extra(56) == 1 and C.mensajes_extra(57) == 2
    assert math.isclose(C.ocupacion(100, 10), 0.12)
    assert math.isclose(C.sin_colision(100, 10), math.exp(-0.24))


def test_tdoa_coherente():
    rx = [[0, 0, 0], [10000, 0, 0], [0, 10000, 0], [10000, 10000, 0]]
    p = [3000, 4000, 5000]
    assert C.residuo_tdoa(p, C.tdoa(p, rx), rx, 1e-8) < 1e-12
    q = [6000, 1000, 5000]
    assert C.residuo_tdoa(q, C.tdoa(p, rx), rx, 1e-8) > 1e3


def test_deteccion_formula():
    # sin sesgo, ½at² = kσg  ->  t = √(2kσg/a)
    t = C.t_deteccion(0.01, 0.0, 3, 5)
    assert math.isclose(t, math.sqrt(2 * 5 * 3 / 0.01))
    assert math.isinf(C.t_deteccion(1e-3, 2.5e-4, 3, 5))


def test_laboratorio():
    lab = cargar("laboratorios/22_suplantacion.py", "lab22")
    r = lab.ejecutar()
    assert r["adsb"]["real"]["rechazados"] <= 2
    assert r["adsb"]["fantasma"]["rechazados"] == \
        r["adsb"]["fantasma"]["mensajes"]
    assert r["gnss"]["falsas_alarmas"] < 0.01
    nav = r["gnss"]["navegacion"]["filas"]
    assert nav[-1]["fraccion"] == 1.0
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap22.py"],
                       cwd=RAIZ, capture_output=True, text=True,
                       check=True)
    d = json.loads(r.stdout)
    assert d["adsb_ecdsa"] == "10" and d["adsb_dur"] == "120 µs"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap22.py", "ej22")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap22.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap22.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
