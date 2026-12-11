"""Pruebas del capítulo 12: lógica tau, encuentros, factor F, radar
meteorológico, laboratorio, cálculos, ejercicios y piezas de IA."""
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

from avionica import anticolision as K  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_umbrales_ac_90_120():
    assert K.UMBRALES[7][:2] == (48, 35)
    assert K.UMBRALES[5][2:4] == (0.75, 0.55)
    assert K.UMBRALES[2][1] is None              # sin RA bajo 1000 ft
    assert [K.nivel_sensibilidad(a) for a in
            (500, 1500, 4000, 8000, 15000, 30000, 45000)] == \
        [2, 3, 4, 5, 6, 7, 8]


def test_tau():
    assert math.isclose(K.tau_s(6, -600 / 3600), 36)
    assert K.tau_s(6, 0.01) == math.inf
    assert K.tau_modificada_s(1.0, -30 / 3600, 1.1) == 0.0
    assert K.tau_modificada_s(6, -600 / 3600, 1.1) < 36


def test_encuentro_y_coordinacion():
    a, b = K.geometria(90, 480, 480, 90.0, 36000, 36000)
    cumplen = K.encuentro(dict(a), dict(b))
    a2 = dict(a, respuesta="ignora")
    nadie = K.encuentro(a2, dict(b, respuesta="ignora"))
    assert cumplen["t_ta"] < cumplen["t_ra"] < cumplen["t_cpa"]
    assert cumplen["dz_cpa_ft"] > 600 and nadie["dz_cpa_ft"] < 1


def test_factor_f_y_radar():
    assert math.isclose(K.factor_f(K.G, 0.0, 70.0), 1.0)
    assert K.factor_f(0.0, -7.0, 70.0) > 0         # descendente: pierde
    assert math.isclose(K.reflectividad_dbz(1), 10 * math.log10(200))
    assert math.isclose(K.lluvia_mm_h(K.reflectividad_dbz(12.0)), 12.0)
    x = np.linspace(-6000, 6000, 1201)
    f = K.factor_f_trayectoria(x, 75, 12, 5, 1500)
    assert abs(x[np.argmax(f)]) < 300


def test_laboratorio():
    lab = cargar("laboratorios/12_tcas.py", "lab12")
    r = lab.ejecutar(n=40)
    assert r == lab.ejecutar(n=40)               # determinista
    a = r["aleatorios"]
    assert a["cumplen"]["nmac"] <= a["ninguno"]["nmac"]
    u = r["uberlingen"]
    assert u["conflicto"]["dz_cpa_ft"] < u["cumplen"]["dz_cpa_ft"]


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap12.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["tau_ej"] == "36 s" and d["t_1500"] == "3,1 s"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap12.py", "ej12")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3 and all(e["enunciado"] and e["solucion"] for e in a)


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap12.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap12.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
