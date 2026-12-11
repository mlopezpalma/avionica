"""Figura 9.1: error de posición de la inercial sola y del filtro.

Laboratorio 9: sesgos hipotéticos de 0,02 y −0,015 m/s², GNSS de 3 m
cada segundo, sin GNSS entre 200 y 260 s (zona gris). Banda: radio del
95 % que el propio filtro predice con su covarianza.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import kalman as K  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab09", RAIZ / "laboratorios" / "09_ins_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = lab.ejecutar()
s = r["serie"]
t = np.array(s["t"])
r95 = np.array([K.radio_95_circular(v) for v in s["sigma"]])
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
ax.axvspan(*r["hueco"], color="0.88", lw=0)
ax.semilogy(t, s["ins"], color="0.45", ls="--", label="inercial sola")
ax.fill_between(t, 0.05, r95, color="0.75", lw=0,
                label="R95 que predice el filtro")
ax.semilogy(t, s["kf"], color="black", lw=0.8, label="filtro INS/GNSS")
ax.text(np.mean(r["hueco"]), 3000, "sin GNSS", ha="center", fontsize=7)
ax.set_ylim(0.05, 1e4)
ax.set_xlim(0, t[-1])
ax.set_xlabel("tiempo (s)")
ax.set_ylabel("error horizontal (m)")
ax.legend(frameon=False, loc="upper left", fontsize=7)
fig.tight_layout()
guardar(fig, "09-hueco.png")
