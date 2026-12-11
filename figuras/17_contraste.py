"""Figura: contraste de una pantalla frente a la luz ambiente.

Lr = ρ·E/π; CR = (Lon + Lr)/(Loff + Lr). Pantallas HIPOTÉTICAS:
Lon = 300 y 1000 cd/m², Loff = 1 cd/m², reflectancia del 1 % y 4 %.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import pantallas as P  # noqa: E402

E = np.logspace(0, 5, 300)
fig, ax = plt.subplots(figsize=(ANCHO, 2.6))
for (lon, rho), ls in zip(((1000, 0.01), (1000, 0.04), (300, 0.01),
                           (300, 0.04)), ("-", "--", "-.", ":")):
    cr = [P.contraste(lon, 1.0, e, rho) for e in E]
    ax.loglog(E, cr, color="black", ls=ls,
              label=f"{lon} cd/m², ρ = {100 * rho:.0f} %")
ax.axhline(3, color="0.6", lw=0.6)
ax.text(1.2, 3.3, "CR = 3 (umbral del laboratorio)", fontsize=7,
        color="0.3")
ax.set_xlabel("iluminancia sobre la pantalla (lux)")
ax.set_ylabel("contraste CR")
ax.legend(frameon=False, loc="upper right")
fig.tight_layout()
guardar(fig, "17-contraste.png")
