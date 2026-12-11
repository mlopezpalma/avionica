"""Figura 3: conexiones de una malla 429 frente a una red AFDX doble.

n equipos que se hablan todos con todos: entradas de receptor 429
(n(n − 1)) y pares 429 (un emisor por par, 20 receptores como mucho),
frente a enlaces a los conmutadores de las redes A y B (2n).
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import arquitectura as A  # noqa: E402

n = list(range(2, 101))
fig, ax = plt.subplots(figsize=(ANCHO, 2.6))
ax.loglog(n, [k * (k - 1) for k in n], color="black",
          label="entradas de receptor ARINC 429")
ax.loglog(n, [A.malla_429(k) for k in n], color="black", ls="--",
          label="pares ARINC 429")
ax.loglog(n, [A.enlaces_afdx(k) for k in n], color="0.45", ls="-.",
          label="enlaces AFDX (redes A y B)")
ax.set_xlabel("equipos que se hablan todos con todos")
ax.set_ylabel("conexiones")
ax.legend(frameon=False, loc="upper left")
ax.grid(True, which="major", color="0.85", lw=0.5)
fig.tight_layout()
guardar(fig, "01-malla.png")
