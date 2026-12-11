"""Capítulo 16 — cifras de «Hardware aviónico».

Calcula con avionica/hardware.py, avionica/atmosfera.py y el
laboratorio laboratorios/16_lru.py. Imprime un único JSON {clave: texto}.
La LRU, sus tasas de fallo, el flujo de neutrones, la vibración y la
flota son SUPUESTOS; los límites de 28 V son los de MIL-STD-704F.
"""
import importlib.util
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera  # noqa: E402
from avionica import hardware as H  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab16", RAIZ / "laboratorios" / "16_lru.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}

# --- alimentación: 28 V frente a 115 V ----------------------------------
for v in (28, 115):
    i, p = H.perdidas(1000, v, 0.05)
    r[f"i{v}"] = es(i, 1) + " A"
    r[f"loss{v}"] = es(p, 1) + " W"
r["loss_coc"] = es((115 / 28) ** 2, 0)
r["v704_min"] = es(H.V_MIN_704, 0) + " V"
r["v704_max"] = es(H.V_MAX_704, 0) + " V"
# 400 Hz: área-producto ∝ 1/f y masa ∝ (área-producto)^(3/4)
r["f_coc"] = es(400 / 50, 0)
r["ap_coc"] = pc(50 / 400, 1)
r["masa_coc"] = pc((50 / 400) ** 0.75, 0)

# --- Arrhenius --------------------------------------------------------------
r["arr_40_60_07"] = es(H.factor_arrhenius(60, 40, 0.7), 1)
r["arr_40_60_03"] = es(H.factor_arrhenius(60, 40, 0.3), 2)
r["arr_10k_07"] = es(H.factor_arrhenius(60, 50, 0.7), 2)
r["arr_40_70_07"] = es(H.factor_arrhenius(70, 40, 0.7), 1)
r["arr_40_70_03"] = es(H.factor_arrhenius(70, 40, 0.3), 2)
r["arr_40_70_09"] = es(H.factor_arrhenius(70, 40, 0.9), 1)

# --- laboratorio --------------------------------------------------------------
res = lab.ejecutar()
alt = lab.ejecutar(altitud_m=12000.0)
t, ta = res["termico"], alt["termico"]
r["lab_p"] = es(t["potencia"], 1) + " W"
r["lab_q_m3"] = es(t["caudal_m3_h"], 0) + " m³/h"
r["lab_q"] = es(t["caudal_kg_h"], 1) + " kg/h"
r["lab_q12"] = es(ta["caudal_kg_h"], 1) + " kg/h"
r["lab_rho0"] = es(atmosfera.densidad(0.0), 3) + " kg/m³"
r["lab_rho12"] = es(atmosfera.densidad(12000.0), 3) + " kg/m³"
r["lab_taire"] = es(t["t_aire"], 1) + " °C"
r["lab_taire12"] = es(ta["t_aire"], 1) + " °C"
r["lab_dt"] = es(t["t_aire"] - 40, 1) + " K"
for f, g in zip(t["filas"], ta["filas"]):
    k = f["nombre"].split()[0].lower().replace("/", "")
    r[f"lab_{k}_t"] = es(f["t"], 1) + " °C"
    r[f"lab_{k}_lam"] = es(f["lam"], 2)
    r[f"lab_{k}_t12"] = es(g["t"], 1) + " °C"
    r[f"lab_{k}_lam12"] = es(g["lam"], 2)
r["lab_mtbf"] = es(t["mtbf_h"], 0) + " h"
r["lab_mtbf12"] = es(ta["mtbf_h"], 0) + " h"
r["lab_lam"] = es(t["lam"], 1)
r["lab_lam12"] = es(ta["lam"], 1)
lam_ref = sum(c["lam_ref"] for c in lab.json.loads(
    lab.DATOS.read_text(encoding="utf-8"))["componentes"])
r["lab_mtbf_ref"] = es(1e6 / lam_ref, 0) + " h"
a = res["alimentacion"]
r["lab_c"] = es(a["c_F"] * 1e3, 1) + " mF"
r["lab_e"] = es(a["energia_J"], 2) + " J"
d = lab.json.loads(lab.DATOS.read_text(encoding="utf-8"))
c28 = H.condensador(40, 0.05, 28, 16)
r["lab_c28"] = es(c28 * 1e3, 1) + " mF"
c50 = H.condensador(40, 0.05, 50, 16)
r["lab_c50"] = es(c50 * 1e3, 2) + " mF"
r["lab_c_coc"] = es(a["c_F"] / c50, 0)
r["lab_seu"] = es(res["seu_h"], 4) + " por hora"
r["lab_seu_h"] = es(res["seu_entre_h"], 0) + " h"
r["lab_seu_vuelo"] = es(res["seu_h"] * 10, 3)
r["lab_grms"] = es(res["vib_grms"], 1) + " g"
r["lab_desp"] = es(res["vib_desp_m"] * 1e6, 0) + " µm"
fl = res["flota"]
r["lab_lru"] = es(fl["lru"], 0)
r["lab_fallos"] = es(fl["fallos_anio"], 1)
r["lab_demanda"] = es(fl["demanda_ciclo"], 2)
r["lab_rep95"] = es(fl["repuestos_95"], 0)
r["lab_rep99"] = es(fl["repuestos_99"], 0)
r["lab_rep95_12"] = es(alt["flota"]["repuestos_95"], 0)
# caudal necesario a 12 km para volver a la temperatura de nivel del mar
q12 = t["caudal_kg_h"] / atmosfera.densidad(12000.0)
r["lab_q12_m3"] = es(q12, 0) + " m³/h"

# --- soluciones de ejercicios ----------------------------------------------
r["e2_q"] = es(H.caudal_para(t["potencia"], 10), 1) + " kg/h"
r["e2_q_m3"] = es(H.caudal_para(t["potencia"], 10)
                  / atmosfera.densidad(0.0), 1) + " m³/h"
# e6: barrido de altitud
for km in (0, 6, 12):
    x = lab.ejecutar(altitud_m=km * 1000.0)["termico"]
    r[f"e6_mtbf{km}"] = es(x["mtbf_h"], 0) + " h"
    r[f"e6_proc{km}"] = es(x["filas"][0]["t"], 1) + " °C"
# e7: vibración
r["e7_psd2"] = es(H.miles(200, 10, 0.08), 1) + " g"
r["e7_fn400"] = es(H.miles(400, 10, 0.04), 1) + " g"
r["e7_desp400"] = es(H.desplazamiento(H.miles(400, 10, 0.04), 400)
                     * 1e6, 0) + " µm"
# e8: perturbaciones acumuladas entre dos barridos de la memoria
for minutos in (1, 10, 60):
    r[f"e8_scrub{minutos}"] = pot(res["seu_h"] * minutos / 60)
# e9: caudal a 12 km para MTBF de 20 000 h
q = 20.0
while lab.ejecutar(caudal_m3_h=q, altitud_m=12000.0)["termico"][
        "mtbf_h"] < 20000 and q < 500:
    q += 1.0
r["e9_q"] = es(q, 0) + " m³/h"
print(json.dumps(r, ensure_ascii=False, indent=1))
