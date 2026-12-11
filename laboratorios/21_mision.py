"""Laboratorio 21: una misión automática en simulación.

Un cuadrirrotor virtual vuela una misión de puntos de paso con viento
cruzado (datos/mision_dron.json, inventado). El autopiloto emite su
posición en tramas MAVLink 2 (GLOBAL_POSITION_INT, 5 Hz); la estación
de tierra las decodifica y reconstruye la trayectoria. Se mide: tiempo
y energía de la misión, error lateral, bytes del enlace y qué hace la
salvaguarda cuando se pierde el enlace. Sin PX4 ni ArduPilot: el
mismo aprendizaje con Python y NumPy.

Uso: python laboratorios/21_mision.py
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import dron as D  # noqa: E402
from avionica import mavlink as M  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
RESULTADOS = RAIZ / "resultados"
FLUJO = {"HEARTBEAT": 1, "ATTITUDE": 10, "GLOBAL_POSITION_INT": 5}


def telemetria(reg, lat0, lon0, hz=5, dt=0.1):
    """Empaqueta la posición en MAVLink 2 y la decodifica en tierra."""
    paso = round(1 / (hz * dt))
    tramas, peor, seq = [], 0.0, 0
    for k, (t, n, e, h, *_r, enlace) in enumerate(reg):
        if k % paso or not enlace:
            continue
        lat, lon = D.a_latlon(n, e, lat0, lon0)
        tr = M.empaquetar("GLOBAL_POSITION_INT", {
            "time_boot_ms": round(t * 1000),
            "lat": round(lat * 1e7), "lon": round(lon * 1e7),
            "relative_alt": round(h * 1000)}, seq=seq)
        seq += 1
        _, v = M.desempaquetar(tr)          # lo que ve la estación
        n2 = (v["lat"] / 1e7 - lat0) * D.math.pi / 180 * D.R_TIERRA
        peor = max(peor, abs(n2 - n))
        tramas.append(tr)
    return {"tramas": len(tramas),
            "bytes": sum(len(x) for x in tramas),
            "error_max_m": peor}


def ejecutar(perdida_enlace=None, baudios=57_600, **cambios):
    m = json.loads((RAIZ / "datos" / "mision_dron.json")
                   .read_text(encoding="utf-8"))
    m.update(cambios)
    r = D.volar(m, perdida_enlace=perdida_enlace)
    lat0, lon0 = m["origen_latlon"]
    tel = telemetria(r["registro"], lat0, lon0)
    return {
        "potencia_W": r["potencia_W"], "rho": r["rho"],
        "tiempo_s": r["tiempo_s"],
        "energia_Wh": r["energia_J"] / 3600,
        "energia_util_Wh": r["energia_util_J"] / 3600,
        "autonomia_min": D.autonomia_min(m["bateria_wh"], m["util"],
                                         r["potencia_W"]),
        "error_lateral_m": D.error_lateral(r["registro"], m["puntos"]),
        "sucesos": r["sucesos"],
        "telemetria": tel,
        "carga_enlace": M.carga_enlace(FLUJO, baudios),
        "carga_enlace_firmada": M.carga_enlace(FLUJO, baudios,
                                               firmada=True),
        "baudios": baudios,
    }


def informe(r):
    print(f"potencia {r['potencia_W']:.0f} W; autonomía "
          f"{r['autonomia_min']:.1f} min")
    print(f"misión {r['tiempo_s']:.1f} s, {r['energia_Wh']:.1f} Wh de "
          f"{r['energia_util_Wh']:.0f} Wh útiles")
    print(f"error lateral máximo {r['error_lateral_m']:.1f} m")
    tel = r["telemetria"]
    print(f"{tel['tramas']} tramas, {tel['bytes']} bytes, error de "
          f"cuantificación {1000 * tel['error_max_m']:.1f} mm")
    print(f"carga del enlace a {r['baudios']} baudios: "
          f"{r['carga_enlace']:.1%} ({r['carga_enlace_firmada']:.1%}"
          " firmado)")
    for t, s in r["sucesos"]:
        print(f"  t = {t:6.1f} s  {s}")


if __name__ == "__main__":
    res = {"nominal": ejecutar(),
           "sin_enlace": ejecutar(perdida_enlace=(90.0, 130.0))}
    for k, v in res.items():
        print(f"--- {k}")
        informe(v)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "21_mision.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
