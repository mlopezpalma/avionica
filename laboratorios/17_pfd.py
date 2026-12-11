"""Laboratorio 17: un prototipo de PFD alimentado por el simulador.

El avión es el hipotético de avionica/dinamica.py (no es ningún avión
real ni JSBSim). Una maniobra: un tirón del timón de profundidad en
crucero y un alabeo prescrito (inventado), para que el horizonte gire.
El PFD se dibuja con matplotlib a partir de lo que «llega» por el bus:
los datos del simulador retrasados por un presupuesto de latencia
hipotético. Mide cuánto se desplaza la actitud presentada de la real.

Uso: python laboratorios/17_pfd.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import arquitectura as A  # noqa: E402
from avionica import atmosfera as ISA  # noqa: E402
from avionica import dinamica as D  # noqa: E402
from avionica import pantallas as P  # noqa: E402

RESULTADOS = Path(__file__).resolve().parents[1] / "resultados"
KT, FT = 1852 / 3600, 0.3048
DT = 0.005                     # s, paso de integración

# Etapas de la cadena sensor -> pantalla (valores HIPOTÉTICOS)
ETAPAS = [
    ("muestreo de la IRS (50 Hz)", "muestreo", 1 / 50),
    ("palabra ARINC 429 rápida", "fijo",
     (A.BITS_PALABRA + A.HUECO) / A.A429_ALTA),
    ("cálculo del generador gráfico", "fijo", 0.015),
    ("cuadro de la pantalla (60 Hz)", "muestreo", 1 / 60),
    ("respuesta del cristal líquido", "fijo", 0.010),
]


def maniobra(t_fin=30.0, tiron=-1.5, t0=2.0, t1=5.0):
    """Simula el avión con un escalón de profundidad de `tiron` grados
    entre t0 y t1 s (negativo: morro arriba)."""
    p = D.avion("crucero")
    x0, u0 = D.equilibrio(230.0, 10000.0, p)

    def ley(t, x):
        de = u0[0] + (math.radians(tiron) if t0 <= t < t1 else 0.0)
        return (de, u0[1])

    t, X, _ = D.simular(p, x0, ley, t_fin, DT)
    return t, X


def alabeo(t):
    """Alabeo prescrito (inventado): de 0 a 20° entre 8 y 12 s."""
    s = np.clip((np.asarray(t) - 8.0) / 4.0, 0.0, 1.0)
    return 20.0 * (3 * s ** 2 - 2 * s ** 3)


def cas(V, h):
    """Velocidad calibrada (m/s) a partir de la verdadera V (m/s) a la
    altitud h (m), flujo subsónico isentrópico (capítulo de datos de
    aire): presión de impacto qc y velocidad que la daría al nivel
    del mar."""
    p, a = ISA.presion(h), ISA.sonido(h)
    qc = p * ((1 + 0.2 * (V / a) ** 2) ** 3.5 - 1)
    return ISA.A0 * math.sqrt(5 * ((qc / ISA.P0 + 1) ** (2 / 7) - 1))


def estado(t, X, i):
    """Magnitudes que presenta el PFD en la muestra i. La cinta de
    velocidad presenta la calibrada, no la verdadera."""
    V, a, q, th, h = X[i]
    return {"t": float(t[i]), "cabeceo": math.degrees(th),
            "alabeo": float(alabeo(t[i])), "V_kt": cas(V, h) / KT,
            "Vv_kt": V / KT,
            "h_ft": h / FT,
            "vs_fpm": V * math.sin(th - a) / FT * 60,
            "q": math.degrees(q)}


def retrasar(t, y, tau):
    """Señal presentada: la real vista tau segundos tarde."""
    return np.interp(t - tau, t, y, left=y[0])


def ejecutar(etapas=ETAPAS, tiron=-1.5, d_ojo=750.0, h_car=4.0,
             mm_10grados=25.0):
    t, X = maniobra(tiron=tiron)
    lat = P.latencia(etapas)
    th = np.degrees(X[:, 3])
    q = np.degrees(X[:, 2])
    err = np.abs(retrasar(t, th, lat["peor"]) - th)
    i_max = int(np.argmax(err))
    conf = P.mm_por_grado(d_ojo)
    return {
        "latencia": lat,
        "q_max": float(np.max(np.abs(q))),
        "err_max": float(err[i_max]), "t_err_max": float(t[i_max]),
        "err_formula": P.error_por_latencia(float(np.max(np.abs(q))),
                                            lat["peor"]),
        "cabeceo_max": float(np.max(th)), "cabeceo_ini": float(th[0]),
        "dh_max_ft": float(np.max(X[:, 4]) - X[0, 4]) / FT,
        "dV_min_kt": float(np.min(X[:, 0]) - X[0, 0]) / KT,
        "legibilidad": {"d_ojo_mm": d_ojo, "h_car_mm": h_car,
                        "arcmin": P.angulo_visual(h_car, d_ojo)},
        "escalera": {"mm_10grados": mm_10grados,
                     "conforme_mm_10grados": 10 * conf,
                     "compresion": 10 * conf / mm_10grados},
        "cuadros": [estado(t, X, i) for i in
                    (0, int(4 / DT), int(12 / DT), int(20 / DT))],
    }


def dibujar(ax, c):
    """Dibuja un PFD esquemático en ax con el estado c (de estado()).

    Alabeo a la derecha: el horizonte gira en sentido antihorario.
    Morro arriba: el horizonte baja. Todo se recorta a su ventana.
    """
    from matplotlib.patches import Rectangle
    import matplotlib.transforms as mt
    ax.set_xlim(-1.75, 1.9)
    ax.set_ylim(-1.2, 1.1)
    ax.set_aspect("equal")
    ax.axis("off")
    k = 0.04                             # unidades de dibujo por grado
    rot = mt.Affine2D().rotate_deg(c["alabeo"]) + ax.transData
    dy = -c["cabeceo"] * k
    marco = Rectangle((-0.9, -1.0), 1.8, 2.0, fill=False, lw=0.8,
                      zorder=5)
    ax.add_patch(marco)
    piezas = [Rectangle((-3, dy), 6, 3, color="0.82", transform=rot),
              Rectangle((-3, dy - 3), 6, 3, color="0.50", transform=rot)]
    piezas += ax.plot([-3, 3], [dy, dy], color="white", lw=1.0,
                      transform=rot)
    for g in range(-20, 25, 5):          # escalera de cabeceo
        if g == 0:
            continue
        y = dy + g * k
        w = 0.28 if g % 10 == 0 else 0.14
        piezas += ax.plot([-w, w], [y, y], color="black", lw=0.7,
                          transform=rot)
        if g % 10 == 0:
            piezas.append(ax.text(w + 0.05, y, f"{abs(g)}", fontsize=7,
                                  va="center", transform=rot))
    for pz in piezas:
        if isinstance(pz, Rectangle):
            ax.add_patch(pz)
        pz.set_clip_on(True)
        pz.set_clip_path(marco)
    ax.plot([-0.45, -0.12, -0.12], [0, 0, -0.06], color="black", lw=2.2,
            zorder=6)
    ax.plot([0.45, 0.12, 0.12], [0, 0, -0.06], color="black", lw=2.2,
            zorder=6)
    ax.plot([0], [0], "s", color="black", ms=3, zorder=6)
    for x0, val, et in ((-1.62, c["V_kt"], "kt"),
                        (0.96, c["h_ft"], "ft")):
        cinta = Rectangle((x0, -1.0), 0.66, 2.0, color="0.25")
        ax.add_patch(cinta)
        paso = 10 if et == "kt" else 100
        base = round(val / paso) * paso
        for j in range(-5, 6):
            v = base + j * paso
            y = (v - val) / paso * 0.22
            tx = ax.text(x0 + 0.62, y, f"{v:.0f}", color="white",
                         fontsize=7, ha="right", va="center")
            tx.set_clip_on(True)
            tx.set_clip_path(cinta)
        ax.add_patch(Rectangle((x0 - 0.02, -0.11), 0.70, 0.22,
                               color="black", ec="white", lw=0.6,
                               zorder=7))
        ax.text(x0 + 0.62, 0, f"{val:.0f}", color="white", fontsize=7.5,
                ha="right", va="center", weight="bold", zorder=8)
        ax.text(x0 + 0.33, -1.13, et, fontsize=7, ha="center")
    ax.text(1.80, 0.0, f"{c['vs_fpm']:+.0f} ft/min", fontsize=7,
            va="center", ha="center", rotation=90)

def informe(r):
    lat = r["latencia"]
    print(f"{'etapa':32}{'media ms':>10}{'peor ms':>9}")
    for e in lat["tabla"]:
        print(f"{e['etapa']:32}{1000 * e['media']:10.1f}"
              f"{1000 * e['peor']:9.1f}")
    print(f"{'total':32}{1000 * lat['media']:10.1f}"
          f"{1000 * lat['peor']:9.1f}")
    print(f"q máx {r['q_max']:.2f} °/s; error de actitud máx "
          f"{r['err_max']:.3f}° (fórmula {r['err_formula']:.3f}°)")
    lg = r["legibilidad"]
    print(f"carácter de {lg['h_car_mm']} mm a {lg['d_ojo_mm']:.0f} mm:"
          f" {lg['arcmin']:.1f} minutos de arco")


if __name__ == "__main__":
    res = ejecutar()
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "17_pfd.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1),
        encoding="utf-8")
