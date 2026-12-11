"""Figura 20-registro: aproximación INVENTADA con las excedencias.

Tres paneles (altura, velocidad, velocidad vertical) del registro de
laboratorios/20_excedencias.py; sombreados, los sucesos que detecta la
regla con 2 s de persistencia por debajo de 1000 ft.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import datos_vuelo as F  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

R = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab20", R / "laboratorios" / "20_excedencias.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

reg = F.registro_didactico()
ev = lab.detectar(reg, 2.0)
t = reg["t"]
fig, ax = plt.subplots(3, 1, figsize=(ANCHO, 4.4), sharex=True)
ax[0].plot(t, reg["alt_ft"], color="black", lw=0.9)
ax[0].axhline(1000, color="0.5", ls="--", lw=0.7)
ax[0].text(2, 1060, "1000 ft: empiezan las reglas", fontsize=7,
           color="0.3")
ax[0].set_ylabel("altura (ft)")
ax[1].plot(t, reg["ias_kt"], color="black", lw=0.6)
for v, et, dy in ((F.VREF, "VREF", -7), (F.VREF + 20, "VREF + 20 kt",
                                                  2)):
    ax[1].axhline(v, color="0.5", ls="--", lw=0.7)
    ax[1].text(185, v + dy, et, fontsize=7, color="0.3")
ax[1].set_ylabel("velocidad (kt)")
ax[1].set_ylim(100, 180)
ax[2].plot(t, reg["vs_fpm"], color="black", lw=0.5)
ax[2].axhline(-1000, color="0.5", ls="--", lw=0.7)
ax[2].text(95, -1150, "−1000 ft/min", fontsize=7, color="0.3")
ax[2].set_ylabel("vel. vertical\n(ft/min)")
ax[2].set_xlabel("tiempo (s)")
for e in ev:
    a = ax[1] if e["regla"].startswith("velocidad") else ax[2]
    a.axvspan(e["inicio"], e["inicio"] + e["duracion"], color="0.8",
              zorder=0)
ax[2].annotate("E: fuera de regla", xy=(66, -1420), xytext=(80, -1450),
               fontsize=7, va="center",
               arrowprops=dict(arrowstyle="-", lw=0.6))
ax[2].annotate("C: 1 s,\nfiltrado", xy=(207.5, -1450),
               xytext=(215, -1350), fontsize=7, va="center",
               arrowprops=dict(arrowstyle="-", lw=0.6))
ax[2].set_ylim(-1700, 300)
ax[2].text(176, -1300, "B", fontsize=7.5)
ax[1].text(150, 165, "A", fontsize=7.5)
menos = FuncFormatter(lambda v, _: f"{v:g}".replace("-", "−")
                     .replace(".", ","))
for a in ax:
    coma(a, "x")
    a.yaxis.set_major_formatter(menos)
    a.set_xlim(0, 260)
fig.tight_layout()
guardar(fig, "20-registro.png")
