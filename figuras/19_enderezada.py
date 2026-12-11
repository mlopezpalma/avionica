"""Figura 19-enderezada: senda de 3° y enderezada exponencial.

72 m/s, enderezada desde 15 m para tocar a 0,6 m/s (datos del texto).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import guiado as GU  # noqa: E402

V, H0, VT = 72.0, 15.0, 0.6
vz = GU.senda(V, 3.0)
e = GU.enderezada(H0, vz, VT)
t = np.linspace(0, e["t_toma"], 200)
h = e["h_obj"] + (H0 - e["h_obj"]) * np.exp(-t / e["tau"])
x = V * t
xs = np.linspace(-H0 / math.tan(math.radians(3)) * 1.6, 0, 50)
fig, ax = plt.subplots(figsize=(ANCHO, 2.3))
ax.plot(xs, H0 - xs * math.tan(math.radians(3)), color="black",
        label="senda de 3°")
ax.plot(x, h, color="black", ls="--", label="enderezada")
ax.plot(np.linspace(0, x[-1] * 1.3, 2),
        H0 - np.linspace(0, x[-1] * 1.3, 2) * math.tan(math.radians(3)),
        color="0.6", ls=":", label="senda de 3° prolongada")
ax.axhline(0, color="0.3", lw=0.8)
ax.set_xlabel("distancia desde el inicio de la enderezada (m)")
ax.set_ylabel("altura (m)")
ax.set_ylim(-2, 26)
ax.legend(frameon=False)
coma(ax)
fig.tight_layout()
guardar(fig, "19-enderezada.png")
