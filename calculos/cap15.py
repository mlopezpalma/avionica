"""Capítulo 15 — cifras de «Aviónica modular integrada y software».

Calcula con avionica/particiones.py, avionica/mcdc.py y el laboratorio
laboratorios/15_mcdc.py. Imprime un único JSON {clave: texto}.
Las particiones, la función de vuelo y sus pruebas son inventadas.
"""
import importlib.util
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import mcdc  # noqa: E402
from avionica import particiones as P  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab15", RAIZ / "laboratorios" / "15_mcdc.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def ms(x, d=1):
    """Décimas de milisegundo -> texto en ms."""
    return es(x / 10, d) + " ms"


# --- plan de particiones (tiempos en décimas de ms) -----------------------
PART = [{"nombre": "mandos", "periodo": 250, "presupuesto": 50},
        {"nombre": "datos de aire", "periodo": 500, "presupuesto": 80},
        {"nombre": "pantallas", "periodo": 1000, "presupuesto": 200},
        {"nombre": "mantenimiento", "periodo": 2000, "presupuesto": 200}]
ven, mm = P.plan(PART)
r["p_mm"] = ms(mm, 0)
r["p_uso"] = pc(P.uso(PART), 0)
r["p_ventanas"] = es(len(ven), 0)
for p in PART:
    k = p["nombre"].split()[0]
    r[f"p_{k}_uso"] = pc(p["presupuesto"] / p["periodo"], 0)
    r[f"p_{k}_hueco"] = ms(P.hueco_max(ven, mm, p["nombre"]))
r["p_pant_resp15"] = ms(P.respuesta(ven, mm, "pantallas", 150))
r["p_pant_resp5"] = ms(P.respuesta(ven, mm, "pantallas", 50))
r["p_mandos_resp3"] = ms(P.respuesta(ven, mm, "mandos", 30))
r["p_libre"] = pc(1 - P.uso(PART), 0)
# con 0,2 ms de cambio de partición antes de cada ventana
ven2, _ = P.plan(PART, cambio=2)
r["p_cambio_uso"] = pc(sum(d for _, d, _ in ven2) / mm, 1)
r["p_cambio_n"] = es(len(ven2), 0)
# ejercicio 8: pantallas con 25 ms por cada 100 ms
PART8 = [dict(p) for p in PART]
PART8[2]["presupuesto"] = 250
ven8, _ = P.plan(PART8)
r["e8_resp15"] = ms(P.respuesta(ven8, mm, "pantallas", 150))
r["e8_uso"] = pc(P.uso(PART8), 0)
r["e8_hueco"] = ms(P.hueco_max(ven8, mm, "pantallas"))
# ejercicio 9: una partición nueva de 6 ms cada 50 ms
PART9 = PART + [{"nombre": "tráfico", "periodo": 500, "presupuesto": 60}]
ven9, _ = P.plan(PART9)
r["e9_uso"] = pc(P.uso(PART9), 0)
r["e9_trafico_hueco"] = ms(P.hueco_max(ven9, mm, "tráfico"))
r["e9_trafico_resp6"] = ms(P.respuesta(ven9, mm, "tráfico", 60))
r["e9_pant_resp15"] = ms(P.respuesta(ven9, mm, "pantallas", 150))
# ejercicio 5: tres particiones de 20/40/80 ms (en décimas de ms)
PART5 = [{"nombre": "A", "periodo": 200, "presupuesto": 40},
         {"nombre": "B", "periodo": 400, "presupuesto": 100},
         {"nombre": "C", "periodo": 800, "presupuesto": 200}]
ven5, mm5 = P.plan(PART5)
r["e5_mm"] = ms(mm5, 0)
r["e5_uso"] = pc(P.uso(PART5), 1)
r["e5_hueco_a"] = ms(P.hueco_max(ven5, mm5, "A"))
r["e5_hueco_c"] = ms(P.hueco_max(ven5, mm5, "C"))
r["e5_plan"] = "; ".join(f"{n} de {ms(i)} a {ms(i + d)}"
                         for i, d, n in ven5)

# --- MC/DC ---------------------------------------------------------------
for n in (4, 10, 20):
    r[f"n{n}_exh"] = es(2 ** n, 0)
    r[f"n{n}_mcdc"] = es(n + 1, 0)
res = lab.ejecutar()
nuevo = lab.ejecutar(con_caso_nuevo=True)
r["lab_casos"] = es(res["casos"], 0)
r["lab_sent"] = pc(res["sentencias"], 0)
r["lab_dec"] = "sí" if res["decision"] else "no"
r["lab_cond"] = "sí" if res["condicion"] else "no"
r["lab_mcdc"] = pc(res["mcdc"], 0)
r["lab_falta"] = ", ".join(res["sin_mcdc"])
r["lab_sug"] = ", ".join(str(c) for v in res["sugeridos"].values()
                         for c in v)
r["lab_req"] = ", ".join(res["requisitos_sin_prueba"])
r["lab_min"] = es(res["minimo"], 0)
r["lab2_mcdc"] = pc(nuevo["mcdc"], 0)
r["lab2_casos"] = es(nuevo["casos"], 0)
r["lab_un_caso_sent"] = pc(lab.sentencias(lab.dato_valido,
                                          [(1, 1, 1, 1)]), 0)


def d_e1(a, b, c):
    return a and (b or c)


m1 = mcdc.minimo_mcdc(d_e1, 3)
r["e1_min"] = es(len(m1), 0)
r["e1_casos"] = ", ".join(str(c) for c in m1)
r["e1_res"] = ", ".join("V" if d_e1(*c) else "F" for c in m1)


def d_e6(a, b, c, d):
    return (a and b) or (c and d)


m6 = mcdc.minimo_mcdc(d_e6, 4)
r["e6_min"] = es(len(m6), 0)
r["e6_casos"] = ", ".join(str(c) for c in m6)
casos_lab = [tuple(p["entradas"]) for p in json.loads(
    lab.DATOS.read_text(encoding="utf-8"))["casos"]]
f6, falt6 = mcdc.mcdc(d_e6, casos_lab, 4)
r["e6_con_lab"] = pc(f6, 0)
r["e6_falta"] = ", ".join("ABCD"[i] for i in falt6)

# --- contadores que desbordan ---------------------------------------------
DIA = 86400
r["gcu_dias"] = es(2 ** 31 / 100 / DIA, 2) + " días"
r["ms32_dias"] = es(2 ** 32 / 1000 / DIA, 1) + " días"
r["ms31_dias"] = es(2 ** 31 / 1000 / DIA, 1) + " días"
r["cs64_anios"] = es(2 ** 63 / 100 / DIA / 365.25 / 1e9, 1) \
    + " miles de millones de años"
import math  # noqa: E402
r["e7_bits"] = es(math.ceil(math.log2(30 * 365.25 * DIA * 100)) + 1, 0)
r["e7_us32"] = es(2 ** 31 / 1e6 / 60, 1) + " minutos"
print(json.dumps(r, ensure_ascii=False, indent=1))
