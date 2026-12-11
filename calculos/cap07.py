"""Capítulo 7 — cifras de «Radionavegación».

Calcula con avionica/radionav.py y con laboratorios/07_vor_ils.py.
Imprime un único JSON {clave: texto}. Las bandas, la modulación del
VOR, el retardo del DME y las DDM del ILS están en las fuentes
verificadas; las pistas, alturas, errores y reflejos de los ejemplos
son inventados.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import radionav as R  # noqa: E402
from avionica.formato import cifras, es  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab07", RAIZ / "laboratorios" / "07_vor_ils.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
NM = R.MILLA

# --- alcance de visión directa ---------------------------------------------
for nombre, ft in (("fl350", 35000), ("ft10000", 10000), ("ft1000", 1000)):
    r[f"hor_{nombre}"] = es(R.horizonte(ft * R.PIE) / NM, 0) + " NM"
r["hor_fl350_km"] = es(R.horizonte(35000 * R.PIE) / 1000, 0) + " km"
r["hor_coef"] = es(math.sqrt(2 * R.K_REFR * R.R_T * R.PIE) / NM, 2)
r["hor_suelo_30m"] = es(R.horizonte(1000 * R.PIE, 30) / NM, 0) + " NM"

# --- VOR -------------------------------------------------------------------
r["vor_indice"] = es(R.DESV / R.F_VOR, 0)
r["vor_lambda"] = es(R.C / 113e6, 2) + " m"
for dnm in (10, 50, 100):
    r[f"vor_1g_{dnm}"] = es(R.desvio_lateral(dnm * NM, 1.0) / NM, 2) \
        + " NM"
    r[f"vor_1g_{dnm}_m"] = es(R.desvio_lateral(dnm * NM, 1.0), 0) + " m"

# --- DME -------------------------------------------------------------------
r["dme_us_nm"] = es(2 * NM / R.C * 1e6, 2) + " µs"
r["dme_t_100"] = es(R.dme_tiempo(100 * NM) * 1e6, 0) + " µs"
r["dme_retardo_nm"] = es(R.C * R.RETARDO_DME / 2 / NM, 1) + " NM"
r["dme_ns_m"] = es(2 / R.C * 1e9, 2) + " ns"
h = 30000 * R.PIE
r["dme_sobre_oblicua"] = es(h / NM, 2) + " NM"
r["dme_10_oblicua"] = es(math.hypot(10 * NM, h) / NM, 2) + " NM"
r["dme_10_error_pc"] = es(100 * (math.hypot(10 * NM, h) / (10 * NM)
                                 - 1), 1) + " %"

# --- ILS -------------------------------------------------------------------
lp, da = 3000.0, 300.0
th_semi = math.degrees(math.atan2(R.SEMI_LOC, lp + da))
r["loc_semi_grados"] = es(th_semi, 2) + "°"
r["loc_sector_grados"] = es(2 * th_semi, 1) + "°"
r["loc_semi_10nm"] = es(R.anchura_loc(10 * NM + lp + da, lp + da), 0) \
    + " m"
r["loc_ddm_m"] = es(R.DDM_LOC / R.SEMI_LOC * 1000, 2) + " × 10⁻³"
r["gp_012"] = es(0.12 * 3, 2) + "°"
r["gp_h_10nm"] = es(R.gp_altura(10 * NM) / R.PIE, 0) + " ft"
r["gp_h_10nm_m"] = es(R.gp_altura(10 * NM), 0) + " m"
r["gp_h_1nm"] = es(R.gp_altura(1 * NM) / R.PIE, 0) + " ft"
r["gp_punto_10nm"] = es(R.gp_altura(10 * NM, 3.0)
                        - R.gp_altura(10 * NM, 3.0 - 0.36), 0) + " m"
r["gp_punto_1nm"] = es(R.gp_altura(1 * NM, 3.0)
                       - R.gp_altura(1 * NM, 3.0 - 0.36), 0) + " m"
r["gp_vs_140"] = es(140 * R.MILLA / 60 * math.tan(math.radians(3))
                    / R.PIE, 0) + " ft/min"

# --- laboratorio --------------------------------------------------------------
res = lab.ejecutar()
r["lab_snr"] = es(res["snr_db"], 0) + " dB"
r["lab_dur"] = es(res["dur_s"], 1) + " s"
r["lab_n_az"] = es(len(lab.AZIMUTS), 0)
r["lab_rms"] = es(res["vor"]["rms"], 2) + "°"
r["lab_max"] = es(res["vor"]["max"], 2) + "°"
for s, v in res["vor_snr"].items():
    k = f"m{-s}" if s < 0 else str(s)
    r[f"lab_rms_snr{k}"] = es(v["rms"], 2) + "°"
er = res["reflejo"]["error"]
imax = max(range(len(er)), key=lambda i: abs(er[i]))
r["lab_ref_amp"] = es(res["reflejo"]["amp"], 2)
r["lab_ref_az"] = es(res["reflejo"]["az_obst"], 0) + "°"
r["lab_ref_max"] = es(abs(er[imax]), 1) + "°"
r["lab_ref_radial"] = es(lab.AZIMUTS[imax], 0) + "°"
r["lab_ref_teoria"] = es(math.degrees(math.asin(res["reflejo"]["amp"])),
                         1) + "°"
for f in res["ils"]["filas"]:
    n = f["nm"]
    r[f"lab_ils_{n}_loc"] = es(f["loc_puntos"], 2)
    r[f"lab_ils_{n}_gp"] = es(f["gp_puntos"], 2)
    r[f"lab_ils_{n}_semi"] = es(f["loc_semi_m"], 0) + " m"
for f in res["dme"]:
    n = str(f["nm"]).replace(".", "_")
    r[f"lab_dme_{n}_obl"] = es(f["oblicua_nm"], 3) + " NM"
    r[f"lab_dme_{n}_us"] = es(f["tiempo_us"], 1) + " µs"
r10 = lab.ejecutar(dur=0.1)
r["lab_rms_dur01"] = es(r10["vor"]["rms"], 2) + "°"

# --- ejercicios -------------------------------------------------------------------
# e3: DME con 412,6 µs medidos; avión a 25 000 ft
t3 = 412.6e-6
o3 = R.dme_distancia(t3)
r["e3_obl"] = es(o3 / NM, 2) + " NM"
r["e3_hor"] = es(R.horizontal(o3, 25000 * R.PIE) / NM, 2) + " NM"
# e4: alcance entre un avión a 5000 ft y un VOR en una colina de 300 m
r["e4_alc"] = es(R.horizonte(5000 * R.PIE, 300) / NM, 0) + " NM"
r["e4_alc_llano"] = es(R.horizonte(5000 * R.PIE, 5) / NM, 0) + " NM"
# e5: VOR con 2° de error a 40 NM; pasillo de 4 NM a cada lado
r["e5_desvio"] = es(R.desvio_lateral(40 * NM, 2) / NM, 2) + " NM"
r["e5_dist_max"] = es(4 / math.sin(math.radians(2)), 0) + " NM"
# e6: pista de 2500 m, antena a 250 m; avión a 4 NM, 80 m a la derecha
x6 = 4 * NM + 2500 + 250
d6 = R.loc_ddm(80, x6, 2750)
r["e6_ddm"] = es(d6, 4)
r["e6_puntos"] = es(R.puntos(d6, 0.155 / 2), 2)
r["e6_semi"] = es(R.anchura_loc(x6, 2750), 0) + " m"
r["e6_sector"] = es(2 * math.degrees(math.atan2(R.SEMI_LOC, 2750)), 2) \
    + "°"
# e7: senda de 3,5° a 3 NM y 50 ft por debajo
d7 = 3 * NM
g7 = R.gp_ddm(R.gp_altura(d7, 3.5) - 50 * R.PIE, d7, 3.5)
r["e7_h"] = es(R.gp_altura(d7, 3.5) / R.PIE, 0) + " ft"
r["e7_ddm"] = es(g7, 4)
r["e7_puntos"] = es(R.puntos(g7, R.DDM_GP), 2)
r["e7_vs"] = es(140 * NM / 60 * math.tan(math.radians(3.5)) / R.PIE, 0) \
    + " ft/min"
# e8: reflejo de 0,2 a 200°
r8 = lab.ejecutar(reflejo=0.2)
e8 = r8["reflejo"]["error"]
r["e8_max"] = es(max(abs(x) for x in e8), 1) + "°"
r["e8_teoria"] = es(math.degrees(math.asin(0.2)), 1) + "°"

print(json.dumps(r, ensure_ascii=False, indent=1))
