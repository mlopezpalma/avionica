"""Figura 6.3: el laboratorio con los datos sintéticos (inventados).

a) Error de posición en reposo durante 120 s, sin calibrar y con los
sesgos estimados en los primeros 30 s. b) Cabeceo durante la maniobra:
referencia, giróscopo calibrado, acelerómetro y filtro complementario
(τ = 2 s), en los primeros 30 s de maniobra.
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
    "lab06", RAIZ / "laboratorios" / "06_deriva_imu.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

sin, con, cb = lab.series()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.9))
a1.plot(sin["t"], sin["pos"], "k--", label="sin calibrar")
a1.plot(con["t"], con["pos"], "k-", label="calibrada")
a1.set_xlabel("tiempo (s)")
a1.set_ylabel("error de posición (m)")
a1.set_title("a) en reposo")
a1.legend(frameon=False, loc="upper left")
m = cb["t"] < lab.T_REPOSO + 30
tt = cb["t"][m] - lab.T_REPOSO
a2.plot(tt, np.degrees(cb["acel"][m]), color="0.7", lw=0.6,
        label="acelerómetro")
a2.plot(tt, np.degrees(cb["ref"][m]), "k:", lw=1.6, label="referencia")
a2.plot(tt, np.degrees(cb["giro_cal"][m]), color="0.4", ls="--",
        lw=0.9, label="giróscopo")
a2.plot(tt, np.degrees(cb["comp"][m]), "k-", lw=0.9,
        label="complementario")
a2.set_xlabel("tiempo de maniobra (s)")
a2.set_ylabel("cabeceo (°)")
a2.set_title("b) en maniobra")
a2.set_ylim(-25, 25)
a2.legend(frameon=False, loc="upper center", ncol=2, fontsize=7,
           columnspacing=0.8, handlelength=1.6,
           bbox_to_anchor=(0.45, -0.25))
for a in (a1, a2):
    coma(a)
fig.tight_layout()
guardar(fig, "06-deriva.png")
