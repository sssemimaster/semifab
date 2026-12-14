"""자료 대 자료·논문 서술 대 저장소 상수 점검 (모델은 돌리지 않는다, 판정 아님).
Cobianu·Holleman 1997 그림 1(`cobianu1997_fig1`, validation_holdout)을 읽기만 한다: (1) 간격 비, (2) 20 Pa 겉보기 활성화 에너지,
(3) 간격에 민감한 몫의 활성화 에너지(읽기 오차 몬테카를로), (4) 논문이 낸 k4 와 Weerts 회귀·RRKM k1 대조(단위 미기재), (5) Park 1991(823 K)과 자료 대 자료.
출력: results/phase2/cobianu1997_data_check.json   실행: PYTHONPATH=src python3 tools/phase2_cobianu1997_data_check.py
"""
import dataclasses
import json
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab.data import load_datasets, load_parameters

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618
SIGMA_REL = {500: 0.03, 550: 0.025}  # 세로 읽기 오차를 상대값으로(500 °C ±0.02/0.7, 550 °C ±0.06/3)


def main():
    ds = {d.id: d for d in load_datasets()}
    rows = [(float(t), float(p), int(s), float(g)) for t, p, s, g in ds["cobianu1997_fig1"].rows]
    g = {(t, p, s): v for t, p, s, v in rows}
    out = {"source": "cobianu_isc_1997 그림 1 (digitized, validation_holdout, 모델 미실행)"}
    # (1) 간격 비
    ratios = {}
    for t in (500, 550):
        for p in (20, 53, 100):
            r = {}
            if (t, p, 60) in g and (t, p, 6) in g:
                r["60_over_6"] = g[(t, p, 60)] / g[(t, p, 6)]
            if (t, p, 15) in g and (t, p, 6) in g:
                r["15_over_6"] = g[(t, p, 15)] / g[(t, p, 6)]
            ratios[f"{t}C_{p}Pa"] = r
    out["spacing_ratios"] = ratios
    # (2) 20 Pa 겉보기 Ea
    x = 1 / 773.15 - 1 / 823.15
    out["Ea_20Pa_kJmol"] = R * np.log(g[(550, 20, 15)] / g[(500, 20, 15)]) / x / 1e3
    # (3) 100 Pa 에서 간격 민감 몫(60 mm − 6 mm)의 겉보기 Ea, 읽기 오차 몬테카를로
    rng = np.random.default_rng(20261213)
    ea = []
    for _ in range(20000):
        v = {k: val * (1 + rng.normal(0, SIGMA_REL[int(k[0])])) for k, val in g.items()}
        e500 = v[(500, 100, 60)] - v[(500, 100, 6)]
        e550 = v[(550, 100, 60)] - v[(550, 100, 6)]
        if e500 > 0 and e550 > 0:
            ea.append(R * np.log(e550 / e500) / x / 1e3)
    out["Ea_spacing_excess_100Pa_kJmol"] = {"median": float(np.median(ea)), "p16": float(np.percentile(ea, 16)), "p84": float(np.percentile(ea, 84)), "n_ok": len(ea),
                                           "excess_500C": g[(500, 100, 60)] - g[(500, 100, 6)], "excess_550C": g[(550, 100, 60)] - g[(550, 100, 6)]}
    # (4) 논문 k4 = 6.0e7 exp(-175000/RT) (단위 미기재, s^-1 로 읽으면) 대 Weerts 회귀·RRKM k1
    r1 = gk.weerts_full().r1
    rrkm_A = {p.id: p.value for p in load_parameters()}["weerts1995_rrkm_gas1_A"]
    r1_rrkm = dataclasses.replace(r1, A=rrkm_A)
    k4 = {}
    for T in (773.15, 823.15, 896.0):
        k4[f"{T:.0f}K"] = {"cobianu_k4": 6.0e7 * np.exp(-175000 / (R * T)), "weerts_regression_100Pa": float(r1.k(T, 100.0)), "weerts_rrkm_100Pa": float(r1_rrkm.k(T, 100.0))}
    out["k4_vs_weerts"] = k4
    out["yeckel_middleman_per_thesis"] = {"k_896K_100Pa_s": 0.52, "note": "Weerts 박사논문 5.5절: 3.9e1 m3/(mol s) 를 100 Pa·100 % 실란·896 K 에서 5.2e-1 s^-1 로 환산"}
    # (5) Park 1991 823.1 K 와 자료 대 자료(다른 반응기, 웨이퍼 온도 미측정)
    pk = {(r[0], r[1]): r[2] for r in ds["park1991_fig3"].rows}
    p_nm = {"66.7Pa": pk[(500, 823.1)] / 10.0, "133Pa": pk[(1000, 823.1)] / 10.0}
    c15 = [(20, g[(550, 20, 15)]), (53, g[(550, 53, 15)]), (100, g[(550, 100, 15)])]
    out["park_vs_cobianu_550C_nm_min"] = {"park_823K": p_nm, "cobianu_15mm_interp_66.7Pa": float(np.interp(66.7, [c[0] for c in c15], [c[1] for c in c15])),
                                         "cobianu_15mm_100Pa": g[(550, 100, 15)]}
    # (6) 625 °C Holleman 1993 그림 9 의 15/5 mm 비(보고)
    h = ds["holleman1993_fig9"].rows
    by = {}
    for r in h:
        by.setdefault(round(r[0]), {}).setdefault(int(r[2]), []).append(r[4])
    out["holleman_fig9_625C_15_over_5"] = {str(p): float(np.mean(v[15]) / np.mean(v[5])) for p, v in sorted(by.items()) if 5 in v and 15 in v}
    path = ROOT / "results" / "phase2" / "cobianu1997_data_check.json"
    path.write_text(json.dumps(out, indent=1, ensure_ascii=False, default=float))
    print(json.dumps(out, indent=1, ensure_ascii=False, default=float))


if __name__ == "__main__":
    main()
