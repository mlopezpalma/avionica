"""Laboratorio 23: el presupuesto de un eVTOL.

Para un eVTOL inventado (datos/evtol_didactico.json) calcula la
potencia en estacionario y en crucero, la energía de una misión con su
reserva, el alcance máximo, el efecto de un día caluroso en altura y
la probabilidad de perder la propulsión con 4, 6 u 8 rotores.

Uso: python laboratorios/23_evtol.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import dron as D  # noqa: E402
from avionica import evtol as E  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"


def mision(d):
    """Energía (kWh) por fases y margen frente a la batería útil."""
    rho = ISA.densidad(d["altitud_m"], d["isa_dt"])
    area = D.area_rotores(d["rotores"], d["diametro_m"])
    p_h = E.potencia_estacionario(d["masa_kg"], area, rho, d["fm"],
                                  d["eta_motor"])
    p_c = E.potencia_crucero(d["masa_kg"], d["v_crucero_ms"], d["l_d"],
                             d["eta_motor"] * d["eta_helice_crucero"])
    t_c = 1000 * d["tramo_km"] / d["v_crucero_ms"]
    t_r = 1000 * d["reserva_km"] / d["v_crucero_ms"]
    fases = {"estacionario": p_h * sum(d["estacionario_s"]),
             "crucero": p_c * t_c,
             "reserva": p_c * t_r + p_h * d["reserva_estacionario_s"]}
    kwh = {k: v / 3.6e6 for k, v in fases.items()}
    util = d["bateria_kg"] * d["energia_especifica_wh_kg"] \
        * d["util"] / 1000
    sobra = util - sum(kwh.values())
    alcance = d["tramo_km"] + sobra * 3.6e6 / p_c \
        * d["v_crucero_ms"] / 1000
    return {"rho": rho, "area": area,
            "carga_disco": d["masa_kg"] * ISA.G0 / area,
            "p_estacionario_kW": p_h / 1000, "p_crucero_kW": p_c / 1000,
            "energia_kWh": kwh, "util_kWh": util, "sobra_kWh": sobra,
            "alcance_km": alcance}


def propulsion(d):
    out = []
    for n, k in d["configuraciones"]:
        p = E.perdida_k_de_n(d["lam_propulsion_h"], d["vuelo_h"], n, k,
                             d["beta"])
        p0 = E.perdida_k_de_n(d["lam_propulsion_h"], d["vuelo_h"], n, k)
        out.append({"n": n, "k": k, "por_hora": p / d["vuelo_h"],
                    "por_hora_sin_cc": p0 / d["vuelo_h"]})
    return out


def ejecutar(**cambios):
    d = json.loads((RAIZ / "datos" / "evtol_didactico.json")
                   .read_text(encoding="utf-8"))
    d.update(cambios)
    calor = dict(d, altitud_m=1000, isa_dt=20)
    return {"nominal": mision(d), "calor": mision(calor),
            "propulsion": propulsion(d)}


def informe(r):
    for k in ("nominal", "calor"):
        m = r[k]
        print(f"--- {k}: ρ = {m['rho']:.3f} kg/m³")
        print(f"estacionario {m['p_estacionario_kW']:.0f} kW, crucero "
              f"{m['p_crucero_kW']:.0f} kW")
        for f, v in m["energia_kWh"].items():
            print(f"  {f:13} {v:6.1f} kWh")
        print(f"útil {m['util_kWh']:.1f} kWh, "
              f"sobra {m['sobra_kWh']:.1f} kWh, "
              f"alcance máximo {m['alcance_km']:.0f} km")
    print("rotores  necesarios  pérdida/h  (sin causa común)")
    for p in r["propulsion"]:
        print(f"{p['n']:7} {p['k']:11}  {p['por_hora']:9.1e}  "
              f"({p['por_hora_sin_cc']:.1e})")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "23_evtol.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
