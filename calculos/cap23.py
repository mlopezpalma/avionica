"""Capítulo 23 — cifras de «Tendencias».

Usa avionica/evtol.py y el laboratorio laboratorios/23_evtol.py.
Imprime un único JSON {clave: texto}. El eVTOL, las tasas de fallo e
incapacitación y las configuraciones son hipotéticos.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import evtol as E  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab23", RAIZ / "laboratorios" / "23_evtol.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
res = lab.ejecutar()
d = json.loads((RAIZ / "datos/evtol_didactico.json").read_text("utf-8"))

# --- física del estacionario ----------------------------------------------
for dl in (300, 600, 1500):
    r[f"pt_{dl}"] = es(E.potencia_por_peso_ideal(dl, ISA.RHO0), 1) \
        + " W/N"
r["pt_razon"] = es(math.sqrt(1500 / 300), 2)

# --- laboratorio ------------------------------------------------------------
n, c = res["nominal"], res["calor"]
r["ev_masa"] = es(d["masa_kg"], 0) + " kg"
r["ev_area"] = es(n["area"], 1) + " m²"
r["ev_dl"] = es(n["carga_disco"], 0) + " N/m²"
r["ev_ph"] = es(n["p_estacionario_kW"], 0) + " kW"
r["ev_pc"] = es(n["p_crucero_kW"], 0) + " kW"
r["ev_razon"] = es(n["p_estacionario_kW"] / n["p_crucero_kW"], 1)
for k, v in n["energia_kWh"].items():
    r[f"ev_e_{k}"] = es(v, 1) + " kWh"
r["ev_e_total"] = es(sum(n["energia_kWh"].values()), 1) + " kWh"
r["ev_util"] = es(n["util_kWh"], 1) + " kWh"
r["ev_sobra"] = es(n["sobra_kWh"], 1) + " kWh"
r["ev_alcance"] = es(n["alcance_km"], 0) + " km"
r["ev_frac_h"] = pc(n["energia_kWh"]["estacionario"]
                    / (n["energia_kWh"]["estacionario"]
                       + n["energia_kWh"]["crucero"]), 0)
r["ev_t_h"] = es(sum(d["estacionario_s"]), 0) + " s"
r["ev_t_c"] = es(1000 * d["tramo_km"] / d["v_crucero_ms"], 0) + " s"
r["calor_rho"] = es(c["rho"], 3) + " kg/m³"
r["calor_ph"] = es(c["p_estacionario_kW"], 0) + " kW"
r["calor_pc"] = pc(c["p_estacionario_kW"] / n["p_estacionario_kW"] - 1, 0)
r["calor_alcance"] = es(c["alcance_km"], 0) + " km"
r["bat_kwh"] = es(d["bateria_kg"] * d["energia_especifica_wh_kg"] / 1000,
                  1) + " kWh"
for p in res["propulsion"]:
    k = f"prop_{p['n']}_{p['k']}"
    r[k] = pot(p["por_hora"])
    r[k + "_sin"] = pot(p["por_hora_sin_cc"])
r["prop_beta"] = pc(d["beta"], 0)
r["prop_suelo"] = pot(d["beta"] * d["lam_propulsion_h"])

# --- IA: cuántas pruebas ----------------------------------------------------
for p0 in (1e-3, 1e-5, 1e-7, 1e-9):
    k = f"ia_{-int(round(math.log10(p0)))}"
    r[k] = pot(E.casos_sin_fallo(p0, 0.95), 2)
r["ia_9_99"] = pot(E.casos_sin_fallo(1e-9, 0.99), 2)
# a una imagen por segundo, sin correlación (hipótesis optimista)
r["ia_9_anios"] = es(E.casos_sin_fallo(1e-9) / 3600 / 24 / 365, 0) \
    + " años"

# --- piloto único -----------------------------------------------------------
LAM = 1e-6     # incapacitación por hora, hipotética
r["sp_lam"] = pot(LAM) + " por hora"
r["sp_q"] = pot(1e-9 / LAM)
r["sp_q2"] = pot(E.piloto_unico(LAM, 1e-2)) + " por hora"

# --- soluciones de los ejercicios ---------------------------------------
r["e2_300"] = r["pt_300"]
r["e2_600"] = es(E.potencia_por_peso_ideal(600, ISA.RHO0), 1) + " W/N"
r["e2_600c"] = es(E.potencia_por_peso_ideal(600, ISA.densidad(1000, 20)),
                  1) + " W/N"
r["e3_4_95"] = pot(E.casos_sin_fallo(1e-4, 0.95), 2)
r["e3_4_99"] = pot(E.casos_sin_fallo(1e-4, 0.99), 2)
r["e4_q"] = r["sp_q"]
r["e4_q7"] = pot(1e-9 / 1e-7)
# e5: 1500 kg, 50 m/s, L/D 10, eta 0,72, 40 km
p5 = E.potencia_crucero(1500, 50, 10, 0.72)
r["e5_p"] = es(p5 / 1000, 0) + " kW"
r["e5_t"] = es(40_000 / 50, 0) + " s"
r["e5_e"] = es(p5 * 800 / 3.6e6, 1) + " kWh"
# e6: 8 rotores, hacen falta 6; lam 2e-4/h; 0,5 h; beta 0 y 2 %
for b in (0.0, 0.02):
    r[f"e6_b{int(b * 100)}"] = pot(E.perdida_k_de_n(2e-4, 0.5, 8, 6, b)
                                   / 0.5)
r["e6_suelo"] = pot(0.02 * 2e-4)
# e7: 300 y 180 Wh/kg
for wh in (300, 230, 180):
    x = lab.ejecutar(energia_especifica_wh_kg=wh)["nominal"]
    r[f"e7_{wh}"] = es(x["alcance_km"], 0) + " km"
    r[f"e7_{wh}_sobra"] = es(x["sobra_kWh"], 1) + " kWh"
    # batería envejecida: un 20 % menos de energía útil
    r[f"e7_{wh}_viejo"] = es(x["sobra_kWh"] - 0.2 * x["util_kWh"], 1) \
        + " kWh"
# e8: beta 0,1 %
r["e8_suelo"] = pot(0.001 * d["lam_propulsion_h"])
for p in lab.ejecutar(beta=0.001)["propulsion"]:
    r[f"e8_{p['n']}_{p['k']}"] = pot(p["por_hora"])

print(json.dumps(r, ensure_ascii=False, indent=1))
