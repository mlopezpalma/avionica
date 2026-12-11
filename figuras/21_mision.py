"""Figura 21.1: la misión del laboratorio vista desde arriba.

Trayectoria nominal y trayectoria con el enlace perdido entre 90 y
130 s (regreso a casa), con viento de 6 m/s hacia el este. Dron y
misión inventados (datos/mision_dron.json).
"""
import importlib.util
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import dron as D  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
m = json.loads((RAIZ / "datos/mision_dron.json").read_text("utf-8"))
nom = D.volar(m)["registro"]
sin = D.volar(m, perdida_enlace=(90.0, 130.0))["registro"]

fig, ax = plt.subplots(figsize=(ANCHO, 3.2))
ax.plot([f[2] for f in nom], [f[1] for f in nom], color="black",
        lw=1.0, label="misión completa")
ax.plot([f[2] for f in sin], [f[1] for f in sin], color="0.5",
        ls="--", lw=1.2, label="enlace perdido a los 90 s")
rtl = next(f for f in sin if f[7] == "RTL")
ax.plot(rtl[2], rtl[1], "x", color="black", ms=6)
ax.annotate("salvaguarda: RTL", (rtl[2], rtl[1]),
            xytext=(rtl[2] + 8, rtl[1] - 70), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.5))
for k, p in enumerate(m["puntos"], 1):
    ax.plot(p[1], p[0], "o", mfc="white", mec="black", ms=5)
    ax.annotate(str(k), (p[1], p[0]),
                xytext=(-10, 4) if k == 1 else (4, 4),
                textcoords="offset points", fontsize=7)
ax.plot(0, 0, "s", color="black", ms=5)
ax.annotate("casa", (0, 0), xytext=(-8, -11), textcoords="offset points",
            fontsize=7)
ax.annotate("", xy=(345, 240), xytext=(285, 240),
            arrowprops=dict(arrowstyle="->", lw=1.0))
ax.text(315, 250, "viento 6 m/s", ha="center", fontsize=7)
ax.set_xlabel("este (m)")
ax.set_ylabel("norte (m)")
ax.set_aspect("equal")
ax.set_xlim(-60, 360)
ax.set_ylim(-40, 330)
coma(ax)
ax.legend(frameon=False, loc="center", bbox_to_anchor=(0.45, 0.72),
          fontsize=7)
fig.tight_layout()
guardar(fig, "21-mision.png")
