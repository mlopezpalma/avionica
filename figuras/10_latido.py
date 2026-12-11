"""Figura 10.2: dos emisoras AM a la vez en el mismo canal.

Salida del detector de envolvente con la voz útil (tono de 1 kHz) y
otra emisora igual de fuerte (tono de 400 Hz) cuya portadora está
1,5 kHz por encima (desvío hipotético). a) Señal en 20 ms. b) Espectro:
aparece el latido a la diferencia de portadoras.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from estilo import ANCHO, coma, guardar, plt  # noqa: E402

from avionica import comunicaciones as K  # noqa: E402

FS = 48_000.0
fig, (a1, a2) = plt.subplots(2, 1, figsize=(ANCHO, 3.6))
t, solo = K.envolvente_dos_portadoras(1500, a2=0.0, fs=FS)
t, dos = K.envolvente_dos_portadoras(1500, a2=1.0, fs=FS)
n = int(0.02 * FS)
a1.plot(t[:n] * 1000, dos[:n], color="black", lw=0.8,
        label="dos emisoras")
a1.plot(t[:n] * 1000, solo[:n], color="0.6", lw=0.8, ls="--",
        label="solo la útil")
a1.set_xlabel("tiempo (ms)")
a1.set_ylim(-0.1, 3.9)
a1.set_ylabel("envolvente")
a1.set_title("a) salida del detector", loc="left")
a1.legend(loc="upper right", frameon=False, ncol=2)
coma(a1)
f, x = K.espectro_db(dos, FS)
a2.plot(f, x, color="black", lw=0.8)
for f0, et in ((400, "voz B"), (1000, "voz A"), (1500, "latido")):
    a2.annotate(et, (f0, -8), ha="center", fontsize=7)
a2.set_xlim(0, 3500)
a2.set_ylim(-70, 0)
a2.set_xlabel("frecuencia de audio (Hz)")
a2.set_ylabel("nivel (dB)")
a2.set_title("b) espectro", loc="left")
a2.grid(color="0.88", lw=0.5)
fig.tight_layout()
guardar(fig, "10-latido.png")
