"""Figura 20-persistencia: falsas alarmas y picos perdidos.

a) Falsas alarmas por hora de ruido gaussiano independiente a 8 Hz con
un umbral a 2,4 σ, frente a la persistencia (teoría y simulación de
20 h). b) Pico de un golpe de 1,9 g (pulso de 0,24 s) que ve un
registro según su frecuencia de muestreo, en el peor y el mejor caso
de fase; línea a 1,8 g, el umbral inventado de toma dura.
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import datos_vuelo as F  # noqa: E402

R = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab20", R / "laboratorios" / "20_excedencias.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

fa = lab.falsas_alarmas()
fig, (a1, a2) = plt.subplots(1, 2, figsize=(ANCHO, 2.3))
ks = list(range(1, 7))
a1.semilogy(ks, [F.falsas_alarmas_hora(240, 100, 8, k) for k in ks],
            color="black", label="teoría")
a1.semilogy([a["k"] for a in fa if a["simulacion"]],
            [a["simulacion"] for a in fa if a["simulacion"]], "o",
            color="black", ms=4, mfc="white", label="simulación")
a1.set_xlabel("persistencia (muestras a 8 Hz)")
a1.set_ylabel("falsas alarmas por hora")
a1.legend(frameon=False, fontsize=7)
a1.set_title("a) ruido, umbral a 2,4 σ")
fs = [2, 4, 6, 8, 12, 16, 24, 32, 48, 64]
mn, mx = [], []
for f in fs:
    v = [1 + F.pico_muestreado(0, 0.12, 0.9, f, k / 64 / f)
         for k in range(64)]
    mn.append(min(v))
    mx.append(max(v))
a2.fill_between(fs, mn, mx, color="0.85")
a2.semilogx(fs, mn, color="black", marker="s", ms=3, label="peor fase")
a2.axhline(1.8, color="0.4", ls="--", lw=0.7)
a2.text(2.2, 1.83, "umbral 1,8 g", fontsize=7)
a2.set_xlabel("muestreo (Hz)")
a2.set_ylabel("pico registrado (g)")
a2.set_title("b) golpe real de 1,9 g")
a2.set_xticks([2, 4, 8, 16, 32, 64])
a2.set_xticklabels(["2", "4", "8", "16", "32", "64"])
coma(a2, "y")
a2.legend(frameon=False, fontsize=7, loc="lower right")
fig.tight_layout()
guardar(fig, "20-persistencia.png")
