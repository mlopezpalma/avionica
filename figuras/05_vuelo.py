"""Figura 5.2: el ascenso inventado del laboratorio, en ISA+10.

CAS, TAS y Mach frente al tiempo: 250 kt hasta 10 000 ft, 300 kt
después y Mach 0,78 desde el cruce; la altitud de presión en el eje de
la derecha. Calculado por el ADC del laboratorio a partir de pt y ps.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import datos_aire as D  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab05", RAIZ / "laboratorios" / "05_datos_aire.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

d, s = lab.series()
t = d["t"] / 60
fig, (a0, ax) = plt.subplots(2, 1, figsize=(ANCHO, 3.4), sharex=True,
                             gridspec_kw={"height_ratios": [1, 1.8]})
a0.plot(t, s["h_presion"] / D.FT / 1000, "k-")
a0.set_ylabel("altitud\n(miles de ft)")
a0.set_ylim(0, 40)
ax.plot(t, s["cas"] / D.KT, "k-", label="CAS")
ax.plot(t, s["tas"] / D.KT, "k--", label="TAS")
ax.set_xlabel("tiempo (min)")
ax.set_ylabel("velocidad (kt)")
ax.set_ylim(0, 550)
a2 = ax.twinx()
a2.plot(t, s["mach"], color="0.55", ls="-.", label="Mach")
a2.set_ylabel("Mach")
a2.set_ylim(0, 1.1)
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = a2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, frameon=False, loc="lower right", ncol=3,
          fontsize=7)
for a in (a0, ax, a2):
    coma(a)
fig.tight_layout()
guardar(fig, "05-vuelo.png")
