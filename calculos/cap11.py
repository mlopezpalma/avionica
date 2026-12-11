"""Capítulo 11 — cifras de «Vigilancia».

Calcula con avionica/vigilancia.py, avionica/modos.py y con el
laboratorio laboratorios/11_adsb.py. Imprime un único JSON.
Los mensajes de prueba públicos (KLM1023 y los pares de posición y de
velocidad) son los ejemplos de J. Sun, «The 1090 Megahertz Riddle»
(mode-s.org); los aviones del laboratorio, las estaciones de
multilateración y los ruidos son inventados.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import modos as M  # noqa: E402
from avionica import vigilancia as V  # noqa: E402
from avionica.formato import es, pc, pot, prob  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab11", RAIZ / "laboratorios" / "11_adsb.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
ID = "8D4840D6202CC371C32CE0576098"
PAR = "8D40621D58C382D690C8AC2863A7"
IMPAR = "8D40621D58C386435CC412692AD6"
VEL = "8D485020994409940838175B284F"

# --- radar ----------------------------------------------------------------
r["codigos_a"] = es(V.codigos_modo_a(), 0)
r["dir_oaci"] = es(2 ** 24, 0)
r["p16_prim"] = es(V.ganancia_alcance(16, True), 0)
r["p16_sec"] = es(V.ganancia_alcance(16, False), 0)
r["p2_prim"] = pc(V.ganancia_alcance(2, True) - 1, 0)
r["p2_sec"] = pc(V.ganancia_alcance(2, False) - 1, 0)
r["eco_1ms"] = es(V.distancia_eco_km(1000), 0) + " km"
r["res_1us"] = es(V.distancia_eco_km(1) * 1000, 0) + " m"
r["dur_largo"] = es(8 + 112, 0) + " µs"
r["dur_corto"] = es(8 + 56, 0) + " µs"

# --- mensajes de prueba públicos -----------------------------------------
r["v_crc"] = ", ".join(es(M.crc(h), 0) for h in (ID, PAR, IMPAR, VEL))
r["v_ind"] = M.indicativo(ID)
r["v_icao"] = M.icao(ID)
r["v_tc_id"] = es(M.tc(ID), 0)
r["v_tc_pos"] = es(M.tc(PAR), 0)
r["v_alt"] = es(M.altitud_ft(PAR), 0) + " ft"
lat, lon = M.cpr_global(M.cpr_campos(PAR)[1:], M.cpr_campos(IMPAR)[1:],
                        ultimo_impar=False)
r["v_lat"] = es(lat, 5) + "°"
r["v_lon"] = es(lon, 5) + "°"
r["v_nl"] = es(M.nl(lat), 0)
gs, trk, vs = M.velocidad(VEL)
r["v_gs"] = es(gs, 1) + " kt"
r["v_trk"] = es(trk, 1) + "°"
r["v_vs"] = es(vs, 0) + " ft/min"
roto = f"{int(ID, 16) ^ (1 << 60):028X}"
r["v_roto"] = f"{M.crc(roto):06X}"

# --- resolución de CPR ---------------------------------------------------
m_grado = 2 * math.pi * 6_371_000 / 360
r["cpr_res_lat"] = es(6 / 2 ** 17 * m_grado, 1) + " m"
nl41 = M.nl(41.4)
r["cpr_nl41"] = es(nl41, 0)
r["cpr_res_lon41"] = es(360 / nl41 / 2 ** 17 * m_grado
                        * math.cos(math.radians(41.4)), 1) + " m"

# --- ocupación de 1090 MHz ------------------------------------------------
tasa = 0.2 + 2 + 2 + 0.2 + 0.8 + 0.4      # mensajes/s en vuelo (ADS-B v2)
tau = 120e-6
r["es_tasa"] = es(tasa, 1) + " mensajes/s"
r["es_ocup"] = pc(tasa * tau, 3)
for n in (100, 300, 1000):
    r[f"solape_{n}"] = prob(V.p_sin_solape(n, tasa, tau))
    r[f"perd_{n}"] = pc(1 - V.p_sin_solape(n, tasa, tau), 1)

# --- multilateración (estaciones y ruido INVENTADOS) ---------------------
rng = np.random.default_rng(11)
cuadrado = [(0, 0, 0), (30e3, 0, 0), (30e3, 30e3, 0), (0, 30e3, 0),
            (15e3, 15e3, 0)]
juntas = [(0, 0, 0), (4e3, 0, 0), (4e3, 4e3, 0), (0, 4e3, 0),
          (2e3, 2e3, 0)]
blanco = np.array([12e3, 18e3, 3000.0])
sig = 10e-9
for nombre, est in (("cuad", cuadrado), ("junt", juntas)):
    err = []
    for _ in range(200):
        t = V.toa(est, blanco, sig, rng)
        x = V.multilateracion(est, t, blanco + [500, -500, 300])
        err.append(np.linalg.norm(x[:2] - blanco[:2]))
    r[f"mlat_{nombre}"] = es(float(np.sqrt(np.mean(np.square(err)))), 0) \
        + " m"
    r[f"gdop_{nombre}"] = es(V.gdop(est, blanco), 1)
r["mlat_sigma"] = es(sig * 1e9, 0) + " ns"
r["mlat_dist"] = es(sig * V.C, 0) + " m"

# --- laboratorio -----------------------------------------------------------
res = lab.ejecutar()
r["lab_msg"] = es(res["mensajes"], 0)
r["lab_malos"] = es(res["paridad_mala"], 0)
r["lab_av"] = es(len(res["aviones"]), 0)
r["lab_err"] = es(max(a["err_max_m"] for a in res["aviones"]), 1) + " m"
r["lab_alt_err"] = es(max(a["err_alt_max_ft"] for a in res["aviones"]),
                      0) + " ft"
r["lab_npos"] = es(sum(a["posiciones"] for a in res["aviones"]), 0)
for a in res["aviones"]:
    k = a["indicativo"].lower()
    r[f"lab_{k}_gs"] = es(a["gs_kt"], 1) + " kt"
    r[f"lab_{k}_gsv"] = es(a["gs_verdad_kt"], 1) + " kt"
    r[f"lab_{k}_alt"] = (es(a["alt_ini_ft"], 0) + " → "
                         + es(a["alt_fin_ft"], 0) + " ft")
fis = {int(x["snr_db"]): x for x in res["fisica"]}
for s, x in fis.items():
    r[f"lab_snr{s}"] = pc(x["fraccion"], 1)
r["lab_nfis"] = es(fis[10]["enviados"], 0)

# --- ejercicios ------------------------------------------------------------
r["e2_km"] = es(V.distancia_eco_km(600), 0) + " km"
r["e2_nm"] = es(V.distancia_eco_km(600) / 1.852, 0) + " NM"
r["e5_prim"] = es(V.ganancia_alcance(10, True), 2)
r["e5_sec"] = es(V.ganancia_alcance(10, False), 2)
r["e5_pot_prim"] = es(2 ** 4, 0)
r["e5_pot_sec"] = es(2 ** 2, 0)
r["e8_p"] = prob(V.p_sin_solape(400, tasa, tau))
r["e8_perd"] = pc(1 - V.p_sin_solape(400, tasa, tau), 1)
r["e8_dos"] = prob(1 - (1 - V.p_sin_solape(400, tasa, tau)) ** 2)
# e9: precisión de reloj para 10 m con GDOP 3
r["e9_ns"] = es(10 / 3 / V.C * 1e9, 0) + " ns"
r["e9_m"] = es(10 / 3, 1) + " m"
# e7: modificar el laboratorio: SNR de 9, 10 y 11 dB
msgs = M.leer_mensajes(lab.DATOS.read_text().splitlines())
largos = [m for m in msgs if len(m[1]) == 28 and M.crc(m[1]) == 0]
for s in (9, 11):
    r[f"e7_snr{s}"] = pc(lab.capa_fisica(largos[:400], s)["fraccion"], 1)

print(json.dumps(r, ensure_ascii=False, indent=1))
