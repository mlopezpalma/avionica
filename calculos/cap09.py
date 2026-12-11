"""Capítulo 9 — cifras de «Navegación integrada y FMS».

Calcula con avionica/kalman.py, avionica/fms.py y el laboratorio
laboratorios/09_ins_gnss.py. Imprime un único JSON {clave: texto}.
Los sensores, las trayectorias y los puntos de recorrido son
hipotéticos; la definición de RNP (TSE al 95 % y FTE de RNP 1) está en
investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import stats

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import fms as M  # noqa: E402
from avionica import kalman as K  # noqa: E402
from avionica.formato import cifras, es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab09", RAIZ / "laboratorios" / "09_ins_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}

# --- deriva de la inercial sin ayudas -----------------------------------
for b, nombre in ((0.02, "2mg"), (0.0005, "50ug")):
    for t in (60, 600, 3600):
        r[f"deriva_{nombre}_{t}"] = cifras(K.deriva_sesgo(b, t), 2) + " m"
r["schuler"] = es(K.periodo_schuler() / 60, 1) + " min"
r["g0"] = es(K.G0, 2) + " m/s²"
r["mg_2"] = es(0.02 / K.G0 * 1000, 1) + " mg"
r["ug_50"] = es(0.0005 / K.G0 * 1e6, 0) + " µg"

# --- ejemplo 1: Kalman escalar -------------------------------------------
sp, sm = 4.0, 3.0
k1 = sp ** 2 / (sp ** 2 + sm ** 2)
r["ej1_k"] = es(k1, 2)
r["ej1_sigma"] = es(math.sqrt((1 - k1) * sp ** 2), 1) + " m"
r["ej1_x"] = es(100 + k1 * (106 - 100), 1) + " m"

# --- ejemplo 3: giro «fly-by» ---------------------------------------------
v3 = 250 * M.KT
R3 = M.radio_giro(v3, 25)
r["ej3_v"] = es(v3, 1) + " m/s"
r["ej3_r"] = es(R3, 0) + " m"
r["ej3_r_nm"] = es(R3 / M.NM, 2) + " NM"
r["ej3_ant"] = es(M.anticipacion(R3, 60), 0) + " m"
r["ej3_ant_nm"] = es(M.anticipacion(R3, 60) / M.NM, 2) + " NM"
r["ej3_rec"] = es(M.recorte_giro(R3, 60), 0) + " m"
r["ej3_reg"] = es(M.alabeo_regimen(v3), 1) + "°"
r["ej3_reg450"] = es(M.alabeo_regimen(450 * M.KT), 1) + "°"

# --- ejemplo 4: presupuesto RNP 1 ----------------------------------------
fte = 0.5
r["rnp1_nse"] = es(M.nse_admisible(1.0, fte), 2) + " NM"
r["rnp1_nse_m"] = es(M.nse_admisible(1.0, fte) * M.NM, 0) + " m"
sig_nse = M.nse_admisible(1.0, fte) * M.NM / math.sqrt(-2 * math.log(0.05))
r["rnp1_sigma"] = es(sig_nse, 0) + " m"
# cuánto aguanta sin GNSS una inercial con sesgo b (deriva determinista)
for b, nombre in ((0.02, "2mg"), (0.0005, "50ug")):
    t = math.sqrt(2 * M.nse_admisible(1.0, fte) * M.NM / b)
    r[f"rnp1_t_{nombre}"] = es(t, 0) + " s"
    r[f"rnp1_tmin_{nombre}"] = es(t / 60, 0) + " min"
r["tse_ej"] = es(M.tse(0.1, 0.5), 2) + " NM"

# --- laboratorio ---------------------------------------------------------
res = lab.ejecutar()
res["barrido"] = lab.barrido_huecos()
r["lab_v"] = "120 m/s"
r["lab_sesgo_n"] = es(res["sesgo"][0], 3) + " m/s²"
r["lab_sesgo_e"] = es(res["sesgo"][1], 3) + " m/s²"
r["lab_ruido"] = es(res["ruido_acc"], 2) + " m/s²"
r["lab_sigma_gnss"] = es(res["sigma_gnss"], 0) + " m"
r["lab_f_imu"] = es(res["f_imu"], 0) + " Hz"
r["lab_hueco"] = (es(res["hueco"][0], 0) + " a " + es(res["hueco"][1], 0)
                  + " s")
r["lab_hueco_d"] = es(res["hueco"][1] - res["hueco"][0], 0) + " s"
r["lab_gnss_rms"] = es(res["gnss_rms"], 1) + " m"
r["lab_kf_rms"] = es(res["kf_rms_con_gnss"], 1) + " m"
r["lab_mejora"] = es(res["gnss_rms"] / res["kf_rms_con_gnss"], 1)
r["lab_ins_final"] = es(res["ins_final"], 0) + " m"
r["lab_ins_teorica"] = es(K.deriva_sesgo(math.hypot(*res["sesgo"]), 400),
                          0) + " m"
r["lab_ins_hueco"] = es(res["ins_en_hueco_fin"], 0) + " m"
r["lab_kf_antes"] = es(res["kf_antes_hueco"], 1) + " m"
r["lab_kf_fin"] = es(res["kf_fin_hueco"], 1) + " m"
r["lab_kf_r95"] = es(res["kf_r95_fin_hueco"], 1) + " m"
r["lab_kf_sigma"] = es(res["kf_sigma_fin_hueco"], 1) + " m"
r["lab_b_est_n"] = es(res["sesgo_estimado"][0], 4) + " m/s²"
r["lab_b_est_e"] = es(res["sesgo_estimado"][1], 4) + " m/s²"
r["lab_b_res"] = es(res["sesgo_residual"] * 1000, 2) + " mm/s²"
r["lab_deriva_res"] = es(K.deriva_sesgo(res["sesgo_residual"], 60), 2) \
    + " m"
r["lab_dentro"] = pc(res["dentro_r95"], 0)
r["lab_nis"] = es(res["nis_medio"], 2)
r["lab_reenganche"] = es(res["kf_max_tras_hueco"], 1) + " m"
for d, v in res["barrido"].items():
    r[f"lab_hueco{d}_err"] = es(v["error"], 1) + " m"
    r[f"lab_hueco{d}_r95"] = es(v["r95"], 1) + " m"
r["chi2_2_95"] = es(stats.chi2.ppf(0.95, 2), 2)

# --- soluciones de los ejercicios -----------------------------------------
# e2: sesgo 0,01 m/s², error de velocidad 0,5 m/s
for t in (60, 300):
    r[f"e2_b_{t}"] = cifras(K.deriva_sesgo(0.01, t), 2) + " m"
r["e2_v_60"] = es(K.deriva_velocidad(0.5, 60), 0) + " m"
r["e2_tc"] = es(2 * 0.5 / 0.01, 0) + " s"
r["e2_mg"] = es(0.01 / K.G0 * 1000, 2) + " mg"
# e3: predicción σ = 5 m, medida σ = 5 m; luego medida σ = 15 m
for sm3, nom in ((5.0, "a"), (15.0, "b")):
    k = 25 / (25 + sm3 ** 2)
    r[f"e3_k{nom}"] = es(k, 2)
    r[f"e3_s{nom}"] = es(math.sqrt((1 - k) * 25), 2) + " m"
# e4: RNP 1 con FTE 0,5 NM; RNP 2 con FTE 1 NM
r["e4_nse1"] = es(M.nse_admisible(1.0, 0.5), 2) + " NM"
r["e4_nse2"] = es(M.nse_admisible(2.0, 1.0), 2) + " NM"
# e5: 180 kt, alabeo 20°, cambio de rumbo 90°
v5 = 180 * M.KT
R5 = M.radio_giro(v5, 20)
r["e5_r"] = es(R5, 0) + " m"
r["e5_ant"] = es(M.anticipacion(R5, 90), 0) + " m"
r["e5_rec"] = es(M.recorte_giro(R5, 90), 0) + " m"
r["e5_reg"] = es(M.alabeo_regimen(v5), 1) + "°"
# e6: de 35 000 ft a 3000 ft con 3°, 280 kt de velocidad respecto al suelo
dh = (35_000 - 3000) * M.FT
r["e6_dh"] = es(dh, 0) + " m"
r["e6_d"] = es(M.distancia_descenso(dh) / M.NM, 0) + " NM"
vz = M.velocidad_vertical(280 * M.KT)
r["e6_vz"] = es(vz, 1) + " m/s"
r["e6_vz_ftmin"] = es(vz / M.FT * 60, 0) + " ft/min"
r["e6_regla"] = es((35_000 - 3000) / 1000 * 3, 0) + " NM"
# e7: modificar el laboratorio
r7 = lab.ejecutar(hueco_fin=320.0, guardar_serie=False)
r["e7_fin"] = es(r7["kf_fin_hueco"], 1) + " m"
r["e7_r95"] = es(r7["kf_r95_fin_hueco"], 1) + " m"
r["e7_ins"] = es(r7["ins_en_hueco_fin"], 0) + " m"
r7b = lab.ejecutar(sigma_gnss=10.0, guardar_serie=False)
r["e7_rms10"] = es(r7b["kf_rms_con_gnss"], 1) + " m"
r["e7_gnss10"] = es(r7b["gnss_rms"], 1) + " m"
r["e7_fin10"] = es(r7b["kf_fin_hueco"], 1) + " m"
r["e7_bres10"] = es(r7b["sesgo_residual"] * 1000, 2) + " mm/s²"
# e8: dos puntos de recorrido inventados y una posición
A8, B8, P8 = (41.30, 2.08), (40.40, -3.60), (41.00, -0.60)
r["e8_d"] = es(M.distancia(*A8, *B8) / M.NM, 1) + " NM"
r["e8_d_km"] = es(M.distancia(*A8, *B8) / 1000, 1) + " km"
r["e8_rumbo"] = es(M.rumbo_inicial(*A8, *B8), 1) + "°"
r["e8_xtk"] = es(M.error_lateral(*A8, *B8, *P8) / M.NM, 2) + " NM"
r["e8_lado"] = "derecha" if M.error_lateral(*A8, *B8, *P8) > 0 \
    else "izquierda"
# e10: inercial de 0,005 m/s², RNP 1 (FTE 0,5 NM) y RNP 0,3 (FTE 0,15 NM)
for rnp, f, nom in ((1.0, 0.5, "1"), (0.3, 0.15, "03")):
    nse = M.nse_admisible(rnp, f) * M.NM
    r[f"e10_nse{nom}"] = es(nse, 0) + " m"
    r[f"e10_t{nom}"] = es(math.sqrt(2 * nse / 0.005), 0) + " s"

print(json.dumps(r, ensure_ascii=False, indent=1))
