"""Pruebas del capítulo 9: Kalman INS/GNSS y geometría del FMS."""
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

from avionica import fms as M  # noqa: E402
from avionica import kalman as K  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_kalman_escalar():
    # una medida con la misma σ que la predicción: K = ½, σ/√2
    x, P, nu, S, Kg = K.actualizar(np.array([0.0]), np.array([[4.0]]),
                                   np.array([2.0]), np.eye(1),
                                   np.array([[4.0]]))
    assert math.isclose(Kg[0, 0], 0.5)
    assert math.isclose(x[0], 1.0) and math.isclose(P[0, 0], 2.0)
    assert math.isclose(K.nis(nu, S), 0.5)   # 2² / (4 + 4)


def test_transicion_exacta():
    # Φ(dt1)·Φ(dt2) = Φ(dt1 + dt2), y Q es simétrica y semidefinida
    a, b = K.transicion_eje(0.3), K.transicion_eje(0.7)
    assert np.allclose(a @ b, K.transicion_eje(1.0))
    Q = K.ruido_eje(0.5, 1e-3, 1e-6)
    assert np.allclose(Q, Q.T)
    assert np.all(np.linalg.eigvalsh(Q) > -1e-15)


def test_deriva_y_schuler():
    assert math.isclose(K.deriva_sesgo(0.02, 60), 36.0)
    assert 84 < K.periodo_schuler() / 60 < 85
    assert math.isclose(K.radio_95_circular(1.0), 2.4477, rel_tol=1e-4)


def test_fms():
    # un grado de meridiano en la esfera de 6371 km
    d = M.distancia(40.0, 0.0, 41.0, 0.0)
    assert math.isclose(d, math.radians(1) * M.R_TIERRA)
    assert math.isclose(M.rumbo_inicial(0, 0, 0, 1), 90.0)
    assert math.isclose(M.rumbo_inicial(0, 0, 1, 0), 0.0, abs_tol=1e-9)
    # un punto al este de un tramo hacia el norte queda a la derecha
    assert M.error_lateral(0, 0, 1, 0, 0.5, 0.01) > 0
    R = M.radio_giro(100.0, 45.0)
    assert math.isclose(R, 100.0 ** 2 / M.G0)
    assert math.isclose(M.anticipacion(R, 90), R)
    assert math.isclose(M.tse(3, 4), 5.0)
    assert math.isclose(M.nse_admisible(1.0, 0.5), math.sqrt(0.75))


def test_laboratorio():
    lab = cargar("laboratorios/09_ins_gnss.py", "lab09")
    r = lab.ejecutar()
    assert r == lab.ejecutar()                     # determinista
    assert r["kf_rms_con_gnss"] < r["gnss_rms"]    # el filtro mejora
    assert r["kf_fin_hueco"] > r["kf_antes_hueco"]
    assert r["kf_fin_hueco"] < r["kf_r95_fin_hueco"]
    assert r["ins_final"] > 100 * r["kf_rms_con_gnss"]
    assert 1.5 < r["nis_medio"] < 2.5              # consistencia
    est = np.array(r["sesgo_estimado"])
    assert np.allclose(est, r["sesgo"], atol=2e-3)
    b = lab.barrido_huecos((10, 60, 120))
    assert b[10]["error"] < b[60]["error"] < b[120]["error"]


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap09.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["schuler"] == "84,5 min"  # el mismo que cap06.ts_min
    assert d["ej1_k"] == "0,64"
    for k, v in d.items():
        assert isinstance(v, str) and "." not in v, k


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap09.py", "ej09")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"] and e["nivel"] in (1, 2)
    k = a[1]["datos"]["k"]
    assert 0 < k < 1


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap09.json").read_text())
    ids = [e["id"] for e in err["errores"]]
    assert 5 <= len(ids) <= 10 and all(i.startswith("E9.") for i in ids)
    with open(RAIZ / "ia/tarjetas/cap09.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
