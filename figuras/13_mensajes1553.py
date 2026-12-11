"""Figura 13.2: cronograma de mensajes MIL-STD-1553 y su eficiencia.

Arriba, un mensaje del controlador a un terminal (BC-RT) con 4 palabras
de datos y una transferencia RT-RT, con la respuesta más lenta que
permite la norma (12 µs) y el hueco mínimo (4 µs). Abajo, la fracción
del tiempo que son datos frente al número de palabras.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import m1553 as M  # noqa: E402

fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.3),
                             gridspec_kw={"height_ratios": [1.1, 1]})
T, R, H = 20, 12, 4


def fila(ax, y, piezas):
    x = 0
    for tipo, dur in piezas:
        if tipo in ("resp", "hueco"):
            ax.add_patch(plt.Rectangle((x, y), dur, 0.6, fc="white",
                                       ec="0.6", lw=0.4, hatch="////"))
        else:
            fc = {"orden": "0.55", "datos": "white", "estado": "0.85"}[tipo]
            ax.add_patch(plt.Rectangle((x, y), dur, 0.6, fc=fc,
                                       ec="black", lw=0.5))
        x += dur
    return x


bcrt = [("orden", T)] + [("datos", T)] * 4 + [("resp", R), ("estado", T),
                                             ("hueco", H)]
rtrt = [("orden", T), ("orden", T), ("resp", R), ("estado", T)] \
    + [("datos", T)] * 4 + [("resp", R), ("estado", T), ("hueco", H)]
x1 = fila(a1, 1.0, bcrt)
x2 = fila(a1, 0.0, rtrt)
a1.text(-4, 1.3, "BC-RT", ha="right", va="center", fontsize=7)
a1.text(-4, 0.3, "RT-RT", ha="right", va="center", fontsize=7)
a1.text(x1 + 4, 1.3, f"{x1} µs", va="center", fontsize=7)
a1.text(x2 + 4, 0.3, f"{x2} µs", va="center", fontsize=7)
a1.set_xlim(-30, 235)
a1.set_ylim(-0.2, 1.8)
a1.set_yticks([])
a1.set_xlabel("tiempo (µs)")
a1.set_title("a) dos mensajes con 4 palabras de datos", loc="left")
n = list(range(1, 33))
for tipo, ls in (("BC-RT", "-"), ("RT-RT", "--")):
    a2.plot(n, [100 * M.eficiencia(k, tipo) for k in n], color="black",
            ls=ls, label=tipo)
a2.set_xlabel("palabras de datos por mensaje")
a2.set_ylabel("eficiencia (%)")
a2.set_ylim(0, 100)
a2.legend(frameon=False, loc="lower right")
a2.grid(True, color="0.88", lw=0.5)
a2.set_title("b) fracción del tiempo de bus que son datos", loc="left")
coma(a2)
fig.tight_layout()
guardar(fig, "13-mensajes1553.png")
