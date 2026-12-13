"""Henderson·Helm 1972 표 1 대 표면 모형 점검. 규칙은 docs/phase2_preregistration_henderson1972.md (값을 보기 전에 고정).

사용: PYTHONPATH=src python3 tools/phase2_henderson1972_check.py  -> results/phase2/henderson1972_check.json
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk

R = 8.314462618
M = 0.032117  # kg/mol SiH4
TG = 298.15
V = 2.0e5 * 1e-6  # m3
A = 2.0e-4  # m2
DATA = [(823.0, 1.4e-4), (935.0, 3.2e-4), (987.0, 4.5e-4)]  # 표 1, k [1/s]
P_LO, P_HI = 20e-3 * 133.322, 150e-3 * 133.322  # Pa
FACTOR = 2.0
EA_RANGE = (63.0, 105.0)  # kJ/mol, 20±5 kcal/mol
NA = 6.02214076e23


def vbar(T):
    return math.sqrt(8 * R * T / (math.pi * M))


def model_k(prm, t_c, p, rho_h2=0.0):
    ts = t_c + 273.15
    z = p / math.sqrt(2 * math.pi * M * R * TG)
    s0 = prm.k5 * prm.site_density / (vbar(ts) / 4)
    c_eff = z / (vbar(ts) / 4)
    th = float(gk.vacant_fraction(ts, np.array([c_eff, 0, 0, 0, 0, rho_h2 * c_eff]), prm))
    return s0 * th**2 * (vbar(TG) / 4) * A / V, th


def greve_k(t_c, p, s_sih4=4e-3, a=7.9e11, ea_kcal=47.0):
    ts = t_c + 273.15
    n_sites = gk.weerts_full().site_density * NA  # 1/m2
    z = p * NA / math.sqrt(2 * math.pi * M * R * TG)  # 1/(m2 s)
    k1z = s_sih4 * z / n_sites
    k2 = a * math.exp(-ea_kcal * 4184.0 / (R * ts))
    x = k2 / (4 * k1z)
    th = x * (math.sqrt(1 + 2 / x) - 1)
    return s_sih4 * th**2 * (vbar(TG) / 4) * A / V, th


def judge(name, prm):
    rows, ok1 = [], True
    for t_c, kd in DATA:
        k_lo, th_lo = model_k(prm, t_c, P_LO)
        k_hi, th_hi = model_k(prm, t_c, P_HI)
        band = (min(k_lo, k_hi), max(k_lo, k_hi))
        ok = band[0] / FACTOR <= kd <= band[1] * FACTOR
        ok1 &= ok
        rows.append({"T_C": t_c, "k_data": kd, "k_model_20mTorr": k_lo, "k_model_150mTorr": k_hi,
                     "theta_20": th_lo, "theta_150": th_hi, "ratio_data_over_model_mid": kd / math.sqrt(k_lo * k_hi), "R1_pass": bool(ok)})
    pg = math.sqrt(P_LO * P_HI)
    inv = np.array([1.0 / (t + 273.15) for t, _ in DATA])
    lnk = np.array([math.log(model_k(prm, t, pg)[0]) for t, _ in DATA])
    ea = -np.polyfit(inv, lnk, 1)[0] * R / 1e3
    ok2 = EA_RANGE[0] <= ea <= EA_RANGE[1]
    t0 = DATA[0][0]
    out = {"R1_all": bool(ok1), "Ea_model_kJ": float(ea), "R2_pass": bool(ok2), "verdict": "통과" if (ok1 and ok2) else "실패",
           "rows": rows,
           "report_only": {
               "k150_over_k20_at_823C": model_k(prm, t0, P_HI)[0] / model_k(prm, t0, P_LO)[0],
               "h2_rho2_over_h2_0_at": {f"{t}": model_k(prm, t, pg, 2.0)[0] / model_k(prm, t, pg)[0] for t, _ in DATA}}}
    return out


def main():
    cands = {"base": gk.weerts_full(), "claassen": gk.weerts_full_kh_claassen(), "center": gk.weerts_full_kh_center(), "c1": gk.weerts_full_c1_thermo()}
    res = {n: judge(n, p) for n, p in cands.items()}
    pg = math.sqrt(P_LO * P_HI)
    greve = {f"{t}": {"k_20": greve_k(t, P_LO)[0], "k_150": greve_k(t, P_HI)[0], "k_data": kd} for t, kd in DATA}
    inv = np.array([1.0 / (t + 273.15) for t, _ in DATA])
    ea_g = -np.polyfit(inv, np.log([greve_k(t, pg)[0] for t, _ in DATA]), 1)[0] * R / 1e3
    out = {"candidates": res, "greve1993_report_only": {"rows": greve, "Ea_kJ": float(ea_g)},
           "data_Ea_kJ": float(-np.polyfit(inv, np.log([k for _, k in DATA]), 1)[0] * R / 1e3)}
    p = Path("results/phase2/henderson1972_check.json")
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps({n: {"verdict": r["verdict"], "R1": r["R1_all"], "R2": r["R2_pass"], "Ea": round(r["Ea_model_kJ"], 1)} for n, r in res.items()}, ensure_ascii=False))
    for r in res["base"]["rows"]:
        print({k: (round(v, 6) if isinstance(v, float) else v) for k, v in r.items()})
    print("data Ea", round(out["data_Ea_kJ"], 1), "greve Ea", round(ea_g, 1))
    for t, v in greve.items():
        print("greve", t, {k: round(x, 6) for k, x in v.items()})
    print("report-only base:", res["base"]["report_only"])


if __name__ == "__main__":
    main()
