"""Figura 2: pérdida de una función por hora de vuelo con 1 a 4 canales.

Canales iguales de tasa 10⁻⁴ por hora (hipotética), vuelo de 2 h, sin
reparación; fracción de causa común beta de 0, 0,1 %, 1 % y 10 %.
Líneas de referencia: objetivos de AMC 25.1309 por clase de condición.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

from avionica import seguridad as S  # noqa: E402

LAM, T = 1e-4, 2.0
canales = [1, 2, 3, 4]
fig, ax = plt.subplots(figsize=(ANCHO, 2.9))
estilos = [("0", "-", "o"), ("0,1 %", "--", "s"), ("1 %", "-.", "^"),
           ("10 %", ":", "D")]
for beta, (et, ls, mk) in zip((0, 0.001, 0.01, 0.1), estilos):
    p = [S.por_hora(S.p_perdida(LAM, T, n, beta), T) for n in canales]
    ax.semilogy(canales, p, ls=ls, marker=mk, ms=3.5, color="black",
                label=f"β = {et}")
for (nombre, (p, dal)) in S.OBJETIVOS.items():
    if p:
        ax.axhline(p, color="0.6", lw=0.6)
        ax.text(4.08, p, f"{nombre} (DAL {dal})", fontsize=7,
                va="center", ha="left", color="0.25")
ax.set_xticks(canales)
ax.set_xlim(0.8, 4.05)
ax.set_ylim(1e-17, 1e-2)
ax.set_xlabel("canales iguales en paralelo")
ax.set_ylabel("pérdida de la función por hora de vuelo")
ax.legend(loc="lower left", frameon=False, ncol=2)
fig.tight_layout()
guardar(fig, "01-redundancia.png")
