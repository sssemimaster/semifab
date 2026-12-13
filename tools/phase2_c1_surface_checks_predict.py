"""사전 등록 docs/phase2_preregistration_c1_surface_checks.md 의 S1·S2·S3 예측 계산(표면 모형만). 자료 값은 읽지 않았다."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from semifab import gas_kinetics as gk  # noqa: E402

R = 8.314462618
NAMES = {"base": gk.weerts_full, "claassen": gk.weerts_full_kh_claassen, "center": gk.weerts_full_kh_center, "c1": gk.weerts_full_c1_thermo}


def growth(prm, T, p_si, p_h2):
    c = np.array([p_si / (R * T), 0, 0, 0, 0, p_h2 / (R * T)])
    s = gk.surface_rates(T, c, prm)
    return float(s.si_growth) * prm.m_si / prm.rho_si * 1e9 * 60.0  # nm/min


def ratio(prm, T, p_si, rho):
    return growth(prm, T, p_si, rho * p_si) / growth(prm, T, p_si, 0.0)


def flux_equiv_pressure(flux_cm2s, T):
    """시료 온도 T 에서 분자 플럭스가 flux 가 되는 실란 분압 [Pa]. 플럭스 = p/sqrt(2π m k T)."""
    NA, kB = 6.02214076e23, 1.380649e-23
    m = 0.032042 / NA
    return flux_cm2s * 1e4 * np.sqrt(2 * np.pi * m * kB * T)


def main():
    out = {}
    T1, T2 = 983.15, 1023.15
    p1 = float(flux_equiv_pressure(2.6e18, T1))
    out["S1_center_pSiH4_Pa"] = p1
    f_list = (0.2, 0.33, 0.5, 0.55)
    for n, fn in NAMES.items():
        prm = fn()
        d = {"S1_R10_center": ratio(prm, T1, p1, 10.0),
             "S1_R10_scan": {str(p): ratio(prm, T1, p, 10.0) for p in (0.5, 1.0, 2.0, 5.0, 10.0)},
             "S2_R_by_f": {str(f): ratio(prm, T2, 0.80, f / (1 - f)) for f in f_list}}
        temps = np.arange(600.0, 801.0, 25.0)
        g = np.array([growth(prm, t + 273.15, 0.80, 0.0) for t in temps])
        x = 1.0 / (temps + 273.15)
        d["S3_Ea_kJ_by_pair"] = {f"{int(temps[i])}-{int(temps[i + 1])}C": float(-R * np.log(g[i + 1] / g[i]) / (x[i + 1] - x[i]) / 1e3) for i in range(len(temps) - 1)}
        d["S3_growth_nm_min_700C"] = float(growth(prm, 973.15, 0.80, 0.0))
        out[n] = d
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
