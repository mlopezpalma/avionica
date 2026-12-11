"""Laboratorio 6: integrar una IMU y medir cómo deriva.

Lee un registro de IMU (CSV con t, gx, gy, gz en rad/s y ax, ay, az
en m/s²; ejes x adelante, y derecha, z abajo). Por defecto usa
datos/imu_06_sintetica.csv: datos INVENTADOS, generados con un modelo
de MEMS de consumo (sesgos y ruido ilustrativos), para quien no tenga
la IMU. Con una IMU real, graba el mismo formato y pásalo con
--csv (la columna theta_ref solo existe en los datos sintéticos).

Fase 1 (0–120 s, en reposo y nivelada): estima sesgos con los
primeros segundos e integra la posición horizontal con y sin
corrección. Fase 2 (120–240 s, cabeceo a mano): cabeceo por
giróscopo solo, por acelerómetro solo y con un filtro complementario.

Uso: python laboratorios/06_deriva_imu.py [--csv archivo] [--regenerar]
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from avionica import inercial as I  # noqa: E402

REPO = Path(__file__).resolve().parents[1]
DATOS = REPO / "datos" / "imu_06_sintetica.csv"
RESULTADOS = REPO / "resultados"
FS, T_REPOSO, T_FIN = 25.0, 120.0, 240.0


def sintetizar(semilla=6):
    """Registro inventado: MEMS de consumo, reposo y luego cabeceo."""
    rng = np.random.default_rng(semilla)
    t = np.arange(0, T_FIN, 1 / FS)
    # cabeceo verdadero: 0 en reposo; luego 15° a 0,125 Hz
    th = np.where(t < T_REPOSO, 0.0,
                  np.radians(15) * np.sin(2 * np.pi * 0.125
                                          * (t - T_REPOSO)))
    q = np.gradient(th, 1 / FS)
    qd = np.gradient(q, 1 / FS)
    sesgo_g = np.radians([0.15, -0.25, 0.10])        # °/s -> rad/s
    sesgo_a = np.array([0.04, -0.03, 0.06])          # m/s²
    brazo = 0.10                                     # m, giro a mano
    # vaivén de la mano en la fase 2: aceleración lineal que el
    # acelerómetro confunde con gravedad
    lin = np.where(t < T_REPOSO, 0.0,
                   1.5 * np.sin(2 * np.pi * 1.3 * (t - T_REPOSO)))
    # el sesgo del giróscopo de cabeceo no es constante: paseo lento
    paseo = np.cumsum(rng.standard_normal(t.size)) * 3e-6
    w_t, _ = I.medida_reposo(0, 0, 0, np.radians(41.4))
    gx = w_t[0] + sesgo_g[0] + 0.004 * rng.standard_normal(t.size)
    gy = (q + w_t[1] + sesgo_g[1] + paseo
          + 0.004 * rng.standard_normal(t.size))
    gz = w_t[2] + sesgo_g[2] + 0.004 * rng.standard_normal(t.size)
    ax = (I.G * np.sin(th) + brazo * qd + lin + sesgo_a[0]
          + 0.02 * rng.standard_normal(t.size))
    ay = sesgo_a[1] + 0.02 * rng.standard_normal(t.size)
    az = (-I.G * np.cos(th) - brazo * q ** 2 + sesgo_a[2]
          + 0.02 * rng.standard_normal(t.size))
    cols = np.column_stack([t, gx, gy, gz, ax, ay, az, th])
    cab = "t,gx,gy,gz,ax,ay,az,theta_ref"
    np.savetxt(DATOS, cols, delimiter=",", header=cab, comments="",
               fmt=["%.2f"] + ["%.6f"] * 7)


def cargar(ruta=DATOS):
    d = np.genfromtxt(ruta, delimiter=",", names=True)
    return {k: d[k] for k in d.dtype.names}


def calibrar(d, t_cal):
    """Sesgos medios en reposo, suponiendo la IMU nivelada."""
    m = d["t"] < t_cal
    return {"g": [float(d[k][m].mean()) for k in ("gx", "gy", "gz")],
            "a": [float(d["ax"][m].mean()), float(d["ay"][m].mean()),
                  float(d["az"][m].mean() + I.G)]}


def deriva_reposo(d, cal, corregir):
    """Integra la posición en reposo: todo lo que sale es error."""
    m = d["t"] < T_REPOSO
    dt = 1 / FS
    sg, sa = (cal["g"], cal["a"]) if corregir else ([0] * 3, [0] * 3)
    r = I.integrar_2d(dt, d["gz"][m] - sg[2], d["ax"][m] - sa[0],
                      d["ay"][m] - sa[1])
    return {"pos_final_m": float(np.hypot(r["pn"][-1], r["pe"][-1])),
            "rumbo_final_grados": float(np.degrees(r["psi"][-1])),
            "t": d["t"][m], "pos": np.hypot(r["pn"], r["pe"])}


def cabeceo(d, cal, tau):
    """Cabeceo en la fase de maniobra por tres caminos."""
    m = d["t"] >= T_REPOSO
    dt = 1 / FS
    q = d["gy"][m]
    th_acel = I.cabeceo_acel(d["ax"][m] - cal["a"][0],
                             d["az"][m] - cal["a"][2])
    th_giro = np.concatenate(([0.0], np.cumsum(q[:-1]) * dt))
    th_giro_c = np.concatenate(([0.0],
                                np.cumsum(q[:-1] - cal["g"][1]) * dt))
    th_comp = I.complementario(dt, q - cal["g"][1], th_acel, tau, 0.0)
    out = {"t": d["t"][m], "giro": th_giro, "giro_cal": th_giro_c,
           "acel": th_acel, "comp": th_comp}
    if "theta_ref" in d:
        ref = d["theta_ref"][m]
        out["ref"] = ref
        out["rms_grados"] = {
            k: float(np.degrees(np.sqrt(np.mean((out[k] - ref) ** 2))))
            for k in ("giro", "giro_cal", "acel", "comp")}
    return out


def ejecutar(t_cal=30.0, tau=2.0, ruta=DATOS):
    d = cargar(ruta)
    cal = calibrar(d, t_cal)
    sin = deriva_reposo(d, cal, False)
    con = deriva_reposo(d, cal, True)
    cb = cabeceo(d, cal, tau)
    res = {"t_cal_s": t_cal, "tau_s": tau,
           "muestras": int(d["t"].size), "fs_hz": FS,
           "sesgo_giro_grados_s": [float(np.degrees(x))
                                   for x in cal["g"]],
           "sesgo_acel_m_s2": cal["a"],
           "reposo_sin_cal": {k: sin[k] for k in sin if k not in
                              ("t", "pos")},
           "reposo_con_cal": {k: con[k] for k in con if k not in
                              ("t", "pos")},
           "teoria_sin_cal_m": float(0.5 * np.hypot(cal["a"][0],
                                                    cal["a"][1])
                                     * T_REPOSO ** 2)}
    if "rms_grados" in cb:
        res["cabeceo_rms_grados"] = cb["rms_grados"]
    return res


def series(t_cal=30.0, tau=2.0, ruta=DATOS):
    """Las series completas, para las figuras."""
    d = cargar(ruta)
    cal = calibrar(d, t_cal)
    return (deriva_reposo(d, cal, False), deriva_reposo(d, cal, True),
            cabeceo(d, cal, tau))


def informe(r):
    g, a = r["sesgo_giro_grados_s"], r["sesgo_acel_m_s2"]
    print(f"sesgos giro (°/s): {g[0]:+.3f} {g[1]:+.3f} {g[2]:+.3f}")
    print(f"sesgos acel (m/s²): {a[0]:+.3f} {a[1]:+.3f} {a[2]:+.3f}")
    s, c = r["reposo_sin_cal"], r["reposo_con_cal"]
    print(f"reposo {T_REPOSO:.0f} s sin calibrar: "
          f"{s['pos_final_m']:8.1f} m, "
          f"rumbo {s['rumbo_final_grados']:+.1f}°")
    print(f"reposo {T_REPOSO:.0f} s calibrada:    "
          f"{c['pos_final_m']:8.1f} m, "
          f"rumbo {c['rumbo_final_grados']:+.1f}°")
    for k, v in r.get("cabeceo_rms_grados", {}).items():
        print(f"cabeceo {k:9}: error RMS {v:6.2f}°")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--csv", default=str(DATOS))
    ap.add_argument("--regenerar", action="store_true")
    ap.add_argument("--tau", type=float, default=2.0)
    a = ap.parse_args()
    if a.regenerar or not DATOS.exists():
        sintetizar()
    res = ejecutar(tau=a.tau, ruta=a.csv)
    informe(res)
    RESULTADOS.mkdir(exist_ok=True)
    (RESULTADOS / "06_deriva_imu.json").write_text(
        json.dumps(res, ensure_ascii=False, indent=1), encoding="utf-8")
