"""Figura 7.2: el embudo del ILS en una pista inventada de 3000 m.

Desvío que da la escala completa (dos puntos) frente a la distancia al
umbral: a) lateral, del localizador, con la antena 300 m tras el final
de la pista y 0,155 DDM a ±105 m en el umbral; b) vertical, de la senda
de 3°, con 0,0875 DDM por punto a 0,12·θ. Se toma el origen de la senda
en el umbral (simplificación).
"""
import math
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import radionav as R  # noqa: E402

LP, DA = 3000.0, 300.0
d = np.linspace(0, 10, 200)
dm = d * R.MILLA
semi = np.array([R.anchura_loc(x + LP + DA, LP + DA) for x in dm])
h = np.array([R.gp_altura(x) for x in dm])
arriba = np.array([R.gp_altura(x, 3 * 1.24) for x in dm]) - h
abajo = h - np.array([R.gp_altura(x, 3 * 0.76) for x in dm])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.3))
a1.fill_between(d, -semi, semi, color="0.88")
a1.plot(d, semi, "k-", d, -semi, "k-")
a1.axhline(0, color="k", lw=0.5, ls="--")
a1.set_xlabel("distancia al umbral (NM)")
a1.set_ylabel("desvío lateral (m)")
a1.set_title("a) localizador")
a2.fill_between(d, h - abajo, h + arriba, color="0.88")
a2.plot(d, h, "k--", lw=0.8)
a2.plot(d, h + arriba, "k-", d, h - abajo, "k-")
a2.set_xlabel("distancia al umbral (NM)")
a2.set_ylabel("altura (m)")
a2.set_title("b) senda de 3°")
for a in (a1, a2):
    a.set_xlim(10, 0)
    coma(a)
fig.tight_layout()
guardar(fig, "07-ils.png")
