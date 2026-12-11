"""Capítulo 3 — cifras de «Normas y certificación».

Clasificación de condiciones de fallo, DAL y presupuesto de
probabilidad con avionica/certificacion.py y el laboratorio
laboratorios/03_asignar_dal.py. Las funciones, tasas y tiempos de
datos/03_funciones_didacticas.json son inventados. Los objetivos de
DO-178C por nivel son los que se suelen citar en fuentes secundarias.
Imprime un único JSON {clave: texto}.
"""
import importlib.util
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import certificacion as C  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab03", RAIZ / "laboratorios" / "03_asignar_dal.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}

# --- DO-178C -------------------------------------------------------------
for n, (o, i, cob) in C.DO178C.items():
    r[f"do_{n}"] = es(o, 0)
    r[f"do_{n}_ind"] = es(i, 0)
r["do_A_C"] = es(C.DO178C["A"][0] - C.DO178C["C"][0], 0)
r["do_A_C_ind"] = es(C.DO178C["A"][1] - C.DO178C["C"][1], 0)
r["do_ind_A_frac"] = pc(C.DO178C["A"][1] / C.DO178C["A"][0], 0)

# --- laboratorio ---------------------------------------------------------
base = lab.ejecutar()
filas = base["filas"]
r["lab_n_func"] = es(len(base["fdal"]), 0)
r["lab_n_cond"] = es(len(filas), 0)
r["lab_n_no"] = es(len(base["no_cumplen"]), 0)
r["lab_obj"] = es(base["coste"]["objetivos"], 0)
r["lab_obj_ind"] = es(base["coste"]["con_independencia"], 0)
r["lab_t_vuelo"] = es(lab.cargar()["t_vuelo_h"], 0) + " h"
for k, f in enumerate(filas, 1):
    r[f"lab_c{k}_p"] = pot(f["p_hora"])
    r[f"lab_c{k}_obj"] = pot(f["objetivo"]) if f["objetivo"] else "—"
    r[f"lab_c{k}_ok"] = "sí" if f["cumple"] else "no"
n_dal = {d: sum(v == d for v in base["fdal"].values()) for d in "ABCDE"}
for d, n in n_dal.items():
    r[f"lab_fdal_{d}"] = es(n, 0)

# tiempo de reacción de la tripulación
r12 = lab.ejecutar(t_reaccion=12)
ac = next(f for f in r12["filas"] if f["funcion"] == "Aumento de cabeceo")
ac0 = next(f for f in filas if f["funcion"] == "Aumento de cabeceo")
r["lab_ac_p"] = pot(ac0["p_hora"])
r["lab_ac_veces"] = es(ac0["p_hora"] / 1e-9, 0)
r["lab_r12_n_no"] = es(len(r12["no_cumplen"]), 0)
r["lab_r12_obj"] = es(r12["coste"]["objetivos"], 0)
r["lab_r12_obj_ind"] = es(r12["coste"]["con_independencia"], 0)
r["lab_r12_dobj"] = es(r12["coste"]["objetivos"]
                       - base["coste"]["objetivos"], 0)
r["lab_r12_dind"] = es(r12["coste"]["con_independencia"]
                       - base["coste"]["con_independencia"], 0)
r["lab_ac_clase12"] = ac["clase"]

# altitud errónea: β necesaria y arquitectura disimilar
alt = next(f for f in filas if f["condicion"].startswith("altitud err"))
r["lab_alt_p"] = pot(alt["p_hora"])
r["lab_alt_veces"] = es(alt["p_hora"] / 1e-9, 0)
r["lab_alt_beta_max"] = pc(1e-9 / 1e-4, 3)
BETA_DIS = 5e-6
r["lab_alt_dis_beta"] = pc(BETA_DIS, 4)
dis = lab.ejecutar(cambios={"Presentación de altitud": {"beta": BETA_DIS}})
alt_d = next(f for f in dis["filas"]
             if f["condicion"].startswith("altitud err"))
r["lab_alt_dis_p"] = pot(alt_d["p_hora"])
r["lab_alt_dis_ok"] = "sí" if alt_d["cumple"] else "no"

# radioaltímetro: tiempo de exposición
ra = next(f for f in filas if f["funcion"] == "Radioaltímetro")
r["lab_ra_p"] = pot(ra["p_hora"])
ra_todo = C.prob_hora({"canales": 3, "lam": 5e-5, "beta": 0.001}, 2.0)
r["lab_ra_todo"] = pot(ra_todo)
ra2 = lab.ejecutar(cambios={"Radioaltímetro": {"beta": 5e-4}})
r["lab_ra_fix"] = pot(next(f for f in ra2["filas"]
                           if f["funcion"] == "Radioaltímetro")["p_hora"])

# --- ejemplos ------------------------------------------------------------
r["ej1_clase"] = C.clasificar({"margenes": "grande",
                               "tripulacion": "excesiva"})
r["ej1_dal"] = C.dal(r["ej1_clase"])
r["ej1_obj"] = pot(C.objetivo(r["ej1_clase"]))
# flota hipotética: cuánto se espera cada clase en su límite
av, h, an = 500, 3000, 25
for cl, d in (("mayor", 0), ("peligrosa", 2), ("catastrófica", 3)):
    r[f"ej_flota_{cl[:4]}"] = es(S.eventos_esperados(C.objetivo(cl), av, h,
                                                     an), d)
r["ej_flota_av"] = es(av, 0)
r["ej_flota_h"] = es(h, 0) + " h"

# --- soluciones de los ejercicios ---------------------------------------
# e5: un canal de 5e-6/h, vuelo de 2 h: qué clases admite
p5 = C.prob_hora({"canales": 1, "lam": 5e-6}, 2.0)
r["e5_p"] = pot(p5)
r["e5_clases"] = ", ".join(c for c in C.CLASES
                           if C.objetivo(c) is None or p5 <= C.objetivo(c))
# e6: exposición del radioaltímetro (0,05 h frente a 2 h)
r["e6_exp"] = r["lab_ra_p"]
r["e6_todo"] = r["lab_ra_todo"]
r["e6_cociente"] = es(ra_todo / ra["p_hora"], 0)
# e7: tiempo de reacción de 12 s
r["e7_n_no"] = r["lab_r12_n_no"]
# e8: dos canales disimilares β = 0,1 % frente a tres iguales β = 1 %
r["e8_tres"] = pot(C.prob_hora({"canales": 3, "lam": 1e-4,
                                "beta": 0.01}, 2.0))
r["e8_dos"] = pot(C.prob_hora({"canales": 2, "lam": 1e-4,
                               "beta": 0.001}, 2.0))
r["e8_beta"] = r["lab_alt_beta_max"]
# e9: objetivos si todas las funciones A frente a la matriz del lab
r["e9_todo_A"] = es(C.DO178C["A"][0] * len(base["fdal"]), 0)
r["e9_ahorro"] = pc(1 - base["coste"]["objetivos"]
                    / (C.DO178C["A"][0] * len(base["fdal"])), 0)

print(json.dumps(r, ensure_ascii=False, indent=1))
