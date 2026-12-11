"""Capítulo 2 — cifras de «El avión para el ingeniero de aviónica».

Atmósfera estándar (avionica/atmosfera.py), actuaciones con una polar
parabólica (avionica/vuelo.py) y el laboratorio del primer vuelo en
JSBSim (laboratorios/02_primer_vuelo.py, que aquí lee los vuelos
grabados en datos/). Los dos aviones de datos/02_aviones_didacticos.json
son inventados. Imprime un único JSON {clave: texto}.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import vuelo as V  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab02", RAIZ / "laboratorios" / "02_primer_vuelo.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

AV = json.loads((RAIZ / "datos" / "02_aviones_didacticos.json")
                .read_text(encoding="utf-8"))
A, R = AV["avioneta"], AV["reactor"]
PIE, NUDO, G = ISA.PIE, ISA.NUDO, ISA.G0
r = {}


def kpa(p):
    return es(p / 1000, 1) + " kPa"


def grados_c(t):
    return es(t - 273.15, 1) + " °C"


# --- atmósfera estándar --------------------------------------------------
r["isa_t0"] = es(ISA.T0, 2) + " K"
r["isa_t0c"] = grados_c(ISA.T0)
r["isa_p0"] = es(ISA.P0, 0) + " Pa"
r["isa_rho0"] = es(ISA.RHO0, 3) + " kg/m³"
r["isa_a0"] = es(ISA.A0, 1) + " m/s"
r["isa_a0kt"] = es(ISA.A0 / NUDO, 0) + " kt"
r["isa_t11"] = grados_c(ISA.temperatura(11000))
r["isa_p11"] = kpa(ISA.presion(11000))
r["isa_p11f"] = pc(ISA.presion(11000) / ISA.P0, 1)
r["isa_rho11f"] = pc(ISA.densidad(11000) / ISA.RHO0, 1)
r["isa_exp"] = es(ISA.G0 / (0.0065 * ISA.R), 3)
r["isa_escala"] = es(ISA.R * 216.65 / ISA.G0 / 1000, 2) + " km"
h350 = 35000 * PIE
r["fl350_m"] = es(h350, 0) + " m"
r["fl350_t"] = grados_c(ISA.temperatura(h350))
r["fl350_p"] = kpa(ISA.presion(h350))
r["fl350_rho"] = es(ISA.densidad(h350), 3) + " kg/m³"
r["fl350_sigma"] = pc(ISA.densidad(h350) / ISA.RHO0, 1)
r["fl350_a"] = es(ISA.sonido(h350), 1) + " m/s"
r["geo_11"] = es(ISA.geometrica(11000) - 11000, 0) + " m"

# ejemplo 1: altitud de presión y de densidad
r["ej1_p"] = es(70000, 0) + " Pa"
r["ej1_hp"] = es(ISA.altitud_presion(70000), 0) + " m"
r["ej1_hpft"] = es(ISA.altitud_presion(70000) / PIE, 0) + " ft"
h_ae, dT = 600.0, 20.0
rho_cal = ISA.densidad(h_ae, dT)
r["ej1_rho"] = es(rho_cal, 3) + " kg/m³"
r["ej1_rhoisa"] = es(ISA.densidad(h_ae), 3) + " kg/m³"
r["ej1_hd"] = es(ISA.altitud_densidad(rho_cal), 0) + " m"
r["ej1_t"] = grados_c(ISA.temperatura(h_ae, dT))
r["ej1_perd"] = pc(1 - rho_cal / ISA.densidad(h_ae), 1)

# ejemplo 2: el reactor en crucero
m_r, s_r = R["masa_kg"], R["S_m2"]
k_r = V.k_inducida(R["b_m"], s_r, R["e"])
v_cru = V.tas_desde_mach(R["mach_crucero"], h350)
rho350 = ISA.densidad(h350)
cl_cru = V.cl_necesario(m_r, rho350, v_cru, s_r)
cd_cru = V.cd(cl_cru, R["CD0"], k_r)
d_cru = V.resistencia(m_r, rho350, v_cru, s_r, R["CD0"], k_r)
r["ej2_A"] = es(R["b_m"] ** 2 / s_r, 1)
r["ej2_k"] = es(k_r, 4)
r["ej2_v"] = es(v_cru, 0) + " m/s"
r["ej2_vkt"] = es(v_cru / NUDO, 0) + " kt"
r["ej2_q"] = kpa(V.presion_dinamica(rho350, v_cru))
r["ej2_cl"] = es(cl_cru, 3)
r["ej2_cd"] = es(cd_cru, 4)
r["ej2_ld"] = es(cl_cru / cd_cru, 1)
r["ej2_ldmax"] = es(V.finesa_max(R["CD0"], k_r), 1)
r["ej2_clmax_ld"] = es(V.cl_finesa_max(R["CD0"], k_r), 2)
r["ej2_d"] = es(d_cru / 1000, 1) + " kN"
r["ej2_w"] = es(m_r * G / 1000, 0) + " kN"
r["ej2_re"] = es(V.reynolds(v_cru, h350, R["cuerda_m"]) / 1e6, 0) \
    + " millones"

# ejemplo 3: pérdida y viraje de la avioneta
m_a, s_a = A["masa_kg"], A["S_m2"]
vs0 = V.v_perdida(m_a, ISA.RHO0, s_a, A["CLmax"])
r["ej3_vs"] = es(vs0, 1) + " m/s"
r["ej3_vskt"] = es(vs0 / NUDO, 0) + " kt"
r["ej3_vs3000"] = es(V.v_perdida(m_a, ISA.densidad(3000), s_a,
                                 A["CLmax"]), 1) + " m/s"
r["ej3_vs3000eas"] = es(V.v_perdida(m_a, ISA.densidad(3000), s_a,
                                    A["CLmax"]) * math.sqrt(
    ISA.densidad(3000) / ISA.RHO0), 1) + " m/s"
phi60 = math.radians(60)
r["ej3_n60"] = es(V.factor_carga(phi60), 2)
r["ej3_vs60"] = es(V.v_perdida(m_a, ISA.RHO0, s_a, A["CLmax"],
                               V.factor_carga(phi60)), 1) + " m/s"
r["ej3_sqrt2"] = pc(math.sqrt(V.factor_carga(phi60)) - 1, 0)
v100 = 100 * NUDO
r["ej3_v100"] = es(v100, 1) + " m/s"
r["ej3_r30"] = es(V.radio_viraje(v100, math.radians(30)), 0) + " m"
r["ej3_t30"] = es(2 * math.pi / V.tasa_viraje(v100, math.radians(30)),
                  0) + " s"
r["ej3_tasa_std"] = es(math.degrees(math.atan(
    math.radians(3) * v100 / G)), 1) + "°"

# ejemplo 4: fugoide de Lanchester
k_a = V.k_inducida(A["b_m"], s_a, A["e"])
ld_a = V.finesa_max(A["CD0"], k_a)
t_av, z_av = V.fugoide_lanchester(v100, ld_a)
t_re, z_re = V.fugoide_lanchester(v_cru, V.finesa_max(R["CD0"], k_r))
r["ej4_t_av"] = es(t_av, 1) + " s"
r["ej4_z_av"] = es(z_av, 3)
r["ej4_ld_av"] = es(ld_a, 1)
r["ej4_t_re"] = es(t_re, 0) + " s"
r["ej4_t_re_min"] = es(t_re / 60, 1) + " min"
r["ej4_z_re"] = es(z_re, 3)
r["ej4_lam"] = es(math.pi * math.sqrt(2) / G, 3) + " s²/m"

# potencia y subida de la avioneta (para el apartado de actuaciones)
vmd0 = V.v_finesa_max(m_a, ISA.RHO0, s_a, A["CD0"], k_a)
r["act_vmd"] = es(vmd0, 1) + " m/s"
r["act_vmd_kt"] = es(vmd0 / NUDO, 0) + " kt"
r["act_vmp"] = es(vmd0 * 3 ** -0.25, 1) + " m/s"
r["act_vmp_frac"] = pc(1 - 3 ** -0.25, 0)
r["act_pn"] = es(V.potencia_necesaria(m_a, ISA.RHO0, vmd0, s_a,
                                      A["CD0"], k_a) / 1000, 1) + " kW"
roc = V.velocidad_subida(A["potencia_util_W"], m_a, ISA.RHO0, vmd0, s_a,
                         A["CD0"], k_a)
r["act_roc"] = es(roc, 1) + " m/s"
r["act_roc_fpm"] = es(roc / PIE * 60, 0) + " ft/min"
r["act_pu"] = es(A["potencia_util_W"] / 1000, 0) + " kW"

# --- laboratorio ---------------------------------------------------------
lp = lab.ejecutar(mando="profundidad", fuente="grabado")
lt = lab.ejecutar(mando="timon", fuente="grabado")
eq = lp["equilibrio"]
r["lab_alfa"] = es(eq["alfa_deg"], 2) + "°"
r["lab_gases"] = pc(eq["gases"], 0)
r["lab_v"] = es(eq["vt_m_s"], 1) + " m/s"
r["lab_masa"] = es(eq["masa_kg"], 0) + " kg"
r["lab_h"] = es(lp["parametros"]["h_ft"] * PIE, 0) + " m"
for k, u, d in (("p_Pa", " Pa", 0), ("T_K", " K", 2), ("rho", " kg/m³", 4)):
    j, i = lp["atmosfera"]["jsbsim"][k], lp["atmosfera"]["isa"][k]
    c = k.split("_")[0].lower()
    r[f"lab_{c}_jsb"] = es(j, d) + u
    r[f"lab_{c}_isa"] = es(i, d) + u
    r[f"lab_{c}_dif"] = pc((j - i) / i, 3)
f = lp["fugoide"]
r["lab_fug_t"] = es(f["periodo"], 1) + " s"
r["lab_fug_z"] = es(f["zeta"], 2)
r["lab_lan_t"] = es(lp["lanchester"], 1) + " s"
r["lab_fug_err"] = pc(lp["lanchester"] / f["periodo"] - 1, 0)
ext = f["extremos"]
r["lab_fug_a1"] = es(abs(ext[0][1]), 2) + " m/s"
r["lab_fug_a3"] = es(abs(ext[2][1]), 2) + " m/s"
r["lab_dh"] = es(lp["h_max"] - lp["h_min"], 0) + " m"
r["lab_q_pico"] = es(abs(lp["q_pico"]), 1) + " °/s"
r["lab_tau"] = es(lp["tau_corto"], 1) + " s"
d = lt["balanceo_holandes"]
r["lab_dr_t"] = es(d["periodo"], 2) + " s"
r["lab_dr_z"] = es(d["zeta"], 2)
r["lab_beta_max"] = es(abs(lt["beta_max"]), 1) + "°"
r["lab_phi_min"] = es(abs(lt["phi_min"]), 1) + "°"
r["lab_puntos"] = es(len(lab.leer("profundidad")["filas"]), 0)
r["lab_hz"] = es(lab.DEFECTO["hz"], 0) + " Hz"
r["lab_tfin"] = es(lab.DEFECTO["t_fin"], 0) + " s"
bar = json.loads((RAIZ / "datos" / "02_barrido_velocidad.json")
                 .read_text(encoding="utf-8"))["filas"]
for b in bar:
    n = b["vc_kts"]
    r[f"bar_{n}_v"] = es(b["vt_m_s"], 1) + " m/s"
    r[f"bar_{n}_t"] = es(b["periodo"], 1) + " s"
    r[f"bar_{n}_lan"] = es(b["lanchester"], 1) + " s"
    r[f"bar_{n}_z"] = es(b["zeta"], 2)
    r[f"bar_{n}_err"] = pc(b["lanchester"] / b["periodo"] - 1, 0)

# --- soluciones de los ejercicios del texto ------------------------------
for h in (5000, 15000):
    r[f"e1_t{h}"] = es(ISA.temperatura(h), 2) + " K"
    r[f"e1_p{h}"] = kpa(ISA.presion(h))
    r[f"e1_rho{h}"] = es(ISA.densidad(h), 3) + " kg/m³"
r["e2_gamma"] = es(5 - 3, 0) + "°"
for v, h in ((50, 0), (50, 3000)):
    r[f"e3_cl_{h}"] = es(V.cl_necesario(m_a, ISA.densidad(h), v, s_a), 2)
r["e3_cociente"] = es(ISA.RHO0 / ISA.densidad(3000), 2)
for v in (60, 120, 240):
    r[f"e4_t{v}"] = es(V.fugoide_lanchester(v)[0], 1) + " s"
for fl in (250, 350):
    hh = fl * 100 * PIE
    vmd = V.v_finesa_max(m_r, ISA.densidad(hh), s_r, R["CD0"], k_r)
    r[f"e5_vmd{fl}"] = es(vmd, 0) + " m/s"
    r[f"e5_m{fl}"] = es(V.mach(vmd, hh), 2)
r["e5_ldmax"] = r["ej2_ldmax"]
r["e5_cl"] = r["ej2_clmax_ld"]
for g in (30, 45, 60):
    ph = math.radians(g)
    r[f"e6_n{g}"] = es(V.factor_carga(ph), 2)
    r[f"e6_r{g}"] = es(V.radio_viraje(50, ph), 0) + " m"
    r[f"e6_vs{g}"] = es(V.v_perdida(m_a, ISA.RHO0, s_a, A["CLmax"],
                                    V.factor_carga(ph)), 1) + " m/s"
r["e6_phimax"] = es(math.degrees(math.acos((vs0 / 50) ** 2)), 0) + "°"
rho7 = ISA.densidad(1500, 25)
r["e7_rho"] = es(rho7, 3) + " kg/m³"
r["e7_hd"] = es(ISA.altitud_densidad(rho7), 0) + " m"
r["e7_perd"] = pc(1 - rho7 / ISA.RHO0, 0)
r["e7_vs"] = es(V.v_perdida(m_a, rho7, s_a, A["CLmax"]), 1) + " m/s"
r["e7_vs0"] = es(vs0, 1) + " m/s"
for v in (30, 40, 50, 60):
    r[f"e9_p{v}"] = es(V.potencia_necesaria(m_a, ISA.RHO0, v, s_a,
                                            A["CD0"], k_a) / 1000, 1) + " kW"
    r[f"e9_roc{v}"] = es(V.velocidad_subida(A["potencia_util_W"], m_a,
                                            ISA.RHO0, v, s_a, A["CD0"],
                                            k_a), 2) + " m/s"
# e10: frecuencia de muestreo para ver cada modo (≥ 20 muestras/periodo)
r["e10_corto"] = es(20 / (4 * lp["tau_corto"]), 0) + " Hz"
r["e10_dr"] = es(20 / d["periodo"], 1) + " Hz"
r["e10_fug"] = es(20 / f["periodo"], 1) + " Hz"
# e11: extrapolar la fórmula de la troposfera a 15 km
t_mal = ISA.T0 - 0.0065 * 15000
p_mal = ISA.P0 * (t_mal / ISA.T0) ** (ISA.G0 / (0.0065 * ISA.R))
r["e11_tmal"] = es(t_mal, 2) + " K"
r["e11_pmal"] = kpa(p_mal)
r["e11_pbien"] = kpa(ISA.presion(15000))
r["e11_err"] = pc(p_mal / ISA.presion(15000) - 1, 1)

print(json.dumps(r, ensure_ascii=False, indent=1))
