"""Figura 3 del capítulo 3: probabilidad de cada condición de fallo del
laboratorio frente a su objetivo (datos inventados)."""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab03", RAIZ / "laboratorios" / "03_asignar_dal.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

filas = lab.ejecutar()["filas"]
CORTAS = ["luces de lectura", "registro de datos", "pérdida del aviso",
          "aviso de pérdida falso", "altitud en un PFD",
          "altitud errónea en dos PFD", "picado no mandado",
          "control de cabeceo", "radioaltímetro en el aterrizaje"]
fig, ax = plt.subplots(figsize=(ANCHO, 3.4))
for i, f in enumerate(filas):
    y = len(filas) - 1 - i
    mk = "o" if f["cumple"] else "X"
    ax.semilogx(f["p_hora"], y, mk, color="black", ms=5 if f["cumple"]
                else 6.5, mfc="white" if f["cumple"] else "black")
    if f["objetivo"]:
        ax.plot([f["objetivo"]] * 2, [y - 0.35, y + 0.35], color="0.4",
                lw=1.6)
ax.set_yticks(range(len(filas)))
ax.set_yticklabels([f"{c} ({f['dal']})" for c, f in
                    zip(reversed(CORTAS), reversed(filas))], fontsize=7)
ax.set_xlim(1e-11, 1e-2)
ax.set_xlabel("probabilidad media por hora de vuelo")
ax.grid(True, axis="x", color="0.88", lw=0.5)
ax.plot([], [], "o", color="black", mfc="white", label="cumple")
ax.plot([], [], "X", color="black", label="no cumple")
ax.plot([], [], color="0.4", lw=1.6, label="objetivo de su clase")
ax.legend(frameon=False, fontsize=7, loc="lower right")
fig.tight_layout()
guardar(fig, "03-presupuesto.png")
