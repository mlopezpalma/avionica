"""Figura 19-barrido: captura de 1000 ft con cinco ganancias kh.

Avión hipotético; los demás lazos, como en el laboratorio.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import dinamica as D  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab19", RAIZ / "laboratorios" / "19_altitud.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

p = D.avion("crucero")
x0, u0 = D.equilibrio(230.0, 10000.0, p)
fig, ax = plt.subplots(figsize=(ANCHO, 2.7))
for kh, ls in zip((0.05, 0.1, 0.2, 0.4, 0.8),
                  ("-", "--", "-.", ":", "-")):
    r = lab.vuelo(p, x0, u0, 304.8, kh=kh, t_fin=150.0)
    ax.plot(r["t"], r["X"][:, 4] - x0[4], ls=ls, color="black"
            if kh != 0.8 else "0.55", lw=1.0,
            label=f"kh = {kh:g} 1/s".replace(".", ","))
ax.axhline(304.8, color="0.6", lw=0.6)
ax.set_xlim(20, 150)
ax.set_ylim(150, 400)
ax.set_xlabel("tiempo (s)")
ax.set_ylabel("Δh (m)")
ax.legend(frameon=False, ncol=2, loc="lower right")
coma(ax)
fig.tight_layout()
guardar(fig, "19-barrido.png")
