"""Figura 23.2: pérdida de la propulsión por hora de vuelo según la
fracción de causa común β, para cuatro configuraciones (n rotores, k
necesarios). Tasa hipotética de 10⁻⁴ por hora por unidad y vuelos de
0,3 h. Con β > 0 todas las configuraciones redundantes caen al suelo
β·λ.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import evtol as E  # noqa: E402

LAM, T = 1e-4, 0.3
beta = np.logspace(-5, -1, 60)
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
for (n, k), ls in zip(((4, 4), (6, 5), (8, 7), (8, 6)),
                      ("-", "--", "-.", ":")):
    ax.loglog(beta * 100, [E.perdida_k_de_n(LAM, T, n, k, b) / T
                           for b in beta],
              color="black", ls=ls, label=f"{k} de {n}")
ax.loglog(beta * 100, beta * LAM, color="0.6", lw=3, alpha=0.5,
          label="suelo β·λ")
for p, et in ((1e-7, "peligrosa"), (1e-9, "catastrófica")):
    ax.axhline(p, color="0.6", lw=0.6)
    ax.text(12, p * 1.4, et, fontsize=7, color="0.3", ha="right")
ax.set_xticks([1e-3, 1e-2, 1e-1, 1, 10])
ax.set_xticklabels(["0,001", "0,01", "0,1", "1", "10"])
ax.minorticks_off()
ax.set_ylim(1e-13, 1e-3)
ax.set_xlabel("fracción de causa común β (%)")
ax.set_ylabel("pérdida por hora de vuelo")
ax.legend(frameon=False, fontsize=7, loc="lower right", ncol=2)
fig.tight_layout()
guardar(fig, "23-rotores.png")
