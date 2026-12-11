"""Capítulo 19 — cifras de «Piloto automático y empuje automático».

Avión hipotético de avionica/dinamica.py; guiado de avionica/guiado.py;
laboratorio laboratorios/19_altitud.py. Imprime un único JSON
{clave: texto}. Tasas de fallo y avión: hipotéticos.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import dinamica as D  # noqa: E402
from avionica import guiado as GU  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab19", RAIZ / "laboratorios" / "19_altitud.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

PIE = 0.3048
r = {}


def grados(x, dec=1):
    return es(math.degrees(x), dec) + "°"


# --- el avión: equilibrio y modos -------------------------------------
p = D.avion("crucero")
x0, u0 = D.equilibrio(230.0, 10000.0, p)
A, B = D.linealizar(x0, u0, p)
m = D.modos(A)
r["V"] = es(230, 0) + " m/s"
r["h"] = es(10000, 0) + " m"
r["alfa"] = grados(x0[1], 1)
r["gases"] = pc(u0[1], 0)
r["corto_w"] = es(m["corto"]["wn"], 2) + " rad/s"
r["corto_z"] = es(m["corto"]["zeta"], 2)
r["corto_T"] = es(m["corto"]["periodo"], 1) + " s"
r["fug_w"] = es(m["fugoide"]["wn"], 3) + " rad/s"
r["fug_z"] = es(m["fugoide"]["zeta"], 3)
r["fug_T"] = es(m["fugoide"]["periodo"], 0) + " s"
wl = D.fugoide_lanchester(230.0)
r["lanch_w"] = es(wl, 3) + " rad/s"
r["lanch_T"] = es(2 * math.pi / wl, 0) + " s"
r["lanch_err"] = pc(abs(wl / m["fugoide"]["wn"] - 1), 0)
# amortiguamiento del fugoide ≈ 1/(√2·L/D)
f = D.fuerzas(x0, u0, p)
LD = f["L"] / f["D"]
r["LD"] = es(LD, 1)
r["lanch_z"] = es(1 / (math.sqrt(2) * LD), 3)

# --- energía: lo que cuesta subir sin empuje ---------------------------
dh = 1000 * PIE
r["dh"] = es(dh, 1) + " m"
dv_energia = (230.0 - math.sqrt(230.0 ** 2 - 2 * D.G * dh))
r["dv_energia"] = es(dv_energia, 1) + " m/s"
r["dv_energia_kt"] = es(dv_energia / (1852 / 3600), 0) + " kt"
# empuje extra para subir a 1500 ft/min a 230 m/s
vs = 1500 * PIE / 60
gam = math.asin(vs / 230.0)
r["vs_ms"] = es(vs, 2) + " m/s"
r["gamma_sub"] = grados(gam, 2)
x1, u1 = D.equilibrio(230.0, 10000.0, p, gamma=gam)
f1 = D.fuerzas(x1, u1, p)
r["T_nivel"] = es(f["T"] / 1000, 1) + " kN"
r["T_sub"] = es(f1["T"] / 1000, 1) + " kN"
r["dT_sub"] = es((f1["T"] - f["T"]) / 1000, 1) + " kN"
r["dT_peso"] = es(p["m"] * D.G * math.sin(gam) / 1000, 1) + " kN"
r["gases_sub"] = pc(u1[1], 0)
r["dT_frac"] = pc(f1["T"] / f["T"] - 1, 0)

# --- laboratorio ------------------------------------------------------
res = lab.ejecutar()
b, s = res["base"], res["sin_autoempuje"]
r["lab_ca_w"] = es(res["con_actitud"]["corto"]["wn"], 2) + " rad/s"
r["lab_ca_z"] = es(res["con_actitud"]["corto"]["zeta"], 2)
r["lab_sobre"] = es(b["sobrepaso_m"], 1) + " m"
r["lab_estab"] = es(b["establecimiento"], 0) + " s"
r["lab_n"] = es(b["n_max"], 3) + " g"
r["lab_hp"] = es(b["hp_max"], 1) + " m/s"
r["lab_dv"] = es(-b["dV_min"], 1) + " m/s"
r["lab_t_cap"] = es(b["modos"][0][1], 1) + " s"
r["lab_t_alt"] = es(b["modos"][1][1], 1) + " s"
r["lab_sin_dv"] = es(-s["dV_min"], 1) + " m/s"
r["lab_sin_dvfin"] = es(-s["dV_fin"], 1) + " m/s"
for kh, mm in res["barrido"].items():
    k = kh.replace(".", "")
    r[f"bar_{k}_sobre"] = es(mm["sobrepaso_m"], 1) + " m"
    est = mm["establecimiento"]
    r[f"bar_{k}_estab"] = ("no se establece" if math.isnan(est)
                           else es(est, 0) + " s")
    r[f"bar_{k}_n"] = es(mm["n_max"], 3) + " g"
r["cap_dist"] = es(GU.altura_captura(vs, 1 / 0.1), 0) + " m"

# --- giros -------------------------------------------------------------
w1 = math.radians(3.0)
r["r1_crucero"] = grados(GU.alabeo_para_giro(230.0, w1), 0)
r["r1_aprox"] = grados(GU.alabeo_para_giro(72.0, w1), 0)
r["R25_crucero"] = es(GU.radio_giro(230.0, math.radians(25)) / 1000, 1) \
    + " km"
r["R25_aprox"] = es(GU.radio_giro(72.0, math.radians(25)) / 1000, 2) \
    + " km"
r["w25_crucero"] = es(math.degrees(D.G * math.tan(math.radians(25))
                                   / 230.0), 2) + " °/s"
r["n25"] = es(GU.factor_carga(math.radians(25)), 3)
r["n30"] = es(GU.factor_carga(math.radians(30)), 3)

# --- aproximación y enderezada ----------------------------------------
pa = D.avion("aproximacion")
xa, ua = D.equilibrio(72.0, 300.0, pa, gamma=-math.radians(3))
ma = D.modos(D.linealizar(xa, ua, pa)[0])
r["ap_fug_z"] = es(ma["fugoide"]["zeta"], 3)
r["ap_fug_T"] = es(ma["fugoide"]["periodo"], 0) + " s"
r["ap_alfa"] = grados(xa[1], 1)
vz = GU.senda(72.0, 3.0)
r["ap_V"] = es(72, 0) + " m/s"
r["ap_vz"] = es(vz, 2) + " m/s"
r["ap_vz_fpm"] = es(vz / PIE * 60, 0) + " ft/min"
fl = GU.enderezada(15.0, vz, 0.6)
r["fl_tau"] = es(fl["tau"], 2) + " s"
r["fl_hobj"] = es(fl["h_obj"], 2) + " m"
r["fl_t"] = es(fl["t_toma"], 1) + " s"
r["fl_x"] = es(GU.distancia_enderezada(72.0, fl["t_toma"]), 0) + " m"
# 5 m/s más de velocidad respecto al suelo (viento en cola): más pista
r["fl_x_cola"] = es(GU.distancia_enderezada(72.0 + 5.0, fl["t_toma"])
                    - GU.distancia_enderezada(72.0, fl["t_toma"]), 0) \
    + " m"

# --- aterrizaje automático: un canal, dos y tres (hipotético) ---------
lam, t_exp = 1e-4, 30 / 3600       # por hora; últimos 30 s
r["al_lam"] = pot(lam) + " por hora"
p1 = S.p_fallo(lam, t_exp)
r["al_p1"] = pot(p1)
r["al_p2"] = pot(p1 ** 2)          # independientes: se multiplican
r["al_p3"] = pot(p1 ** 3)
r["al_p2_cc"] = pot(S.p_perdida(lam, t_exp, 2, 0.01))

# --- soluciones de los ejercicios -------------------------------------
# e2: giro de régimen 1 a 120 y 250 kt
for kt in (120, 250):
    V = kt * 1852 / 3600
    r[f"e2_{kt}_phi"] = grados(GU.alabeo_para_giro(V, w1), 1)
    r[f"e2_{kt}_R"] = es(GU.radio_giro(V, GU.alabeo_para_giro(V, w1)), 0) \
        + " m"
# e3: subir 2000 ft a 180 m/s sin empuje
r["e3_dv"] = es(180 - math.sqrt(180 ** 2 - 2 * D.G * 2000 * PIE), 1) \
    + " m/s"
# e4: senda de 3° a 65 y 80 m/s; enderezada desde 12 m a 0,5 m/s
for V in (65, 80):
    r[f"e4_vz{V}"] = es(GU.senda(V, 3.0), 2) + " m/s"
    e = GU.enderezada(12.0, GU.senda(V, 3.0), 0.5)
    r[f"e4_tau{V}"] = es(e["tau"], 2) + " s"
    r[f"e4_t{V}"] = es(e["t_toma"], 1) + " s"
    r[f"e4_x{V}"] = es(GU.distancia_enderezada(V, e["t_toma"]), 0) + " m"
# e5: inicio de captura con 3000 ft/min y kh 0,1 y 0,2 1/s
v5 = 3000 * PIE / 60
r["e5_vs"] = es(v5, 2) + " m/s"
r["e5_01"] = es(GU.altura_captura(v5, 10), 0) + " m"
r["e5_02"] = es(GU.altura_captura(v5, 5), 0) + " m"
r["e5_01ft"] = es(GU.altura_captura(v5, 10) / PIE, 0) + " ft"
# e6 (laboratorio): sin limitador de aceleración vertical
r6 = lab.vuelo(p, x0, u0, dh, a_max=10.0)["metricas"]
r["e6_n"] = es(r6["n_max"], 3) + " g"
r["e6_sobre"] = es(r6["sobrepaso_m"], 1) + " m"
r["e6_estab"] = es(r6["establecimiento"], 0) + " s"
# e7 (laboratorio): motor más lento (6 s)
r7 = lab.vuelo(p, x0, u0, dh, tau_motor=6.0)["metricas"]
r["e7_dv"] = es(-r7["dV_min"], 1) + " m/s"
# e9: aterrizaje automático con λ = 2·10⁻⁴ y 45 s
lam9, t9 = 2e-4, 45 / 3600
r["e9_p1"] = pot(S.p_fallo(lam9, t9))
r["e9_p2"] = pot(S.p_fallo(lam9, t9) ** 2)
r["e9_p2cc"] = pot(S.p_perdida(lam9, t9, 2, 0.02))
r["e9_p3cc"] = pot(S.p_perdida(lam9, t9, 3, 0.02))

# e10: lazo de rumbo a 230 m/s, constante de tiempo 20 s, alabeo 25°
k10 = 230.0 / (D.G * 20.0)          # phi_c = k·Δψ; τ = V/(g·k)
r["e10_k"] = es(k10, 2)
r["e10_sat"] = es(math.degrees(math.radians(25) / k10), 0) + "°"
w10 = D.G * math.tan(math.radians(25)) / 230.0
r["e10_t90"] = es(math.radians(90) / w10, 0) + " s"

print(json.dumps(r, ensure_ascii=False, indent=1))
