"""Figura 12.2: un cruce idealizado al mismo nivel (FL360).

Geometría INVENTADA inspirada en Überlingen (cruce en ángulo recto,
480 kt, sin reconstruir el accidente). Diferencia de altitud entre
los dos aviones frente al tiempo que falta para el máximo acercamiento:
si los dos cumplen el RA, si uno sigue una orden de descender y si
nadie hace nada.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import anticolision as K  # noqa: E402

a, b = K.geometria(90, 480, 480, 90.0, 36000, 36000)
base = K.encuentro(dict(a), dict(b))
a2, b2 = dict(a), dict(b)
a2["respuesta"], a2["orden"] = "ignora", (base["t_ra"], -1500.0)
conf = K.encuentro(a2, b2)
fig, ax = plt.subplots(figsize=(ANCHO, 2.8))
for r, ls, et in ((base, "-", "los dos cumplen el RA"),
                  (conf, "--", "uno sigue la orden de descender")):
    t = np.array(r["tray"]["t"]) - r["t_cpa"]
    dz = np.array(r["tray"]["za"]) - np.array(r["tray"]["zb"])
    ax.plot(t, dz, ls=ls, color="black", label=et)
ax.axhline(0, color="0.5", lw=0.8, ls=":")
ax.text(-88, 60 - 160, "nadie responde: 0 ft", fontsize=7, color="0.35")
for tt, et in ((-base["aviso_ta_s"], "TA"), (-base["aviso_ra_s"], "RA")):
    ax.axvline(tt, color="0.6", lw=0.6)
    ax.text(tt + 1, -300, et, fontsize=7)
ax.set_xlim(-90, 5)
ax.set_ylim(-350, 1800)
ax.set_xlabel("tiempo hasta el máximo acercamiento (s)")
ax.set_ylabel("diferencia de altitud (ft)")
ax.legend(loc="upper left", frameon=False)
ax.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "12-encuentro.png")
