"""Capítulo 4 — cifras de «Seguridad funcional».

Árboles de fallos, cortes mínimos, fallos latentes, importancia y FMEA
con avionica/arboles.py y el laboratorio
laboratorios/04_arbol_datos_aire.py. El sistema de datos de aire de
datos/04_datos_aire.json y todas sus tasas son inventados. Imprime un
único JSON {clave: texto}.
"""
import copy
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import arboles as F  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab04", RAIZ / "laboratorios" / "04_arbol_datos_aire.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
ph = " por hora de vuelo"

# --- ejemplos de la teoría -----------------------------------------------
lam, t = 1e-4, 2.0
q1 = 1 - math.exp(-lam * t)
r["t_q1"] = pot(q1)
r["t_and2"] = pot(q1 ** 2)
r["t_or3_ex"] = pot(1 - (1 - q1) ** 3, 4)
r["t_or3_ap"] = pot(3 * q1, 4)
r["t_or3_err"] = pc(3 * q1 / (1 - (1 - q1) ** 3) - 1, 3)
r["t_2de3"] = pot(3 * q1 ** 2 - 2 * q1 ** 3)
lam_l, tau = 1e-5, 500.0
q_lat = F.q_basico({"lam": lam_l, "tau": tau}, t)
r["t_lat"] = pot(q_lat)
r["t_lat_aprox"] = pot(lam_l * tau / 2)
r["t_lat_activo"] = pot(1 - math.exp(-lam_l * t))
r["t_lat_veces"] = es(q_lat / (1 - math.exp(-lam_l * t)), 0)

# --- laboratorio ---------------------------------------------------------
base = lab.ejecutar()
d = lab.cargar()
r["lab_t"] = es(base["t_vuelo"], 0) + " h"
r["lab_lam_canal"] = pot(base["lam_canal"]) + " por hora"
r["lab_lam_perd"] = pot(base["lam_perdida"]) + " por hora"
lam_tot = sum(c["lam"] for c in d["canal"])
r["lab_lam_tot"] = pot(lam_tot) + " por hora"
r["lab_frac_err"] = pc(base["lam_canal"] / lam_tot, 0)
for k, f in enumerate(base["fmea"], 1):
    r[f"fm{k}_lam"] = pot(f["lam"])
# PSSA: reparto del objetivo entre los cortes
r["pssa_q_mon_max"] = pot(base["objetivo"] * base["t_vuelo"]
                          / base["q"]["HIELO"])
r["pssa_tau_aprox"] = es(2 * base["objetivo"] * base["t_vuelo"]
                         / base["q"]["HIELO"] / d["monitor"]["lam"], 0) \
    + " h"
r["lab_q_c"] = pot(base["q"]["C1"])
r["lab_q_hielo"] = pot(base["q"]["HIELO"])
r["lab_q_mon"] = pot(base["q"]["MON"])
r["lab_tau"] = es(base["tau"], 0) + " h"
r["lab_lam_mon"] = pot(d["monitor"]["lam"]) + " por hora"
r["lab_lam_cc"] = pot(d["causa_comun"]["lam"]) + " por hora"
r["lab_n_cortes"] = es(len(base["cortes"]), 0)
r["lab_p_hielo_mon"] = pot(base["p_cortes"]["HIELO+MON"])
r["lab_p_c1c2_mon"] = pot(base["p_cortes"]["C1+C2+MON"])
r["lab_p_hora"] = pot(base["p_hora"]) + ph
r["lab_p_aprox"] = pot(base["p_vuelo_aprox"] / base["t_vuelo"]) + ph
r["lab_dif_aprox"] = pc(base["p_vuelo_aprox"] / base["p_vuelo"] - 1, 4)
r["lab_cumple"] = "sí" if base["cumple"] else "no"
r["lab_margen"] = es(base["objetivo"] / base["p_hora"], 1)
imp = base["importancia"]
r["lab_fv_hielo"] = pc(imp["HIELO"]["fussell_vesely"], 1)
r["lab_fv_c"] = pc(imp["C1"]["fussell_vesely"], 1)
r["lab_fv_mon"] = pc(imp["MON"]["fussell_vesely"], 0)
r["lab_bb_hielo"] = pot(imp["HIELO"]["birnbaum"])
r["lab_bb_c"] = pot(imp["C1"]["birnbaum"])
r["lab_bb_mon"] = pot(imp["MON"]["birnbaum"])

# variantes
sin = lab.ejecutar(monitor=False)
r["var_sin_mon"] = pot(sin["p_hora"]) + ph
r["var_sin_ok"] = "sí" if sin["cumple"] else "no"
r["var_sin_mon_veces"] = es(sin["p_hora"] / base["objetivo"], 0)
for tau_v in (2, 500, 1000, 5000):
    v = lab.ejecutar(tau=tau_v)
    r[f"var_tau{tau_v}"] = pot(v["p_hora"]) + ph
    r[f"var_tau{tau_v}_ok"] = "sí" if v["cumple"] else "no"
