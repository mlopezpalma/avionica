"""Figura 23.1: potencia ideal por unidad de empuje en estacionario
frente a la carga de disco, P/T = √(DL/2ρ), a nivel del mar y a
1000 m con ISA+20. Puntos: el dron del laboratorio 21 y el eVTOL del
laboratorio 23 (los dos inventados).
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import atmosfera as ISA  # noqa: E402
from avionica import dron as D  # noqa: E402
from avionica import evtol as E  # noqa: E402

dl = np.logspace(1.5, 3.5, 100)
fig, ax = plt.subplots(figsize=(ANCHO, 2.6))
for rho, ls, et in ((ISA.RHO0, "-", "nivel del mar, ISA"),
                    (ISA.densidad(1000, 20), "--", "1000 m, ISA+20")):
    ax.loglog(dl, [E.potencia_por_peso_ideal(x, rho) for x in dl],
              color="black", ls=ls, label=et)
for nombre, masa, n, dia in (("dron (cap. 21)", 4.5, 4, 0.38),
                             ("eVTOL (cap. 23)", 2200, 6, 2.9)):
    x = masa * ISA.G0 / D.area_rotores(n, dia)
    y = E.potencia_por_peso_ideal(x, ISA.RHO0)
    ax.plot(x, y, "o", mfc="white", mec="black", ms=5)
    ax.annotate(nombre, (x, y), xytext=(5, -11),
                textcoords="offset points", fontsize=7)
ax.set_xticks([50, 100, 300, 1000, 3000])
ax.set_xticklabels(["50", "100", "300", "1000", "3000"])
ax.set_yticks([3, 5, 10, 20, 30])
ax.set_yticklabels(["3", "5", "10", "20", "30"])
ax.minorticks_off()
ax.set_xlabel("carga de disco (N/m²)")
ax.set_ylabel("potencia ideal por empuje (W/N)")
ax.legend(frameon=False, loc="upper left", fontsize=7)
fig.tight_layout()
guardar(fig, "23-carga-disco.png")
