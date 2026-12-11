"""Capítulo 20 — cifras de «Mantenimiento y datos de vuelo».

Usa avionica/datos_vuelo.py y laboratorios/20_excedencias.py. Imprime
un único JSON {clave: texto}. El registro de vuelo, la flota, las
retiradas de equipos, los márgenes de motor y los costes son
INVENTADOS; los criterios de aproximación estabilizada son los de la
FSF (ALAR, nota 7.1) y las duraciones de registradores, las del
Reglamento (UE) 2015/2338 (investigacion/fuentes-verificadas.md).
"""
import datetime as dt
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import datos_vuelo as F  # noqa: E402
from avionica.formato import cifras, es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab20", RAIZ / "laboratorios" / "20_excedencias.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def num(x):
    """Cifra legible: decimal entre 0,01 y 1000; potencia fuera."""
    return cifras(x) if 0.01 <= abs(x) < 1000 else pot(x)


# --- AF447: cuánto tardaron en aparecer los registradores ------------
d = (dt.date(2011, 5, 1) - dt.date(2009, 6, 1)).days
r["af_dias"] = es(d, 0) + " días"
r["af_meses"] = es(d / 30.44, 0) + " meses"

# --- capacidad de un registrador ARINC 717 ----------------------------
for w in (64, 256, 1024):
    b = F.capacidad_registro(w, 12, 25)
    r[f"cap_{w}_bit"] = es(w * 12, 0) + " bit/s"
    r[f"cap_{w}_mb"] = es(b / 8 / 1e6, 1) + " MB"
# audio de cabina: 4 canales a 16 kbit/s (hipótesis de compresión)
b_cvr = 4 * 16000 * 25 * 3600
r["cvr_gb"] = es(b_cvr / 8 / 1e9, 2) + " GB"
r["cvr_2h_mb"] = es(4 * 16000 * 2 * 3600 / 8 / 1e6, 0) + " MB"

# --- laboratorio -------------------------------------------------------
res = lab.ejecutar()
reg = F.registro_didactico()
r["reg_dur"] = es(reg["t"][-1], 0) + " s"
r["reg_n"] = es(len(reg["t"]), 0)
r["reg_fs"] = es(F.FS, 0) + " Hz"
r["vref"] = es(F.VREF, 0) + " kt"
r["vref20"] = es(F.VREF + 20, 0) + " kt"
r["toma_t"] = es(res["t_toma"], 1) + " s"
con, sin = res["con_persistencia"], res["sin_persistencia"]
r["lab_n_con"] = es(len(con), 0)
r["lab_n_sin"] = es(len(sin), 0)
for e in con:
    k = "va" if e["regla"] == "velocidad alta" else "df"
    r[f"lab_{k}_t"] = es(e["inicio"], 1) + " s"
    r[f"lab_{k}_dur"] = es(e["duracion"], 2) + " s"
    r[f"lab_{k}_alt"] = es(e["altura"], 0) + " ft"
    unidad = " kt" if k == "va" else " ft/min"
    r[f"lab_{k}_pico"] = es(e["pico"], 0) + unidad
pico_c = [e for e in sin if e["regla"] == "descenso fuerte"
          and e["duracion"] < 2]
r["lab_c_dur"] = es(pico_c[0]["duracion"], 1) + " s"
r["lab_c_alt"] = es(pico_c[0]["altura"], 0) + " ft"
r["lab_c_pico"] = es(pico_c[0]["pico"], 0) + " ft/min"
r["lab_ruido_va"] = es(sum(e["regla"] == "velocidad alta"
                           for e in sin) - 1, 0)
r["lab_nz_reg"] = es(res["nz_max_registrado"], 2) + " g"
r["nz_real"] = es(1.9, 1) + " g"
for p in res["picos"]:
    r[f"pico_{p['fs']}_min"] = es(p["min"], 2) + " g"
# persistencia de 1 s y techo de 500 ft (ejercicios 6 y 7)
r["e6_n1"] = es(len(lab.detectar(reg, 1.0)), 0)
r["e6_n05"] = es(len(lab.detectar(reg, 0.5)), 0)
r["e6_n0125"] = es(len(lab.detectar(reg, 0.125)), 0)
r["e7_n"] = es(len(lab.detectar(reg, 2.0, 500.0)), 0)
r["e7_lista"] = ", ".join(e["regla"] for e in lab.detectar(reg, 2.0,
                                                             500.0)) or "ninguno"
r["e7_n2500"] = es(len(lab.detectar(reg, 2.0, 2500.0)), 0)

# --- falsas alarmas del ruido ------------------------------------------
fa = res["falsas_alarmas"]
r["fa_sigma"] = es(100, 0) + " ft/min"
r["fa_margen"] = es(240, 0) + " ft/min"
r["fa_q"] = pot(F.q_gauss(240, 100))
for a in fa:
    k = a["k"]
    r[f"fa_k{k}_t"] = num(a["teoria"]) + " por hora"
    r[f"fa_k{k}_s"] = (es(a["simulacion"], 1) + " por hora"
                       if a["simulacion"] else "ninguna")
