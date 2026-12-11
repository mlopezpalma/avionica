"""Laboratorio 18: una ley de mando de cabeceo para un avión inestable.

Avión HIPOTÉTICO de avionica/dinamica.py (no es ningún avión real).
Cuatro experimentos:
  1. estabilidad estática: polos con distintos Cm_alfa, libres y con
     la ley de mando (LeyCabeceo);
  2. límite de velocidad del actuador con un piloto que sigue una
     actitud: oscilación inducida por el piloto (PIO) o pérdida;
  3. protección de alfa con la palanca a fondo atrás;
  4. tres algoritmos de alfa con un canal que da picos (al estilo
     QF72, con un modelo simplificado) y su efecto en la protección.

Uso: python laboratorios/18_mandos.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import control as C  # noqa: E402
from avionica import dinamica as D  # noqa: E402
from avionica import mandos as M  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
DT = 0.02
RAD = math.radians


def estabilidad(cmas=(-1.2, -0.3, 0.0, 0.15, 0.3), ka=1.0, kq=1.0):
    """Polos del avión libre y con la ley (realimentación lineal)."""
    filas = []
    for cma in cmas:
        p = D.avion("crucero", Cma=cma)
        x0, u0 = D.equilibrio(230.0, 10000.0, p)
        A, B = D.linealizar(x0, u0, p)
        libre = D.modos(A)
        K = np.zeros(5)
        K[1], K[2] = ka, kq            # de = ka·alfa + kq·q
        ley = D.modos(A + np.outer(B[:, 0], K))
        fila = {"Cma": cma, "margen": M.margen_estatico(cma, p["CLa"]),
                "s_max": float(max(np.linalg.eigvals(A).real)),
                "t_doble": libre.get("divergente", {}).get("t_doble"),
                "corto_libre": libre.get("corto", {}).get("wn"),
                "zeta_libre": libre.get("corto", {}).get("zeta"),
                "wn_ley": ley["corto"]["wn"],
                "zeta_ley": ley["corto"]["zeta"]}
        filas.append(fila)
    return filas


def seguir_actitud(cma, R, kp=2.0, salto=3.0, retardo=0.25, t_fin=40.0):
    """Piloto que corrige la actitud (orden q = kp·error, con retardo)
    sobre la ley de mando y un actuador de velocidad máxima R (°/s)."""
    p = D.avion("crucero", Cma=cma)
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    act = C.Actuador(tau=0.05, vmax=RAD(R), pmax=p["de_max"], x0=u0[0])
    ley = M.LeyCabeceo(u0[0], x0[1], dt=DT)
    cola = [0.0] * int(round(retardo / DT))

    def mando(t, x):
        obj = x0[3] + (RAD(salto) if t >= 1.0 else 0.0)
        cola.append(kp * (obj - x[3]))
        return (act.paso(ley(cola.pop(0), x[1], x[2]), DT), u0[1])

    t, X, U = D.simular(p, x0, mando, t_fin, DT)
    th = np.degrees(X[:, 3] - x0[3])
    cola_t = th[t >= t_fin - 10]
    pp = float(cola_t.max() - cola_t.min())
    if np.max(np.abs(th)) > 45:
        estado = "pérdida de control"
    elif pp > 0.5:
        estado = "oscilación sostenida"
    else:
        estado = "estable"
    vel = np.abs(np.diff(U[:, 0])) / DT
    satura = float(np.mean(vel >= RAD(R) * 0.99))
    return {"t": t, "theta": th, "de": np.degrees(U[:, 0] - u0[0]),
            "pp": pp, "max": float(np.max(np.abs(th))),
            "estado": estado,
            "satura": satura}


def proteccion(alfa_prot=10.0, alfa_max=12.0, t_fin=20.0):
    """Palanca a fondo atrás (orden de 5 °/s) en aproximación, con y
    sin protección de alfa. Ángulos hipotéticos."""
    p = D.avion("aproximacion")
    x0, u0 = D.equilibrio(72.0, 300.0, p, gamma=-RAD(3))
    out = {"alfa0": math.degrees(x0[1]), "alfa_prot": alfa_prot,
           "alfa_max": alfa_max}
    for clave, protegida in (("sin", False), ("con", True)):
        ley = M.LeyCabeceo(u0[0], x0[1], dt=DT)
        act = C.Actuador(tau=0.05, vmax=RAD(40), pmax=p["de_max"],
                         x0=u0[0])

        def mando(t, x):
            qc = RAD(5.0) if t >= 1.0 else 0.0
            if protegida and x[1] >= RAD(alfa_prot):
                qc = M.proteger_alfa(qc, x[1], RAD(alfa_max))
            return (act.paso(ley(qc, x[1], x[2]), DT), 1.0)

        t, X, _ = D.simular(p, x0, mando, t_fin, DT)
        out[clave] = {"alfa_max": float(np.degrees(X[:, 1].max())),
                      "t": t, "alfa": np.degrees(X[:, 1])}
    return out


def perturbaciones(t, pico=50.625, t_picos=(10.0, 11.2), dur=0.1,
                   ruido=0.1, semilla=18):
    """Lo que cada sensor de alfa suma al alfa verdadera (grados):
    ruido blanco en los tres y dos picos en el sensor 1."""
    rng = np.random.default_rng(semilla)
    d = [ruido * rng.standard_normal(len(t)) for _ in range(3)]
    for tp in t_picos:
        d[0] = np.where((t >= tp) & (t < tp + dur), pico, d[0])
    return d


def votacion(retencion=1.0, alfa_prot=8.0, alfa_max=10.0, **kw):
    """Cada algoritmo de alfa alimenta la ley y la protección del avión
    en crucero; la protección, una vez activa, se mantiene «retencion»
    segundos (hipótesis del modelo, no de ningún avión)."""
    p = D.avion("crucero")
    x0, u0 = D.equilibrio(230.0, 10000.0, p)
    t = np.arange(0, 20 + DT / 2, DT)
    d = perturbaciones(t, **kw)
    out = {}
    for nombre in ("promedio de tres", "valor medio de tres",
                   "promedio de dos con monitor"):
        mon = M.MonitorDos(umbral=4.0, memoria=1.2, dt=DT)
        # ley de velocidad de cabeceo pura (ka = 0): el alfa estimada
        # solo entra por la protección, como en el caso real
        ley = M.LeyCabeceo(u0[0], x0[1], ka=0.0, dt=DT)
        act = C.Actuador(tau=0.05, vmax=RAD(40), pmax=p["de_max"],
                         x0=u0[0])
        reg = {"hasta": -1.0, "n": 0, "a": 0.0, "err": 0.0}

        def mando(tt, x):
            i = min(int(round(tt / DT)), len(t) - 1)
            verdad = math.degrees(x[1])
            s = [verdad + d[k][i] for k in range(3)]
            if nombre == "promedio de tres":
                a = C.voto_promedio(*s)
            elif nombre == "valor medio de tres":
                a = C.voto_medio(*s)
            else:
                a = mon(s[0], s[1])
            reg["err"] = max(reg["err"], abs(a - verdad))
            reg["amax"] = max(reg.get("amax", 0.0), a)
            reg.setdefault("serie", []).append(a)
            qc = 0.0
            if a >= alfa_prot:
                reg["hasta"], reg["a"] = tt + retencion, RAD(a)
            if tt < reg["hasta"]:
                reg["n"] += 1
                qc = M.proteger_alfa(qc, reg["a"], RAD(alfa_max))
            return (act.paso(ley(qc, x[1], x[2]), DT), u0[1])

        tt, X, _ = D.simular(p, x0, mando, 20.0, DT)
        gam = X[:, 3] - X[:, 1]
        n = np.cos(gam) + X[:, 0] * np.gradient(gam, tt) / D.G
        out[nombre] = {"err_max": reg["err"], "t_activa": reg["n"] * DT,
                       "a_max": reg["amax"],
                       "dtheta_min": float(np.degrees(
                           np.min(X[:, 3] - x0[3]))),
                       "n_min": float(n.min()),
                       "dh_min": float(np.min(X[:, 4] - x0[4])),
                       "t": tt, "theta": np.degrees(X[:, 3] - x0[3]),
                       "est": np.array(reg["serie"]),
                       "s1": np.degrees(X[:, 1]) + d[0]}
    return out


def ejecutar(R=(40, 20, 10, 5, 3), cmas_pio=(-1.2, 0.15), **cambios):
    est = estabilidad(**{k: v for k, v in cambios.items()
                         if k in ("ka", "kq")})
    pio = {f"{c}|{r}": {k: v for k, v in seguir_actitud(c, r).items()
                        if k in ("pp", "max", "estado", "satura")}
           for c in cmas_pio for r in R}
    pr = proteccion()
    vo = votacion()
    return {
        "estabilidad": est, "pio": pio,
        "proteccion": {k: (v["alfa_max"] if isinstance(v, dict) else v)
                       for k, v in pr.items()},
        "votacion": {k: {c: w for c, w in v.items()
                         if c not in ("t", "theta", "est", "s1")}
                     for k, v in vo.items()},
    }


def informe(r):
    print(f"{'Cma':>6}{'margen':>8}{'t doble':>9}{'wn ley':>8}"
          f"{'z ley':>7}")
    for f in r["estabilidad"]:
        td = f"{f['t_doble']:.1f}" if f["t_doble"] else "-"
        print(f"{f['Cma']:6.2f}{f['margen']:8.1%}{td:>9}"
              f"{f['wn_ley']:8.2f}{f['zeta_ley']:7.2f}")
    for k, v in r["pio"].items():
        c, R = k.split("|")
        print(f"Cma {c:>5} R {R:>2} °/s: {v['estado']:22}"
              f" pico a pico {min(v['pp'], 999):6.1f}°")
    pr = r["proteccion"]
    print(f"Alfa máx. sin protección {pr['sin']:.1f}°, "
          f"con ella {pr['con']:.1f}°")
    for k, v in r["votacion"].items():
        print(f"{k:28} error {v['err_max']:5.1f}°  dtheta "
              f"{v['dtheta_min']:5.2f}°  n mín {v['n_min']:.2f}")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "18_mandos.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1, default=float),
        encoding="utf-8")
