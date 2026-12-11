"""Figura 24.1: velocidad verdadera que calcula el ADC y velocidad
sobre el suelo del GNSS en el registro simulado del laboratorio 24,
con el pitot bloqueado a los 70 s. a) Toma bloqueada y drenaje libre.
b) Toma y drenaje bloqueados, con el dron subiendo 3 m/s. La marca
indica cuándo el monitor invalida la velocidad. Registro inventado.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab24", RAIZ / "laboratorios" / "24_adc.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

fig, axs = plt.subplots(2, 1, figsize=(ANCHO, 3.6), sharex=True)
for ax, tipo, et in zip(axs, ("drenaje", "total"),
                        ("a) toma bloqueada, drenaje libre",
                         "b) toma y drenaje bloqueados, subiendo")):
    v = lab.volar(tipo)
    ax.plot(v["t"], v["gs"], color="0.6", lw=0.6,
            label="velocidad sobre el suelo (GNSS)")
    ax.plot(v["t"], v["tas"], color="black", lw=1.0,
            label="velocidad verdadera (ADC)")
    ax.axvline(70, color="black", ls=":", lw=0.8)
    ax.axvline(v["t_invalida"], color="black", ls="--", lw=0.8)
    ax.text(70.5, 52, "bloqueo", fontsize=7)
    ax.text(v["t_invalida"] + 0.5, 42, "inválida", fontsize=7)
    ax.set_ylim(-2, 62)
    ax.set_ylabel("m/s")
    ax.set_title(et, loc="left")
axs[0].legend(frameon=False, loc="upper left", fontsize=7)
axs[1].set_xlabel("tiempo (s)")
fig.tight_layout()
guardar(fig, "24-bloqueo.png")
