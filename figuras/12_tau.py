"""Figura 12.1: cuándo salta el TA y el RA en el nivel 5.

Distancia a la que se cumple la prueba horizontal frente a la
velocidad de acercamiento, con la tau modificada de TCAS II y los
umbrales del nivel de sensibilidad 5 (tau 40 y 25 s; DMOD 0,75 y
0,55 NM; FAA AC 90-120).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import anticolision as K  # noqa: E402

v = np.linspace(1, 1200, 400)            # kt de acercamiento
fig, ax = plt.subplots(figsize=(ANCHO, 2.8))
u = K.UMBRALES[5]
for tau, dmod, ls, et in ((u[0], u[2], "--", "TA"),
                          (u[1], u[3], "-", "RA")):
    # τ_mod = (r² − DMOD²)/(r·v) = τ  →  r² − τ·v·r − DMOD² = 0
    tv = tau * v / 3600
    r = (tv + np.sqrt(tv ** 2 + 4 * dmod ** 2)) / 2
    ax.plot(v, r, ls=ls, color="black", label=f"{et}: τ = {tau} s, "
            f"DMOD = {dmod:g} NM".replace(".", ","))
    ax.plot(v, tv, ls=":", color="0.5", lw=0.8)
ax.text(1180, 3.6, "punteadas: sin DMOD (r = τ·v)", fontsize=7, color="0.35",
        ha="right")
ax.set_xlabel("velocidad de acercamiento (kt)")
ax.set_ylabel("distancia de la alerta (NM)")
ax.set_xlim(0, 1200)
ax.set_ylim(0, 14)
coma(ax)
ax.legend(loc="upper left", frameon=False)
ax.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "12-tau.png")
