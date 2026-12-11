"""Capítulo 22 — cifras de «Ciberseguridad».

Usa avionica/ciber.py y el laboratorio laboratorios/22_suplantacion.py.
Imprime un único JSON {clave: texto}. El tráfico, los receptores, los
sesgos de las inerciales y los suplantadores son hipotéticos; el
formato de 1090ES está en investigacion/fuentes-verificadas.md.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import ciber as C  # noqa: E402
from avionica.formato import cifras, es, pc, pot  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab22", RAIZ / "laboratorios" / "22_suplantacion.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}


def seg(x):
    return "más de 600 s" if math.isinf(x) else es(x, 0) + " s"


# --- ADS-B: el coste de autenticar ---------------------------------------
r["adsb_bits"] = es(C.BITS_MENSAJE, 0) + " bits"
r["adsb_me"] = es(C.BITS_ME, 0) + " bits"
r["adsb_dur"] = es(C.DURACION_US, 0) + " µs"
r["adsb_ecdsa"] = es(C.mensajes_extra(512), 0)
r["adsb_hmac32"] = es(C.mensajes_extra(32), 0)
r["adsb_128"] = es(C.mensajes_extra(128), 0)
# espacio aéreo hipotético: 300 aviones al alcance, 6,2 squitters/s
N, TASA = 300, 6.2
g0 = C.ocupacion(N, TASA)
r["occ_n"] = es(N, 0)
r["occ_tasa"] = es(TASA, 1) + " mensajes/s"
r["occ_0"] = pc(g0, 1)
r["occ_ok0"] = pc(C.sin_colision(N, TASA), 1)
# firmar cada posición (2 por segundo) con ECDSA de 512 bits
extra = 2 * C.mensajes_extra(512)
r["occ_extra"] = es(extra, 0) + " mensajes/s"
r["occ_1"] = pc(C.ocupacion(N, TASA + extra), 1)
r["occ_ok1"] = pc(C.sin_colision(N, TASA + extra), 1)
# firmar un resumen de todos los mensajes de 5 s
extra5 = C.mensajes_extra(512) / 5
r["occ_extra5"] = es(extra5, 0) + " mensajes/s"
r["occ_ok5"] = pc(C.sin_colision(N, TASA + extra5), 1)

# --- TDOA ------------------------------------------------------------------
r["tdoa_ns_m"] = es(C.C * 1e-9, 2) + " m"
res = lab.ejecutar()
d = json.loads((RAIZ / "datos/suplantacion.json").read_text("utf-8"))
r["tdoa_sigma"] = es(d["sigma_t_ns"], 0) + " ns"
r["tdoa_sigma_m"] = es(d["sigma_t_ns"] * 1e-9 * C.C, 0) + " m"
a = res["adsb"]
r["tdoa_umbral"] = es(a["umbral"], 1)
r["tdoa_pfa"] = pc(d["prob_falsa_alarma"], 1)
r["tdoa_real_med"] = es(a["real"]["mediana_chi2"], 1)
r["tdoa_real_rech"] = es(a["real"]["rechazados"], 0)
r["tdoa_msj"] = es(a["real"]["mensajes"], 0)
r["tdoa_fant_med"] = pot(a["fantasma"]["mediana_chi2"])
r["tdoa_fant_rech"] = es(a["fantasma"]["rechazados"], 0)
rx = d["receptores_m"]
emisor = d["fantasma"]["emisor_m"]
decl = d["fantasma"]["inicio_m"]
dif = C.tdoa(emisor, rx) - C.tdoa(decl, rx)
r["tdoa_fant_us"] = es(max(abs(x) for x in dif) * 1e6, 1) + " µs"

# --- GNSS frente a la inercial ------------------------------------------
g = res["gnss"]
gd = d["gnss"]
r["g_sigma_g"] = es(gd["sigma_g_m"], 0) + " m"
r["g_k"] = es(gd["k"], 0)
r["g_tmax"] = es(gd["t_max_s"], 0) + " s"
r["g_falsas"] = pc(g["falsas_alarmas"], 2)
for clase in ("navegacion", "tactica", "mems"):
    v = g[clase]
    r[f"g_{clase}_sb"] = pot(v["sigma_b"]) + " m/s²"
    r[f"g_{clase}_lim"] = pot(v["a_limite"]) + " m/s²"
    r[f"g_{clase}_deriva10"] = cifras(C.deriva(v["a_limite"], 600), 2) \
        + " m"
    for f in v["filas"]:
        k = f"g_{clase}_{f['a']:g}".replace(".", "p")
        r[k + "_frac"] = pc(f["fraccion"], 0)
        r[k + "_t"] = seg(f["mediana_s"])
r["g_a_ej"] = pot(0.01) + " m/s²"
r["g_ej_t_teo"] = seg(C.t_deteccion(0.01, 2.5e-4, 3, 5))
r["g_ej_deriva"] = es(C.deriva(0.01, C.t_deteccion(0.01, 2.5e-4, 3, 5)),
                      0) + " m"
r["g_lento_1h"] = cifras(C.deriva(1e-3, 3600) / 1000, 2) + " km"
r["g_lento_10"] = es(C.deriva(1e-3, 600), 0) + " m"

# --- soluciones de los ejercicios ---------------------------------------
# e3: autenticadores de 256 y 512 bits
r["e3_256"] = es(C.mensajes_extra(256), 0)
r["e3_512"] = r["adsb_ecdsa"]
r["e3_us"] = es(C.mensajes_extra(256) * C.DURACION_US, 0) + " µs"
# e4: 1 ns, 50 ns y 10 km
r["e4_1ns"] = r["tdoa_ns_m"]
r["e4_50ns"] = r["tdoa_sigma_m"]
r["e4_10km"] = es(10_000 / C.C * 1e6, 1) + " µs"
# e5: 150 aviones a 6,2 msg/s, con y sin 2 firmas ECDSA por segundo
for k, n in (("150", 150), ("600", 600)):
    r[f"e5_{k}_g"] = pc(C.ocupacion(n, TASA), 1)
    r[f"e5_{k}_ok"] = pc(C.sin_colision(n, TASA), 1)
    r[f"e5_{k}_okf"] = pc(C.sin_colision(n, TASA + extra), 1)
# e6: a = 0,02 m/s², sigma_b = 10⁻³, sigma_g = 3 m, k = 5
r["e6_lim"] = pot(5e-3) + " m/s²"
t6 = C.t_deteccion(0.02, 1e-3, 3, 5)
r["e6_t"] = es(t6, 0) + " s"
r["e6_deriva"] = es(C.deriva(0.02, t6), 0) + " m"
r["e6_t_004"] = seg(C.t_deteccion(0.004, 1e-3, 3, 5))
# e7: sincronización mala, sigma_t = 500 ns
r7 = lab.ejecutar(sigma_t_ns=500)["adsb"]
r["e7_real"] = es(r7["real"]["rechazados"], 0)
r["e7_fant"] = es(r7["fantasma"]["rechazados"], 0)
r["e7_fant_med"] = pot(r7["fantasma"]["mediana_chi2"])
r["e7_sigma_m"] = es(500e-9 * C.C, 0) + " m"
# e8: k = 3 en lugar de 5, inercial de navegación, a = 10⁻³ m/s²
for k in (3, 5):
    mc = C.montecarlo_deteccion(1e-3, 2.5e-4, 3, k)
    fa = C.montecarlo_deteccion(0.0, 2.5e-4, 3, k)
    r[f"e8_k{k}_frac"] = pc(mc["fraccion"], 0)
    r[f"e8_k{k}_fa"] = pc(fa["fraccion"], 1)
    r[f"e8_k{k}_lim"] = pot(k * 2.5e-4) + " m/s²"
# e11: desplazar 1 km en 10 min; k = 5
a11 = 2 * 1000 / 600 ** 2
r["e11_a"] = pot(a11) + " m/s²"
r["e11_sb"] = pot(a11 / 5) + " m/s²"

print(json.dumps(r, ensure_ascii=False, indent=1))
