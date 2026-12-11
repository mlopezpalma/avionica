"""Hardware aviónico: temperatura, fiabilidad, alimentación y entorno.

Física de primeros principios con datos de los ejemplos SUPUESTOS:
  - aire de refrigeración: P = ṁ·cp·ΔT;
  - temperatura de un componente: aire + P·θ (resistencia térmica);
  - Arrhenius: la tasa de fallo se multiplica por
    exp(Ea/k·(1/Tref − 1/T));
  - condensador de mantenimiento: ½·C·(V1² − V2²) = P·t/η;
  - ecuación de Miles para la vibración aleatoria de un modo;
  - perturbaciones de un solo suceso: tasa = Φ·σ·N.
Los límites de 28 V (22 a 29 V en régimen normal) son los de
MIL-STD-704F, en investigacion/fuentes-verificadas.md.
"""
import math

K_BOLTZ = 8.617333e-5     # eV/K
CP_AIRE = 1005.0          # J/(kg·K)
G = 9.80665               # m/s²
V_NOM, V_MIN_704, V_MAX_704 = 28.0, 22.0, 29.0   # MIL-STD-704F


def kelvin(c):
    return c + 273.15


def factor_arrhenius(t_c, t_ref_c, ea):
    """Cuánto se multiplica la tasa de fallo al pasar de t_ref a t."""
    inv = 1 / kelvin(t_ref_c) - 1 / kelvin(t_c)
    return math.exp(ea / K_BOLTZ * inv)


def dt_aire(potencia, caudal_kg_h):
    """Calentamiento del aire de refrigeración (K)."""
    return potencia / (caudal_kg_h / 3600 * CP_AIRE)


def caudal_para(potencia, dt):
    """Caudal (kg/h) que limita el calentamiento del aire a dt."""
    return potencia / (CP_AIRE * dt) * 3600


def presupuesto(componentes, t_entrada, caudal_kg_h, t_ref=40.0):
    """Temperatura y tasa de fallo de cada componente de una LRU.

    Cada componente: nombre, potencia (W), theta (K/W, de su unión al
    aire), lam_ref (fallos por 10⁶ h a t_ref) y ea (eV). Se usa la
    temperatura del aire a la salida, la más caliente (cota segura).
    """
    p_total = sum(c["potencia"] for c in componentes)
    t_aire = t_entrada + dt_aire(p_total, caudal_kg_h)
    filas = []
    for c in componentes:
        t = t_aire + c["potencia"] * c["theta"]
        lam = c["lam_ref"] * factor_arrhenius(t, t_ref, c["ea"])
        filas.append({"nombre": c["nombre"], "t": t, "lam": lam})
    lam_total = sum(f["lam"] for f in filas)
    return {"potencia": p_total, "t_aire": t_aire, "filas": filas,
            "lam": lam_total, "mtbf_h": 1e6 / lam_total}


def condensador(potencia, t_corte, v1, v2, rendimiento=0.85):
    """Capacidad (F) que mantiene la carga durante t_corte bajando de
    v1 a v2 a la entrada del convertidor."""
    return 2 * potencia * t_corte / rendimiento / (v1 ** 2 - v2 ** 2)


def miles(fn, q, psd):
    """Aceleración eficaz (en g) de un modo de frecuencia fn (Hz) y
    factor de calidad q ante una vibración aleatoria de densidad
    espectral psd (g²/Hz) plana alrededor de fn."""
    return math.sqrt(math.pi / 2 * fn * q * psd)


def desplazamiento(g_rms, fn):
    """Desplazamiento eficaz (m) de un oscilador a fn con g_rms."""
    return g_rms * G / (2 * math.pi * fn) ** 2


def seu(flujo_cm2_h, sigma_cm2_bit, bits):
    """Perturbaciones por hora de una memoria de `bits` bits."""
    return flujo_cm2_h * sigma_cm2_bit * bits


def perdidas(potencia, v, r_ohm):
    """Corriente y pérdidas en un cable de resistencia r a tensión v."""
    i = potencia / v
    return i, i ** 2 * r_ohm


def repuestos(demanda, confianza=0.95):
    """Repuestos que cubren una demanda de Poisson con esa confianza."""
    k, p, acum = 0, math.exp(-demanda), math.exp(-demanda)
    while acum < confianza:
        k += 1
        p *= demanda / k
        acum += p
    return k
