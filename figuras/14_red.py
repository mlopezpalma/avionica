"""Figura 14.3: la red AFDX inventada del laboratorio 14 (red A).

Ocho sistemas finales unidos a dos conmutadores; cada línea es un
enlace full-duplex de 100 Mbit/s. La red B, idéntica, no se dibuja.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402

D = Path(__file__).resolve().parents[1] / "datos" / "14_red_afdx.json"
red = json.loads(D.read_text("utf-8"))
fig, ax = plt.subplots(figsize=(ANCHO, 2.2))
pos_sw = {"SW1": (1.5, 1.0), "SW2": (4.5, 1.0)}
for sw, (x, y) in pos_sw.items():
    ax.add_patch(plt.Rectangle((x - 0.45, y - 0.2), 0.9, 0.4, fc="0.6", zorder=2,
                               ec="black", lw=0.6))
    ax.text(x, y, sw, ha="center", va="center", fontsize=7.5, zorder=3,
            color="white")
    ess = red["conmutadores"][sw]
    for k, es in enumerate(ess):
        ex = x + (-0.55 if k % 2 == 0 else 0.55)
        ey = 2.0 if k < 2 else 0.0
        ax.plot([ex, x], [ey, y], color="black", lw=0.6, zorder=0)
        ax.add_patch(plt.Rectangle((ex - 0.4, ey - 0.17), 0.8, 0.34,
                                   fc="white", ec="black", lw=0.6, zorder=2))
        ax.text(ex, ey, es, ha="center", va="center", fontsize=7, zorder=3)
ax.plot([1.95, 4.05], [1.0, 1.0], color="black", lw=1.6)
ax.text(3.0, 1.12, "enlace entre", ha="center", fontsize=7)
ax.text(3.0, 0.78, "conmutadores", ha="center", fontsize=7)
ax.set_xlim(0.3, 5.7)
ax.set_ylim(-0.35, 2.35)
ax.axis("off")
fig.tight_layout()
guardar(fig, "14-red.png")
