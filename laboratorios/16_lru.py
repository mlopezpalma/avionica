"""Laboratorio 16: presupuesto térmico, de fiabilidad y de alimentación
de una LRU.

Lee datos/16_lru.json (módulo inventado con datos supuestos) y calcula:
la temperatura del aire y de cada componente con el caudal del
ventilador, a nivel del mar o en un compartimento sin presurizar; la
tasa de fallo de cada componente con Arrhenius y el MTBF de la LRU; el
condensador que la mantiene durante un corte de alimentación; las
perturbaciones de la FPGA por radiación; la vibración de la placa; y
los repuestos que necesita una flota.

Uso: python laboratorios/16_lru.py
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera  # noqa: E402
from avionica import hardware as H  # noqa: E402

DATOS = RAIZ / "datos" / "16_lru.json"
RESULTADOS = RAIZ / "resultados"


def termico(d, caudal_m3_h=None, altitud_m=0.0, t_entrada=None):
    """Presupuesto térmico con un ventilador de caudal volumétrico fijo:
    el caudal másico baja con la densidad del aire."""
    ref = d["refrigeracion"]
    q = caudal_m3_h if caudal_m3_h is not None else ref["caudal_m3_h"]
    t_in = t_entrada if t_entrada is not None else ref["t_entrada"]
    masico = q * atmosfera.densidad(altitud_m)
    r = H.presupuesto(d["componentes"], t_in, masico, d["t_ref"])
    r.update({"caudal_m3_h": q, "caudal_kg_h": masico,
              "altitud_m": altitud_m})
    return r


def alimentacion(d, v1=H.V_MIN_704):
    a = d["alimentacion"]
    c = H.condensador(a["potencia_entrada"], a["corte_s"], v1,
                      a["v_min_convertidor"], a["rendimiento"])
    energia = 0.5 * c * (v1 ** 2 - a["v_min_convertidor"] ** 2)
    return {"c_F": c, "v1": v1, "energia_J": energia}


def flota(d, mtbf_h):
    f = d["flota"]
    n = f["aviones"] * f["lru_por_avion"]
    fallos_anio = n * f["horas_anio"] / mtbf_h
    demanda = fallos_anio * f["dias_reparacion"] / 365
    return {"lru": n, "fallos_anio": fallos_anio,
            "demanda_ciclo": demanda,
            "repuestos_95": H.repuestos(demanda, 0.95),
            "repuestos_99": H.repuestos(demanda, 0.99)}


def ejecutar(caudal_m3_h=None, altitud_m=0.0, t_entrada=None,
             datos=DATOS):
    d = json.loads(Path(datos).read_text(encoding="utf-8"))
    ter = termico(d, caudal_m3_h, altitud_m, t_entrada)
    s, v = d["seu"], d["vibracion"]
    tasa = H.seu(s["flujo_cm2_h"], s["sigma_cm2_bit"], s["bits"])
    grms = H.miles(v["fn"], v["q"], v["psd"])
    return {"termico": ter,
            "alimentacion": alimentacion(d),
            "seu_h": tasa, "seu_entre_h": 1 / tasa,
            "vib_grms": grms,
            "vib_desp_m": H.desplazamiento(grms, v["fn"]),
            "flota": flota(d, ter["mtbf_h"])}


def informe(r):
    t = r["termico"]
    print(f"potencia {t['potencia']:.1f} W, caudal "
          f"{t['caudal_kg_h']:.1f} kg/h, aire a la salida "
          f"{t['t_aire']:.1f} °C")
    for f in t["filas"]:
        print(f"  {f['nombre']:20}{f['t']:7.1f} °C"
              f"{f['lam']:8.2f} fallos/10⁶ h")
    print(f"MTBF {t['mtbf_h']:.0f} h; condensador "
          f"{r['alimentacion']['c_F'] * 1e6:.0f} µF; SEU cada "
          f"{r['seu_entre_h']:.0f} h; vibración {r['vib_grms']:.1f} g")
    print(f"repuestos (95 %): {r['flota']['repuestos_95']}")


if __name__ == "__main__":
    res = {"nivel_del_mar": ejecutar(),
           "sin_presurizar_12km": ejecutar(altitud_m=12000.0)}
    informe(res["nivel_del_mar"])
    print("--- compartimento sin presurizar a 12 km ---")
    informe(res["sin_presurizar_12km"])
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "16_lru.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
