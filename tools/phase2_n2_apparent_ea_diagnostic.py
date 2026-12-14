"""Claassen 1982 N2 겉보기 활성화 에너지 불일치(A4 실패 기록) 원인 진단. 소진 자료, 적합=평가라 검증이 아니다.

표면식만(기상 반응·고갈 없음) 쓴다. 엔진 표면 균형 gas_kinetics.surface_rates 를 그대로 호출하고,
k5 만 T 의존(E5)과 규모(f)를 바꿔 본다. 기본값은 바꾸지 않는다.
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import brentq

from semifab import gas_kinetics as gk

R = 8.314462618
T0 = 898.15
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/phase2/n2_apparent_ea_diagnostic.json"


def _rows(name):
    return yaml.safe_load((ROOT / f"data/datasets/{name}.yaml").read_text())["dataset"]["rows"]


def make_rate(base, E5=0.0, f=1.0):
    def rate(T, pS, pH=0.0):
        p = replace(base, k5=base.k5 * f * np.exp(-E5 / R * (1 / T - 1 / T0)))
        C = np.zeros(6)
        C[0] = pS / (R * T)
        C[5] = pH / (R * T)
        return float(gk.surface_rates(T, C, p).si_growth) * base.m_si / base.rho_si * 1e9 * 60  # nm/min

    return rate


def ea_of(rate, pS, tc, pH=0.0):
    T = np.array(tc, dtype=float) + 273.15
    return float(-R * np.polyfit(1 / T, np.log([rate(t, pS, pH) for t in T]), 1)[0] / 1e3)


def order_of(rate, pS, T=T0, h=1e-3):
    return float((np.log(rate(T, pS * (1 + h))) - np.log(rate(T, pS * (1 - h)))) / (2 * h))


def data_order(rows):
    return [float(np.log(b[2] / a[2]) / np.log(b[1] / a[1])) for a, b in zip(rows[:-1], rows[1:])]


def data_ea(rows, pS):
    r = [x for x in rows if abs(x[1] - pS) < 1e-9]
    x = 1 / (np.array([a[2] for a in r]) + 273.15)
    return float(-R * np.polyfit(x, np.log([a[3] for a in r]), 1)[0] / 1e3)


def main():
    base = gk.weerts_full()
    kh = gk.weerts_full_kh_claassen()
    f5, f8, f7 = _rows("claassen1982_fig5_n2"), _rows("claassen1982_fig8_n2"), _rows("claassen1982_fig7_h2")
    res = {"note": "소진 자료 진단. 적합=평가. 채택·판정 아님."}
    rb = make_rate(base)
    res["base_order_vs_Ea"] = [
        {"pS_Pa": pS, "order_898K": order_of(rb, pS), "Ea_kJ_798_898K": ea_of(rb, pS, [525, 550, 575, 600, 625])}
        for pS in (0.1, 0.21, 0.51, 1, 2, 5, 10, 25)
    ]
    res["data"] = {"order_fig5_n2": data_order(f5[:6]), "Ea_0.51Pa": data_ea(f8, 0.51)}
    res["surface_only_over_data_625C"] = {
        str(r[1]): rb(T0, r[1]) / r[2] for r in f5[:5]
    }
    scan = []
    for E5 in (0.0, 100e3, 150e3, 200e3, 250e3):
        f = brentq(lambda f: make_rate(base, E5, f)(T0, 0.51) - 4.30, 1e-4, 10)
        r = make_rate(base, E5, f)
        scan.append({
            "E5_kJ": E5 / 1e3, "f_level_match_0.51Pa": f,
            "Ea_0.51": ea_of(r, 0.51, [550, 575, 600, 625]), "Ea_0.21": ea_of(r, 0.21, [575, 625]),
            "order_0.51": order_of(r, 0.51),
            "level_over_data": {str(x[1]): r(T0, x[1]) / x[2] for x in f5[:6]},
        })
    res["k5_scan_level_matched_at_0.51Pa"] = scan
    E5, f = 200e3, [s for s in scan if s["E5_kJ"] == 200.0][0]["f_level_match_0.51Pa"]
    h2 = []
    for pS in (0.41, 0.82, 3.3):
        rows = [x for x in f7 if abs(x[1] - pS) < 0.02]
        tc = [x[2] for x in rows]
        g625 = [x for x in rows if x[2] == 625][0][3]
        for name, b, e, ff in (("base", base, 0.0, 1.0), ("KH", kh, 0.0, 1.0), ("KH+k5(E200)", kh, E5, f)):
            r = make_rate(b, e, ff)
            h2.append({"pS": pS, "model": name, "Ea": ea_of(r, pS, tc, 70 - pS), "level_625": r(T0, pS, 70 - pS) / g625})
    res["h2_carrier_with_k5_barrier"] = h2
    rc = make_rate(base, E5, f)
    res["weerts_region_ratio_cand_over_base"] = {
        k: rc(T, pS) / rb(T, pS) for k, T, pS in (("912K_10Pa", 912.0, 10.0), ("900K_25Pa", 900.0, 25.0), ("873K_5Pa", 873.15, 5.0))
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    return res


if __name__ == "__main__":
    main()
