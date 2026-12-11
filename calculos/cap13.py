"""Capítulo 13 — cifras de «Buses I» (ARINC 429, MIL-STD-1553 y CAN).

Calcula con avionica/a429.py, m1553.py, can.py y el laboratorio
laboratorios/13_a429.py. Imprime un único JSON {clave: texto}.
Las etiquetas, escalas, vuelos y buses de los ejemplos son didácticos.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import a429  # noqa: E402
from avionica import arquitectura as A  # noqa: E402
from avionica import can  # noqa: E402
from avionica import m1553 as M  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab13", RAIZ / "laboratorios" / "13_a429.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def hx(w):
    return f"{w:08X}"


# --- ARINC 429: tiempos ----------------------------------------------------
r["bit_alta"] = es(1e6 / A.A429_ALTA, 0) + " µs"
r["bit_baja"] = es(1e6 / A.A429_BAJA, 0) + " µs"
r["pal_alta"] = es(1e6 * 36 / A.A429_ALTA, 0) + " µs"
r["pal_baja"] = es(1e6 * 36 / A.A429_BAJA, 0) + " µs"
r["cap_alta"] = es(A.palabras_max(A.A429_ALTA), 0) + " palabras/s"

# --- ejemplo de BNR: altitud de 12 000 ft --------------------------------
w_alt = a429.codificar_bnr(12000, "203", 131072, 17)
c = a429.campos(w_alt)
r["alt_res"] = es(a429.resolucion(131072, 17), 0) + " ft"
r["alt_hex"] = hx(w_alt)
r["alt_etq_bits"] = f"{a429.invertir8(a429.etiqueta('203')):08b}"
r["alt_etq_dec"] = es(a429.etiqueta("203"), 0)
r["alt_datos"] = es(c["datos"], 0)
r["alt_n"] = es(c["datos"] >> 1, 0)
r["alt_unos"] = es(bin(w_alt & 0x7FFF_FFFF).count("1"), 0)
r["alt_max"] = es(131072 - a429.resolucion(131072, 17), 0) + " ft"
# velocidad calibrada y ángulo de ataque
r["cas_res"] = es(a429.resolucion(1024, 14), 4) + " kt"
w_cas = a429.codificar_bnr(280.3, "206", 1024, 14)
r["cas_dec"] = es(a429.decodificar_bnr(w_cas, 1024, 14), 4) + " kt"
r["cas_err"] = es(abs(a429.decodificar_bnr(w_cas, 1024, 14) - 280.3), 4) \
    + " kt"
r["aoa_res"] = es(a429.resolucion(180, 12), 4) + "°"
w_neg = a429.codificar_bnr(-3.2, "221", 180, 12)
r["neg_hex"] = hx(w_neg)
r["neg_dec"] = es(a429.decodificar_bnr(w_neg, 180, 12), 3) + "°"
# BCD: 1013,2 hPa
w_bcd = a429.codificar_bcd(1013.2, "235", 0.1, 5)
r["bcd_hex"] = hx(w_bcd)
r["bcd_campo"] = f"{a429.campos(w_bcd)['datos']:019b}"
r["bcd_dec"] = es(a429.decodificar_bcd(w_bcd, 0.1, 5), 1) + " hPa"

# --- el modo de fallo del QF72, con la tabla didáctica ----------------------
res = lab.ejecutar()
w_mez = res["fallos"]["w_bnr_aoa"]
r["mez_hex"] = hx(w_mez)
r["mez_aoa"] = es(a429.decodificar_bnr(w_mez, 180, 12), 2) + "°"
r["mez_paridad"] = "correcta" if a429.campos(w_mez)["paridad_ok"] \
    else "incorrecta"

# --- laboratorio -------------------------------------------------------------
r["lab_pal"] = es(res["palabras"], 0) + " palabras/s"
r["lab_carga_alta"] = pc(res["carga_alta"], 1)
r["lab_carga_baja"] = pc(res["carga_baja"], 1)
r["lab_iguales"] = es(res["iguales"], 0)
r["lab_alarmas"] = es(len(res["alarmas"]), 0)
r["lab_rafaga"] = es(res["duracion_rafaga"] * 1000, 2) + " ms"
al = {f["alarma"]: f for f in res["alarmas"]}
r["lab_salto_n"] = es(al["salto de ángulo de ataque"]["n"], 0)
r["lab_paridad_n"] = es(al["paridad"]["n"], 0)
for s in (1, 2, 3, 4, 5):
    x = lab.ejecutar(ruido=s)
    r[f"ruido{s}_rx"] = es(x["recibidas"], 0)
    r[f"ruido{s}_ok"] = es(x["iguales"], 0)
    r[f"ruido{s}_al"] = es(len(x["alarmas"]), 0)
r["snr3"] = es(20 * math.log10(a429.V_DIF / 3), 1) + " dB"
# edad del dato: 16 Hz detrás de todas las palabras de un segundo
r["edad16"] = es(1000 * a429.edad_max(16, res["palabras"]), 1) + " ms"
r["edad16_cola"] = es(1000 * res["palabras"] * 36 / A.A429_ALTA, 2) + " ms"

# --- paridad: errores dobles --------------------------------------------------
for p in (1e-5, 1e-3):
    k = f"{p:.0e}".replace("-0", "m")
    r[f"par_{k}"] = pot(math.comb(32, 2) * p ** 2 * (1 - p) ** 30)
    r[f"par1_{k}"] = pot(32 * p * (1 - p) ** 31)
r["par_comb"] = es(math.comb(32, 2), 0)

# --- MIL-STD-1553 --------------------------------------------------------------
r["m_tpal"] = es(M.T_PALABRA * 1e6, 0) + " µs"
for n in (1, 4, 32):
    r[f"m_bcrt{n}"] = es(M.mensaje(n) * 1e6, 0) + " µs"
    r[f"m_ef{n}"] = pc(M.eficiencia(n), 0)
r["m_rtrt32"] = es(M.mensaje(32, "RT-RT") * 1e6, 0) + " µs"
r["m_ef_rtrt32"] = pc(M.eficiencia(32, "RT-RT"), 0)
r["m_bcrt4_min"] = es(M.mensaje(4, resp=M.RESP_MIN) * 1e6, 0) + " µs"
# plan de un bus didáctico: 12 mensajes de 4 palabras a 50 Hz, 6 de
# 32 a 10 Hz y 3 transferencias RT-RT de 8 palabras a 25 Hz
plan = [(4, "BC-RT", 12 * 50), (32, "RT-BC", 6 * 10), (8, "RT-RT", 3 * 25)]
r["m_plan_carga"] = pc(M.carga(plan, 1.0), 1)
r["m_plan_men"] = es(sum(k for _, _, k in plan), 0) + " mensajes/s"
r["m_marco_menor"] = es(1000 / 50, 0) + " ms"
r["m_marco_mayor"] = es(1000 / 10, 0) + " ms"
peor = (12 * M.mensaje(4) + 6 * M.mensaje(32, "RT-BC")
        + 3 * M.mensaje(8, "RT-RT"))
r["m_peor_menor"] = es(peor * 1000, 2) + " ms"
r["m_peor_menor_pc"] = pc(peor / 0.020, 0)

# --- CAN ---------------------------------------------------------------------
for idb in (11, 29):
    r[f"can{idb}_8"] = es(can.bits_trama(8, idb), 0) + " bits"
    r[f"can{idb}_8nom"] = es(can.bits_trama(8, idb, peor=False), 0) \
        + " bits"
    r[f"can{idb}_0"] = es(can.bits_trama(0, idb), 0) + " bits"
r["can29_ef"] = pc(64 / can.bits_trama(8, 29), 0)
r["can29_t500"] = es(can.tiempo_trama(8, 500e3) * 1e6, 0) + " µs"
# bus didáctico de una avioneta (inventado), 500 kbit/s, 29 bits
MENS = [(8, 0.010), (8, 0.010), (6, 0.020), (8, 0.025), (4, 0.050),
        (8, 0.100), (8, 0.100), (2, 0.500)]
r["can_carga"] = pc(can.carga(MENS, 500e3), 1)
for i in (0, 3, 7):
    r[f"can_r{i}"] = es(can.respuesta(MENS, i, 500e3) * 1e3, 3) + " ms"
r["can_r7_per"] = es(MENS[7][1] * 1000, 0) + " ms"
r["can_carga_125"] = pc(can.carga(MENS, 125e3), 0)
r["can_r7_125"] = "no cumple" if can.respuesta(MENS, 7, 125e3) is None \
    else es(can.respuesta(MENS, 7, 125e3) * 1e3, 2) + " ms"

# --- soluciones de ejercicios ---------------------------------------------------
# e1: decodificar 0xE17700C1 (altitud, rango 131072 ft, 17 bits)
r["e1_valor"] = es(a429.decodificar_bnr(w_alt, 131072, 17), 0) + " ft"
# e2: velocidad 300,03 kt con rango 1024 y 14 bits
w2 = a429.codificar_bnr(300.03, "206", 1024, 14)
r["e2_dec"] = es(a429.decodificar_bnr(w2, 1024, 14), 4) + " kt"
r["e2_err"] = es(abs(a429.decodificar_bnr(w2, 1024, 14) - 300.03), 4) \
    + " kt"
r["e2_max"] = es(1024 - a429.resolucion(1024, 14), 4) + " kt"
# e2 c): 1100 kt en un codificador que da la vuelta (15 bits con signo)
n2 = round(1100 / a429.resolucion(1024, 14))
n2v = (n2 + 2 ** 14) % 2 ** 15 - 2 ** 14
r["e2_vuelta"] = es(n2v * a429.resolucion(1024, 14), 1) + " kt"
# e3: 1553
r["e3_rt_bc4"] = es(M.mensaje(4, "RT-BC") * 1e6, 0) + " µs"
# e5: −12,3° con rango 180 y 12 bits, etiqueta 324 (didáctica)
w5 = a429.codificar_bnr(-12.3, "324", 180, 12)
r["e5_hex"] = hx(w5)
r["e5_dec"] = es(a429.decodificar_bnr(w5, 180, 12), 4) + "°"
r["e5_n"] = es(round(-12.3 / a429.resolucion(180, 12)), 0)
r["e5_c2"] = f"{round(-12.3 / a429.resolucion(180, 12)) & 0x1FFF:013b}"
# e6: 987,6 hPa en BCD
w6 = a429.codificar_bcd(987.6, "235", 0.1, 5)
r["e6_hex"] = hx(w6)
r["e6_campo"] = f"{a429.campos(w6)['datos']:019b}"
r["e6_max"] = es(79999 * 0.1, 1) + " hPa"
# e8 c): errores dobles no detectados en una hora a 2500 palabras/s
r["e8_hora"] = es(2500 * 3600 * math.comb(32, 2) * 1e-10
                  * (1 - 1e-5) ** 30, 2)
# e9: plan 1553 de un helicóptero: 20 mensajes de 2 palabras a 100 Hz
#     y 4 de 32 a 20 Hz
p9 = [(2, "BC-RT", 20 * 100), (32, "BC-RT", 4 * 20)]
r["e9_carga"] = pc(M.carga(p9, 1.0), 1)
r["e9_carga_agrup"] = pc(
    M.carga([(32, "BC-RT", 100), (8, "BC-RT", 100), (32, "BC-RT", 80)],
            1.0), 1)
# e10: salto legítimo del ángulo de ataque a 10 °/s en 1/16 s
r["e10_salto"] = es(10 / 16, 3) + "°"
print(json.dumps(r, ensure_ascii=False, indent=1))
