"""Figura 11.3: fracción de mensajes recuperados frente a la SNR.

Laboratorio 11, parte 1: 400 mensajes válidos modulados en PPM,
muestreados a 2 MS/s con ruido gaussiano (semilla fija) y
demodulados sin corrección de errores.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, guardar, plt  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab11", RAIZ / "laboratorios" / "11_adsb.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

res = lab.ejecutar(snrs=range(5, 17))
snr = [x["snr_db"] for x in res["fisica"]]
fr = [100 * x["fraccion"] for x in res["fisica"]]
fig, ax = plt.subplots(figsize=(ANCHO, 2.4))
ax.plot(snr, fr, "o-", color="black", ms=3.5)
ax.set_xlabel("relación señal/ruido del pulso (dB)")
ax.set_ylabel("mensajes con paridad\ncorrecta (%)")
ax.set_ylim(-3, 103)
ax.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "11-snr.png")
