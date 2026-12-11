"""Anexo A — atmósfera estándar, constantes y conversiones.

Todas las cifras del Anexo A salen de aquí, con avionica/atmosfera.py
(la ISA del libro, OACI Doc 7488/3) y avionica/formato.py.

Uso:
  python calculos/anexo_a.py                 imprime un JSON {clave: texto}
  python calculos/anexo_a.py --markdown      imprime las tablas del anexo
  python calculos/anexo_a.py --comprobar F…  comprueba que cada archivo F
                                             contiene esas tablas tal cual

El montador del libro (simulador/caso021_libro.py, cargar_calculos)
solo ejecuta calculos/cap*.py, así que las marcas {=anexo_a.…} no se
resolverían. Por eso las tablas de anexos/tomoN/90-anexo-atmosfera.md
son la SALIDA de «--markdown» pegada tal cual, nunca tecleada a mano,
y «--comprobar» avisa si el anexo y el código dejan de coincidir.
"""
import json
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as ISA  # noqa: E402
from avionica.formato import es  # noqa: E402

PIE, NUDO = ISA.PIE, ISA.NUDO
NM = 1852.0              # m, milla náutica (definición)
LIBRA = 0.45359237       # kg (definición)
INHG = 3386.389          # Pa, pulgada de mercurio (valor convencional)
PIES = [0, 1000, 2000, 3000, 4000, 5000, 6000, 8000, 10000, 12000,
        14000, 16000, 18000, 20000, 22000, 24000, 26000, 28000, 30000,
        32000, 34000, 35000, 36000, None, 38000, 40000, 41000, 43000,
        45000, 47000, 50000]   # None: la tropopausa (11 000 m)
KM = list(range(0, 33, 2))


def fila(h_m, etiqueta_ft):
    e = ISA.estado(h_m)
    return [etiqueta_ft, es(h_m, 0), es(e["T_K"] - 273.15, 1),
            es(e["p_Pa"] / 100, 2), es(e["rho_kg_m3"], 4),
            es(e["sigma"], 4), es(e["a_m_s"] / NUDO, 1)]


def tablas():
    cab = ["h (ft)", "h (m)", "T (°C)", "p (hPa)", "ρ (kg/m³)", "σ",
           "a (kt)"]
    pies = [cab, ["---"] * len(cab)]
    for ft in PIES:
        if ft is None:
            h = ISA.CAPAS[1][0]
            pies.append(fila(h, es(h / PIE, 0) + " (tropopausa)"))
        else:
            pies.append(fila(ft * PIE, es(ft, 0)))
    cab_km = ["h (km)", "T (K)", "T (°C)", "p (hPa)", "ρ (kg/m³)", "σ",
              "a (m/s)"]
    km = [cab_km, ["---"] * len(cab_km)]
    for k in KM:
        e = ISA.estado(1000.0 * k)
        km.append([str(k), es(e["T_K"], 2), es(e["T_K"] - 273.15, 2),
                   es(e["p_Pa"] / 100, 3 if k >= 20 else 2),
                   es(e["rho_kg_m3"], 5 if k >= 20 else 4),
                   es(e["sigma"], 5 if k >= 20 else 4),
                   es(e["a_m_s"], 1)])
    return pies, km


def constantes():
    p11, p20 = ISA.P_BASES[1], ISA.P_BASES[2]
    mu0 = ISA.viscosidad(0)
    return [
        ["Temperatura al nivel del mar", "T₀",
         f"{es(ISA.T0, 2)} K ({es(ISA.T0 - 273.15, 0)} °C)"],
        ["Presión al nivel del mar", "p₀",
         f"{es(ISA.P0, 0)} Pa ({es(ISA.P0 / 100, 2)} hPa)"],
        ["Densidad al nivel del mar", "ρ₀",
         f"{es(ISA.RHO0, 4)} kg/m³"],
        ["Velocidad del sonido al nivel del mar", "a₀",
         f"{es(ISA.A0, 2)} m/s ({es(ISA.A0 / NUDO, 2)} kt)"],
        ["Gradiente de temperatura (0–11 km)", "a",
         f"{es(ISA.CAPAS[0][2] * 1000, 1)} K/km"],
        ["Altitud de la tropopausa", "h₁₁",
         f"{es(ISA.CAPAS[1][0], 0)} m ({es(ISA.CAPAS[1][0] / PIE, 0)} ft)"],
        ["Temperatura de 11 a 20 km", "T₁₁",
         f"{es(ISA.CAPAS[1][1], 2)} K "
         f"({es(ISA.CAPAS[1][1] - 273.15, 2)} °C)"],
        ["Presión a 11 km", "p₁₁", f"{es(p11 / 100, 2)} hPa"],
        ["Presión a 20 km", "p₂₀", f"{es(p20 / 100, 2)} hPa"],
        ["Gradiente de temperatura (20–32 km)", "—",
         f"+{es(ISA.CAPAS[2][2] * 1000, 1)} K/km"],
        ["Gravedad de referencia", "g₀", f"{es(ISA.G0, 5)} m/s²"],
        ["Constante del aire seco", "R", f"{es(ISA.R, 5)} J/(kg·K)"],
        ["Cociente de calores específicos", "γ", es(ISA.GAMMA, 1)],
        ["Radio terrestre de la ISA", "—", f"{es(ISA.RADIO, 0)} m"],
        ["Viscosidad dinámica al nivel del mar (Sutherland)", "μ₀",
         f"{es(mu0 * 1e5, 4)} × 10⁻⁵ Pa·s"],
    ]


