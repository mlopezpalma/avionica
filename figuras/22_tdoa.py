"""Figura 22.2: estadístico χ² de la prueba TDOA para cada mensaje del
avión real y del fantasma (laboratorio 22, escenario inventado), con
el umbral para una falsa alarma del 0,1 %.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab22", RAIZ / "laboratorios" / "22_suplantacion.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)
a = lab.ejecutar()["adsb"]
t = np.arange(len(a["real"]["chi2"])) * 0.5
fig, ax = plt.subplots(figsize=(ANCHO, 2.4))
ax.semilogy(t, a["real"]["chi2"], ".", color="0.45", ms=2.5,
            label="avión real")
ax.semilogy(t, a["fantasma"]["chi2"], "-", color="black",
            label="fantasma emitido desde tierra")
ax.axhline(a["umbral"], color="black", ls="--", lw=0.8)
ax.text(119, a["umbral"] * 1.8, "umbral", ha="right", fontsize=7)
ax.set_ylim(1e-2, 1e8)
ax.set_yticks([1e-2, 1, 1e2, 1e4, 1e6, 1e8])
ax.set_yticklabels(["0,01", "1", "100", "10⁴", "10⁶", "10⁸"])
ax.minorticks_off()
ax.set_xlabel("tiempo (s)")
ax.set_ylabel("estadístico χ²")
ax.legend(frameon=False, loc="center right", fontsize=7)
fig.tight_layout()
guardar(fig, "22-tdoa.png")
