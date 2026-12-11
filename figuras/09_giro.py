"""Figura 9.2: geometría de un giro «fly-by» de 60° a 250 kt y 25°.

El FMS empieza a girar una distancia de anticipación antes del punto
de recorrido y no lo sobrevuela: pasa a una distancia «recorte».
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import fms as M  # noqa: E402

R = M.radio_giro(250 * M.KT, 25) / M.NM
dpsi = math.radians(60)
L = M.anticipacion(R, 60)
# tramo 1 hacia el norte hasta el punto P = (0, 0); tramo 2 a 60° de rumbo
fig, ax = plt.subplots(figsize=(ANCHO * 0.75, ANCHO * 0.62))
ax.plot([0, 0], [-4.5, 0], color="0.6", ls="--", lw=0.8)
d2 = np.array([math.sin(dpsi), math.cos(dpsi)])
ax.plot([0, 4.5 * d2[0]], [0, 4.5 * d2[1]], color="0.6", ls="--", lw=0.8)
# centro del arco a la derecha del tramo 1, a distancia R
c = np.array([R, -L])
a = np.linspace(math.pi, math.pi - dpsi, 60)
arco = c[:, None] + R * np.vstack([np.cos(a), np.sin(a)])
ax.plot([0, 0], [-4.5, -L], color="black", lw=1.2)
ax.plot(arco[0], arco[1], color="black", lw=1.2)
fin = arco[:, -1]
ax.plot([fin[0], fin[0] + 3 * d2[0]], [fin[1], fin[1] + 3 * d2[1]],
        color="black", lw=1.2)
ax.plot(0, 0, "^", color="black", ms=5)
ax.text(-0.25, 0.1, "punto de\nrecorrido", ha="right", fontsize=7)
ax.plot(*c, "+", color="0.4", ms=6)
ax.plot([c[0], 0], [c[1], -L], color="0.4", lw=0.6)
ax.text(c[0] / 2, -L - 0.35, f"R = {R:.2f} NM".replace(".", ","),
        ha="center", fontsize=7)
ax.annotate("", xy=(-0.35, 0), xytext=(-0.35, -L),
            arrowprops=dict(arrowstyle="<->", lw=0.6))
ax.text(-0.45, -L / 2, f"anticipación\n{L:.2f} NM".replace(".", ","),
        ha="right", va="center", fontsize=7)
ax.set_aspect("equal")
ax.set_xlim(-2.6, 3.2)
ax.set_ylim(-4.0, 2.4)
ax.set_xlabel("este (NM)")
ax.set_ylabel("norte (NM)")
fig.tight_layout()
guardar(fig, "09-giro.png")
