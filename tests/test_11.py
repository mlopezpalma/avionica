"""Pruebas del capítulo 11: decodificador de modo S y ADS-B, radar,
multilateración, laboratorio, cálculos, ejercicios y piezas de IA."""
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

from avionica import modos as M  # noqa: E402
from avionica import vigilancia as V  # noqa: E402

# mensajes públicos de J. Sun, «The 1090 Megahertz Riddle» (mode-s.org)
ID = "8D4840D6202CC371C32CE0576098"
PAR = "8D40621D58C382D690C8AC2863A7"
IMPAR = "8D40621D58C386435CC412692AD6"
VEL = "8D485020994409940838175B284F"


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_vectores_publicos():
    for h in (ID, PAR, IMPAR, VEL):
        assert M.crc(h) == 0 and M.df(h) == 17
    assert M.indicativo(ID) == "KLM1023" and M.icao(ID) == "4840D6"
    assert M.altitud_ft(PAR) == 38000
    lat, lon = M.cpr_global(M.cpr_campos(PAR)[1:], M.cpr_campos(IMPAR)[1:],
                            ultimo_impar=False)
    assert abs(lat - 52.25720) < 1e-5 and abs(lon - 3.91937) < 1e-5
    gs, trk, vs = M.velocidad(VEL)
    assert abs(gs - 159.20) < 0.01 and abs(trk - 182.88) < 0.01
    assert vs == -832


def test_paridad_detecta_errores():
    x = int(ID, 16)
    for b in range(112):
        assert M.crc(f"{x ^ (1 << b):028X}") != 0


def test_ida_y_vuelta():
    h = M.mensaje_identificacion("ABC123", "PRUEBA1")
    assert M.crc(h) == 0 and M.indicativo(h) == "PRUEBA1"
    p0 = M.mensaje_posicion("ABC123", 41.3, 2.1, 12025, False)
    p1 = M.mensaje_posicion("ABC123", 41.3, 2.1, 12025, True)
    assert M.altitud_ft(p0) == 12025
    lat, lon = M.cpr_global(M.cpr_campos(p0)[1:], M.cpr_campos(p1)[1:],
                            True)
    assert M.distancia_m(lat, lon, 41.3, 2.1) < 10
    gs, trk, vs = M.velocidad(M.mensaje_velocidad("ABC123", 0, 250, 640))
    assert abs(gs - 250) < 1e-9 and abs(trk) < 1e-9 and vs == 640


def test_modular_demodular():
    x = M.modular(ID)
    assert len(x) == 240                       # 120 µs a 2 MS/s
    ok, _ = M.demodular(np.r_[np.zeros(40), x, np.zeros(40)])
    assert ok == [(40, ID)]


def test_radar_y_mlat():
    assert math.isclose(V.ganancia_alcance(16, True), 2)
    assert math.isclose(V.ganancia_alcance(16, False), 4)
    assert abs(V.distancia_eco_km(1000) - 149.896) < 0.01
    assert V.codigos_modo_a() == 4096
    est = [(0, 0, 0), (3e4, 0, 0), (3e4, 3e4, 0), (0, 3e4, 0),
           (1.5e4, 1.5e4, 0)]
    blanco = np.array([12e3, 18e3, 3000.0])
    x = V.multilateracion(est, V.toa(est, blanco), blanco + 500)
    assert np.linalg.norm(x - blanco) < 1e-3


def test_laboratorio():
    lab = cargar("laboratorios/11_adsb.py", "lab11")
    r = lab.ejecutar(snrs=(6, 14))
    assert len(r["aviones"]) == 4 and r["paridad_mala"] > 0
    assert all(a["err_max_m"] < 10 for a in r["aviones"])
    assert r["fisica"][0]["fraccion"] < r["fisica"][1]["fraccion"]
    v = json.loads(lab.VERDAD.read_text())
    lineas = lab.sintetizar(v)
    assert lineas == lab.sintetizar(v)          # determinista
    guardado = M.leer_mensajes(lab.DATOS.read_text().splitlines())
    assert [h for _, h in guardado] == [h for _, h in lineas]


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap11.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["v_ind"] == "KLM1023" and d["v_alt"] == "38 000 ft"
    assert all(isinstance(v, str) for v in d.values())


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap11.py", "ej11")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3 and all(e["enunciado"] and e["solucion"] for e in a)


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap11.json").read_text())
    assert 5 <= len(err["errores"]) <= 10
    with open(RAIZ / "ia/tarjetas/cap11.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
