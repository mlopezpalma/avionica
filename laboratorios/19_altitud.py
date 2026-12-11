"""Laboratorio 19: diseñar y ajustar un control de altitud.

Avión hipotético de avionica/dinamica.py (no es JSBSim ni ningún avión
real). Tres lazos anidados, de dentro afuera:
  1. actitud:  de = de0 + kth·(theta − theta_c) + kq·q
  2. velocidad vertical: theta_c = theta0 + PI(h'_c − h')
  3. altitud, con lógica de modos V/S -> ALT* -> ALT
y, aparte, el empuje automático: dt = dt0 + PI(V0 − V) con un motor
de primer orden. Mide sobrepaso, establecimiento, carga y velocidad.

Uso: python laboratorios/19_altitud.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import control as C  # noqa: E402
from avionica import dinamica as D  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
PIE = 0.3048
FPM = PIE / 60          # 1 ft/min en m/s
DT = 0.02               # s, periodo del computador


def lazo_actitud(p, x0, u0, kth, kq):
    """Polos del avión con el lazo de actitud cerrado (lineal)."""
    A, B = D.linealizar(x0, u0, p)
    K = np.zeros(5)
    K[2], K[3] = kq, kth
    Acl = A + np.outer(B[:, 0], K)
    return D.modos(A), D.modos(Acl), np.linalg.eigvals(Acl)


def vuelo(p, x0, u0, dh, kh=0.1, kth=2.0, kq=1.0, kvs=0.008,
          kvi=0.0008, vs_sel=1500, a_max=0.1, autoempuje=True,
          tau_motor=3.0, t_fin=200.0):
    """Cambio de altitud dh (m) con lógica de modos.

    kh: ganancia de captura (1/s); vs_sel: velocidad vertical
    seleccionada (ft/min); a_max: aceleración vertical máxima (g).
    """
    h_obj = x0[4] + dh
    act = C.Actuador(tau=0.05, vmax=math.radians(40),
                     pmax=p["de_max"], x0=u0[0])
    motor = C.Actuador(tau=tau_motor, x0=u0[1])
    lim_vs = C.Actuador(tau=0.0, vmax=a_max * D.G, x0=0.0)
    vs = C.PID(kvs, kvi, 0.0, DT, math.radians(8))
    at = C.PID(0.05, 0.004, 0.0, DT, 1.0)
    estado = {"modo": "V/S", "cambios": []}

    def ley(t, x):
        V, a, q, th, h = x
        hp = V * math.sin(th - a)
        e = h_obj - h
        if estado["modo"] == "V/S" and abs(e) <= abs(hp) / kh:
            estado["modo"] = "ALT*"
            estado["cambios"].append(("ALT*", t))
        elif estado["modo"] == "ALT*" and abs(e) < 6 and abs(hp) < .5:
            estado["modo"] = "ALT"
            estado["cambios"].append(("ALT", t))
        if estado["modo"] == "V/S":
            hpc = math.copysign(vs_sel * FPM, e)
        else:
            hpc = kh * e
        hpc = lim_vs.paso(hpc, DT)
        thc = x0[3] + vs(hpc - hp)
        de = act.paso(u0[0] + kth * (th - thc) + kq * q, DT)
        dtc = u0[1] + at(x0[0] - V) if autoempuje else u0[1]
        dtr = motor.paso(min(1.0, max(0.05, dtc)), DT)
        return (de, dtr)

    t, X, U = D.simular(p, x0, ley, t_fin, DT)
    hp = X[:, 0] * np.sin(X[:, 3] - X[:, 1])
    gp = np.gradient(X[:, 3] - X[:, 1], t)
    n = np.cos(X[:, 3] - X[:, 1]) + X[:, 0] * gp / D.G
    m = C.respuesta(t, X[:, 4], x0[4], h_obj, banda=6.0 / abs(dh))
    return {"t": t, "X": X, "U": U, "hp": hp, "n": n,
            "metricas": {**m,
                         "sobrepaso_m": m["sobrepaso"] * abs(dh),
                         "dV_min": float(np.min(X[:, 0]) - x0[0]),
                         "dV_fin": float(X[-1, 0] - x0[0]),
                         "n_max": float(np.max(np.abs(n - 1))),
                         "hp_max": float(np.max(np.abs(hp))),
                         "modos": estado["cambios"]}}


def ejecutar(V=230.0, h=10000.0, dh=1000 * PIE, ganancias=(0.05, 0.1,
             0.2, 0.4, 0.8), **cambios):
    p = D.avion("crucero")
    x0, u0 = D.equilibrio(V, h, p)
    sin_ap, con_ap, _ = lazo_actitud(p, x0, u0, cambios.get("kth", 2.0),
                                     cambios.get("kq", 1.0))
    base = vuelo(p, x0, u0, dh, **cambios)["metricas"]
    sin_at = vuelo(p, x0, u0, dh, autoempuje=False,
                   **{k: v for k, v in cambios.items()
                      if k != "autoempuje"})["metricas"]
    barrido = {}
    for kh in ganancias:
        c = {k: v for k, v in cambios.items() if k != "kh"}
        barrido[str(kh)] = vuelo(p, x0, u0, dh, kh=kh, **c)["metricas"]
    return {"V": V, "h": h, "dh": dh,
            "trim": {"alfa": x0[1], "de": u0[0], "dt": u0[1]},
            "avion_libre": {k: {"wn": v["wn"], "zeta": v["zeta"]}
                            for k, v in sin_ap.items()
                            if k in ("corto", "fugoide")},
            "con_actitud": {k: {"wn": v["wn"], "zeta": v["zeta"]}
                            for k, v in con_ap.items()
                            if k in ("corto", "fugoide")},
            "base": base, "sin_autoempuje": sin_at, "barrido": barrido}


def informe(r):
    print(f"Equilibrio a {r['V']:.0f} m/s y {r['h']:.0f} m: "
          f"alfa {math.degrees(r['trim']['alfa']):.2f}°, "
          f"de {math.degrees(r['trim']['de']):.2f}°, "
          f"gases {r['trim']['dt']:.2f}")
    for k in ("corto", "fugoide"):
        a, b = r["avion_libre"][k], r["con_actitud"].get(k)
        fin = (f"con actitud wn {b['wn']:.2f} z {b['zeta']:.2f}" if b
               else "con actitud: polos reales")
        print(f"{k:8} libre wn {a['wn']:.3f} z {a['zeta']:.2f} | {fin}")
    print(f"{'kh 1/s':>7}{'sobr. m':>9}{'estab. s':>10}"
          f"{'|n-1|':>8}{'dV min':>8}")
    for kh, m in r["barrido"].items():
        print(f"{float(kh):7.2f}{m['sobrepaso_m']:9.1f}"
              f"{m['establecimiento']:10.1f}{m['n_max']:8.3f}"
              f"{m['dV_min']:8.1f}")
    s = r["sin_autoempuje"]
    print(f"Sin empuje automático: dV min {s['dV_min']:.1f} m/s, "
          f"final {s['dV_fin']:.1f} m/s")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "19_altitud.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1, default=float),
        encoding="utf-8")
