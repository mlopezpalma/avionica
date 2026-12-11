"""Capítulo 1 — cifras de «Qué es la aviónica».

Calcula con la biblioteca del libro (avionica/) y con el laboratorio
laboratorios/01_arquitectura.py. Imprime un único JSON {clave: texto}.
Las flotas, tasas de fallo y la cabina son hipotéticas o didácticas;
las constantes de ARINC 429 y de AMC 25.1309 están verificadas en
investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import arquitectura as A  # noqa: E402
from avionica import seguridad as S  # noqa: E402
from avionica.formato import es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab01", RAIZ / "laboratorios" / "01_arquitectura.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}

# --- ARINC 429 ----------------------------------------------------------
for k, v in (("alta", A.A429_ALTA), ("baja", A.A429_BAJA)):
    r[f"a429_{k}"] = es(v / 1000, 1 if v % 1000 else 0) + " kbit/s"
    r[f"a429_{k}_pal"] = es(A.palabras_max(v), 0) + " palabras/s"
    r[f"a429_{k}_t"] = es(1000 * (A.BITS_PALABRA + A.HUECO) / v, 2) + " ms"
r["a429_alta_sin_hueco"] = es(A.A429_ALTA / A.BITS_PALABRA, 0) \
    + " palabras/s"
r["ia_sobre"] = pc((A.BITS_PALABRA + A.HUECO) / A.BITS_PALABRA - 1, 1)
r["a429_alta_bit"] = es(1e6 / A.A429_ALTA, 0) + " µs"
r["a429_baja_bit"] = es(1e6 / A.A429_BAJA, 0) + " µs"
r["afdx_veces"] = es(A.AFDX / A.A429_ALTA, 0)

# --- de dónde sale 10⁻⁹ (AMC 25.1309) -----------------------------------
acc, frac, n_cond = 1e-6, 0.10, 100
r["amc_acc"] = pot(acc) + " por hora de vuelo"
r["amc_frac"] = pc(frac, 0)
r["amc_sist"] = pot(acc * frac) + " por hora de vuelo"
r["amc_ncond"] = es(n_cond, 0)
r["amc_cat"] = pot(acc * frac / n_cond) + " por hora de vuelo"

# flota hipotética
av, h, an = 1000, 3000, 25
horas = av * h * an
r["flota_av"] = es(av, 0)
r["flota_h"] = es(h, 0) + " h"
r["flota_an"] = es(an, 0)
r["flota_horas"] = pot(horas) + " h"
n1 = S.eventos_esperados(1e-9, av, h, an)
r["flota_n1"] = es(n1, 3)
r["flota_p1"] = pc(S.al_menos_uno(n1), 1)
r["flota_n100"] = es(n_cond * n1, 1)
r["flota_mayor"] = es(S.eventos_esperados(1e-5, av, h, an), 0)
r["flota_mayor_anio"] = es(S.eventos_esperados(1e-5, av, h, 1), 0)
r["flota_mayor_dia"] = es(S.eventos_esperados(1e-5, av, h, 1) / 365, 2)

# --- laboratorio ---------------------------------------------------------
res = lab.ejecutar()
fe, mo = res["federada"], res["modular"]
r["lab_margen"] = pc(res["margen"], 0)
r["lab_equipos"] = es(mo["equipos"], 0)
r["lab_emisores"] = es(len(fe["filas"]), 0)
r["lab_pares"] = es(fe["pares"], 0)
r["lab_entradas"] = es(fe["entradas"], 0)
r["lab_enlaces"] = es(mo["enlaces"], 0)
r["lab_pal"] = es(fe["palabras_s"], 0) + " palabras/s"
r["lab_kbit"] = es(mo["bits_s"] / 1000, 1) + " kbit/s"
r["lab_ocup"] = pc(mo["ocupacion"], 3)
r["lab_n_alta"] = es(sum(f["velocidad"] == A.A429_ALTA
                         for f in fe["filas"]), 0)
for f in fe["filas"]:
    k = f["equipo"].lower()
    r[f"lab_{k}_pal"] = es(f["palabras_s"], 0) + " palabras/s"
    r[f"lab_{k}_carga"] = pc(f["carga"], 1)
    r[f"lab_{k}_rx"] = es(f["receptores"], 0)
adc = next(f for f in fe["filas"] if f["equipo"] == "ADC")
r["lab_adc_umbral"] = es(res["margen"] * A.palabras_max(A.A429_BAJA), 0) \
    + " palabras/s"

# redundancia (tasa hipotética)
r["red_lam"] = pot(res["lam"]) + " por hora"
r["red_t"] = es(res["t"], 0) + " h"
r["red_beta"] = pc(res["beta"], 0)
for n, v in res["redundancia"].items():
    r[f"red_{n}_sin"] = pot(v["sin_cc"])
    r[f"red_{n}_con"] = pot(v["con_cc"])

# --- malla completa frente a red conmutada -----------------------------
for n in (10, 20, 40, 100):
    r[f"malla_{n}_pares"] = es(A.malla_429(n), 0)
    r[f"malla_{n}_entradas"] = es(n * (n - 1), 0)
    r[f"malla_{n}_afdx"] = es(A.enlaces_afdx(n), 0)

# --- soluciones de los ejercicios del texto ------------------------------
# e3: un emisor con 12 parámetros a 50 Hz y 20 a 5 Hz
w3 = 12 * 50 + 20 * 5
r["e3_pal"] = es(w3, 0) + " palabras/s"
r["e3_baja"] = pc(w3 / A.palabras_max(A.A429_BAJA), 0)
r["e3_alta"] = pc(w3 / A.palabras_max(A.A429_ALTA), 1)
# e4: flota de 400 aviones, 2500 h/año, 20 años; condición mayor y cat.
h4 = 400 * 2500 * 20
r["e4_horas"] = pot(h4) + " h"
r["e4_cat"] = es(S.eventos_esperados(1e-9, 400, 2500, 20), 3)
r["e4_cat_p"] = pc(S.al_menos_uno(S.eventos_esperados(1e-9, 400, 2500,
                                                       20)), 1)
r["e4_peli"] = es(S.eventos_esperados(1e-7, 400, 2500, 20), 1)
r["e4_mayor"] = es(S.eventos_esperados(1e-5, 400, 2500, 20), 0)
# e5: dos canales, lam 2e-4/h, vuelo 5 h, beta 0, 1 % y 5 %
for b in (0.0, 0.01, 0.05):
    p = S.por_hora(S.p_perdida(2e-4, 5, 2, b), 5)
    r[f"e5_b{int(b * 100)}"] = pot(p)
r["e5_suelo"] = pot(0.05 * 2e-4)
r["e5_1canal"] = pot(S.por_hora(S.p_perdida(2e-4, 5, 1), 5))
# e6: malla de 15 equipos
r["e6_pares"] = es(A.malla_429(15), 0)
r["e6_entradas"] = es(15 * 14, 0)
r["e6_afdx"] = es(A.enlaces_afdx(15), 0)
r["e6_pares30"] = es(A.malla_429(30), 0)
r["e6_entradas30"] = es(30 * 29, 0)
r["e6_afdx30"] = es(A.enlaces_afdx(30), 0)
r["e6_coc15"] = es(15 * 14 / A.enlaces_afdx(15), 1)
r["e6_coc30"] = es(30 * 29 / A.enlaces_afdx(30), 1)
# e8: margen 30 % en el laboratorio
r8 = lab.ejecutar(margen=0.3)
r["e8_n_alta"] = es(sum(f["velocidad"] == A.A429_ALTA
                        for f in r8["federada"]["filas"]), 0)
r["e8_cambian"] = ", ".join(
    f["equipo"] for f, g in zip(r8["federada"]["filas"], fe["filas"])
    if f["velocidad"] != g["velocidad"])
r["e8_todos"] = "sí" if r8["federada"]["todos_caben"] else "no"
# e9: tres canales con beta 1 % frente a dos canales disimilares (beta 0,1 %)
r["e9_tres"] = pot(S.por_hora(S.p_perdida(1e-4, 2, 3, 0.01), 2))
r["e9_dos_dis"] = pot(S.por_hora(S.p_perdida(1e-4, 2, 2, 0.001), 2))
r["e9_beta_max"] = pc(1e-9 / 1e-4, 3)

# e10: segundo ADC igual al primero y un monitor de salud (HUMS) que
# escucha a todos los emisores
cab = A.cargar_cabina()
adc1 = next(e for e in cab["emisores"] if e["equipo"] == "ADC")
cab["emisores"].append(dict(adc1, equipo="ADC2"))
cab["equipos"] += ["ADC2", "HUMS"]
for e in cab["emisores"]:
    e["receptores"] = e["receptores"] + ["HUMS"]
f10 = lab.federada(cab, 0.5)
m10 = lab.modular(cab)
r["e10_pares"] = es(f10["pares"], 0)
r["e10_entradas"] = es(f10["entradas"], 0)
r["e10_enlaces"] = es(m10["enlaces"], 0)
r["e10_max_rx"] = es(max(x["receptores"] for x in f10["filas"]), 0)
r["e10_d_enlaces"] = es(m10["enlaces"] - mo["enlaces"], 0)
r["e10_d_entradas"] = es(f10["entradas"] - fe["entradas"], 0)

print(json.dumps(r, ensure_ascii=False, indent=1))