def conversiones():
    return [
        ["Pie", "ft", f"{es(PIE, 4)} m", "Altitudes y niveles de vuelo"],
        ["Nivel de vuelo", "FL", f"100 ft = {es(100 * PIE, 2)} m",
         "Altitud de presión en cientos de pies"],
        ["Milla náutica", "NM", f"{es(NM, 0)} m", "Distancias"],
        ["Nudo", "kt", f"{es(NUDO, 4)} m/s ({es(NUDO * 3.6, 3)} km/h)",
         "Velocidades"],
        ["Pie por minuto", "ft/min", f"{es(PIE / 60, 5)} m/s",
         "Velocidad vertical"],
        ["Hectopascal", "hPa", "100 Pa (= 1 mbar)",
         "Calaje del altímetro"],
        ["Pulgada de mercurio", "inHg",
         f"{es(INHG / 100, 4)} hPa (convencional)",
         "Calaje en Norteamérica"],
        ["Libra (masa)", "lb", f"{es(LIBRA, 4)} kg", "Masas y pesos"],
        ["Factor de carga", "g", f"{es(ISA.G0, 5)} m/s²",
         "Aceleraciones en múltiplos de g₀"],
        ["Kelvin y Celsius", "K, °C", "T(K) = T(°C) + 273,15",
         "Temperaturas"],
    ]


def md(filas):
    return ["| " + " | ".join(f) + " |" for f in filas]


def markdown():
    pies, km = tablas()
    out = ["<!-- constantes -->"]
    out += md([["Magnitud", "Símbolo", "Valor"], ["---"] * 3]
              + constantes())
    out += ["<!-- pies -->"] + md(pies) + ["<!-- km -->"] + md(km)
    out += ["<!-- conversiones -->"]
    out += md([["Unidad", "Símbolo", "Equivale a", "Uso"], ["---"] * 4]
              + conversiones())
    return "\n".join(out)


def bloques():
    """Las cuatro tablas, sin las líneas de comentario que las separan."""
    res, actual = [], []
    for ln in markdown().splitlines():
        if ln.startswith("<!--"):
            if actual:
                res.append("\n".join(actual))
            actual = []
        else:
            actual.append(ln)
    res.append("\n".join(actual))
    return res


def cifras():
    r = {}
    e0, e11 = ISA.estado(0), ISA.estado(ISA.CAPAS[1][0])
    r["t0"] = es(ISA.T0, 2) + " K"
    r["p0"] = es(ISA.P0 / 100, 2) + " hPa"
    r["rho0"] = es(e0["rho_kg_m3"], 4) + " kg/m³"
    r["a0"] = es(ISA.A0, 2) + " m/s"
    r["a0_kt"] = es(ISA.A0 / NUDO, 1) + " kt"
    r["h11_ft"] = es(ISA.CAPAS[1][0] / PIE, 0) + " ft"
    r["p11"] = es(e11["p_Pa"] / 100, 2) + " hPa"
    r["t11_c"] = es(e11["T_K"] - 273.15, 2) + " °C"
    r["fl350_p"] = es(ISA.presion(35000 * PIE) / 100, 1) + " hPa"
    r["fl350_t"] = es(ISA.temperatura(35000 * PIE) - 273.15, 1) + " °C"
    r["fl350_sigma"] = es(ISA.estado(35000 * PIE)["sigma"], 3)
    # sensibilidad del altímetro cerca del suelo: pies por hPa
    dh = ISA.altitud_presion(ISA.P0 - 100) - ISA.altitud_presion(ISA.P0)
    r["ft_hpa0"] = es(dh / PIE, 1) + " ft/hPa"
    r["m_hpa0"] = es(dh, 2) + " m/hPa"
    r["kt_m_s"] = es(NUDO, 4) + " m/s"
    r["ft_m"] = es(PIE, 4) + " m"
    return r


if __name__ == "__main__":
    args = sys.argv[1:]
    if args[:1] == ["--markdown"]:
        print(markdown())
    elif args[:1] == ["--comprobar"]:
        fallos = 0
        for f in args[1:]:
            texto = Path(f).read_text(encoding="utf-8")
            for i, b in enumerate(bloques(), 1):
                if b not in texto:
                    print(f"NO  {f}: la tabla {i} no coincide con el código")
                    fallos += 1
        print("OK" if not fallos else f"{fallos} tablas distintas")
        sys.exit(1 if fallos else 0)
    else:
        print(json.dumps(cifras(), ensure_ascii=False, indent=1))
