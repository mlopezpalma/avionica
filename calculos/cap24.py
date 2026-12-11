"""Capítulo 24 — cifras de «Proyecto integrador».

Usa avionica/adc_dron.py, avionica/trazabilidad.py y el laboratorio
laboratorios/24_adc.py. Imprime un único JSON {clave: texto}. Los
requisitos, el dron y el registro de vuelo son inventados.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import adc_dron as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab24", RAIZ / "laboratorios" / "24_adc.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
res = lab.ejecutar()
m = res["trazabilidad"]
reqs = json.loads((RAIZ / "datos/proyecto24/requisitos.json")
                  .read_text("utf-8"))["requisitos"]

# --- física del ADC --------------------------------------------------------
v = 22.0
qc = A.qc_de_mach(v / ISA.A0, ISA.P0)
r["adc_v"] = es(v, 0) + " m/s"
r["adc_qc"] = es(qc, 1) + " Pa"
r["adc_incomp"] = es(0.5 * ISA.RHO0 * v * v, 1) + " Pa"
r["adc_dif"] = pc(qc / (0.5 * ISA.RHO0 * v * v) - 1, 2)
q60 = A.qc_de_mach(60 / ISA.A0, ISA.P0)
r["adc_qc60"] = es(q60, 0) + " Pa"
r["adc_dif60"] = pc(q60 / (0.5 * ISA.RHO0 * 3600) - 1, 1)
# 22 m/s de TAS a 1000 m con ISA+20: qué marca la CAS
p1, t1 = ISA.presion(1000), ISA.temperatura(1000, 20)
q1 = A.qc_de_mach(v / math.sqrt(ISA.GAMMA * ISA.R * t1), p1)
r["alt_cas"] = es(A.cas(q1), 1) + " m/s"
r["alt_pc"] = pc(1 - A.cas(q1) / v, 0)
# sensibilidad de la altitud: 1 hPa
r["alt_1hpa"] = es(A.altitud(ISA.P0 - 100), 1) + " m"

# --- trazabilidad ------------------------------------------------------------
r["tr_req"] = es(len(reqs), 0)
r["tr_req_prueba"] = es(sum(x["metodo"] == "prueba" for x in reqs), 0)
r["tr_pruebas"] = es(sum(len(f["pruebas"]) for f in m["filas"])
                     + len(m["pruebas_sin_req"]), 0)
r["tr_sin_prueba"] = ", ".join(m["req_sin_prueba"])
r["tr_sin_codigo"] = ", ".join(m["req_sin_codigo"])
r["tr_prueba_huerf"] = ", ".join(m["pruebas_sin_req"])
r["tr_codigo_huerf"] = ", ".join(m["codigo_sin_req"])
r["tr_n_codigo_huerf"] = es(len(m["codigo_sin_req"]), 0)
cubiertos = sum(1 for f in m["filas"]
                if f["metodo"] == "prueba" and f["pruebas"])
r["tr_cobertura"] = pc(cubiertos / sum(x["metodo"] == "prueba"
                                       for x in reqs), 0)
r["tr_fallos"] = es(len(m["fallos"]), 0)

# --- vuelos con bloqueo ------------------------------------------------------
vu = res["vuelos"]
r["vu_drenaje_lat"] = es(vu["drenaje"]["latencia"], 1) + " s"
r["vu_total_lat"] = es(vu["total"]["latencia"], 1) + " s"
r["vu_total_tas"] = es(vu["total"]["tas_100"], 0) + " m/s"
r["vu_total_max"] = es(vu["total"]["tas_max"], 0) + " m/s"
r["vu_drenaje_tas"] = es(vu["drenaje"]["tas_100"], 1) + " m/s"
r["vu_nominal"] = "válida" if vu["ninguno"]["t_invalida"] is None \
    else "inválida"
# la física del bloqueo total: pt congelada y el dron sube 3 m/s
# durante los 50 s que quedan de registro (de 100 a 250 m)
p100, p250 = ISA.presion(100), ISA.presion(250)
r["bl_dp"] = es(p100 - p250, 0) + " Pa"
r["bl_dpdh"] = es(ISA.densidad(100) * ISA.G0, 1) + " Pa/m"
r["bl_qc_fin"] = es(qc + p100 - p250, 0) + " Pa"

# --- soluciones de los ejercicios ---------------------------------------
# e2: qc = 300 Pa
r["e2_cas"] = es(A.cas(300), 2) + " m/s"
r["e2_inc"] = es(math.sqrt(2 * 300 / ISA.RHO0), 2) + " m/s"
r["e2_dif"] = es(math.sqrt(2 * 300 / ISA.RHO0) - A.cas(300), 3) + " m/s"
# e3: p = 95 000 Pa y 80 000 Pa
r["e3_95"] = es(A.altitud(95_000), 0) + " m"
r["e3_80"] = es(A.altitud(80_000), 0) + " m"
# e5: qc = 400 Pa a 2000 m con ISA+15
p5, t5 = ISA.presion(2000), ISA.temperatura(2000, 15)
r["e5_cas"] = es(A.cas(400), 2) + " m/s"
r["e5_tas"] = es(A.tas(400, p5, t5), 2) + " m/s"
r["e5_mach"] = es(A.mach(400, p5), 4)
r["e5_p"] = es(p5, 0) + " Pa"
r["e5_t"] = es(t5, 2) + " K"
# e6: respuesta del variómetro a un ascenso de 3 m/s, dt = 0,02 s
vv, h, dt = 0.0, 0.0, 0.02
salida = {}
for k in range(1, 151):
    h2 = 3.0 * k * dt
    vv = A.variometro(h, h2, dt, vv)
    h = h2
    if k in (25, 50, 100, 150):
        salida[k] = vv
r["e6_05"] = es(salida[25], 2) + " m/s"
r["e6_1"] = es(salida[50], 2) + " m/s"
r["e6_2"] = es(salida[100], 2) + " m/s"
r["e6_63"] = es(3 * (1 - math.exp(-1)), 2) + " m/s"
# e8: umbral del monitor de 5, 8 y 10 m/s
for vm in (5, 8, 10):
    x = lab.ejecutar(viento_max=vm)["vuelos"]
    r[f"e8_{vm}_nom"] = "sin falsa alarma" if x["ninguno"]["t_invalida"] \
        is None else ("falsa alarma a los "
                      + es(x["ninguno"]["t_invalida"], 1) + " s")
    for k, tipo in (("dren", "drenaje"), ("tot", "total")):
        la = x[tipo]["latencia"]
        r[f"e8_{vm}_{k}"] = (es(la, 1) + " s") if la > 0 \
            else "inválida antes del bloqueo"

print(json.dumps(r, ensure_ascii=False, indent=1))
