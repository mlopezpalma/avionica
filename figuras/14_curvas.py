"""Figura 14.1: cálculo de red en un puerto AFDX.

Curva de llegada agregada de tres enlaces virtuales (ráfaga de una
trama cada uno y tasa Lmax/BAG) y curva de servicio de un puerto de
100 Mbit/s con 16 µs de latencia supuesta. La cota del retardo es la
mayor distancia horizontal entre las dos.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import afdx  # noqa: E402

flujos = [(afdx.en_linea(1518) * 8, afdx.ancho_vl(1518, 8)),
          (afdx.en_linea(500) * 8, afdx.ancho_vl(500, 4)),
          (afdx.en_linea(200) * 8, afdx.ancho_vl(200, 2))]
T = 16e-6
d, _ = afdx.cota_puerto(flujos, T)
B = sum(b for b, _ in flujos)
R = sum(x for _, x in flujos)
t = np.linspace(0, 300e-6, 400)
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
ax.plot(t * 1e6, (B + R * t) / 1000, color="black",
        label="llegada: Σb + Σr·t")
ax.plot(t * 1e6, np.maximum(0, afdx.NBW * (t - T)) / 1000, color="black",
        ls="--", label="servicio: R·(t − T)")
ax.annotate("", xy=(d * 1e6, B / 1000), xytext=(0, B / 1000),
            arrowprops={"arrowstyle": "<->", "lw": 0.8})
ax.text(d * 1e6 / 2, B / 1000 + 0.6, f"cota = T + Σb/R = {d * 1e6:.0f} µs"
        .replace(".", ","), ha="center", fontsize=7)
ax.axvline(T * 1e6, color="0.6", lw=0.6)
ax.text(T * 1e6 + 3, 22, "T", fontsize=7, color="0.3")
ax.set_xlabel("tiempo (µs)")
ax.set_ylabel("kbit acumulados")
ax.set_xlim(0, 300)
ax.set_ylim(0, 28)
ax.legend(frameon=False, loc="lower right")
coma(ax)
fig.tight_layout()
guardar(fig, "14-curvas.png")
