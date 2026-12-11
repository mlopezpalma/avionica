"""Pantallas de cabina: legibilidad, contraste, latencia, HUD y escalas.

Fórmulas de óptica y de muestreo, sin datos de ningún equipo real:
  ángulo visual        θ = 2·atan(h / 2d)
  luminancia reflejada Lr = ρ·E/π   (superficie difusa, lambertiana)
  contraste            CR = (Lon + Lr)/(Loff + Lr)
  latencia             suma de etapas; muestrear a T retrasa T/2 de media
  paralaje de un HUD   θ ≈ Δ·|1/d_img − 1/d_obj|  (Δ: movimiento de cabeza)
  escala conforme      mm por grado = d·tan(1°)

API estable (la usan los capítulos 17 a 20; no cambies las firmas):
  angulo_visual(h_mm, d_mm)        minutos de arco
  altura_minima(arcmin, d_mm)      mm
  luminancia_reflejada(E, rho)     cd/m²
  contraste(Lon, Loff, E, rho)     cociente adimensional
  latencia(etapas)                 dict con media, peor caso y tabla
  error_por_latencia(q, tau)       grados de actitud desplazados
  paralaje(delta, d_img, d_obj)    rad
  mm_por_grado(d_mm)               mm de escala por grado conforme
  salto_por_cuadro(vel, hz, escala) mm que salta un símbolo por cuadro
"""
import math


def angulo_visual(h_mm, d_mm):
    """Ángulo (minutos de arco) que subtiende un carácter de h mm a d mm."""
    return math.degrees(2 * math.atan(h_mm / (2 * d_mm))) * 60


def altura_minima(arcmin, d_mm):
    """Altura (mm) de carácter para subtender arcmin a d mm."""
    return 2 * d_mm * math.tan(math.radians(arcmin / 60) / 2)


def luminancia_reflejada(E_lux, rho):
    """Luminancia (cd/m²) que añade la luz ambiente E (lux) al
    reflejarse en una superficie difusa de reflectancia rho."""
    return rho * E_lux / math.pi


def contraste(L_on, L_off, E_lux, rho):
    """Contraste de un símbolo encendido (L_on) sobre el fondo (L_off),
    ambos en cd/m², con luz ambiente E (lux) y reflectancia rho."""
    Lr = luminancia_reflejada(E_lux, rho)
    return (L_on + Lr) / (L_off + Lr)


def latencia(etapas):
    """etapas: lista de (nombre, tipo, valor_s).

    tipo «fijo»: retardo constante (cálculo, tránsito por el bus);
    tipo «muestreo»: periodo T de una etapa muestreada, que retrasa
    entre 0 y T (T/2 de media, T en el peor caso).
    """
    media = peor = 0.0
    tabla = []
    for nombre, tipo, v in etapas:
        if tipo == "muestreo":
            m, p = v / 2, v
        else:
            m = p = v
        media += m
        peor += p
        tabla.append({"etapa": nombre, "tipo": tipo, "valor": v,
                      "media": m, "peor": p})
    return {"media": media, "peor": peor, "tabla": tabla}


def error_por_latencia(q_grados_s, tau_s):
    """Desplazamiento (grados) de la actitud presentada respecto a la
    real si el avión gira a q y la imagen llega tau segundos tarde."""
    return q_grados_s * tau_s


def paralaje(delta_m, d_img_m, d_obj_m=math.inf):
    """Error angular (rad) entre un símbolo y el objeto exterior al
    mover la cabeza delta metros.

    El símbolo se forma a d_img (inf si está colimado) y el objeto
    está a d_obj. Para ángulos pequeños, θ ≈ delta·|1/d_img − 1/d_obj|.
    """
    inv = lambda d: 0.0 if math.isinf(d) else 1.0 / d  # noqa: E731
    return delta_m * abs(inv(d_img_m) - inv(d_obj_m))


def mm_por_grado(d_mm):
    """mm de pantalla que ocupa un grado visto desde d mm (escala
    conforme: un grado en la pantalla es un grado en el mundo)."""
    return d_mm * math.tan(math.radians(1.0))


def salto_por_cuadro(velocidad, hz, escala_mm):
    """mm que salta un símbolo entre dos cuadros.

    velocidad: unidades/s de la magnitud (°/s, m/s…);
    escala_mm: mm de pantalla por unidad.
    """
    return velocidad / hz * escala_mm
