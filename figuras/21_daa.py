"""Figura 21.2: por qué detectar y evitar es difícil en un dron.

a) Distancia a la que hay que detectar a un intruso de frente según
la velocidad de cierre, para tres presupuestos de tiempo (detectar,
decidir y maniobrar; hipotéticos). b) Tamaño angular de un dron de
0,5 m frente a la distancia, comparado con un minuto de arco.
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import dron as D  # noqa: E402

fig, (a, b) = plt.subplots(1, 2, figsize=(ANCHO, 2.4))
vc = np.linspace(10, 120, 50)
for tt, ls in ((15, ":"), (25, "-"), (35, "--")):
    a.plot(vc, [D.alcance_necesario(v, 0, 0, tt) / 1000 for v in vc],
           color="black", ls=ls, label=f"{tt} s")
a.set_xlabel("velocidad de cierre (m/s)")
a.set_ylabel("alcance necesario (km)")
a.legend(frameon=False, title="tiempo total", fontsize=7,
         title_fontsize=7)
a.set_title("a)", loc="left")
coma(a)
d = np.linspace(100, 3000, 100)
b.plot(d, [math.degrees(0.5 / x) * 60 for x in d], color="black")
b.axhline(1, color="0.5", lw=0.8, ls="--")
b.text(3000, 1.25, "1′ de arco", ha="right", fontsize=7, color="0.3")
b.set_yscale("log")
b.set_yticks([0.5, 1, 2, 5, 10])
b.set_yticklabels(["0,5", "1", "2", "5", "10"])
b.minorticks_off()
b.set_xlabel("distancia (m)")
b.set_ylabel("tamaño angular (′)")
b.set_title("b)", loc="left")
coma(b, "x")
fig.tight_layout()
guardar(fig, "21-daa.png")
