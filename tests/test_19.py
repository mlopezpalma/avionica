"""Pruebas del capítulo 19: dinámica, guiado, laboratorio, cálculos,
ejercicios y piezas de IA."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import control as C  # noqa: E402
from avionica import dinamica as D  # noqa: E402
from avionica import guiado as GU  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_equilibrio_y_modos():
    p = D.avion("crucero")
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    assert np.allclose(D.derivadas(x0, u0, p)[:3], 0, atol=1e-9)
    m = D.modos(D.linealizar(x0, u0, p)[0])
    assert m["corto"]["wn"] > 10 * m["fugoide"]["wn"]
    # Lanchester acierta el fugoide en un 20 %
    assert abs(D.fugoide_lanchester(230.0) / m["fugoide"]["wn"] - 1) < 0.2


def test_lazo_actitud_mata_el_fugoide():
    lab = cargar("laboratorios/19_altitud.py", "lab19")
    p = D.avion("crucero")
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    _, con, polos = lab.lazo_actitud(p, x0, u0, 2.0, 1.0)
    assert "fugoide" not in con and con["corto"]["zeta"] > 0.4
    assert np.all(polos.real < 0)


def test_guiado():
    assert math.isclose(GU.radio_giro(100.0, math.radians(45)),
                        100.0 ** 2 / GU.G)
    e = GU.enderezada(15.0, 3.77, 0.6)
    # la ley da exactamente la velocidad pedida al tocar
    assert math.isclose(-e["h_obj"] / e["tau"], 0.6)
    assert math.isclose((15.0 - e["h_obj"]) / e["tau"], 3.77)
    assert GU.altura_captura(-7.62, 10) == 76.2


def test_pid_y_actuador():
    act = C.Actuador(tau=0.0, vmax=1.0)
    for _ in range(10):
        act.paso(5.0, 0.1)
    assert math.isclose(act.x, 1.0)
    assert C.voto_medio(1, 100, 2) == 2


def test_laboratorio():
    lab = cargar("laboratorios/19_altitud.py", "lab19")
    r = lab.ejecutar()
    b = r["base"]
    assert [m for m, _ in b["modos"]] == ["ALT*", "ALT"]
    assert b["sobrepaso_m"] < 15 and b["n_max"] < 0.1
    assert r["sin_autoempuje"]["dV_min"] < 3 * b["dV_min"]
    assert r["barrido"]["0.8"]["sobrepaso_m"] > r["barrido"]["0.1"][
        "sobrepaso_m"]
    assert lab.ejecutar() == r          # determinista


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap19.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["dT_sub"] == d["dT_peso"]
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap19.py", "ej19")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c and len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap19.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap19.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
