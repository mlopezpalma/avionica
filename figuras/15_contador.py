"""Figura 15.2: un contador con signo de 32 bits que cuenta centésimas
de segundo desborda a los 248,55 días de funcionamiento continuo.

Es la explicación que se suele dar del problema de los controladores
de generador del 787 (AD 2015-09-07); la directiva solo dice que un
contador interno desborda tras 248 días.
"""
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

dias = np.linspace(0, 400, 4001)
n = np.floor(dias * 86400 * 100)
con_signo = (n + 2 ** 31) % 2 ** 32 - 2 ** 31
fig, ax = plt.subplots(figsize=(ANCHO, 2.3))
ax.plot(dias, con_signo / 1e9, color="black")
lim = 2 ** 31 / 100 / 86400
ax.axvline(lim, color="0.5", lw=0.6, ls="--")
ax.text(lim + 5, 1.5, f"{lim:.2f} días".replace(".", ","), fontsize=7)
ax.axhline(0, color="0.8", lw=0.5)
ax.set_xlabel("días con el equipo encendido sin interrupción")
ax.set_ylabel("valor del contador (×10⁹)")
ax.set_xlim(0, 400)
coma(ax, "x")
from matplotlib.ticker import FuncFormatter  # noqa: E402
ax.yaxis.set_major_formatter(FuncFormatter(
    lambda v, _: f"{v:g}".replace("-", "−").replace(".", ",")))
fig.tight_layout()
guardar(fig, "15-contador.png")