r["fa_horas_sim"] = es(20, 0) + " h"
# en el registro: σ = 60 ft/min, margen 240 (4σ)
r["reg_q"] = pot(F.q_gauss(240, 60))
r["reg_fa1"] = cifras(F.falsas_alarmas_hora(240, 60, 8, 1)) + " por hora"
r["reg_fa16"] = pot(F.falsas_alarmas_hora(240, 60, 8, 16)) + " por hora"
# flota inventada: 40 aviones, 6 aproximaciones al día, 4 min bajo 1000 ft
horas_dia = 40 * 6 * 4 / 60
r["flota_h_dia"] = es(horas_dia, 0) + " h"
r["flota_fa1"] = es(horas_dia * fa[0]["teoria"], 0)
r["flota_fa2"] = es(horas_dia * fa[1]["teoria"], 0)
r["flota_fa3"] = cifras(horas_dia * fa[2]["teoria"])

# --- eventos cortos ----------------------------------------------------
r["pd_1s_k16"] = pc(F.p_detectar(1.0, 8, 16), 0)
r["pd_1s_k8"] = pc(F.p_detectar(1.0, 8, 8), 0)
r["pd_03_4_2"] = pc(F.p_detectar(0.3, 4, 2), 0)

# --- fiabilidad: retiradas de una LRU (flota inventada) ---------------
h_flota = 40 * 3000 * 5 * 2          # 40 aviones, 2 LRU, 5 años
fi = F.fiabilidad(h_flota, 300, 120)
r["fi_horas"] = es(h_flota, 0) + " h"
r["fi_mtbur"] = es(fi["mtbur"], 0) + " h"
r["fi_mtbf"] = es(fi["mtbf"], 0) + " h"
r["fi_nff"] = pc(fi["nff"], 0)
r["fi_coste"] = es((300 - 120) * 4500, 0) + " €"

# --- tendencia del margen de temperatura de gases (inventado) -------
ciclos, margen = F.margen_egt_didactico()
tn = F.tendencia(ciclos, margen, 15.0)
r["egt_pend"] = es(tn["pendiente"] * 1000, 1) + " °C cada 1000 ciclos"
r["egt_ord"] = es(tn["ordenada"], 1) + " °C"
r["egt_s"] = es(tn["s"], 1) + " °C"
r["egt_cruce"] = es(round(tn["cruce"], -2), 0) + " ciclos"
r["egt_faltan"] = es(round(tn["cruce"] - ciclos[-1], -2), 0) + " ciclos"
r["egt_inc"] = es(round(2 * tn["s"] / abs(tn["pendiente"]), -2), 0) \
    + " ciclos"
r["egt_lim"] = es(15, 0) + " °C"

# --- soluciones de los ejercicios --------------------------------------
# e2: 40 aviones, 2 LRU, 3000 h/año, 3 años; 96 retiradas, 36 fallos
f2 = F.fiabilidad(40 * 2 * 3000 * 3, 96, 36)
r["e2_horas"] = es(40 * 2 * 3000 * 3, 0) + " h"
r["e2_mtbur"] = es(f2["mtbur"], 0) + " h"
r["e2_mtbf"] = es(f2["mtbf"], 0) + " h"
r["e2_nff"] = pc(f2["nff"], 1)
# e3: 256 y 1024 palabras/s de 12 bits durante 25 h
for w in (256, 1024):
    b = F.capacidad_registro(w, 12, 25)
    r[f"e3_{w}_bit"] = pot(b, 3) + " bit"
    r[f"e3_{w}_mb"] = es(b / 8 / 1e6, 1) + " MB"
# e4: suceso de 0,6 s, persistencia de 3 muestras, a 4 y 8 Hz
r["e4_4"] = pc(F.p_detectar(0.6, 4, 3), 0)
r["e4_8"] = pc(F.p_detectar(0.6, 8, 3), 0)
r["e4_n4"] = es(0.6 * 4, 1)
r["e4_n8"] = es(0.6 * 8, 1)
# e5: σ = 80 ft/min, margen 200, 8 Hz, k = 1, 2, 4
r["e5_q"] = pot(F.q_gauss(200, 80))
for k in (1, 2, 4):
    r[f"e5_k{k}"] = num(F.falsas_alarmas_hora(200, 80, 8, k))
# e8: margen de EGT 52, 49, 45, 43, 39 °C a 0..2000 ciclos; límite 20
t8 = F.tendencia([0, 500, 1000, 1500, 2000], [52, 49, 45, 43, 39], 20)
r["e8_pend"] = es(t8["pendiente"] * 1000, 1) + " °C cada 1000 ciclos"
r["e8_ord"] = es(t8["ordenada"], 1) + " °C"
r["e8_cruce"] = es(t8["cruce"], 0) + " ciclos"
r["e8_s"] = es(t8["s"], 2) + " °C"
# e10: frecuencia mínima para ver 1,9 g por encima de 1,8 g
fs10 = next(fs for fs in range(4, 200)
            if 1 + min(F.pico_muestreado(0, 0.12, 0.9, fs, f / 64 / fs)
                       for f in range(64)) >= 1.8)
r["e10_fs"] = es(fs10, 0) + " Hz"
r["e10_min16"] = r["pico_16_min"]
r["e10_min32"] = r["pico_32_min"]
# e12: vibración: media 2,0, σ 0,25 (sano); con fallo, media 3,0
for u in (2.5, 2.75):
    r[f"e12_fa_{int(u * 100)}"] = pot(F.q_gauss(u - 2.0, 0.25))
    r[f"e12_pd_{int(u * 100)}"] = pc(1 - F.q_gauss(3.0 - u, 0.25), 1)

print(json.dumps(r, ensure_ascii=False, indent=1))
