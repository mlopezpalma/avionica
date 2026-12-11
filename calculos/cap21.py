"""Capítulo 21 — cifras de «Aviónica de drones».

Usa avionica/mavlink.py, avionica/dron.py, avionica/atmosfera.py y el
laboratorio laboratorios/21_mision.py. Imprime un único JSON
{clave: texto}. El dron, la misión, los intrusos y los tiempos de
reacción son inventados o hipotéticos; el formato MAVLink 2 sigue
mavlink.io (investigacion/fuentes-verificadas.md).
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import dron as D  # noqa: E402
from avionica import mavlink as M  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab21", RAIZ / "laboratorios" / "21_mision.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def seg(x):
    return es(x, 1) + " s"


# --- MAVLink 2 -----------------------------------------------------------
r["mav_cab"] = es(M.CABECERA, 0) + " bytes"
r["mav_firma"] = es(M.FIRMA, 0) + " bytes"
for k, nombre in (("hb", "HEARTBEAT"), ("att", "ATTITUDE"),
                  ("gpi", "GLOBAL_POSITION_INT")):
    r[f"{k}_len"] = es(M.longitud(nombre), 0) + " bytes"
    r[f"{k}_crc"] = es(M.crc_extra(nombre), 0)
    r[f"{k}_trama"] = es(M.bytes_trama(nombre), 0) + " bytes"
    r[f"{k}_firmada"] = es(M.bytes_trama(nombre, True), 0) + " bytes"
r["hb_sobre"] = pc((M.CABECERA + M.SUMA) / M.bytes_trama("HEARTBEAT"), 0)
r["hb_sobre_firm"] = pc((M.CABECERA + M.SUMA + M.FIRMA)
                        / M.bytes_trama("HEARTBEAT", True), 0)
r["gpi_res_cm"] = es(1e-7 * math.pi / 180 * D.R_TIERRA * 100, 2) + " cm"
ej = M.empaquetar("HEARTBEAT", {"type": 2, "autopilot": 3,
                                "base_mode": 81, "system_status": 4,
                                "mavlink_version": 3})
r["hb_ej_hex"] = " ".join(f"{b:02X}" for b in ej)
r["hb_ej_bytes"] = es(len(ej), 0) + " bytes"

# --- potencia, laboratorio y misión --------------------------------------
res = lab.ejecutar()
sin = lab.ejecutar(perdida_enlace=(90.0, 130.0))
m = json.loads((RAIZ / "datos/mision_dron.json").read_text("utf-8"))
area = D.area_rotores(m["rotores"], m["diametro_m"])
r["dron_area"] = es(area, 3) + " m²"
r["dron_empuje"] = es(m["masa_kg"] * ISA.G0, 1) + " N"
r["dron_carga_disco"] = es(m["masa_kg"] * ISA.G0 / area, 0) + " N/m²"
r["dron_rho"] = es(res["rho"], 3) + " kg/m³"
r["dron_p_ideal"] = es(res["potencia_W"] * m["fm"] * m["eta"], 0) + " W"
r["dron_p"] = es(res["potencia_W"], 0) + " W"
r["dron_aut"] = es(res["autonomia_min"], 1) + " min"
r["dron_util"] = es(res["energia_util_Wh"], 0) + " Wh"
r["lab_t"] = seg(res["tiempo_s"])
r["lab_e"] = es(res["energia_Wh"], 1) + " Wh"
r["lab_e_pc"] = pc(res["energia_Wh"] / res["energia_util_Wh"], 0)
r["lab_lat"] = es(res["error_lateral_m"], 1) + " m"
r["lab_tramas"] = es(res["telemetria"]["tramas"], 0)
r["lab_bytes"] = es(res["telemetria"]["bytes"], 0) + " bytes"
r["lab_cuant"] = es(1000 * res["telemetria"]["error_max_m"], 1) + " mm"
r["lab_carga"] = pc(res["carga_enlace"], 1)
r["lab_carga_f"] = pc(res["carga_enlace_firmada"], 1)
r["lab_baud"] = es(res["baudios"], 0) + " baudios"
r["lab_bps"] = es(res["carga_enlace"] * res["baudios"], 0) + " bit/s"
suc = dict((s, t) for t, s in sin["sucesos"])
r["sin_rtl"] = seg(suc["enlace perdido: RTL"])
r["sin_casa"] = seg(suc["sobre casa: aterrizar"])
r["sin_t"] = seg(sin["tiempo_s"])
r["sin_e"] = es(sin["energia_Wh"], 1) + " Wh"
r["sin_puntos"] = es(sum(s.startswith("punto") for s in suc), 0)
for t, s in res["sucesos"]:
    if s.startswith("punto 1 "):
        r["lab_wp1"] = seg(t)
    if s.startswith("misión hecha"):
        r["lab_fin_mision"] = seg(t)

# densidad: el mismo dron a 2000 m con ISA+20 (día caluroso)
rho_c = ISA.densidad(2000, 20)
p_c = D.potencia_estacionario(m["masa_kg"], area, rho_c, m["fm"],
                              m["eta"])
r["cal_rho"] = es(rho_c, 3) + " kg/m³"
r["cal_p"] = es(p_c, 0) + " W"
r["cal_pc"] = pc(p_c / res["potencia_W"] - 1, 0)
r["cal_aut"] = es(D.autonomia_min(m["bateria_wh"], m["util"], p_c), 1) \
    + " min"

# --- detectar y evitar ---------------------------------------------------
# avioneta de frente a 50 m/s; dron a 10 m/s; tiempos hipotéticos
vc = 50 + 10
r["daa_vc"] = es(vc, 0) + " m/s"
r["daa_alcance"] = es(D.alcance_necesario(vc, 5, 5, 15), 0) + " m"
r["daa_alcance_heli"] = es(D.alcance_necesario(70 + 10, 5, 5, 15), 0) \
    + " m"
t, d = D.cpa([2000, 300, 0], [-50, -10, 0])
r["cpa_t"] = seg(t)
r["cpa_d"] = es(d, 0) + " m"
# tamaño angular de un dron de 0,5 m
for dist in (300, 1000, 2000):
    ang = 0.5 / dist
    r[f"ang_{dist}"] = es(math.degrees(ang) * 60, 1) + "′"
r["ang_1min"] = es(0.5 / math.radians(1 / 60), 0) + " m"
r["ang_mrad_1000"] = es(1000 * 0.5 / 1000, 1) + " mrad"

# --- soluciones de los ejercicios ---------------------------------------
# e2: HEARTBEAT sin firmar y firmado
r["e2_hb"] = r["hb_trama"]
r["e2_hbf"] = r["hb_firmada"]
# e3: dron de 2 kg, 4 rotores de 0,25 m, FM 0,6, eta 0,85, 100 Wh, 80 %
a3 = D.area_rotores(4, 0.25)
p3 = D.potencia_estacionario(2.0, a3, ISA.RHO0, 0.6, 0.85)
r["e3_area"] = es(a3, 4) + " m²"
r["e3_p"] = es(p3, 0) + " W"
r["e3_aut"] = es(D.autonomia_min(100, 0.8, p3), 1) + " min"
# e4: tamaño angular de un dron de 0,4 m a 300 m y 1000 m
for dist in (300, 1000):
    r[f"e4_{dist}"] = es(math.degrees(0.4 / dist) * 60, 1) + "′"
# e5: el dron de e3 a 2000 m e ISA+20
p5 = D.potencia_estacionario(2.0, a3, ISA.densidad(2000, 20), 0.6, 0.85)
r["e5_p"] = es(p5, 0) + " W"
r["e5_razon"] = es(p5 / p3, 3)
r["e5_raiz"] = es(math.sqrt(ISA.RHO0 / ISA.densidad(2000, 20)), 3)
r["e5_aut"] = es(D.autonomia_min(100, 0.8, p5), 1) + " min"
# ejemplo 3: intruso a 1500 m al norte y 200 m al este, (−55, −2) m/s
t3, d3 = D.cpa([1500, 200, 0], [-55, -2, 0])
r["ej3_t"] = seg(t3)
r["ej3_d"] = es(d3, 0) + " m"
r["ej3_alerta"] = "sí" if (d3 < 150 and t3 < 30) else "no"
t3b, d3b = D.cpa([1500, 200, 0], [-55, -10, 0])
r["ej3b_t"] = seg(t3b)
r["ej3b_d"] = es(d3b, 0) + " m"
# e6: intruso a 1800 m al norte y 250 m al oeste, (−60, 6) m/s
t6, d6 = D.cpa([1800, -250, 0], [-60, 6, 0])
r["e6_t"] = seg(t6)
r["e6_d"] = es(d6, 0) + " m"
r["e6_alerta"] = "sí" if (d6 < 150 and t6 < 30) else "no"
t6b, d6b = D.cpa([1800, -250, 0], [-60, 12, 0])
r["e6b_t"] = seg(t6b)
r["e6b_d"] = es(d6b, 0) + " m"
r["e6b_alerta"] = "sí" if (d6b < 150 and t6b < 30) else "no"
# e7: cortes de enlace de 3 s y de 10 s a los 40 s
for k, corte in (("corto", (40.0, 43.0)), ("largo", (40.0, 50.0))):
    x = lab.ejecutar(perdida_enlace=corte)
    rtl = [t for t, s in x["sucesos"] if s.startswith("enlace")]
    r[f"e7_{k}"] = ("RTL a los " + seg(rtl[0])) if rtl else "sin RTL"
    r[f"e7_{k}_t"] = seg(x["tiempo_s"])
# e8: ATTITUDE a 50 Hz y posición a 10 Hz, 57 600 baudios, firmado o no
f8 = {"HEARTBEAT": 1, "ATTITUDE": 50, "GLOBAL_POSITION_INT": 10}
r["e8_carga"] = pc(M.carga_enlace(f8, 57_600), 1)
r["e8_carga_f"] = pc(M.carga_enlace(f8, 57_600, firmada=True), 1)
r["e8_bps"] = es(M.carga_enlace(f8, 57_600) * 57_600, 0) + " bit/s"
# e9: batería de 30 Wh
x9 = lab.ejecutar(bateria_wh=30)
r["e9_suceso"] = next(s for t, s in x9["sucesos"] if "RTL" in s)
r["e9_t_rtl"] = seg(next(t for t, s in x9["sucesos"] if "RTL" in s))
r["e9_puntos"] = es(sum(s.startswith("punto") for _, s in x9["sucesos"]),
                    0)
r["e9_e"] = es(x9["energia_Wh"], 1) + " Wh"
r["e9_util"] = es(x9["energia_util_Wh"], 1) + " Wh"
# e10: helicóptero a 70 m/s y dron a 10 m/s; tiempos 5 + 5 + 15 s
r["e10_alcance"] = r["daa_alcance_heli"]
r["e10_alcance_20"] = es(D.alcance_necesario(80, 5, 5, 20), 0) + " m"

print(json.dumps(r, ensure_ascii=False, indent=1))
