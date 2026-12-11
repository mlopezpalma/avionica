"""Pruebas del capítulo 14: AFDX, cálculo de red y laboratorio."""
import csv
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import afdx  # noqa: E402


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_tramas():
    assert afdx.trama(1) == 64 and afdx.trama(1471) == 1518
    assert afdx.en_linea(64) == 84 and afdx.en_linea(1518) == 1538
    assert math.isclose(afdx.t_trama(1518), 1538 * 8 / 1e8)


def test_jitter():
    # la cota de 500 µs admite 3 tramas máximas, no 4
    assert afdx.jitter_es([1518] * 3) <= afdx.JITTER_MAX
    assert afdx.jitter_es([1518] * 4) > afdx.JITTER_MAX


def test_cota_puerto():
    d, sal = afdx.cota_puerto([(1000, 1e6), (2000, 1e6)], 10e-6)
    assert math.isclose(d, 10e-6 + 3000 / 1e8)
    assert math.isclose(sal[0], 1000 + 1e6 * d)
    try:
        afdx.cota_puerto([(1, 6e7), (1, 6e7)], 0)
        assert False
    except ValueError:
        pass


def test_laboratorio():
    lab = cargar("laboratorios/14_latencia_afdx.py", "lab14")
    r = lab.ejecutar(semillas=5)
    assert all(f["obs_us"] <= f["cota_us"] + 1e-9 for f in r["filas"])
    assert all(j <= 500 for j in r["jitter_es_us"].values())
    assert lab.ejecutar(semillas=5) == r          # determinista
    # más latencia en los conmutadores, cotas mayores
    r2 = lab.ejecutar(semillas=0, latencia=100e-6)
    assert max(f["cota_us"] for f in r2["filas"]) > max(
        f["cota_us"] for f in r["filas"])


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap14.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["li_max"] == "1538 bytes" and d["jit_n_max"] == "3"
    assert not any("." in v for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap14.py", "ej14")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    d = a[2]["datos"]
    assert d["d"] > sum(x for x, _ in d["flujos"]) / afdx.NBW


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap14.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap14.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
