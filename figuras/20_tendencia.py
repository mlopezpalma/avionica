"""Figura 20-tendencia: margen de temperatura de gases (INVENTADO).

Puntos cada 100 ciclos, recta por mínimos cuadrados, banda de ±2 s
(s: error típico de los residuos) y límite de 15 °C.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import datos_vuelo as F  # noqa: E402

c, m = F.margen_egt_didactico()
tn = F.tendencia(c, m, 15.0)
x = np.linspace(0, 4800, 100)
y = tn["pendiente"] * x + tn["ordenada"]
fig, ax = plt.subplots(figsize=(ANCHO, 2.4))
ax.fill_between(x, y - 2 * tn["s"], y + 2 * tn["s"], color="0.88")
ax.plot(c, m, "o", ms=3, color="black", mfc="white", label="medido")
ax.plot(x, y, color="black", lw=1, label="recta ajustada")
ax.axhline(15, color="0.4", ls="--", lw=0.7)
ax.text(100, 16, "límite: 15 °C", fontsize=7)
ax.axvline(tn["cruce"], color="0.4", ls=":", lw=0.7)
ax.text(tn["cruce"] + 60, 40, "cruce\nprevisto", fontsize=7)
ax.set_xlabel("ciclos del motor")
ax.set_ylabel("margen de EGT (°C)")
ax.set_xlim(0, 4800)
ax.legend(frameon=False, fontsize=7, loc="upper right")
coma(ax)
fig.tight_layout()
guardar(fig, "20-tendencia.png")
