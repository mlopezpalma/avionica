"""Figura 8.3: errores horizontales de un registro NMEA inventado.

Receptor parado 15 min; errores correlados (Gauss-Markov, 120 s).
Círculo: radio que contiene el 95 % de los fijos.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import gnss as G  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab08", RAIZ / "laboratorios" / "08_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

lineas = lab.NMEA.read_text(encoding="ascii").splitlines()
fijos = [f for f in map(G.leer_gga, lineas) if f]
e = G.errores_horizontales(fijos, lab.REF)
h95 = np.percentile(np.hypot(e[:, 0], e[:, 1]), 95)
fig, ax = plt.subplots(figsize=(ANCHO * 0.62, ANCHO * 0.62))
ax.plot(e[:, 0], e[:, 1], color="0.55", lw=0.5)
ax.plot(e[:, 0], e[:, 1], ".", color="black", ms=1.5)
a = np.linspace(0, 2 * np.pi, 200)
ax.plot(h95 * np.cos(a), h95 * np.sin(a), color="black", ls="--", lw=0.8)
ax.plot(0, 0, "+", color="black", ms=8)
ax.text(0.03, 0.03, "círculo del 95 %", transform=ax.transAxes, fontsize=7)
ax.set_aspect("equal")
ax.set_xlabel("error este (m)")
ax.set_ylabel("error norte (m)")
lim = 1.15 * h95
ax.set_xlim(-lim, lim)
ax.set_ylim(-lim, lim)
coma(ax)
fig.tight_layout()
guardar(fig, "08-nmea.png")
