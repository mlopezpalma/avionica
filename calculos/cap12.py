"""Capítulo 12 — cifras de «Anticolisión y alertas».

Calcula con avionica/anticolision.py y con el laboratorio
laboratorios/12_tcas.py. Imprime un único JSON {clave: texto}.
Los umbrales de TCAS II y la respuesta supuesta del piloto están en
investigacion/fuentes-verificadas.md (FAA AC 90-120 y folleto de la
versión 7.1). Encuentros, microrráfaga, radar y terreno son
hipotéticos o didácticos.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import anticolision as K  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab12", RAIZ / "laboratorios" / "12_tcas.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
s = lambda x, d=0: es(x, d) + " s"        # noqa: E731
ft = lambda x: es(x, 0) + " ft"           # noqa: E731


def subida_ft(t_s, retardo=K.RESPUESTA_S, g=K.RESPUESTA_G,
              vz=K.RESPUESTA_FPM):
    """Altura ganada t_s después del RA con la respuesta supuesta."""
    a = g * K.G / K.FPM / 60                  # ft/s²
    v = vz / 60                                # ft/s
    t = max(0.0, t_s - retardo)
    t_acel = v / a
    if t <= t_acel:
        return 0.5 * a * t ** 2
    return 0.5 * a * t_acel ** 2 + v * (t - t_acel)


# --- respuesta al RA --------------------------------------------------------
a_fpm_s = K.RESPUESTA_G * K.G / K.FPM
r["acel_fpm_s"] = es(a_fpm_s, 0) + " ft/min por segundo"
r["t_1500"] = s(K.RESPUESTA_FPM / a_fpm_s, 1)
for t in (10, 15, 25, 35):
    r[f"sube_{t}"] = ft(subida_ft(t))
r["sube_25_r10"] = ft(subida_ft(25, retardo=10))
r["sube_15_r10"] = ft(subida_ft(15, retardo=10))

# --- tau ----------------------------------------------------------------------
r["tau_ej"] = s(K.tau_s(6, -600 / 3600))
r["taum_ej"] = s(K.tau_modificada_s(6, -600 / 3600, 1.10), 1)
r["dist_ra7"] = es(35 * 960 / 3600, 1) + " NM"
r["dist_ta7"] = es(48 * 960 / 3600, 1) + " NM"
r["lento_tau"] = s(K.tau_s(1.0, -30 / 3600))
r["lento_taum"] = s(K.tau_modificada_s(1.0, -30 / 3600, 1.10), 1)
r["lento_taum2"] = s(K.tau_modificada_s(1.0, -30 / 3600, 0.55), 1)

# --- laboratorio -------------------------------------------------------------
res = lab.ejecutar()
for sl, x in res["niveles"].items():
    r[f"lab_sl{sl}_ta"] = s(x["ta_s"], 1)
    r[f"lab_sl{sl}_ra"] = s(x["ra_s"], 1)
    r[f"lab_sl{sl}_alt"] = ft(x["alt_ft"])
a = res["aleatorios"]
r["lab_n"] = es(a["n"], 0)
r["lab_ra"] = es(a["con_ra"], 0)
r["lab_ra_pc"] = pc(a["con_ra"] / a["n"], 0)
for k in ("cumplen", "ninguno", "uno_desciende"):
    r[f"lab_{k}_med"] = ft(a[k]["dz_mediana_ft"])
    r[f"lab_{k}_p5"] = ft(a[k]["dz_p5_ft"])
    r[f"lab_{k}_nmac"] = es(a[k]["nmac"], 0)
u = res["uberlingen"]
for k in ("cumplen", "conflicto", "nadie"):
    r[f"ub_{k}"] = ft(u[k]["dz_cpa_ft"])
r["ub_ra"] = s(u["cumplen"]["aviso_ra_s"], 1)
r["ub_ta"] = s(u["cumplen"]["aviso_ta_s"], 1)
m = res["microrrafaga"]
r["mr_v"] = es(m["v"], 0) + " m/s"
r["mr_v_kt"] = es(m["v"] / K.KT, 0) + " kt"
r["mr_wx"] = es(m["wx_max"], 0) + " m/s"
r["mr_dwx"] = es(2 * m["wx_max"], 0) + " m/s"
r["mr_wd"] = es(m["wd_max"], 0) + " m/s"
r["mr_wd_fpm"] = es(m["wd_max"] / K.FPM, 0) + " ft/min"
r["mr_radio"] = es(m["radio_m"], 0) + " m"
r["mr_fmax"] = es(m["f_max"], 2)
r["mr_fmed"] = es(m["f_media_max"], 2)
r["mr_tramo"] = es(m["tramo_m"], 0) + " m"
r["mr_tramo_s"] = s(m["tramo_m"] / m["v"])
r["mr_perdida"] = es(m["perdida_fpm"], 0) + " ft/min"
r["mr_ancho"] = es(m["ancho_m"], 0) + " m"

# --- factor F: ejemplo resuelto ------------------------------------------
v = 140 * K.KT
# el viento pasa de 15 kt de cara a 0 en 5 s: el viento de cola sube
# 15 kt en 5 s → dWx/dt = +3 kt/s
f_ej = K.factor_f(15 * K.KT / 5, -500 * K.FPM, v)
r["fej_h"] = es(15 * K.KT / 5 / K.G, 3)
r["fej_v"] = es(500 * K.FPM / v, 3)
r["fej"] = es(f_ej, 3)
r["fej_fpm"] = es(K.perdida_ascenso_fpm(f_ej, v), 0) + " ft/min"
r["fej_v_ms"] = es(v, 1) + " m/s"

# --- radar meteorológico -------------------------------------------------
for rr in (1, 4, 12, 50):
    r[f"dbz_{rr}"] = es(K.reflectividad_dbz(rr), 0) + " dBZ"
r["lluvia_40"] = es(K.lluvia_mm_h(40), 0) + " mm/h"
r["lluvia_50"] = es(K.lluvia_mm_h(50), 0) + " mm/h"
r["f10dbz"] = es(K.lluvia_mm_h(50) / K.lluvia_mm_h(40), 1)
r["z_doble_d"] = es(10 * math.log10(2 ** 6), 0) + " dB"
th = K.ancho_haz_grados(9.3e9, 0.76)
r["haz"] = es(th, 1) + "°"
r["lam_x"] = es(299_792_458.0 / 9.3e9 * 100, 1) + " cm"
for nm in (20, 50, 100):
    r[f"huella_{nm}"] = es(K.huella_m(nm * K.NM, th) / K.NM, 1) + " NM"
r["huella_100_ft"] = ft(K.huella_m(100 * K.NM, th) / K.FT)

# --- terreno: tiempo hasta el impacto ------------------------------------
v_t, vs_t, h_t = 250, 3000, 2000
r["gpws_t"] = s(h_t / (vs_t / 60))
r["gpws_d"] = es(v_t * (h_t / (vs_t / 60)) / 3600, 1) + " NM"

# --- ejercicios ------------------------------------------------------------
r["e1_tau"] = s(K.tau_s(4, -480 / 3600))
r["e1_taum"] = s(K.tau_modificada_s(4, -480 / 3600, 0.80), 1)
r["e1_taum_ta"] = s(K.tau_modificada_s(4, -480 / 3600, 1.00), 1)
r["e1_sl"] = es(K.nivel_sensibilidad(15000), 0)
r["e1_ta"] = "sí" if K.prueba_alerta(4, -480, 800, -2000, 6, "TA") else "no"
r["e1_ra"] = "sí" if K.prueba_alerta(4, -480, 800, -2000, 6, "RA") else "no"
r["e1_vtau"] = s(K.tau_s(800, -2000 / 60))
r["e3_dbz30"] = es(K.lluvia_mm_h(30), 1) + " mm/h"
r["e3_dbz45"] = es(K.lluvia_mm_h(45), 0) + " mm/h"
r["e3_r25"] = es(K.reflectividad_dbz(25), 0) + " dBZ"
# e5: retardo de 5 s y de 10 s, RA 25 s antes del CPA
r["e5_r5"] = ft(subida_ft(25))
r["e5_r10"] = ft(subida_ft(25, retardo=10))
r["e5_dos"] = ft(2 * subida_ft(25))
# e6: 20 kt de cara a 10 kt de cola en 10 s, ascendente 0, 150 kt
v6 = 150 * K.KT
f6 = K.factor_f(30 * K.KT / 10, 0.0, v6)
r["e6_f"] = es(f6, 3)
f6b = K.factor_f(30 * K.KT / 10, -800 * K.FPM, v6)
r["e6_fb"] = es(f6b, 3)
r["e6_fpm"] = es(K.perdida_ascenso_fpm(f6b, v6), 0) + " ft/min"
# e7: modificar el laboratorio: retardo de 8 s
a8 = lab.aleatorios(respuesta_s=8.0)
r["e7_med"] = ft(a8["cumplen"]["dz_mediana_ft"])
r["e7_p5"] = ft(a8["cumplen"]["dz_p5_ft"])
r["e7_nmac"] = es(a8["cumplen"]["nmac"], 0)
# e8: antena de 0,30 m a 9,3 GHz y huella a 40 NM
th8 = K.ancho_haz_grados(9.3e9, 0.30)
r["e8_haz"] = es(th8, 1) + "°"
r["e8_huella"] = es(K.huella_m(40 * K.NM, th8) / K.NM, 1) + " NM"
r["e8_huella76"] = es(K.huella_m(40 * K.NM, th) / K.NM, 1) + " NM"
# e9: ascenso de 1500 ft a 2000 ft/min, 5 s de reacción, 160 kt
t9 = 5 + 1500 / (2000 / 60)
r["e9_t"] = s(t9)
r["e9_d"] = es(160 * t9 / 3600, 1) + " NM"
r["e9_tr"] = s(t9 + 10)
r["e9_dr"] = es(160 * (t9 + 10) / 3600, 1) + " NM"

print(json.dumps(r, ensure_ascii=False, indent=1))
