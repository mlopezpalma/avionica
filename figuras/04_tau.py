"""Figura 2 del capítulo 4: probabilidad del suceso cumbre del
laboratorio frente al intervalo de inspección del monitor latente."""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab04", RAIZ / "laboratorios" / "04_arbol_datos_aire.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

taus = [2 * 10 ** (k / 10) for k in range(0, 41)]
fig, ax = plt.subplots(figsize=(ANCHO, 2.8))
for lam_cc, ls, et in ((1e-7, "-", "10⁻⁷"), (1e-8, "--", "10⁻⁸")):
    p = [lab.ejecutar(tau=t, lam_cc=lam_cc)["p_hora"] for t in taus]
    ax.loglog(taus, p, color="black", ls=ls,
              label=f"hielo común {et} por hora")
sin = lab.ejecutar(monitor=False)["p_hora"]
ax.axhline(sin, color="0.55", lw=0.9, ls=":")
ax.text(2.3, sin * 1.4, "sin monitor", fontsize=7, color="0.3")
ax.axhline(1e-9, color="0.5", lw=0.8)
ax.text(2.3, 1.3e-9, "objetivo catastrófico, 10⁻⁹ por hora", fontsize=7,
        color="0.3")
ax.axvline(500, color="0.75", lw=0.6)
ax.set_xlabel("intervalo de inspección del monitor τ (h)")
ax.set_ylabel("P(cumbre) por hora de vuelo")
ax.set_ylim(1e-13, 1e-6)
ax.legend(frameon=False, loc="lower right")
ax.grid(True, which="major", color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "04-tau.png")