r["var_tau_factor"] = es(round(lab.ejecutar(tau=5000)["p_hora"]
                             / lab.ejecutar(tau=2)["p_hora"], -2), 0)
# τ máximo que cumple (bisección sobre el laboratorio)
lo, hi = 2.0, 20000.0
for _ in range(60):
    m = 0.5 * (lo + hi)
    lo, hi = (m, hi) if lab.ejecutar(tau=m)["cumple"] else (lo, m)
r["var_tau_max"] = es(lo, 0) + " h"
v10 = lab.ejecutar(lam_cc=1e-6)
r["var_cc10"] = pot(v10["p_hora"]) + ph
r["var_cc10_ok"] = "sí" if v10["cumple"] else "no"
v2c = lab.ejecutar(canales=2)
r["var_2c"] = pot(v2c["p_hora"]) + ph
r["var_2c_ok"] = "sí" if v2c["cumple"] else "no"
r["var_2c_cortes"] = es(len(v2c["cortes"]), 0)

# --- ejercicios ----------------------------------------------------------
# e2: puertas con λ = 2·10⁻⁴ /h, vuelo de 3 h
q2 = 1 - math.exp(-2e-4 * 3)
r["e2_q"] = pot(q2)
r["e2_or_ex"] = pot(1 - (1 - q2) ** 3, 4)
r["e2_or_ap"] = pot(3 * q2, 4)
r["e2_and"] = pot(q2 ** 2)
r["e2_and_h"] = pot(q2 ** 2 / 3)
# e3: latente con λ = 2·10⁻⁵ /h, τ = 1000 h y τ = 100 h
for tv in (1000, 100):
    r[f"e3_q{tv}"] = pot(F.q_basico({"lam": 2e-5, "tau": tv}, 2))
    r[f"e3_ap{tv}"] = pot(2e-5 * tv / 2)
# e4: cortes de (A O B) Y (A O C)
a4 = {"A": {"tipo": "BASICO", "q": 1e-3}, "B": {"tipo": "BASICO", "q": 1e-3},
      "C": {"tipo": "BASICO", "q": 1e-3},
      "G1": {"tipo": "O", "hijos": ["A", "B"]},
      "G2": {"tipo": "O", "hijos": ["A", "C"]},
      "T": {"tipo": "Y", "hijos": ["G1", "G2"]}}
c4 = F.cortes_minimos(a4, "T")
r["e4_cortes"] = "; ".join("{" + ", ".join(sorted(c)) + "}" for c in c4)
r["e4_p"] = pot(F.p_exacta(a4, "T", 1.0), 3)
r["e4_ap"] = pot(F.p_cortes(a4, c4, 1.0), 3)
r["e4_mal"] = pot((1 - (1 - 1e-3) ** 2) ** 2, 3)
# e5: τ
r["e5_5000"] = r["var_tau5000"]
r["e5_2"] = r["var_tau2"]
# e7: modo de picos intermitentes no detectado (2 % del ADC, del ruido)
d7 = copy.deepcopy(d)
adc = d7["canal"][1]
for m in adc["modos"]:
    if m["modo"].startswith("ruido"):
        m["fraccion"] -= 0.02
adc["modos"].append({"modo": "picos intermitentes con validez",
                     "fraccion": 0.02, "efecto": "dato erróneo",
                     "detectado": False})
v7 = lab.ejecutar(datos=d7)
r["e7_lam"] = pot(v7["lam_canal"]) + " por hora"
r["e7_p"] = pot(v7["p_hora"]) + ph
r["e7_dp"] = pc(v7["p_hora"] / base["p_hora"] - 1, 1)
r["e7_fv_c"] = pc(v7["importancia"]["C1"]["fussell_vesely"], 1)
# e8: mitad de λcc frente a mitad de τ
r["e8_cc"] = pot(lab.ejecutar(lam_cc=0.5e-7)["p_hora"]) + ph
r["e8_tau"] = pot(lab.ejecutar(tau=250)["p_hora"]) + ph
# e9: con τ = 3000 h, ¿qué λcc cumple?
lo, hi = 0.0, 1e-6
for _ in range(60):
    m = 0.5 * (lo + hi)
    lo, hi = (m, hi) if lab.ejecutar(tau=3000, lam_cc=m)["cumple"] \
        else (lo, m)
r["e9_lamcc"] = pot(lo) + " por hora"
r["e9_factor"] = es(d["causa_comun"]["lam"] / lo, 1)
# flota: cuántas veces en la vida de una flota hipotética
r["flota"] = es(S.eventos_esperados(base["p_hora"], 1000, 3000, 25), 3)

print(json.dumps(r, ensure_ascii=False, indent=1))
