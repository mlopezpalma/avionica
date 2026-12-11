"""Figura: cabeceo real y presentado con la latencia del laboratorio 17.

Avión hipotético; latencia del peor caso del presupuesto hipotético.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

from avionica import pantallas as P  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab17", RAIZ / "laboratorios" / "17_pfd.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

t, X = lab.maniobra()
tau = P.latencia(lab.ETAPAS)["peor"]
th = np.degrees(X[:, 3])
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 2.9), sharex=True)
a1.plot(t, th, color="black", label="real")
a1.plot(t, lab.retrasar(t, th, tau), color="0.5", ls="--",
        label=f"presentado ({1000 * tau:.0f} ms)".replace(".", ","))
a1.set_ylabel("cabeceo (°)")
a1.set_xlim(0, 12)
a1.legend(frameon=False, loc="lower right")
for tt, ls in ((tau, "-"), (0.25, "--"), (0.5, ":")):
    e = lab.retrasar(t, th, tt) - th
    a2.plot(t, e, color="black", ls=ls,
            label=f"{1000 * tt:.0f} ms")
a2.set_ylabel("presentado − real (°)")
a2.set_xlabel("tiempo (s)")
a2.legend(frameon=False, ncol=3, loc="upper left")
fmt = FuncFormatter(lambda v, _: f"{v:g}".replace(".", ",")
                    .replace("-", "−"))
for a in (a1, a2):
    a.xaxis.set_major_formatter(fmt)
    a.yaxis.set_major_formatter(fmt)
a2.set_ylim(-1.4, 1.6)
fig.tight_layout()
guardar(fig, "17-latencia.png")
