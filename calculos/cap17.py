"""Capítulo 17 — cifras de «Pantallas e interfaz».

Biblioteca avionica/pantallas.py y laboratorio laboratorios/17_pfd.py
(avión hipotético de avionica/dinamica.py). Imprime un único JSON
{clave: texto}. Las pantallas, luminancias, latencias y velocidades de
los ejemplos son hipotéticas; el criterio de 16 minutos de arco es el
de la MIL-STD-1472F (§ 5.2.6.7.4), verificado en la fuente.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import pantallas as P  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab17", RAIZ / "laboratorios" / "17_pfd.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

KT_FPM = 1852 / 0.3048 / 60       # ft/min por nudo
r = {}


def ms(x, dec=1):
    return es(1000 * x, dec) + " ms"


# --- legibilidad -------------------------------------------------------
MIN_ARC = 16.0
r["min_arc"] = es(MIN_ARC, 0) + " minutos de arco"
r["h16_750"] = es(P.altura_minima(MIN_ARC, 750), 1) + " mm"
r["h16_1000"] = es(P.altura_minima(MIN_ARC, 1000), 1) + " mm"
r["ej1_arc"] = es(P.angulo_visual(3.0, 800), 1) + " minutos de arco"
r["ej1_hmin"] = es(P.altura_minima(MIN_ARC, 800), 2) + " mm"
r["ej1_dmax"] = es(3.0 / (2 * math.tan(math.radians(MIN_ARC / 60) / 2)),
                  0) + " mm"
r["arc_mrad"] = es(math.radians(MIN_ARC / 60) * 1000, 1) + " mrad"

# --- contraste --------------------------------------------------------
r["lr_sol"] = es(P.luminancia_reflejada(1e5, 0.02), 0) + " cd/m²"
r["cr_noche"] = es(P.contraste(500, 2, 0, 0.02), 0)
r["cr_ofi"] = es(P.contraste(500, 2, 500, 0.02), 0)
r["cr_sol"] = es(P.contraste(500, 2, 1e5, 0.02), 2)
r["cr_sol_1000"] = es(P.contraste(1000, 2, 1e5, 0.02), 2)
r["cr_sol_rho"] = es(P.contraste(500, 2, 1e5, 0.005), 2)
# luminancia para CR = 3 al sol con ρ = 2 %
lr = P.luminancia_reflejada(1e5, 0.02)
r["lon_cr3"] = es(3 * (2 + lr) - lr, 0) + " cd/m²"

# --- laboratorio ------------------------------------------------------
res = lab.ejecutar()
lat = res["latencia"]
r["lat_media"] = ms(lat["media"])
r["lat_peor"] = ms(lat["peor"])
for i, e in enumerate(lat["tabla"]):
    r[f"lat_{i}_media"] = ms(e["media"])
    r[f"lat_{i}_peor"] = ms(e["peor"])
r["lab_qmax"] = es(res["q_max"], 2) + " °/s"
r["lab_err"] = es(res["err_max"], 2) + "°"
r["lab_err_f"] = es(res["err_formula"], 2) + "°"
r["lab_t_err"] = es(res["t_err_max"], 1) + " s"
r["lab_th0"] = es(res["cabeceo_ini"], 1) + "°"
r["lab_thmax"] = es(res["cabeceo_max"], 1) + "°"
r["lab_dh"] = es(res["dh_max_ft"], 0) + " ft"
r["lab_dv"] = es(-res["dV_min_kt"], 1) + " kt"
c4, c12 = res["cuadros"][1], res["cuadros"][2]
r["c12_cas"] = es(c12["V_kt"], 0) + " kt"
r["c12_tas"] = es(c12["Vv_kt"], 0) + " kt"
r["c12_vs"] = es(c12["vs_fpm"], 0) + " ft/min"
r["c4_q"] = es(c4["q"], 1) + " °/s"
lg = res["legibilidad"]
r["lab_car"] = es(lg["h_car_mm"], 0) + " mm"
r["lab_ojo"] = es(lg["d_ojo_mm"], 0) + " mm"
r["lab_arc"] = es(lg["arcmin"], 1) + " minutos de arco"
esc = res["escalera"]
r["esc_pfd"] = es(esc["mm_10grados"], 0) + " mm"
r["esc_conf"] = es(esc["conforme_mm_10grados"], 0) + " mm"
r["esc_comp"] = es(esc["compresion"], 1)
r["mm_grado"] = es(P.mm_por_grado(750), 1) + " mm"
# alabeo de 15 °/s con la latencia del peor caso
r["err_alabeo15"] = es(P.error_por_latencia(15, lat["peor"]), 2) + "°"
r["err_alabeo15_250"] = es(P.error_por_latencia(15, 0.25), 2) + "°"
# salto por cuadro: cinta de altitud a 2000 ft/min, 0,5 mm por pie
for hz in (60, 20):
    r[f"salto_{hz}"] = es(P.salto_por_cuadro(2000 / 60, hz, 0.5), 2) \
        + " mm"

# --- HUD --------------------------------------------------------------
r["hud_sin"] = es(math.degrees(P.paralaje(0.05, 0.8)), 1) + "°"
r["hud_col"] = es(math.degrees(P.paralaje(0.05, math.inf, 2000)) * 60,
                  2) + " minutos de arco"
r["hud_20m"] = es(math.degrees(P.paralaje(0.05, 20, math.inf)) * 60,
                  1) + " minutos de arco"
r["hud_veces"] = es(MIN_ARC / (math.degrees(P.paralaje(0.05, math.inf,
                                                      2000)) * 60), 0)
# visión sintética: error de 30 m de la base de datos a 1 y 5 km
for km in (1, 5):
    r[f"svs_{km}"] = es(math.degrees(math.atan(30 / (km * 1000))), 2) \
        + "°"

# --- Air Inter 148: V/S frente a FPA (velocidad hipotética) -----------
V = 150.0
r["ai_V"] = es(V, 0) + " kt"
r["ai_fpa"] = es(V * KT_FPM * math.sin(math.radians(3.3)), 0) + " ft/min"
r["ai_vs"] = es(3300, 0) + " ft/min"
r["ai_coc"] = es(3300 / (V * KT_FPM * math.sin(math.radians(3.3))), 1)
r["ai_ang"] = es(math.degrees(math.asin(3300 / (V * KT_FPM))), 1) + "°"

# --- soluciones de los ejercicios -------------------------------------
# e2: carácter de 2,5 mm a 700 mm y de 5 mm a 1100 mm
r["e2_a"] = es(P.angulo_visual(2.5, 700), 1) + " minutos de arco"
r["e2_b"] = es(P.angulo_visual(5.0, 1100), 1) + " minutos de arco"
r["e2_hmin"] = es(P.altura_minima(MIN_ARC, 700), 2) + " mm"
# e3: Lon 400, Loff 1, ρ 3 %; 10 000 y 80 000 lux
r["e3_lr10"] = es(P.luminancia_reflejada(1e4, 0.03), 1) + " cd/m²"
r["e3_lr80"] = es(P.luminancia_reflejada(8e4, 0.03), 0) + " cd/m²"
r["e3_cr10"] = es(P.contraste(400, 1, 1e4, 0.03), 2)
r["e3_cr80"] = es(P.contraste(400, 1, 8e4, 0.03), 2)
lr80 = P.luminancia_reflejada(8e4, 0.03)
r["e3_lon"] = es(3 * (1 + lr80) - lr80, 0) + " cd/m²"
# e5: presupuesto: ADC a 16 Hz, bus lento (palabra de 36 bits a 12,5
# kbit/s), cálculo 25 ms, cuadro a 30 Hz, cristal 15 ms
l5 = P.latencia([("ADC", "muestreo", 1 / 16),
                 ("429 lento", "fijo", 36 / 12500),
                 ("cálculo", "fijo", 0.025),
                 ("cuadro", "muestreo", 1 / 30),
                 ("cristal", "fijo", 0.015)])
r["e5_media"] = ms(l5["media"])
r["e5_peor"] = ms(l5["peor"])
r["e5_bus"] = ms(36 / 12500, 2)
r["e5_err"] = es(P.error_por_latencia(3, l5["peor"]), 2) + "°"
# e6: HUD con imagen a 1,5 m y a infinito; cabeza 8 cm; pista a 3 km
r["e6_15"] = es(math.degrees(P.paralaje(0.08, 1.5, 3000)), 2) + "°"
r["e6_inf"] = es(math.degrees(P.paralaje(0.08, math.inf, 3000)) * 60,
                 2) + " minutos de arco"
# e7 (laboratorio): IRS a 20 Hz y pantalla a 30 Hz
et7 = [("IRS 20 Hz", "muestreo", 1 / 20)] + lab.ETAPAS[1:3] + \
    [("cuadro 30 Hz", "muestreo", 1 / 30), lab.ETAPAS[4]]
r7 = lab.ejecutar(etapas=et7)
r["e7_peor"] = ms(r7["latencia"]["peor"])
r["e7_media"] = ms(r7["latencia"]["media"])
r["e7_err"] = es(r7["err_max"], 2) + "°"
r["e7_coc"] = es(r7["err_max"] / res["err_max"], 1)
# e8: visión sintética, error vertical de 15 m a 2 km y a 500 m
r["e8_2km"] = es(math.degrees(math.atan(15 / 2000)), 2) + "°"
r["e8_500"] = es(math.degrees(math.atan(15 / 500)), 2) + "°"

# e10: latencia para no desplazar más de 0,5° alabeando a 30 °/s
r["e10_tau"] = ms(0.5 / 30, 0)

print(json.dumps(r, ensure_ascii=False, indent=1))
