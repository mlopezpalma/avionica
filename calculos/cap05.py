"""Capítulo 5 — cifras de «Datos de aire».

Calcula con avionica/atmosfera.py (ISA, OACI Doc 7488), con
avionica/datos_aire.py y con laboratorios/05_datos_aire.py. Imprime un
único JSON {clave: texto}. El vuelo del laboratorio, los días no
estándar y los fallos son inventados; las precisiones del BMP390 son
las que da el fabricante.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from avionica import atmosfera as A  # noqa: E402
from avionica import datos_aire as D  # noqa: E402
from avionica.formato import es, pc  # noqa: E402

spec = importlib.util.spec_from_file_location(
    "lab05", RAIZ / "laboratorios" / "05_datos_aire.py")
lab = importlib.util.module_from_spec(spec)
spec.loader.exec_module(lab)

r = {}
FT, KT = D.FT, D.KT


def kt(v):
    return es(v / KT, 0) + " kt"


def ft(h):
    return es(h / FT, 0) + " ft"


# --- atmósfera estándar --------------------------------------------------------
r["isa_t0"] = es(A.T0, 2) + " K"
r["isa_t0_c"] = es(A.T0 - 273.15, 0) + " °C"
r["isa_p0"] = es(A.P0, 0) + " Pa"
r["isa_rho0"] = es(A.RHO0, 3) + " kg/m³"
r["isa_a0"] = es(A.A0, 2) + " m/s"
r["isa_a0_kt"] = kt(A.A0)
h350 = 35000 * FT
r["fl350_m"] = es(h350, 0) + " m"
r["fl350_p"] = es(A.presion(h350) / 100, 1) + " hPa"
r["fl350_t"] = es(A.temperatura(h350) - 273.15, 1) + " °C"
r["fl350_rho"] = es(A.densidad(h350), 3) + " kg/m³"
r["fl350_sigma"] = pc(A.densidad(h350) / A.RHO0, 0)
r["fl350_delta"] = pc(A.presion(h350) / A.P0, 0)
r["trop_p"] = es(A.presion(11000) / 100, 1) + " hPa"

# --- Bernoulli frente a compresible a nivel del mar -------------------------
for v in (100, 300):
    qc = D.qc_desde_cas(v * KT)
    vb = D.bernoulli(qc, A.RHO0)
    r[f"slb_{v}_qc"] = es(qc / 100, 1) + " hPa"
    r[f"slb_{v}_bern"] = kt(vb)
    r[f"slb_{v}_err"] = pc(vb / (v * KT) - 1, 1)
r["slb_300_q"] = es(0.5 * A.RHO0 * (300 * KT) ** 2 / 100, 1) + " hPa"

# --- crucero a FL350, Mach 0,78, ISA+10 -----------------------------------------
ps = A.presion(h350)
m = 0.78
qc = D.qc_desde_mach(m, ps)
sat = A.temperatura(h350, 10)
v = D.tas(m, sat)
r["cr_ps"] = es(ps / 100, 1) + " hPa"
r["cr_qc"] = es(qc / 100, 1) + " hPa"
r["cr_cas"] = kt(D.cas_desde_qc(qc))
r["cr_sat"] = es(sat - 273.15, 1) + " °C"
r["cr_tat"] = es(sat * (1 + D.K * m ** 2) - 273.15, 1) + " °C"
r["cr_tas"] = kt(v)
r["cr_tas_isa"] = kt(D.tas(m, A.temperatura(h350)))
r["cr_eas"] = kt(D.eas(v, ps / (A.R * sat)))
r["cr_bern"] = kt(D.bernoulli(qc, ps / (A.R * sat)))

# --- altímetro ---------------------------------------------------------------------
r["alt_m_hpa0"] = es(D.sensibilidad_altimetro(0), 1) + " m/hPa"
r["alt_ft_hpa0"] = es(D.sensibilidad_altimetro(0) / FT, 0) + " ft/hPa"
r["alt_m_hpa350"] = es(D.sensibilidad_altimetro(h350), 1) + " m/hPa"
# altímetro calado a 1013 con QNH de 993 hPa: indica más de lo real
ps_campo = 99300.0
r["qnh_err"] = ft(D.altitud_indicada(ps_campo, 101325.0))
r["qnh_err_m"] = es(D.altitud_indicada(ps_campo, 101325.0), 0) + " m"
# día frío: ISA−30, altímetro calado a QNH, marca 3000 ft sobre el campo
ind = 3000 * FT
tm = A.temperatura(ind / 2)
real = ind * (tm - 30) / tm
r["frio_real"] = ft(real)
r["frio_err"] = ft(ind - real)
r["frio_pc"] = pc(1 - real / ind, 1)
# variómetro: 2000 ft/min a nivel del mar
vs = 2000 * FT / 60
r["vario_pa_s"] = es(vs * A.RHO0 * A.G0, 1) + " Pa/s"
# BMP390: ±3 Pa relativos y ±50 Pa absolutos (fabricante)
r["bmp_rel_m"] = es(3 / (A.RHO0 * A.G0), 2) + " m"
r["bmp_abs_m"] = es(50 / (A.RHO0 * A.G0), 1) + " m"
r["bmp_rel_ft"] = es(3 / (A.RHO0 * A.G0) / FT, 1) + " ft"
# hielo en el pitot: CAS si qc cae al 30 % en crucero
r["hielo30_cas"] = kt(D.cas_desde_qc(0.3 * qc))

# --- laboratorio ------------------------------------------------------------------
res = lab.ejecutar()
r["lab_n"] = es(res["muestras"], 0)
r["lab_dt_isa"] = "ISA+" + es(res["dt_isa"], 0)
e = res["err_max"]
r["lab_err_h"] = es(e["h_m"], 1) + " m"
r["lab_err_cas"] = es(e["cas_kt"], 2) + " kt"
r["lab_err_mach"] = es(e["mach"], 4)
r["lab_err_tas"] = es(e["tas_kt"], 2) + " kt"
for caso in ("normal", "pitot", "estatica", "hielo"):
    for f in res[caso]:
        k = f"lab_{caso}_{f['t']}"
        r[k + "_h"] = es(f["h_ft"], 0) + " ft"
        r[k + "_cas"] = es(f["cas_kt"], 0) + " kt"
        r[k + "_m"] = es(f["mach"], 2)
        r[k + "_tas"] = es(f["tas_kt"], 0) + " kt"
        r[k + "_sat"] = es(f["sat_c"], 1) + " °C"
r["lab_tau"] = es(res["tau_estatica"], 0) + " s"
r["lab_hielo"] = pc(res["frac_hielo"], 0)
r["lab_t_pitot"] = es(lab.T_PITOT, 0) + " s"

# --- ejercicios -------------------------------------------------------------------
# e2: ISA a FL250 y FL390
for fl in (250, 390):
    h = fl * 100 * FT
    r[f"e2_{fl}_p"] = es(A.presion(h) / 100, 1) + " hPa"
    r[f"e2_{fl}_t"] = es(A.temperatura(h) - 273.15, 1) + " °C"
    r[f"e2_{fl}_rho"] = es(A.densidad(h), 3) + " kg/m³"
    r[f"e2_{fl}_a"] = kt(A.sonido(h))
# e3: QNH 1003 hPa con el altímetro en 1013,25; sensibilidad a 1000 ft
r["e3_err"] = ft(D.altitud_indicada(100300.0, 101325.0))
r["e3_sens"] = es(D.sensibilidad_altimetro(1000 * FT) / FT, 1) \
    + " ft/hPa"
# e4: CAS 140 kt
qc4 = D.qc_desde_cas(140 * KT)
r["e4_qc"] = es(qc4, 0) + " Pa"
r["e4_bern"] = es(D.bernoulli(qc4, A.RHO0) / KT, 2) + " kt"
r["e4_err"] = pc(D.bernoulli(qc4, A.RHO0) / (140 * KT) - 1, 2)
# e5: FL300, ISA−5, CAS 280 kt
h5 = 30000 * FT
ps5 = A.presion(h5)
qc5 = D.qc_desde_cas(280 * KT)
m5 = D.mach_desde_presiones(qc5, ps5)
t5 = A.temperatura(h5, -5)
r["e5_mach"] = es(m5, 3)
r["e5_tas"] = kt(D.tas(m5, t5))
r["e5_tat"] = es(t5 * (1 + D.K * m5 ** 2) - 273.15, 1) + " °C"
r["e5_sat"] = es(t5 - 273.15, 1) + " °C"
# e6: aeropuerto a nivel del mar, ISA−25, indica 2000 ft
ind6 = 2000 * FT
tm6 = A.temperatura(ind6 / 2)
real6 = ind6 * (tm6 - 25) / tm6
r["e6_real"] = ft(real6)
r["e6_err"] = ft(ind6 - real6)
# e7: estática con tau 30 s y 600 s
for tau in (30.0, 600.0):
    rr = lab.ejecutar(tau=tau)["estatica"]
    f300 = next(f for f in rr if f["t"] == 300)
    r[f"e7_{int(tau)}_h"] = es(f300["h_ft"], 0) + " ft"
    r[f"e7_{int(tau)}_cas"] = es(f300["cas_kt"], 0) + " kt"
# e8: hielo con 50 % y 0 %
for fr in (0.5, 0.0):
    rr = lab.ejecutar(frac_hielo=fr)["hielo"]
    f = next(x for x in rr if x["t"] == 1530)
    r[f"e8_{int(fr * 100)}_cas"] = es(f["cas_kt"], 0) + " kt"
    r[f"e8_{int(fr * 100)}_m"] = es(f["mach"], 2)
# e9: sonda pitot a Mach 1,6 a FL450
h9 = 45000 * FT
ps9 = A.presion(h9)
m9 = 1.6
pt9 = ps9 * 166.92 * m9 ** 7 / (7 * m9 ** 2 - 1) ** 2.5
m_mal = math.sqrt(((pt9 / ps9) ** (1 / D.E) - 1) / D.K)
r["e9_ratio"] = es(pt9 / ps9, 3)
r["e9_mal"] = es(m_mal, 2)
r["e9_bien"] = es(D.mach_desde_presiones(pt9 - ps9, ps9), 3)
# e10: dron a 15 y 30 m/s al nivel del mar
for vv in (15, 30):
    r[f"e10_q{vv}"] = es(0.5 * A.RHO0 * vv ** 2, 0) + " Pa"
r["e10_dq"] = es(A.RHO0 * 15 * 0.5, 1) + " Pa"

print(json.dumps(r, ensure_ascii=False, indent=1))
