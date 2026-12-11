"""Formato de cifras para el texto: coma decimal y potencias de diez.

Norma de la RAE para los millares: espacio a partir de cinco cifras
(«2777», pero «12 500»).
"""
import math

SUPER = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")


def es(x, dec=2):
    """1234.5 -> «1234,50»; 12345 -> «12 345»; menos tipográfico."""
    t = f"{abs(x):.{dec}f}"
    ent, _, fr = t.partition(".")
    if len(ent) > 4:
        grupos = []
        while ent:
            grupos.insert(0, ent[-3:])
            ent = ent[:-3]
        ent = " ".join(grupos)
    t = ent + ("," + fr if fr else "")
    neg = x < 0 and float(t.replace(" ", "").replace(",", ".")) != 0
    return ("−" if neg else "") + t


def pc(x, dec=1):
    """0.4567 -> «45,7 %»."""
    return es(100 * x, dec) + " %"


def pot(x, cifras=2):
    """3.2e-9 -> «3,2 × 10⁻⁹»; 1e-9 -> «10⁻⁹»."""
    if x == 0:
        return "0"
    e = math.floor(math.log10(abs(x)))
    m = x / 10 ** e
    if round(m, cifras - 1) >= 10:
        m, e = m / 10, e + 1
    exp = "10" + str(e).translate(SUPER)
    if abs(round(m, cifras - 1) - 1) < 1e-12:
        return exp
    man = es(m, cifras - 1)
    if "," in man:
        man = man.rstrip("0").rstrip(",")
    return f"{man} × {exp}"


def cifras(x, sig=2):
    """Número con sig cifras significativas, sin notación científica."""
    if x == 0:
        return "0"
    dec = max(0, sig - 1 - math.floor(math.log10(abs(x))))
    return es(x, dec)


def prob(p):
    """Probabilidad en %, sin escribir «100,0 %» cuando no lo es."""
    if p > 0.999:
        return "más del 99,9 %"
    return pc(p, 1)
