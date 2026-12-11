"""Laboratorio 2: primer vuelo en JSBSim desde Python.

Carga la avioneta c172p de JSBSim, la equilibra en vuelo recto y
nivelado, le da un pulso de mando y registra el vuelo. Después mide
en el registro el periodo y el amortiguamiento de los modos propios y
los compara con las fórmulas del capítulo; también compara la
atmósfera de JSBSim con avionica/atmosfera.py.

Sin JSBSim (pip install jsbsim==1.3.3) el laboratorio usa los vuelos
grabados en datos/02_vuelo_*.csv, que salieron de este mismo script.

Uso: python laboratorios/02_primer_vuelo.py            (auto)
     python laboratorios/02_primer_vuelo.py --grabar   (con JSBSim)
"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import atmosfera as ISA  # noqa: E402
from avionica import vuelo as V  # noqa: E402

RAIZ = Path(__file__).resolve().parents[1]
DATOS, RESULTADOS = RAIZ / "datos", RAIZ / "resultados"
PIE, NUDO = ISA.PIE, ISA.NUDO
COLUMNAS = ["t", "h_m", "vt_m_s", "alfa_deg", "theta_deg", "q_deg_s",
            "elev_deg", "beta_deg", "r_deg_s", "phi_deg"]
DEFECTO = dict(modelo="c172p", h_ft=4000, vc_kts=100,
               mando="profundidad", amplitud=-0.1, duracion=1.0,
               t_fin=240.0, hz=10)
AMPLITUD = {"profundidad": -0.1, "timon": 0.3, "alerones": 0.2}


def volar(modelo, h_ft, vc_kts, mando, amplitud, duracion, t_fin, hz):
    """Equilibra, da un pulso de mando y registra a hz muestras/s."""
    import jsbsim
    fdm = jsbsim.FGFDMExec(None)
    fdm.set_debug_level(0)
    fdm.load_model(modelo)
    fdm["ic/h-sl-ft"], fdm["ic/vc-kts"] = h_ft, vc_kts
    fdm["ic/gamma-deg"] = 0.0
    fdm.run_ic()
    fdm["propulsion/set-running"] = -1
    fdm["fcs/mixture-cmd-norm"] = 1.0
    fdm.run()
    fdm.do_trim(1)                     # vuelo recto y nivelado
    prop = {"profundidad": "fcs/elevator-cmd-norm",
            "timon": "fcs/rudder-cmd-norm",
            "alerones": "fcs/aileron-cmd-norm"}[mando]
    m0 = fdm[prop]
    equilibrio = {"alfa_deg": fdm["aero/alpha-deg"],
                  "theta_deg": fdm["attitude/theta-deg"],
                  "gases": fdm["fcs/throttle-cmd-norm"],
                  "compensador": fdm["fcs/pitch-trim-cmd-norm"],
                  "vt_m_s": fdm["velocities/vt-fps"] * PIE,
                  "masa_kg": fdm["inertia/mass-slugs"] * 14.5939,
                  "p_Pa": fdm["atmosphere/P-psf"] * 47.880259,
                  "T_K": fdm["atmosphere/T-R"] / 1.8,
                  "rho": fdm["atmosphere/rho-slugs_ft3"] * 515.378818}
    paso = round(1 / (hz * fdm.get_delta_t()))
    filas, k = [], 0
    while fdm.get_sim_time() < t_fin:
        s = fdm.get_sim_time()
        fdm[prop] = m0 + (amplitud if 1.0 <= s < 1.0 + duracion else 0)
        fdm.run()
        if k % paso == 0:
            filas.append([
                round(s, 3), fdm["position/h-sl-ft"] * PIE,
                fdm["velocities/vt-fps"] * PIE, fdm["aero/alpha-deg"],
                fdm["attitude/theta-deg"],
                fdm["velocities/q-rad_sec"] * 57.29578,
                fdm["fcs/elevator-pos-deg"], fdm["aero/beta-deg"],
                fdm["velocities/r-rad_sec"] * 57.29578,
                fdm["attitude/phi-deg"]])
        k += 1
    return {"equilibrio": equilibrio, "filas": filas}


def archivo(mando):
    return DATOS / f"02_vuelo_{mando}.csv"


def grabar(vuelo, mando):
    with open(archivo(mando), "w", newline="", encoding="utf-8") as f:
        f.write("# vuelo simulado con JSBSim 1.3.3, c172p; equilibrio="
                + json.dumps(vuelo["equilibrio"]) + "\n")
        w = csv.writer(f)
        w.writerow(COLUMNAS)
        for fila in vuelo["filas"]:
            w.writerow([f"{x:.6g}" for x in fila])


def leer(mando):
    with open(archivo(mando), encoding="utf-8") as f:
        cab = f.readline()
        eq = json.loads(cab.split("equilibrio=", 1)[1])
        r = csv.reader(f)
        next(r)
        filas = [[float(x) for x in fila] for fila in r]
    return {"equilibrio": eq, "filas": filas}


def analizar(vuelo, h_ft, mando):
    """Modos medidos frente a fórmulas; atmósfera frente a ISA."""
    col = {c: [f[i] for f in vuelo["filas"]]
           for i, c in enumerate(COLUMNAS)}
    eq = vuelo["equilibrio"]
    h = h_ft * PIE
    atm = {"jsbsim": {k: eq[k] for k in ("p_Pa", "T_K", "rho")},
           "isa": {"p_Pa": ISA.presion(h), "T_K": ISA.temperatura(h),
                   "rho": ISA.densidad(h)}}
    out = {"equilibrio": eq, "atmosfera": atm,
           "h_max": max(col["h_m"]), "h_min": min(col["h_m"]),
           "v_max": max(col["vt_m_s"]), "v_min": min(col["vt_m_s"])}
    if mando == "profundidad":
        fug = V.oscilacion(col["t"], col["vt_m_s"], t_min=3.0)
        t_lan, _ = V.fugoide_lanchester(eq["vt_m_s"])
        q = col["q_deg_s"]
        iq = max(range(len(q)), key=lambda i: abs(q[i]))
        # periodo corto: tiempo hasta que |q| cae a 1/e de su pico tras
        # soltar el mando (aproximación de primer orden)
        t_suelta = 1.0 + DEFECTO["duracion"]
        j = next(i for i, t in enumerate(col["t"]) if t >= t_suelta)
        q0 = q[j]
        k = next((i for i in range(j, len(q))
                  if abs(q[i]) <= abs(q0) / 2.718281828), j)
        out.update({"fugoide": {"periodo": fug["periodo"],
                                "zeta": fug["zeta"],
                                "extremos": fug["extremos"][:8]},
                    "lanchester": t_lan,
                    "q_pico": q[iq], "t_q_pico": col["t"][iq],
                    "tau_corto": col["t"][k] - col["t"][j]})
    else:
        n20 = sum(t <= 20.0 for t in col["t"])   # los primeros 20 s
        dr = V.oscilacion(col["t"][:n20], col["beta_deg"][:n20],
                          t_min=2.0)
        out.update({"balanceo_holandes": {"periodo": dr["periodo"],
                                          "zeta": dr["zeta"]},
                    "beta_max": max(col["beta_deg"], key=abs),
                    "phi_min": min(col["phi_deg"]),
                    "phi_final": col["phi_deg"][-1]})
    return out


def ejecutar(fuente="auto", **cambios):
    """fuente: «auto» (JSBSim si está y hay cambios), «jsbsim» o
    «grabado». Los cambios son los de DEFECTO."""
    p = dict(DEFECTO, **cambios)
    if "amplitud" not in cambios:
        p["amplitud"] = AMPLITUD[p["mando"]]
    try:
        import jsbsim  # noqa: F401
        hay = True
    except ImportError:
        hay = False
    usar_sim = fuente == "jsbsim" or (fuente == "auto" and hay and
                                      bool(set(cambios) - {"mando"}))
    if usar_sim:
        v = volar(**p)
    else:
        if set(cambios) - {"mando"}:
            raise RuntimeError("cambiar el vuelo exige JSBSim: "
                               "pip install jsbsim==1.3.3")
        v = leer(p["mando"])
    r = analizar(v, p["h_ft"], p["mando"])
    r["parametros"] = p
    r["fuente"] = "jsbsim" if usar_sim else "grabado"
    return r


def barrido(velocidades=(80, 100, 120)):
    """Fugoide medida y de Lanchester a varias velocidades (JSBSim)."""
    out = []
    for vc in velocidades:
        p = dict(DEFECTO, vc_kts=vc, amplitud=AMPLITUD["profundidad"])
        r = analizar(volar(**p), p["h_ft"], "profundidad")
        out.append({"vc_kts": vc, "vt_m_s": r["equilibrio"]["vt_m_s"],
                    "periodo": r["fugoide"]["periodo"],
                    "zeta": r["fugoide"]["zeta"],
                    "lanchester": r["lanchester"]})
    return out


def informe(r):
    eq, a = r["equilibrio"], r["atmosfera"]
    print(f"equilibrio: alfa {eq['alfa_deg']:.2f}°, gases "
          f"{eq['gases']:.2f}, V {eq['vt_m_s']:.1f} m/s")
    for k in ("p_Pa", "T_K", "rho"):
        j, i = a["jsbsim"][k], a["isa"][k]
        print(f"{k:5} JSBSim {j:10.4f}  ISA {i:10.4f}  "
              f"dif {100 * (j - i) / i:+.3f} %")
    if "fugoide" in r:
        f = r["fugoide"]
        print(f"fugoide: T = {f['periodo']:.1f} s, "
              f"zeta = {f['zeta']:.3f};"
              f" Lanchester {r['lanchester']:.1f} s")
        print(f"periodo corto: q pico {r['q_pico']:.1f} °/s, "
              f"cae a 1/e en {r['tau_corto']:.2f} s")
    else:
        d = r["balanceo_holandes"]
        print(f"balanceo holandés: T = {d['periodo']:.2f} s, "
              f"zeta = {d['zeta']:.3f}; phi mín {r['phi_min']:.1f}°, "
              f"final {r['phi_final']:.1f}°")


if __name__ == "__main__":
    if "--grabar" in sys.argv:
        for mando in ("profundidad", "timon"):
            p = dict(DEFECTO, mando=mando, amplitud=AMPLITUD[mando])
            grabar(volar(**p), mando)
        (DATOS / "02_barrido_velocidad.json").write_text(json.dumps(
            {"descripcion": "Fugoide de la c172p de JSBSim 1.3.3 a "
             "4000 ft y tres velocidades; generado con --grabar",
             "filas": barrido()}, ensure_ascii=False, indent=1),
            encoding="utf-8")
    RESULTADOS.mkdir(exist_ok=True)
    todo = {m: ejecutar(mando=m) for m in ("profundidad", "timon")}
    for m, r in todo.items():
        print(f"--- pulso de {m} ({r['fuente']})")
        informe(r)
    (RESULTADOS / "02_primer_vuelo.json").write_text(
        json.dumps(todo, ensure_ascii=False, indent=1),
        encoding="utf-8")
