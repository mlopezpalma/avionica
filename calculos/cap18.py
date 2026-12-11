"""Capítulo 18 — cifras de «Mandos de vuelo».

Avión hipotético de avionica/dinamica.py, piezas de avionica/mandos.py
y avionica/control.py, y el laboratorio laboratorios/18_mandos.py.
Imprime un único JSON {clave: texto}. Ganancias, ángulos de protección,
tasas de fallo y el avión son hipotéticos.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import control as C  # noqa: E402
from avionica import dinamica as D  # noqa: E402
from avionica import mandos as M  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab18", RAIZ / "laboratorios" / "18_mandos.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def g(x, dec=1):
    return es(x, dec) + "°"


# --- estabilidad estática ----------------------------------------------
res = lab.ejecutar()
est = {f["Cma"]: f for f in res["estabilidad"]}
p = D.avion("crucero")
r["CLa"] = es(p["CLa"], 1) + " /rad"
for c, k in ((-1.2, "base"), (-0.3, "m03"), (0.15, "r015"), (0.3, "r03")):
    f = est[c]
    r[f"cma_{k}"] = es(c, 2) + " /rad"
    r[f"me_{k}"] = pc(f["margen"], 1)
    r[f"wl_{k}"] = es(f["wn_ley"], 2) + " rad/s"
    r[f"zl_{k}"] = es(f["zeta_ley"], 2)
    if f["t_doble"]:
        r[f"td_{k}"] = es(f["t_doble"], 1) + " s"
        r[f"s_{k}"] = es(f["s_max"], 3) + " s⁻¹"
r["w_base"] = es(est[-1.2]["corto_libre"], 2) + " rad/s"
r["z_base"] = es(est[-1.2]["zeta_libre"], 2)
r["w_m03"] = es(est[-0.3]["corto_libre"], 2) + " rad/s"
r["z_m03"] = es(est[-0.3]["zeta_libre"], 2)
r["V"] = es(230, 0) + " m/s"
r["h"] = es(10000, 0) + " m"
# crecimiento en 3 s del avión inestable
r["crece3_r015"] = es(math.exp(3 * est[0.15]["s_max"]), 1)

# --- límite de velocidad del actuador ----------------------------------
r["lim_40_5"] = es(M.inicio_limite(math.radians(40), math.radians(5)), 0) \
    + " rad/s"
r["lim_5_5"] = es(M.inicio_limite(math.radians(5), math.radians(5)), 0) \
    + " rad/s"
for k, v in res["pio"].items():
    c, R = k.split("|")
    cc = "base" if float(c) < 0 else "r015"
    r[f"pio_{cc}_{R}"] = v["estado"]
    r[f"pio_{cc}_{R}_pp"] = g(v["pp"], 1)
pio = lab.seguir_actitud(-1.2, 5)
m = pio["t"] >= 30
th, de = pio["theta"][m], pio["de"][m]
cruces = np.nonzero(np.diff(np.sign(th - th.mean())))[0]
T_osc = 2 * float(np.mean(np.diff(pio["t"][m][cruces])))
A_de = (de.max() - de.min()) / 2
r["pio_T"] = es(T_osc, 1) + " s"
r["pio_w"] = es(2 * math.pi / T_osc, 2) + " rad/s"
r["pio_Ade"] = g(A_de, 1)
r["pio_vel"] = es(A_de * 2 * math.pi / T_osc, 1) + " °/s"
r["pio_kp1"] = lab.seguir_actitud(-1.2, 5, kp=1.0)["estado"]

# --- protección de alfa (aproximación) ---------------------------------
pr = res["proteccion"]
r["pr_alfa0"] = g(pr["alfa0"], 1)
r["pr_prot"] = g(pr["alfa_prot"], 0)
r["pr_max"] = g(pr["alfa_max"], 0)
r["pr_sin"] = g(pr["sin"], 1)
r["pr_con"] = g(pr["con"], 1)
r["pr_exceso"] = g(pr["con"] - pr["alfa_max"], 1)

# --- votación ----------------------------------------------------------
vo = res["votacion"]
r["vo_pico"] = g(50.625, 1)
for k, n in (("promedio de tres", "p3"), ("valor medio de tres", "m3"),
             ("promedio de dos con monitor", "p2")):
    v = vo[k]
    r[f"vo_{n}_a"] = g(v["a_max"], 1)
    r[f"vo_{n}_th"] = g(v["dtheta_min"], 1)
    r[f"vo_{n}_n"] = es(v["n_min"], 2) + " g"
    r[f"vo_{n}_dh"] = es(-v["dh_min"], 0) + " m"
    r[f"vo_{n}_t"] = es(v["t_activa"], 1) + " s"
for t2, k in (((10.0, 10.6), "06"), ((10.0, 12.0), "20")):
    v = lab.votacion(t_picos=t2)["promedio de dos con monitor"]
    r[f"vo_p2_{k}"] = "no" if v["dtheta_min"] > -0.5 else "sí"

# --- redundancia de computadores (tasas hipotéticas) -------------------
lam, t = 1e-4, 10.0
for n in (1, 2, 3, 4):
    r[f"red_{n}"] = pot(S.por_hora(S.p_perdida(lam, t, n), t))
    r[f"red_{n}_cc"] = pot(S.por_hora(S.p_perdida(lam, t, n, 0.01), t))
r["red_dis"] = pot(S.por_hora(S.p_perdida(lam, t, 2, 0.001), t))
r["red_lam"] = pot(lam) + " por hora"
r["red_t"] = es(t, 0) + " h"

# --- soluciones de los ejercicios ---------------------------------------
r["e2_a"] = pc(M.margen_estatico(-0.8, 5.0), 0)
r["e2_b"] = pc(M.margen_estatico(0.1, 5.0), 0)
r["e3_td"] = es(M.t_doble(0.5), 2) + " s"
r["e3_x"] = es(math.exp(0.5 * 3), 2)
r["e4_med"] = g(C.voto_medio(2.1, 2.3, 50.6), 1)
r["e4_avg"] = g(C.voto_promedio(2.1, 2.3, 50.6), 1)
r["e4_med2"] = g(C.voto_medio(2.1, 50.6, 49.0), 1)
r["e5_a"] = es(M.inicio_limite(30, 4), 1) + " rad/s"
r["e5_b"] = es(M.inicio_limite(8, 4), 1) + " rad/s"
lam6, t6 = 2e-4, 8.0
r["e6_3"] = pot(S.por_hora(S.p_perdida(lam6, t6, 3, 0.005), t6))
r["e6_4"] = pot(S.por_hora(S.p_perdida(lam6, t6, 4, 0.005), t6))
r["e6_3i"] = pot(S.por_hora(S.p_perdida(lam6, t6, 3), t6))
r["e6_suelo"] = pot(0.005 * lam6)
r["e7_pp"] = g(lab.seguir_actitud(-1.2, 5, kp=1.0)["pp"], 2)
r["e7_r10"] = lab.seguir_actitud(-1.2, 10, retardo=0.4)["estado"]
for ka, kq, k in ((1.0, 1.0, "a"), (1.5, 1.2, "b"), (0.5, 0.5, "c")):
    e = lab.estabilidad(cmas=(0.3,), ka=ka, kq=kq)[0]
    r[f"e9_{k}_w"] = es(e["wn_ley"], 2) + " rad/s"
    r[f"e9_{k}_z"] = es(e["zeta_ley"], 2)

print(json.dumps(r, ensure_ascii=False, indent=1))
