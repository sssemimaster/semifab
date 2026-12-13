"""작업 C 탐색(설명용, 자료 spent): 표면 모형만(수송·기상 반응 없음, 차분 영역)으로 후보 구조의 겉보기 활성화 에너지와 수소 억제를 본다.
Claassen 그림 7·8 곡선 조건(총압 70 Pa)과 같은 온도 점을 쓴다. 실측은 이 스크립트에 넣지 않는다(비교는 문서에서 기존 판정 결과와 한다).
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk

R = 8.314462618
CURVES = {  # (캐리어, 실란 Pa): 온도 °C
    ("H2", 3.3): (700, 625, 575), ("H2", 19): (625, 575, 525), ("H2", 0.82): (700, 625, 575), ("H2", 0.41): (700, 625, 575),
    ("N2", 19): (625, 575, 525), ("N2", 0.51): (625, 600, 575, 550), ("N2", 0.21): (625, 575),
}


def growth(prm, car, p_si, t_c, p_tot=70.0):
    T = t_c + 273.15
    c = lambda p: p / (R * T)  # noqa: E731
    conc = np.array([c(p_si), 0, 0, 0, 0, c(p_tot - p_si) if car == "H2" else 0.0])
    s = gk.surface_rates(T, conc, prm)
    return float(s.si_growth) * prm.m_si / prm.rho_si * 1e9 * 60.0  # nm/min


def ea(prm, car, p_si, temps):
    x = np.array([1.0 / (t + 273.15) for t in temps])
    y = np.log([growth(prm, car, p_si, t) for t in temps])
    return float(-R * np.polyfit(x, y, 1)[0] / 1000.0)


def kh_eff(prm, p_si=0.82, t_c=625.0):
    """수소 억제 유효 K: G(N2 대신 H2)/G(H2 없음) = 1/(1+Kρ) 로 읽은 K (ρ = p_H2/p_SiH4)."""
    g0, g1 = growth(prm, "N2", p_si, t_c), growth(prm, "H2", p_si, t_c)
    rho = (70.0 - p_si) / p_si
    return (g0 / g1 - 1.0) / rho


def table(variants):
    out = {}
    for name, prm in variants.items():
        out[name] = {f"{c}_{p}": round(ea(prm, c, p, t), 1) for (c, p), t in CURVES.items()}
        out[name]["K_eff_625C_0.82Pa"] = round(kh_eff(prm), 4)
        out[name]["G625_H2_0.82Pa_nm_min"] = round(growth(prm, "H2", 0.82, 625), 4)
        out[name]["G625_N2_0.82Pa_nm_min"] = round(growth(prm, "N2", 0.82, 625), 4)
    return out


if __name__ == "__main__":
    base = gk.weerts_full()
    v = {"base": base, "claassen": gk.weerts_full_kh_claassen(), "center": gk.weerts_full_kh_center()}
    print(json.dumps(table(v), indent=1, ensure_ascii=False))
