"""Pruebas del capítulo 6: inercial, laboratorio, cálculos y ejercicios."""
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

from avionica import inercial as I  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_schuler():
    # 2π√(R/g) con el semieje del WGS 84: unos 84 min
    assert 84 < I.periodo_schuler() / 60 < 85
    b = 1e-3
    t = np.array([1.0, 10.0])
    # a tiempos cortos, Schuler y doble integración coinciden
    assert np.allclose(I.error_acel(b, t), I.error_acel(b, t, False),
                       rtol=1e-4)
    # el error con Schuler está acotado por 2b/ωs²
    tt = np.linspace(0, 20 * 3600, 5000)
    assert I.error_acel(b, tt).max() <= 2 * b / I.omega_schuler() ** 2 + 1e-9


def test_deriva_giro():
    eps = 0.01 * I.GRADO_H
    # pendiente a largo plazo R·ε: unos 0,6 NM/h
    assert math.isclose(I.deriva_nm_h(eps), 0.601, rel_tol=1e-2)
    t1, t2 = 100 * 3600.0, 101 * 3600.0
    pend = (I.error_giro(eps, t2) - I.error_giro(eps, t1)) / 1852
    assert abs(pend - I.deriva_nm_h(eps)) < 0.25


def test_sagnac():
    a, p = I.triangulo(0.1)
    # Δf proporcional a Ω y al cociente A/L
    f1 = I.rlg_frecuencia(a, p, 632.8e-9, 1.0)
    assert math.isclose(I.rlg_frecuencia(a, p, 632.8e-9, 2.0), 2 * f1)
    assert math.isclose(f1, 4 * a / (632.8e-9 * p))
    assert I.fog_fase(1000, 0.1, 1550e-9, 0) == 0


def test_alineamiento():
    lat = math.radians(41.4)
    for rumbo in (0, 30, 135, 250):
        w, f = I.medida_reposo(math.radians(2), math.radians(-3),
                               math.radians(rumbo), lat)
        al, ca = I.nivelacion(*f)
        assert math.isclose(math.degrees(al), 2, abs_tol=1e-9)
        assert math.isclose(math.degrees(ca), -3, abs_tol=1e-9)
        w0, _ = I.medida_reposo(0, 0, math.radians(rumbo), lat)
        assert math.isclose(math.degrees(I.rumbo_giroscopico(w0[0], w0[1])),
                            rumbo, abs_tol=1e-6)
    niv, ru = I.errores_alineamiento(1e-4 * I.G, 0.01 * I.GRADO_H, lat)
    assert math.isclose(niv, 1e-4)
    assert 0.04 < math.degrees(ru) < 0.06


def test_integrar_2d():
    dt, n = 0.01, 1001
    fx = np.full(n, 1.0)
    r = I.integrar_2d(dt, np.zeros(n), fx, np.zeros(n))
    assert math.isclose(r["pn"][-1], 0.5 * 10 ** 2, rel_tol=2e-2)
    assert abs(r["pe"][-1]) < 1e-12


def test_complementario():
    dt = 0.01
    q = np.full(1000, 0.01)          # giróscopo con sesgo y sin giro
    th = I.complementario(dt, q, np.zeros(1000), tau=1.0)
    # el error queda acotado en sesgo·τ en lugar de crecer
    assert abs(th[-1] - 0.01 * 1.0) < 2e-3


def test_laboratorio():
    lab = cargar("laboratorios/06_deriva_imu.py", "lab06")
    r = lab.ejecutar()
    assert r["reposo_con_cal"]["pos_final_m"] < \
        0.05 * r["reposo_sin_cal"]["pos_final_m"]
    rms = r["cabeceo_rms_grados"]
    assert rms["comp"] < rms["acel"] and rms["comp"] < rms["giro"]
    assert lab.ejecutar() == r


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap06.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["ts_min"] == "84,5 min"
    assert d["apg_nmh"] == "2 NM/h"
    assert all(isinstance(v, str) and "." not in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap06.py", "ej06")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b
    assert a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"]
    assert a[0]["datos"]["con"] <= a[0]["datos"]["tope"] + 1e-9


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap06.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    assert all(e["id"].startswith("E6.") for e in err["errores"])
    with open(RAIZ / "ia/tarjetas/cap06.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
