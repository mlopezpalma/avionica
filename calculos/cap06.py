"""Capítulo 6 — cifras de «Sistemas inerciales».

Calcula con avionica/inercial.py y con laboratorios/06_deriva_imu.py.
Imprime un único JSON {clave: texto}. Los grados de sensor (sesgos,
derivas, ruidos) y el anillo láser son ilustrativos; las constantes
de la Tierra son las del WGS 84 y el requisito de 2 NM/h es el del
14 CFR parte 121, apéndice G (fuentes verificadas).
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import inercial as I  # noqa: E402
from avionica.formato import cifras, es, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab06", RAIZ / "laboratorios" / "06_deriva_imu.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
gr = math.degrees

# --- constantes -------------------------------------------------------------
r["omega_t"] = es(I.OMEGA_T * 1e5, 4) + " × 10⁻⁵ rad/s"
r["omega_t_gh"] = es(gr(I.OMEGA_T) * 3600, 2) + " °/h"
r["ts_min"] = es(I.periodo_schuler() / 60, 1) + " min"
r["ws"] = es(I.omega_schuler() * 1e3, 3) + " × 10⁻³ rad/s"

# --- Sagnac: láser en anillo y fibra (dimensiones ilustrativas) -------------
lado, lam = 0.10, 632.8e-9
area, per = I.triangulo(lado)
r["rlg_lado"] = es(lado * 100, 0) + " cm"
r["rlg_area"] = es(area * 1e4, 1) + " cm²"
r["rlg_df_tierra"] = es(I.rlg_frecuencia(area, per, lam, I.OMEGA_T), 1) \
    + " Hz"
w10 = math.radians(10)
r["rlg_df_10"] = es(I.rlg_frecuencia(area, per, lam, w10) / 1000, 1) \
    + " kHz"
ang_pulso = lam * per / (4 * area)            # rad por ciclo de batido
r["rlg_pulso"] = es(gr(ang_pulso) * 3600, 2) + " segundos de arco"
lf, df, lamf = 1000.0, 0.10, 1550e-9
r["fog_fase_tierra"] = es(I.fog_fase(lf, df, lamf, I.OMEGA_T) * 1e6, 1) \
    + " µrad"
r["fog_fase_10"] = es(I.fog_fase(lf, df, lamf, w10), 2) + " rad"

# --- Schuler: errores por sesgo y por deriva ----------------------------------
b_nav = 100e-6 * I.G                          # 100 µg, ilustrativo
r["b_nav"] = "100 µg"
r["b_nav_ms2"] = es(b_nav * 1e3, 2) + " × 10⁻³ m/s²"
r["acel_1h_sin"] = es(float(I.error_acel(b_nav, 3600, False)) / 1000, 1) \
    + " km"
r["acel_max"] = es(2 * b_nav / I.omega_schuler() ** 2, 0) + " m"
r["acel_10min_sin"] = es(float(I.error_acel(b_nav, 600, False)), 0) + " m"
r["acel_10min_con"] = es(float(I.error_acel(b_nav, 600, True)), 0) + " m"
for nombre, eps_gh in (("nav", 0.01), ("tac", 1.0), ("mems", 10.0)):
    eps = eps_gh * I.GRADO_H
    r[f"giro_{nombre}"] = es(eps_gh, 2 if eps_gh < 1 else 0) + " °/h"
    r[f"giro_{nombre}_nmh"] = cifras(I.deriva_nm_h(eps), 2) + " NM/h"
    r[f"giro_{nombre}_kmh"] = cifras(I.deriva_nm_h(eps) * 1.852, 2) \
        + " km/h"
eps_nav = 0.01 * I.GRADO_H
r["giro_nav_1h"] = es(float(I.error_giro(eps_nav, 3600)) / 1000, 2) + " km"
r["giro_nav_10h"] = es(float(I.error_giro(eps_nav, 36000)) / 1852, 1) \
    + " NM"
r["apg_nmh"] = "2 NM/h"
r["apg_eps"] = cifras(2 * 1852 / 3600 / I.R_T / I.GRADO_H, 2) + " °/h"

# --- alineamiento en Barcelona (41,4° N) ----------------------------------
lat = math.radians(41.4)
r["lat"] = "41,4°"
r["omega_h"] = es(gr(I.OMEGA_T * math.cos(lat)) * 3600, 2) + " °/h"
for nombre, eps_gh, b in (("nav", 0.01, 100e-6), ("mems", 10.0, 5e-3)):
    nivel, rumbo = I.errores_alineamiento(b * I.G, eps_gh * I.GRADO_H, lat)
    r[f"al_{nombre}_nivel"] = cifras(gr(nivel), 2) + "°"
    if eps_gh * I.GRADO_H < I.OMEGA_T * math.cos(lat):
        r[f"al_{nombre}_rumbo"] = cifras(gr(rumbo), 2) + "°"
    else:
        r[f"al_{nombre}_rumbo"] = "más que la propia señal"
r["al_mems_b"] = "5 mg"
r["al_mems_cociente"] = es(10.0 / (gr(I.OMEGA_T * math.cos(lat)) * 3600),
                           2)
# comprobación: medida en reposo con rumbo 30°, nivelado
w, f = I.medida_reposo(0, 0, math.radians(30), lat)
r["al_rumbo_check"] = es(gr(I.rumbo_giroscopico(w[0], w[1])), 1) + "°"
r["al_rumbo_wx"] = es(w[0] * 1e6, 2) + " µrad/s"

# --- paseo angular ------------------------------------------------------------
r["arw_nav_1h"] = cifras(float(I.paseo_angular(0.002, 3600)), 1) + "°"
r["arw_mems_1h"] = cifras(float(I.paseo_angular(0.3, 3600)), 1) + "°"
r["arw_mems_10min"] = cifras(float(I.paseo_angular(0.3, 600)), 2) + "°"

# --- incidente de 2005 (orden de magnitud, ilustrativo) -----------------
r["mh_1g_10s"] = es(float(I.error_acel(I.G, 10, False)), 0) + " m"

# --- laboratorio ----------------------------------------------------------------
res = lab.ejecutar()
r["lab_fs"] = es(res["fs_hz"], 0) + " Hz"
r["lab_n"] = es(res["muestras"], 0)
r["lab_tcal"] = es(res["t_cal_s"], 0) + " s"
r["lab_tau"] = es(res["tau_s"], 0) + " s"
g, a = res["sesgo_giro_grados_s"], res["sesgo_acel_m_s2"]
for i, e in enumerate("xyz"):
    r[f"lab_bg{e}"] = es(g[i], 3) + " °/s"
    r[f"lab_ba{e}"] = es(a[i], 3) + " m/s²"
s, c = res["reposo_sin_cal"], res["reposo_con_cal"]
r["lab_pos_sin"] = es(s["pos_final_m"], 0) + " m"
r["lab_pos_con"] = es(c["pos_final_m"], 1) + " m"
r["lab_teoria_sin"] = es(res["teoria_sin_cal_m"], 0) + " m"
r["lab_rumbo_sin"] = es(s["rumbo_final_grados"], 1) + "°"
r["lab_rumbo_con"] = es(c["rumbo_final_grados"], 1) + "°"
r["lab_gz_120"] = es(g[2] * 120, 1) + "°"
for k, v in res["cabeceo_rms_grados"].items():
    r[f"lab_rms_{k}"] = es(v, 2) + "°"
barrido = {}
for tau in (0.2, 0.5, 1.0, 2.0, 5.0, 10.0, 20.0):
    barrido[tau] = lab.ejecutar(tau=tau)["cabeceo_rms_grados"]["comp"]
tau_opt = min(barrido, key=barrido.get)
r["lab_tau_opt"] = es(tau_opt, 0 if tau_opt >= 1 else 1) + " s"
r["lab_rms_opt"] = es(barrido[tau_opt], 2) + "°"
r["lab_rms_02"] = es(barrido[0.2], 2) + "°"
r["lab_rms_20"] = es(barrido[20.0], 2) + "°"
rc = lab.ejecutar(t_cal=5.0)
r["lab_pos_con_5"] = es(rc["reposo_con_cal"]["pos_final_m"], 1) + " m"

# --- ejercicios -------------------------------------------------------------------
# e3: sesgo de 0,5 mg durante 5, 20 y 60 min, con y sin Schuler
b3 = 0.5e-3 * I.G
for m in (5, 20, 60):
    r[f"e3_sin_{m}"] = cifras(float(I.error_acel(b3, 60 * m, False)), 2) \
        + " m"
    r[f"e3_con_{m}"] = cifras(float(I.error_acel(b3, 60 * m, True)), 2) \
        + " m"
r["e3_max"] = cifras(2 * b3 / I.omega_schuler() ** 2, 2) + " m"
# e4: anillo de 32 cm de perímetro (triángulo), λ 632,8 nm, giro de 3 °/s
a4, p4 = I.triangulo(0.32 / 3)
r["e4_df"] = es(I.rlg_frecuencia(a4, p4, lam, math.radians(3)), 0) + " Hz"
r["e4_df_t"] = es(I.rlg_frecuencia(a4, p4, lam, I.OMEGA_T), 2) + " Hz"
r["e4_pulso"] = es(gr(lam * p4 / (4 * a4)) * 3600, 2) \
    + " segundos de arco"
# e5: deriva 0,05 °/h, vuelo de 8 h
eps5 = 0.05 * I.GRADO_H
r["e5_nmh"] = cifras(I.deriva_nm_h(eps5), 2) + " NM/h"
r["e5_8h"] = cifras(float(I.error_giro(eps5, 8 * 3600)) / 1852, 2) + " NM"
r["e5_cumple"] = "sí" if I.deriva_nm_h(eps5) <= 2 else "no"
# e6: alineamiento a 60° N con 0,02 °/h; en el ecuador
for nombre, latg in (("60", 60.0), ("0", 0.0)):
    _, ru = I.errores_alineamiento(0, 0.02 * I.GRADO_H, math.radians(latg))
    r[f"e6_rumbo_{nombre}"] = cifras(gr(ru), 2) + "°"
r["e6_omega_60"] = es(gr(I.OMEGA_T * 0.5) * 3600, 2) + " °/h"
# e9: AHRS con ARW 0,5 °/√h y sesgo residual 0,02 °/s
r["e9_arw_60"] = cifras(float(I.paseo_angular(0.5, 60)), 2) + "°"
r["e9_sesgo_60"] = es(0.02 * 60, 1) + "°"

# e6 c: a 89° N
_, ru89 = I.errores_alineamiento(0, 0.02 * I.GRADO_H, math.radians(89))
r["e6_rumbo_89"] = cifras(gr(ru89), 2) + "°"
# e7: calibración con 5 y 60 s; inclinación de 1° durante la calibración
r["e7_cal5"] = r["lab_pos_con_5"]
r["e7_cal60"] = es(lab.ejecutar(t_cal=60.0)["reposo_con_cal"]
                   ["pos_final_m"], 1) + " m"
b7 = I.G * math.sin(math.radians(1))
r["e7_b"] = es(b7, 3) + " m/s²"
r["e7_pos"] = es(float(I.error_acel(b7, 90, False)), 0) + " m"
# e9 c: error del sesgo con el complementario, b·τ
r["e9_comp"] = es(0.02 * 5, 1) + "°"
# e10: dron 40 s sin GNSS, 20 mg y 50 °/h
b10, eps10 = 20e-3 * I.G, 50 * I.GRADO_H
r["e10_acel"] = cifras(float(I.error_acel(b10, 40, False)), 2) + " m"
r["e10_giro"] = cifras(float(I.error_giro(eps10, 40, False)), 2) + " m"
r["e10_t2m"] = cifras(math.sqrt(2 * 2 / b10), 2) + " s"

print(json.dumps(r, ensure_ascii=False, indent=1))
