"""Figura 10.1: alcance de la VHF frente a la altitud del avión.

Horizonte radioeléctrico con antena en tierra a 20 m, sin refracción
(k = 1) y con la refracción normal (k = 4/3). Marca las altitudes del
laboratorio 10.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import comunicaciones as K  # noqa: E402
from avionica.formato import es  # noqa: E402

h_ft = np.linspace(0, 45000, 300)
h_m = h_ft * 0.3048
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
for k, ls, et in ((4 / 3, "-", "k = 4/3 (refracción normal)"),
                  (1.0, "--", "k = 1 (sin refracción)")):
    d = [K.horizonte_km(h, 20, k) for h in h_m]
    ax.plot(h_ft / 1000, d, ls=ls, color="black", label=et)
for fl in (100, 200, 350):
    d = K.horizonte_km(fl * 100 * 0.3048, 20)
    ax.plot(fl / 10, d, "o", color="0.4", ms=3.5)
    ax.annotate(f"FL{fl}: {es(d, 0)} km", (fl / 10, d),
                xytext=(-62, 6), textcoords="offset points", fontsize=7)
ax.set_xlabel("altitud del avión (miles de ft)")
ax.set_ylabel("alcance con visión directa (km)")
ax.set_xlim(0, 45)
ax.set_ylim(0, 550)
coma(ax)
ax.legend(loc="lower right", frameon=False)
ax.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "10-horizonte.png")
