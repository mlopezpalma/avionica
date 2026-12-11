"""Capítulo 10 — cifras de «Comunicaciones aeronáuticas».

Calcula con avionica/comunicaciones.py y con el laboratorio
laboratorios/10_enlace_vhf.py. Imprime un único JSON {clave: texto}.
Potencias, ganancias, figuras de ruido y desvíos de portadora son
hipotéticos; la banda, la separación de canales y las velocidades de
ACARS y VDL modo 2 están en investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import comunicaciones as K  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab10", RAIZ / "laboratorios" / "10_enlace_vhf.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
km = lambda x: es(x, 0) + " km"           # noqa: E731
db = lambda x, d=1: es(x, d) + " dB"      # noqa: E731

# --- canales -------------------------------------------------------------
r["c25"] = es(K.n_canales(K.SEP_25), 0)
r["c833"] = es(K.n_canales(K.SEP_833), 0)
r["c_mult"] = es(K.n_canales(K.SEP_833) / K.n_canales(K.SEP_25), 0)
r["ruido_833"] = db(10 * math.log10(25 / (25 / 3)))

# --- longitudes de onda --------------------------------------------------
for clave, f in (("vhf", 125e6), ("hf3", 3e6), ("hf22", 22e6),
                 ("sat", 1.6e9)):
    lam = K.C / f
    r[f"lam_{clave}"] = es(lam, 2 if lam < 10 else 0) + " m"
r["cuarto_vhf"] = es(K.C / 125e6 / 4 * 100, 0) + " cm"

# --- laboratorio ---------------------------------------------------------
res = lab.ejecutar()
hip = res["hipotesis"]
r["lab_pt"] = es(hip["pt_w"], 0) + " W"
r["lab_ht"] = es(hip["h_tierra_m"], 0) + " m"
r["lab_nf"] = db(hip["nf_db"], 0)
r["lab_f"] = es(hip["f_hz"] / 1e6, 0) + " MHz"
for f in res["alcance"]:
    h = int(f["alt_m"])
    r[f"hor_{h}"] = km(f["horizonte_km"])
    r[f"snr_{h}"] = db(f["snr_db"], 0)
    r[f"pr_{h}"] = es(f["pr_dbm"], 0) + " dBm"
    r[f"fspl_{h}"] = db(f["fspl_db"], 0)
r["ruido_dbm"] = es(K.ruido_dbm(hip["b_hz"], hip["nf_db"]), 0) + " dBm"
r["hor_11000_k1"] = km(K.horizonte_km(11000, 20, k=1.0))
r["hor_aire"] = km(K.horizonte_km(10668, 10668))
la = res["latido"]
r["lat_df"] = es(la[0]["df_hz"], 0) + " Hz"
r["lat_pico"] = es(la[0]["pico_hz"], 0) + " Hz"
r["lat_db"] = db(la[0]["latido_db"])
r["lat_db_debil"] = db(la[1]["latido_db"])
r["lat_a2_debil"] = pc(la[1]["a2"], 0)
r["lat_a2_debil_db"] = db(20 * math.log10(la[1]["a2"]), 0)
r["lat_pico_debil"] = es(la[1]["pico_hz"], 0) + " Hz"
s = res["satelite"]
r["geo_km"] = km(s["geo_km"])
r["geo_d"] = km(s["d_geo_km"])
r["geo_ms"] = es(s["geo_ms"], 0) + " ms"
r["geo_ida_vuelta"] = es(2 * s["geo_ms"], 0) + " ms"
r["leo_h"] = km(hip["h_leo_km"])
r["leo_d"] = km(s["d_leo_km"])
r["leo_ms"] = es(s["leo_ms"], 0) + " ms"
r["sat_elev"] = es(hip["elev_grados"], 0) + "°"
r["vhf_ms"] = es(K.retardo_ms(450), 1) + " ms"
d = res["datos"]
r["msg_car"] = es(d["car"], 0)
r["acars_s"] = es(d["acars_s"], 2) + " s"
r["vdl2_ms"] = es(1000 * d["vdl2_s"], 0) + " ms"
r["vdl2_veces"] = es(lab.VDL2_BIT_S / lab.ACARS_BIT_S, 1)

# --- ejemplos del texto --------------------------------------------------
# Ej. 2: balance a 300 km, 10 W, 130 MHz, NF 8 dB, canales de 8,33 y 25
b833 = K.balance(10, 300e3, 130e6, nf_db=8, b_hz=8333)
b25 = K.balance(10, 300e3, 130e6, nf_db=8, b_hz=25000)
r["ej2_fspl"] = db(b833["fspl_db"])
r["ej2_pt"] = es(b833["pt_dbm"], 0) + " dBm"
r["ej2_pr"] = es(b833["pr_dbm"], 1) + " dBm"
r["ej2_n833"] = es(b833["ruido_dbm"], 1) + " dBm"
r["ej2_snr833"] = db(b833["snr_db"])
r["ej2_snr25"] = db(b25["snr_db"])
# 6 dB más de pérdida: el doble de distancia
r["ej2_doble"] = db(K.fspl_db(600e3, 130e6) - K.fspl_db(300e3, 130e6))

# --- ejercicios ----------------------------------------------------------
# e1: canales entre 118,000 y 121,975 MHz
n = round((121.975 - 118.0) / 0.025) + 1
r["e1_25"] = es(n, 0)
r["e1_833"] = es(3 * n, 0)
# e2: avión a 3000 m, antena a 30 m
r["e2_k43"] = km(K.horizonte_km(3000, 30))
r["e2_k1"] = km(K.horizonte_km(3000, 30, k=1.0))
r["e2_avion"] = km(K.horizonte_km(3000, 0))
r["e2_antena"] = km(K.horizonte_km(0, 30))
r["e2_antena60"] = km(K.horizonte_km(0, 60))
r["e2_k43_60"] = km(K.horizonte_km(3000, 60))
# e3: 150 caracteres
r["e3_acars"] = es(K.tiempo_mensaje_s(150, 2400), 2) + " s"
r["e3_vdl2"] = es(1000 * K.tiempo_mensaje_s(150, 31_500), 1) + " ms"
# e4: longitudes de onda y cuarto de onda
for f in (118, 137):
    lam = K.C / (f * 1e6)
    r[f"e4_lam{f}"] = es(lam, 2) + " m"
    r[f"e4_q{f}"] = es(100 * lam / 4, 0) + " cm"
# e5: Pt 5 W, 200 km, 120 MHz, NF 6 dB
b = K.balance(5, 200e3, 120e6, nf_db=6, b_hz=8333)
r["e5_fspl"] = db(b["fspl_db"])
r["e5_pr"] = es(b["pr_dbm"], 1) + " dBm"
r["e5_n"] = es(b["ruido_dbm"], 1) + " dBm"
r["e5_snr"] = db(b["snr_db"])
r["e5_hor"] = km(K.horizonte_km(10000, 10))
# e6: satélites
geo = K.altura_geo_km()
for el in (10, 90):
    dd = K.distancia_satelite_km(geo, el)
    r[f"e6_geo{el}_d"] = km(dd)
    r[f"e6_geo{el}_ms"] = es(2 * K.retardo_ms(dd), 0) + " ms"
dl = K.distancia_satelite_km(780, 90)
r["e6_leo_ms"] = es(2 * K.retardo_ms(dl), 1) + " ms"
# e7: modificar el laboratorio: df = 300 Hz, segunda emisora a 0,5
l7 = lab.latido(300.0, 0.5)
r["e7_pico"] = es(l7["pico_hz"], 0) + " Hz"
r["e7_db"] = db(l7["latido_db"])
# e9: dos estaciones que reutilizan un canal; aviones hasta FL450
h_max = 45000 * 0.3048
r["e9_hmax"] = es(h_max, 0) + " m"
r["e9_hor"] = km(K.horizonte_km(h_max, 20))
r["e9_aa"] = km(2 * K.horizonte_km(h_max, 0))

print(json.dumps(r, ensure_ascii=False, indent=1))
