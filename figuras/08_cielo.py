"""Figura 8.1: cielo visto desde Barcelona y DOP a lo largo de 12 h.

Constelación ideal de tipo GPS (24 satélites, 6 planos), máscara de 5°.
a) Posición de los satélites visibles en el instante inicial.
b) Satélites visibles y HDOP cada 5 min durante 12 h.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab08", RAIZ / "laboratorios" / "08_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

p = lab.errores_posicion(n=1)
g = lab.geometria()
fig = plt.figure(figsize=(ANCHO, 2.3))
ax1 = fig.add_subplot(1, 2, 1, projection="polar")
ax1.set_theta_zero_location("N")
ax1.set_theta_direction(-1)
ax1.scatter(np.radians(p["azim"]), 90 - np.array(p["elev"]), s=14,
            color="black")
ax1.set_rlim(0, 90)
ax1.set_rticks([30, 60, 85])
ax1.set_yticklabels(["60°", "30°", "5°"], fontsize=7)
ax1.set_xticks(np.radians([0, 90, 180, 270]))
ax1.set_xticklabels(["N", "E", "S", "O"])
ax1.set_title("a) cielo en t = 0", pad=10)
ax2 = fig.add_subplot(1, 2, 2)
t = np.array([f["t"] for f in g]) / 3600
ax2.step(t, [f["n"] for f in g], where="mid", color="black",
         label="satélites visibles")
ax2.plot(t, [f["HDOP"] for f in g], color="0.45", ls="--", label="HDOP")
ax2.set_xlabel("tiempo (h)")
ax2.set_ylim(0, 12)
ax2.legend(frameon=False, loc="center", bbox_to_anchor=(0.5, 0.36), fontsize=7)
ax2.set_title("b) geometría en 12 h")
coma(ax2)
fig.tight_layout()
guardar(fig, "08-cielo.png")
