"""Figura 18-pio: un piloto que corrige 3° de actitud con el
actuador del timón de profundidad limitado en velocidad.

Laboratorio 18 (seguir_actitud), avión hipotético: estable con 40 °/s
y con 5 °/s, e inestable (Cmα = +0,15) con 10 °/s.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab18", RAIZ / "laboratorios" / "18_mandos.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.6), sharex=True)
casos = [(-1.2, 40, "estable, 40 °/s", "-"),
         (-1.2, 5, "estable, 5 °/s", "--"),
         (0.15, 10, "inestable, 10 °/s", ":")]
for cma, R, et, ls in casos:
    r = lab.seguir_actitud(cma, R)
    fuera = np.cumsum(np.abs(r["theta"]) > 20) > 0   # tras perderlo
    th = np.where(fuera, np.nan, r["theta"])
    de = np.where(fuera, np.nan, r["de"])
    a1.plot(r["t"], th, ls=ls, color="black", label=et)
    a2.plot(r["t"], de, ls=ls, color="black")
a1.axhline(3, color="0.6", lw=0.6)
a1.set_ylabel("cabeceo (°)")
a1.set_ylim(-22, 25)
a2.set_ylabel("timón respecto\nal equilibrio (°)")
a2.set_xlabel("tiempo (s)")
a2.set_xlim(0, 40)
fig.legend(*a1.get_legend_handles_labels(), loc="upper center",
           ncol=3, frameon=False, bbox_to_anchor=(0.55, 1.04))
coma(a1)
coma(a2)
fig.tight_layout()
guardar(fig, "18-pio.png")
