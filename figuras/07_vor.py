"""Figura 7.1: el receptor VOR del laboratorio (señal sintética).

a) Las dos señales de 30 Hz que separa el receptor en el radial 60°:
la referencia (demodulada en FM de la subportadora de 9960 Hz) y la
variable (en AM); el retraso de la variable es el azimut. b) Error del
azimut en 24 radiales: con ruido (SNR de 10 dB) y con el reflejo de un
obstáculo inventado de amplitud 0,1 situado en el azimut 200°.
"""
import importlib.util
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import radionav as R  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab07", RAIZ / "laboratorios" / "07_vor_ils.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

t, x = R.vor_senal(60, snr_db=30, dur=0.5)
var, ref = R.vor_componentes(x)
m = (t >= 0.2) & (t < 0.3)
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.4))
a1.plot(1000 * (t[m] - 0.2), ref[m] / np.abs(ref[m]).max(), "k-",
        label="referencia (FM)")
a1.plot(1000 * (t[m] - 0.2), var[m] / np.abs(var[m]).max(), "k--",
        label="variable (AM)")
a1.set_xlabel("tiempo (ms)")
a1.set_ylabel("amplitud normalizada")
a1.set_title("a) radial 60°")
a1.set_ylim(-1.3, 1.9)
a1.legend(frameon=False, loc="upper center", ncol=1, fontsize=7)
res = lab.ejecutar()
err_ruido = []
for k, az in enumerate(lab.AZIMUTS):
    tt, xx = R.vor_senal(az, snr_db=10, semilla=k)
    err_ruido.append(R.error_angular(R.vor_demodular(tt, xx), az))
a2.axhline(0, color="0.7", lw=0.5)
a2.plot(lab.AZIMUTS, res["reflejo"]["error"], "k-o", ms=2.5,
        label="reflejo 0,1 en 200°")
a2.plot(lab.AZIMUTS, err_ruido, "k:", marker="s", ms=2.5,
        label="ruido, 10 dB")
a2.set_xlabel("radial (°)")
a2.set_ylabel("error de azimut (°)")
a2.set_title("b) errores")
a2.set_xticks([0, 90, 180, 270, 360])
a2.set_ylim(-8, 10)
a2.legend(frameon=False, loc="upper center", fontsize=7)
for a in (a1, a2):
    coma(a)
fig.tight_layout()
guardar(fig, "07-vor.png")
