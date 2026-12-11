"""Capítulo 14 — cifras de «Buses II» (AFDX y redes deterministas).

Calcula con avionica/afdx.py y el laboratorio
laboratorios/14_latencia_afdx.py. Imprime un único JSON {clave: texto}.
La red, los enlaces virtuales y la latencia de los conmutadores son
inventados o supuestos; los límites de la norma están en
investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import afdx  # noqa: E402
from avionica import arquitectura as A  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab14", RAIZ / "laboratorios" / "14_latencia_afdx.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def us(x, d=1):
    return es(x * 1e6, d) + " µs"


def kbit(x, d=0):
    return es(x / 1000, d) + " kbit/s"


# --- tramas -------------------------------------------------------------
r["sobre"] = es(afdx.CABECERAS + afdx.SN + afdx.FCS, 0) + " bytes"
r["sobre_linea"] = es(afdx.CABECERAS + afdx.SN + afdx.FCS + afdx.PREAMBULO
                      + afdx.IFG, 0) + " bytes"
r["tr_min"] = es(afdx.trama(1), 0) + " bytes"
r["tr_max"] = es(afdx.trama(1471), 0) + " bytes"
r["li_min"] = es(afdx.en_linea(afdx.trama(1)), 0) + " bytes"
r["li_max"] = es(afdx.en_linea(afdx.trama(1471)), 0) + " bytes"
r["t_min"] = us(afdx.t_trama(afdx.trama(1)), 2)
r["t_max"] = us(afdx.t_trama(afdx.trama(1471)), 2)
r["t_sin"] = us(1518 * 8 / afdx.NBW, 2)
r["ef_min"] = pc(1 / afdx.en_linea(afdx.trama(1)), 1)
r["ef_max"] = pc(1471 / afdx.en_linea(afdx.trama(1471)), 1)
# una palabra 429 (4 bytes) en una trama AFDX
r["ef_4"] = pc(4 / afdx.en_linea(afdx.trama(4)), 1)

# --- enlaces virtuales -----------------------------------------------------
r["vl_max_1"] = kbit(afdx.ancho_vl(1518, 1))
r["vl_max_128"] = kbit(afdx.ancho_vl(1518, 128), 1)
r["vl_min_128"] = es(afdx.ancho_vl(64, 128), 0) + " bit/s"
r["vl01"] = kbit(afdx.ancho_vl(afdx.trama(120), 2))
r["vl_429"] = es(A.A429_ALTA / 1000, 0) + " kbit/s"

# --- jitter del sistema final -----------------------------------------------
n_max = math.floor((afdx.JITTER_MAX - afdx.JITTER_FIJO)
                   / afdx.t_trama(1518))
r["jit_n_max"] = es(n_max, 0)
r["jit_n_max_val"] = us(afdx.jitter_es([1518] * n_max))
r["jit_n_mas"] = us(afdx.jitter_es([1518] * (n_max + 1)))
n_min = math.floor((afdx.JITTER_MAX - afdx.JITTER_FIJO)
                   / afdx.t_trama(64))
r["jit_n_min"] = es(n_min, 0)

# --- un puerto a mano (ejemplo 2) ---------------------------------------------
flujos = [(afdx.en_linea(1518) * 8, afdx.ancho_vl(1518, 8)),
          (afdx.en_linea(500) * 8, afdx.ancho_vl(500, 4)),
          (afdx.en_linea(200) * 8, afdx.ancho_vl(200, 2))]
d, salida = afdx.cota_puerto(flujos, 16e-6)
r["p_b"] = ", ".join(es(b, 0) for b, _ in flujos) + " bits"
r["p_r"] = ", ".join(kbit(x) for _, x in flujos)
r["p_sumb"] = es(sum(b for b, _ in flujos), 0) + " bits"
r["p_cola"] = us(sum(b for b, _ in flujos) / afdx.NBW, 2)
r["p_d"] = us(d, 2)
r["p_b1"] = es(salida[0], 0) + " bits"
r["p_db1"] = es(salida[0] - flujos[0][0], 1) + " bits"
r["p_sumr"] = pc(sum(x for _, x in flujos) / afdx.NBW, 2)

# --- laboratorio ------------------------------------------------------------
res = lab.ejecutar()
F = res["filas"]
r["lab_vl"] = es(len({f["vl"] for f in F}), 0)
r["lab_pares"] = es(len(F), 0)
r["lab_sem"] = es(res["semillas"], 0)
r["lab_lat_sw"] = es(res["latencia_conmutador_us"], 0) + " µs"
peor = max(F, key=lambda f: f["cota_us"])
r["lab_cota_max"] = es(peor["cota_us"], 1) + " µs"
r["lab_cota_max_vl"] = f"{peor['vl']} hacia {peor['destino']}"
po = max(F, key=lambda f: f["obs_us"])
r["lab_obs_max"] = es(po["obs_us"], 1) + " µs"
r["lab_obs_max_vl"] = f"{po['vl']} hacia {po['destino']}"
cocientes = [f["obs_us"] / f["cota_us"] for f in F]
r["lab_coc_max"] = pc(max(cocientes), 0)
r["lab_coc_min"] = pc(min(cocientes), 0)
r["lab_todas"] = "sí" if all(f["obs_us"] <= f["cota_us"] for f in F) \
    else "no"
for f in F:
    if (f["vl"], f["destino"]) in (("VL01", "FCC1"), ("VL01", "DU1"),
                                   ("VL08", "FMS"), ("VL13", "DU1"),
                                   ("VL05", "FCC1")):
        k = f"{f['vl'].lower()}_{f['destino'].lower()}"
        r[f"lab_{k}_c"] = es(f["cota_us"], 1) + " µs"
        r[f"lab_{k}_o"] = es(f["obs_us"], 1) + " µs"
jit = res["jitter_es_us"]
je = max(jit, key=jit.get)
r["lab_jit_es"] = je
r["lab_jit"] = es(jit[je], 1) + " µs"
cp = res["carga_puertos"]
pm = max(cp, key=cp.get)
r["lab_carga_max"] = pc(cp[pm], 2)
r["lab_carga_max_p"] = pm.replace("-", " → ")
r["lab_carga_sw"] = pc(cp["SW1-SW2"], 2)
rp = res["retardo_puertos_us"]
r["lab_ret_sw12"] = es(rp["SW1-SW2"], 1) + " µs"
r["lab_ret_es_fms"] = es(rp["ES-FMS"], 1) + " µs"
r["lab_ret_sw2_du1"] = es(rp["SW2-DU1"], 1) + " µs"
# variante: conmutadores más lentos
for lat in (50, 100):
    x = lab.ejecutar(semillas=10, latencia=lat * 1e-6)
    r[f"lab_lat{lat}_max"] = es(max(f["cota_us"] for f in x["filas"]), 1) \
        + " µs"
    r[f"lab_lat{lat}_obs"] = es(max(f["obs_us"] for f in x["filas"]), 1) \
        + " µs"

# --- el caso del 787 ------------------------------------------------------
r["dias51_h"] = es(51 * 24, 0) + " h"

# --- soluciones de ejercicios ------------------------------------------------
# e1: carga útil de 200 bytes
r["e1_tr"] = es(afdx.trama(200), 0) + " bytes"
r["e1_li"] = es(afdx.en_linea(afdx.trama(200)), 0) + " bytes"
r["e1_t"] = us(afdx.t_trama(afdx.trama(200)), 2)
r["e1_t10"] = us(afdx.t_trama(afdx.trama(200), 10e6), 1)
r["e1_jit10"] = us(afdx.jitter_es([afdx.trama(200)], 10e6), 1)
# e2: Lmax 500 bytes, BAG 4 ms
r["e2_bw"] = kbit(afdx.ancho_vl(500, 4))
r["e2_n"] = es(math.floor(0.5 * afdx.NBW / afdx.ancho_vl(500, 4)), 0)
# e3: cinco VL de 1518 bytes en un sistema final
r["e3_jit"] = us(afdx.jitter_es([1518] * 5))
r["e3_jit3"] = us(afdx.jitter_es([1518] * 3))
# e5: tres flujos (en bits y bit/s) con latencia 16 µs
f5 = [(12000, 1.5e6), (4000, 2e6), (1600, 0.8e6)]
d5, s5 = afdx.cota_puerto(f5, 16e-6)
r["e5_d"] = us(d5, 2)
r["e5_sumr"] = es(sum(x for _, x in f5) / 1e6, 1) + " Mbit/s"
r["e5_sal"] = ", ".join(es(b, 0) for b in s5) + " bits"
# e7: VL13 con BAG de 8 ms
red = lab.cargar()
for v in red["enlaces_virtuales"]:
    if v["vl"] == "VL13":
        v["bag_ms"] = 8
c7, _ = lab.cotas(red)
r["e7_vl05_fcc1"] = es(1e6 * c7[("VL05", "FCC1")], 1) + " µs"
r["e7_max"] = es(1e6 * max(c7.values()), 1) + " µs"
r["e7_vl13_du1"] = es(1e6 * c7[("VL13", "DU1")], 1) + " µs"
for v in red["enlaces_virtuales"]:
    if v["vl"] == "VL13":
        v["util"], v["lmax"] = 400, afdx.trama(400)
c7b, _ = lab.cotas(red)
r["e7b_vl05_fcc1"] = es(1e6 * c7b[("VL05", "FCC1")], 1) + " µs"
r["e7b_vl13_du1"] = es(1e6 * c7b[("VL13", "DU1")], 1) + " µs"
r["e7b_max"] = es(1e6 * max(c7b.values()), 1) + " µs"
r["e7_bw13"] = kbit(afdx.ancho_vl(afdx.trama(1471), 8))
# e8: suma de retardos de puerto de VL08 (DU1 -> FMS)
r["e8_es"] = es(rp["ES-DU1"], 1) + " µs"
r["e8_sw"] = es(rp["SW2-FMS"], 1) + " µs"
print(json.dumps(r, ensure_ascii=False, indent=1))
