"""Pruebas del capítulo 20: biblioteca, laboratorio, cálculos y ejercicios."""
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

from avionica import datos_vuelo as F  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_excedencias_persistencia():
    t = np.arange(0, 10, 0.125)
    x = np.zeros_like(t)
    x[8:12] = 5        # 4 muestras: 0,5 s
    x[40:60] = 5       # 20 muestras: 2,5 s
    assert len(F.excedencias(t, x, 1)) == 2
    ev = F.excedencias(t, x, 1, persistencia=1.0)
    assert len(ev) == 1 and math.isclose(ev[0]["duracion"], 2.5)
    assert len(F.excedencias(t, -x, -1, 0, "<")) == 2


def test_falsas_alarmas_y_deteccion():
    assert math.isclose(F.q_gauss(0, 1), 0.5)
    q = F.q_gauss(2.4, 1)
    assert math.isclose(F.falsas_alarmas_hora(2.4, 1, 8, 2),
                        8 * 3600 * (1 - q) * q * q)
    assert F.p_detectar(1.0, 8, 8) == 1.0
    assert math.isclose(F.p_detectar(0.3, 4, 2), 0.2)
    assert F.p_detectar(0.3, 4, 3) == 0.0


def test_pico_y_fiabilidad():
    assert math.isclose(F.pico_muestreado(0, 0.1, 1, 1000), 1.0,
                        rel_tol=1e-3)
    assert F.pico_muestreado(0, 0.12, 1, 8, 0.0625) < 0.6
    f = F.fiabilidad(1000, 10, 4)
    assert f["mtbur"] == 100 and f["mtbf"] == 250
    assert math.isclose(f["nff"], 0.6)
    tn = F.tendencia([0, 1, 2, 3], [10, 8, 6, 4], 0)
    assert math.isclose(tn["cruce"], 5) and tn["s"] < 1e-9


def test_laboratorio():
    lab = cargar("laboratorios/20_excedencias.py", "lab20")
    r = lab.ejecutar()
    reglas = [e["regla"] for e in r["con_persistencia"]]
    assert reglas == ["velocidad alta", "descenso fuerte"]
    assert len(r["sin_persistencia"]) > len(r["con_persistencia"])
    assert r["nz_max_registrado"] < 1.8     # el golpe se pierde a 8 Hz
    assert lab.ejecutar() == r              # determinista
    fa = {a["k"]: a for a in r["falsas_alarmas"]}
    assert abs(fa[1]["simulacion"] / fa[1]["teoria"] - 1) < 0.1


def test_csv_es_el_generado():
    lab = cargar("laboratorios/20_excedencias.py", "lab20b")
    d = lab.leer_csv()
    g = F.registro_didactico()
    assert len(d["t"]) == len(g["t"])
    assert np.allclose(d["vs_fpm"], g["vs_fpm"], atol=1e-3)


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap20.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["lab_n_con"] == "2"
    assert d["fi_nff"] == "60 %"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap20.py", "ej20")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap20.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap20.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
