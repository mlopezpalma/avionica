"""Figura 15.1: plan estático de cuatro particiones en un marco mayor.

Particiones inventadas (periodo y presupuesto): mandos 25 y 5 ms,
datos de aire 50 y 8 ms, pantallas 100 y 20 ms, mantenimiento 200 y
20 ms. Plan de avionica/particiones.py: ventanas lo antes posible, por
orden de periodo. Se marca el mayor hueco de la partición de pantallas.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import particiones as P  # noqa: E402

PART = [{"nombre": "mandos", "periodo": 250, "presupuesto": 50},
        {"nombre": "datos de aire", "periodo": 500, "presupuesto": 80},
        {"nombre": "pantallas", "periodo": 1000, "presupuesto": 200},
        {"nombre": "mantenimiento", "periodo": 2000, "presupuesto": 200}]
ven, mm = P.plan(PART)
nombres = [p["nombre"] for p in PART]
grises = ["0.2", "0.45", "0.7", "0.88"]
fig, ax = plt.subplots(figsize=(ANCHO, 2.1))
for i, d, n in ven:
    k = nombres.index(n)
    ax.broken_barh([(i / 10, d / 10)], (3 - k - 0.35, 0.7),
                   facecolors=grises[k], edgecolor="black", lw=0.4)
mias = sorted((i, i + d) for i, d, n in ven if n == "pantallas")
huecos = [(a[1], b[0]) for a, b in zip(mias, mias[1:])]
huecos.append((mias[-1][1], mias[0][0] + mm))
a, b = max(huecos, key=lambda h: h[1] - h[0])
ax.annotate("", xy=(min(b, mm) / 10, 1.45), xytext=(a / 10, 1.45),
            arrowprops={"arrowstyle": "<->", "lw": 0.7})
ax.text((a + min(b, mm)) / 20, 1.47, "mayor hueco", ha="center", va="bottom",
        fontsize=7)
for t in range(0, mm + 1, 250):
    ax.axvline(t / 10, color="0.75", lw=0.4, zorder=0)
ax.set_yticks([3, 2, 1, 0])
ax.set_yticklabels(nombres, fontsize=7)
ax.set_xlim(0, mm / 10)
ax.set_xlabel("tiempo dentro del marco mayor (ms); líneas cada 25 ms")
fig.tight_layout()
guardar(fig, "15-plan653.png")
