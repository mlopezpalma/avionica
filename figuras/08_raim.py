"""Figura 8.2: un satélite empieza a derivar y el RAIM lo detecta.

Ruido hipotético de 3 m por pseudodistancia; desde t = 60 s, el satélite
peor observado (el de mayor pendiente) suma 0,5 m por segundo.
a) Estadístico SSE/σ² frente al umbral χ² para pfa = 10⁻⁵.
b) Error horizontal frente al nivel de protección horizontal (HPL).
"""
import importlib.util
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "lab08", RAIZ / "laboratorios" / "08_gnss.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = lab.raim()
s = r["serie"]
t = [f["t"] for f in s]
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.3), sharex=True)
a1.semilogy(t, [f["estadistico"] for f in s], color="black", lw=0.8,
            label="SSE/σ²")
a1.axhline(r["umbral"], color="0.4", ls="--", lw=0.9, label="umbral")
a1.axvline(r["inicio"], color="0.7", lw=0.6)
a1.axvline(r["deteccion"], color="black", ls=":", lw=0.8)
a1.set_ylabel("estadístico")
a1.legend(frameon=False, loc="lower right")
a1.set_title("a) prueba de residuos")
a2.plot(t, [f["error_h"] for f in s], color="black", lw=0.8,
        label="error horizontal")
a2.plot(t, [f["sesgo"] for f in s], color="0.5", ls="-.", lw=0.9,
        label="sesgo del satélite")
a2.axhline(r["hpl"], color="0.4", ls="--", lw=0.9, label="HPL")
a2.axvline(r["inicio"], color="0.7", lw=0.6)
a2.axvline(r["deteccion"], color="black", ls=":", lw=0.8)
a2.set_ylabel("metros")
a2.set_xlabel("tiempo (s)")
a2.legend(frameon=False, loc="upper left", fontsize=7)
a2.set_title("b) error y nivel de protección")
coma(a2)
fig.tight_layout()
guardar(fig, "08-raim.png")
