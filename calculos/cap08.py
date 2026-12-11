"""Capítulo 8 — cifras de «GNSS en aviación».

Calcula con avionica/gnss.py y con laboratorios/08_gnss.py. Imprime
un único JSON {clave: texto}. La constelación es ideal (didáctica),
los ruidos, los inhibidores y el registro NMEA son inventados; las
constantes de la señal y de los niveles de protección están en
investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import gnss as G  # noqa: E402
from avionica.formato import cifras, es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab08", RAIZ / "laboratorios" / "08_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def g_azel(pares):
    """Matriz G en ENU a partir de (elevación, acimut) en grados."""
    filas = []
    for el, az in pares:
        e, a = math.radians(el), math.radians(az)
        filas.append([-math.cos(e) * math.sin(a), -math.cos(e) * math.cos(a),
                      -math.sin(e), 1.0])
    return np.array(filas)


# --- la señal ------------------------------------------------------------
r["f_l1"] = es(G.F_L1 / 1e6, 2) + " MHz"
r["lambda_l1"] = es(100 * G.C / G.F_L1, 1) + " cm"
r["p_min"] = es(G.P_MIN_L1_DBW, 1) + " dBW"
r["p_min_w"] = pot(10 ** (G.P_MIN_L1_DBW / 10)) + " W"
r["ruido"] = es(G.ruido_termico_dbw(), 1) + " dBW"
snr = G.P_MIN_L1_DBW - G.ruido_termico_dbw()
r["snr"] = es(snr, 1) + " dB"
r["n0"] = es(G.n0_dbw_hz(), 1) + " dBW/Hz"
cn0 = G.P_MIN_L1_DBW - G.n0_dbw_hz()
r["cn0"] = es(cn0, 1) + " dB-Hz"
r["ganancia_corr"] = es(10 * math.log10(G.B_L1 / 1000), 1) + " dB"
r["snr_corr"] = es(cn0 - 30, 1) + " dB"
r["b_l1"] = es(G.B_L1 / 1e6, 3) + " MHz"

# --- la órbita -----------------------------------------------------------
alt = G.A_ORBITA - 6_371_000.0
r["a_orbita"] = es(G.A_ORBITA / 1000, 0) + " km"
r["alt_orbita"] = es(alt / 1000, 0) + " km"
r["v_orbita"] = es(2 * math.pi * G.A_ORBITA / G.T_ORBITA / 1000, 2) \
    + " km/s"
h_, m_ = divmod(G.T_ORBITA / 60, 60)
r["t_orbita"] = f"{int(h_)} h {int(round(m_))} min"
# distancia al satélite en el cénit y a 5° de elevación (Tierra esférica)
Re = 6_371_000.0
d_cenit = G.A_ORBITA - Re
e5 = math.radians(5)
d_5 = -Re * math.sin(e5) + math.sqrt((Re * math.sin(e5)) ** 2
                                     + G.A_ORBITA ** 2 - Re ** 2)
r["d_cenit"] = es(d_cenit / 1000, 0) + " km"
r["d_5"] = es(d_5 / 1000, 0) + " km"
r["t_cenit"] = es(1000 * d_cenit / G.C, 1) + " ms"
r["t_5"] = es(1000 * d_5 / G.C, 1) + " ms"
r["fspl_cenit"] = es(G.perdida_espacio_libre(d_cenit), 1) + " dB"
r["reloj_1ns"] = es(G.C * 1e-9 * 100, 0) + " cm"
r["reloj_1us"] = es(G.C * 1e-6, 0) + " m"

# --- DOP: dos geometrías de cuatro satélites ------------------------------
buena = g_azel([(90, 0), (15, 0), (15, 120), (15, 240)])
mala = g_azel([(60, 0), (70, 30), (65, 60), (75, 90)])
db, dm = G.dop(buena), G.dop(mala)
for k in ("GDOP", "HDOP", "VDOP"):
    r[f"dop_buena_{k}"] = es(db[k], 2)
    r[f"dop_mala_{k}"] = es(dm[k], 1)

# --- interferencia --------------------------------------------------------
# inhibidor hipotético de 10 mW en un coche, receptor que aguanta 40 dB
r["jam_p"] = "10 mW"
r["jam_js_max"] = "40 dB"
r["jam_d"] = es(G.distancia_js(0.01, 40), 0) + " m"
r["jam_d_0db"] = cifras(G.distancia_js(0.01, 0) / 1000, 2) + " km"
# inhibidor hipotético de 10 W en tierra, avión a 10 000 m y 300 km
pj = G.potencia_interferente(10.0, 300e3)
r["jam10_j"] = es(pj, 1) + " dBW"
r["jam10_js"] = es(pj - G.P_MIN_L1_DBW, 1) + " dB"
r["horizonte_10km"] = es(G.horizonte_radio(10_000) / 1000, 0) + " km"
r["horizonte_1km"] = es(G.horizonte_radio(1_000) / 1000, 0) + " km"
r["horizonte_10km_100m"] = es(G.horizonte_radio(10_000, 100) / 1000, 0) \
    + " km"

# --- laboratorio ---------------------------------------------------------
res = lab.ejecutar()
geo = res["geometria"]
r["lab_ref"] = "41,389° N, 2,113° E"
r["lab_sigma"] = es(res["sigma"], 0) + " m"
r["lab_mascara"] = es(res["mascara"], 0) + "°"
r["lab_nmin"] = es(min(f["n"] for f in geo), 0)
r["lab_nmax"] = es(max(f["n"] for f in geo), 0)
r["lab_hdop_min"] = es(min(f["HDOP"] for f in geo), 2)
r["lab_hdop_max"] = es(max(f["HDOP"] for f in geo), 2)
r["lab_vdop_max"] = es(max(f["VDOP"] for f in geo), 2)
p = res["posicion"]
r["lab_a_n"] = es(p["n_sat"], 0)
r["lab_a_hdop"] = es(p["dop"]["HDOP"], 2)
r["lab_a_vdop"] = es(p["dop"]["VDOP"], 2)
r["lab_a_hrms"] = es(p["h_rms"], 1) + " m"
r["lab_a_hrms_t"] = es(p["h_rms_teorico"], 1) + " m"
r["lab_a_h95"] = es(p["h95"], 1) + " m"
r["lab_a_v95"] = es(p["v95"], 1) + " m"
ra = res["raim"]
r["lab_b_pfa"] = pot(ra["pfa"])
r["lab_b_pmd"] = pot(ra["pmd"])
r["lab_b_n"] = es(ra["n_sat"], 0)
r["lab_b_gl"] = es(ra["n_sat"] - 4, 0)
r["lab_b_umbral"] = es(ra["umbral"], 1)
r["lab_b_hpl"] = es(ra["hpl"], 1) + " m"
r["lab_b_inicio"] = es(ra["inicio"], 0) + " s"
r["lab_b_rampa"] = es(ra["rampa"], 1) + " m/s"
r["lab_b_retardo"] = es(ra["deteccion"] - ra["inicio"], 0) + " s"
r["lab_b_sesgo"] = es(ra["sesgo_deteccion"], 1) + " m"
r["lab_b_errh"] = es(ra["error_h_deteccion"], 1) + " m"
r["lab_b_falsas"] = es(ra["falsas_alarmas"], 0)
r["lab_b_pend_max"] = es(ra["pendiente_max"], 2)
r["lab_b_pend_min"] = es(ra["pendiente_min"], 2)
n = res["nmea"]
r["lab_c_lineas"] = es(n["lineas"], 0)
r["lab_c_validas"] = es(n["validas"], 0)
r["lab_c_descartadas"] = es(n["descartadas"], 0)
r["lab_c_hdop"] = es(n["hdop_medio"], 1)
r["lab_c_hrms"] = es(n["h_rms"], 1) + " m"
r["lab_c_h95"] = es(n["h95"], 1) + " m"
r["lab_c_hmax"] = es(n["h_max"], 1) + " m"
r["lab_c_v95"] = es(n["v95"], 1) + " m"
r["lab_c_media_e"] = es(n["media_e"], 2) + " m"
r["lab_c_sigma_e"] = es(n["sigma_e"], 2) + " m"
r["lab_c_ingenua"] = es(n["media_ingenua"], 2) + " m"
r["lab_c_res_min"] = es(1852 * 0.0001, 2) + " m"

# --- niveles de protección SBAS sobre la geometría del laboratorio ------
el = np.array(p["elev"])
az = np.array(p["azim"])
Ge = g_azel(zip(el, az))
sig = G.sigma_elev(el)
pa = G.niveles_sbas(Ge, sig, G.K_H_PA)
npa = G.niveles_sbas(Ge, sig, G.K_H_NPA)
r["sbas_hpl"] = es(pa["HPL"], 1) + " m"
r["sbas_vpl"] = es(pa["VPL"], 1) + " m"
r["sbas_hpl_npa"] = es(npa["HPL"], 1) + " m"
r["sbas_dmayor"] = es(pa["d_mayor"], 2) + " m"
r["sbas_du"] = es(pa["d_U"], 2) + " m"
r["sbas_sig_min"] = es(sig.min(), 1) + " m"
r["sbas_sig_max"] = es(sig.max(), 1) + " m"
r["sbas_lpv200_ok"] = "sí" if pa["VPL"] <= 35 and pa["HPL"] <= 40 else "no"
# el mismo receptor, sin los dos satélites más altos
quita = np.argsort(el)[:-2]
pa2 = G.niveles_sbas(Ge[quita], sig[quita], G.K_H_PA)
r["sbas2_vpl"] = es(pa2["VPL"], 1) + " m"
r["sbas2_hpl"] = es(pa2["HPL"], 1) + " m"
r["sbas2_ok"] = "sí" if pa2["VPL"] <= 35 and pa2["HPL"] <= 40 else "no"

# --- soluciones de los ejercicios -----------------------------------------
# e2: 20 200 km en el cénit (dato del enunciado), reloj de 1 µs
r["e2_t"] = es(1000 * 20_200e3 / G.C, 1) + " ms"
r["e2_us"] = es(G.C * 1e-6, 0) + " m"
r["e2_ms"] = es(G.C * 1e-3 / 1000, 0) + " km"
# e4: σ = 5 m, HDOP 1,4, VDOP 2,2
r["e4_h"] = es(5 * 1.4, 1) + " m"
r["e4_v"] = es(5 * 2.2, 1) + " m"
r["e4_h95"] = es(5 * 1.4 * math.sqrt(-2 * math.log(0.05)) / math.sqrt(2),
                 1) + " m"
r["e4_v95"] = es(5 * 2.2 * 1.96, 1) + " m"
# e5: inhibidor de 1 W en tierra, avión a 3000 m y 50 km
pj5 = G.potencia_interferente(1.0, 50e3)
r["e5_fspl"] = es(G.perdida_espacio_libre(50e3), 1) + " dB"
r["e5_j"] = es(pj5, 1) + " dBW"
r["e5_js"] = es(pj5 - G.P_MIN_L1_DBW, 1) + " dB"
r["e5_horiz"] = es(G.horizonte_radio(3000) / 1000, 0) + " km"
r["e5_d40"] = es(G.distancia_js(1.0, 40) / 1000, 1) + " km"
# e6: d_mayor = 2,5 m y d_U = 4 m; después d_U = 7 m
r["e6_hpl"] = es(G.K_H_PA * 2.5, 1) + " m"
r["e6_vpl"] = es(G.K_V * 4, 1) + " m"
r["e6_vpl7"] = es(G.K_V * 7, 1) + " m"
r["e6_hpl_npa"] = es(G.K_H_NPA * 2.5, 1) + " m"
# e7: umbrales χ² con pfa = 10⁻⁵
for k in (5, 6, 8):
    r[f"e7_umbral{k}"] = es(G.umbral_raim(k, 1e-5), 1)
# e8: modificar el laboratorio
r8 = lab.geometria(mascara=15.0)
r["e8_nmin"] = es(min(f["n"] for f in r8), 0)
r["e8_nmax"] = es(max(f["n"] for f in r8), 0)
r["e8_hdop_max"] = es(max(f["HDOP"] for f in r8), 2)
r["e8_vdop_max"] = es(max(f["VDOP"] for f in r8), 2)
rb = lab.raim(rampa=2.0)
r["e8_retardo"] = es(rb["deteccion"] - rb["inicio"], 0) + " s"
r["e8_sesgo"] = es(rb["sesgo_deteccion"], 1) + " m"
r["e8_errh"] = es(rb["error_h_deteccion"], 1) + " m"
# e9: la primera frase del registro NMEA
lin = lab.NMEA.read_text(encoding="ascii").splitlines()[0]
f9 = G.leer_gga(lin)
r["e9_linea"] = lin
r["e9_cs"] = lin[-2:]
r["e9_lat"] = es(f9["lat"], 5) + "°"
r["e9_lon"] = es(f9["lon"], 5) + "°"
r["e9_h"] = es(f9["h"], 1) + " m"
r["e9_msl"] = lin.split(",")[9].replace(".", ",") + " m"
# e11: presupuesto H95 ≤ 10 m con σ = 3 m
k95 = math.sqrt(-2 * math.log(0.05)) / math.sqrt(2)
r["e11_k"] = es(k95, 2)
hdop_max = 10 / (k95 * 3)
r["e11_hdop"] = es(hdop_max, 2)
for m in (5.0, 15.0):
    g = lab.geometria(mascara=m)
    r[f"e11_frac{int(m)}"] = pc(np.mean([f["HDOP"] <= hdop_max for f in g]),
                                0)

print(json.dumps(r, ensure_ascii=False, indent=1))
