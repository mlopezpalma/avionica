"""Pruebas del capítulo 8: GNSS (biblioteca, laboratorio, cálculos, IA)."""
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

from avionica import gnss as G  # noqa: E402

REF = (41.389, 2.113, 150.0)


def cargar(ruta, nombre):
    spec = importlib.util.spec_from_file_location(nombre, RAIZ / ruta)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def test_ejes_ida_y_vuelta():
    x = G.lla2ecef(*REF)
    la, lo, h = G.ecef2lla(x)
    assert abs(la - REF[0]) < 1e-9 and abs(lo - REF[1]) < 1e-9
    assert abs(h - REF[2]) < 1e-4
    # un metro al norte en ENU
    R = G.rot_enu(REF[0], REF[1])
    e = G.enu(x + R.T @ np.array([0.0, 1.0, 0.0]), REF)
    assert np.allclose(e, [0, 1, 0], atol=1e-6)


def test_orbita_gps():
    # medio día sidéreo -> semieje de unos 26 560 km
    assert 26_500e3 < G.A_ORBITA < 26_600e3
    s = G.constelacion(1234.0)
    assert s.shape == (24, 3)
    assert np.allclose(np.linalg.norm(s, axis=1), G.A_ORBITA)


def test_posicion_sin_ruido():
    rx = G.lla2ecef(*REF)
    s = G.constelacion(0.0)
    i, _, _ = G.visibles(rx, s, REF[0], REF[1])
    rng = np.random.default_rng(0)
    rho = G.pseudodistancias(rx, s[i], 1234.5, 0.0, rng)
    x, res, _ = G.posicion(rho, s[i])
    assert np.linalg.norm(x[:3] - rx) < 1e-3
    assert abs(x[3] - 1234.5) < 1e-3
    assert np.max(np.abs(res)) < 1e-3


def test_dop_cuatro_satelites():
    # cénit y tres satélites bajos repartidos: buena geometría
    filas = []
    for el, az in [(90, 0), (15, 0), (15, 120), (15, 240)]:
        e, a = math.radians(el), math.radians(az)
        filas.append([-math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a),
                      -math.sin(e), 1.0])
    d = G.dop(np.array(filas))
    assert math.isclose(d["GDOP"] ** 2, d["PDOP"] ** 2 + d["TDOP"] ** 2)
    assert d["HDOP"] < 2


def test_raim_y_proteccion():
    from scipy import stats
    assert math.isclose(G.umbral_raim(5, 1e-5), stats.chi2.ppf(1 - 1e-5, 1))
    lam = G.lambda_no_central(1, 19.5, 1e-3)
    assert math.isclose(stats.ncx2.cdf(19.5, 1, lam), 1e-3, rel_tol=1e-6)
    # con una geometría isótropa, d_mayor = d_E = d_N
    rx = G.lla2ecef(*REF)
    s = G.constelacion(0.0)
    i, el, _ = G.visibles(rx, s, REF[0], REF[1])
    Ge = G.g_local(G.matriz_g(np.r_[rx, 0.0], s[i]), REF[0], REF[1])
    pl = G.niveles_sbas(Ge, np.ones(len(i)))
    Q = np.linalg.inv(Ge.T @ Ge)
    assert pl["d_mayor"] >= math.sqrt(max(Q[0, 0], Q[1, 1])) - 1e-12
    assert math.isclose(pl["VPL"], G.K_V * math.sqrt(Q[2, 2]))
    assert G.hpl_raim(Ge, 3.0, 1e-5, 1e-3) > 0


def test_senal():
    # la señal mínima llega por debajo del ruido térmico en 2,046 MHz
    assert G.P_MIN_L1_DBW - G.ruido_termico_dbw() < -15
    assert abs(G.n0_dbw_hz() + 204) < 0.1
    d = G.distancia_js(1.0, 40)
    assert math.isclose(G.potencia_interferente(1.0, d) - G.P_MIN_L1_DBW,
                        40)


def test_nmea():
    lin = G.escribir_gga(36000.0, 41.389, 2.113, 150.0, n_sat=8, hdop=0.9)
    f = G.leer_gga(lin)
    assert abs(f["lat"] - 41.389) < 1e-5 and abs(f["lon"] - 2.113) < 1e-5
    assert abs(f["h"] - 150.0) < 0.05
    roto = lin[:-2] + ("00" if lin[-2:] != "00" else "11")
    assert G.leer_gga(roto) is None


def test_laboratorio_determinista():
    lab = cargar("laboratorios/08_gnss.py", "lab08")
    texto = lab.NMEA.read_text(encoding="ascii")
    copia = RAIZ / "resultados" / "_prueba_08.nmea"
    copia.parent.mkdir(exist_ok=True)
    try:
        assert lab.generar_nmea(copia) == texto   # el archivo es el generado
    finally:
        copia.unlink(missing_ok=True)
    r1, r2 = lab.ejecutar(), lab.ejecutar()
    assert r1 == r2
    assert r1["raim"]["deteccion"] is not None
    assert r1["raim"]["falsas_alarmas"] == 0
    assert r1["nmea"]["descartadas"] == 5
    # el error rms horizontal se parece a σ·HDOP
    p = r1["posicion"]
    assert 0.8 < p["h_rms"] / p["h_rms_teorico"] < 1.2


def test_calculos_json():
    r = subprocess.run([sys.executable, "-I", "calculos/cap08.py"],
                       cwd=RAIZ, capture_output=True, text=True, check=True)
    d = json.loads(r.stdout)
    assert d["f_l1"] == "1575,42 MHz"
    assert d["p_min"] == "−158,5 dBW"
    assert d["t_orbita"] == "11 h 58 min"
    for k, v in d.items():
        if k != "e9_linea":
            assert isinstance(v, str) and "." not in v, k


def test_ejercicios_parametricos():
    ej = cargar("ejercicios/cap08.py", "ej08")
    a, b, c = ej.generar("23517"), ej.generar("23517"), ej.generar("7")
    assert a == b and a != c
    assert len(a) >= 3
    for e in a:
        assert e["enunciado"] and e["solucion"] and e["nivel"] in (1, 2)
    assert a[1]["datos"]["h95"] > a[1]["datos"]["eh"]


def test_errores_y_tarjetas():
    err = json.loads((RAIZ / "ia/errores/cap08.json").read_text())
    ids = [e["id"] for e in err["errores"]]
    assert 5 <= len(ids) <= 10 and all(i.startswith("E8.") for i in ids)
    with open(RAIZ / "ia/tarjetas/cap08.csv", encoding="utf-8") as f:
        filas = list(csv.reader(f, delimiter=";"))
    assert 10 <= len(filas) <= 15 and all(len(x) == 3 for x in filas)
