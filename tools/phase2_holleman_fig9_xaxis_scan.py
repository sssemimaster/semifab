"""조사 (판정 아님, spent_validation 자료 사용): Holleman 1993 그림 9~11 가로축이 입구 실란 압력인지 첫 웨이퍼 실란 압력인지에 따라
간격에 민감한 초과분(G15-G5)의 압력 차수와 크기가 어떻게 달라지는지 본다. 모델·매개변수는 바꾸지 않는다(`weerts_full()`, λ=0.3).

해석 A: 가로축 x = 입구 압력(웨이퍼 앞 빈 관을 지나며 기상 반응으로 줄어든 조성이 첫 웨이퍼에 닿는다).
해석 B: 가로축 x = 첫 웨이퍼의 실란 분압(입구 압력 p_in 을 고정점 반복으로 x = p_in·잔류분율 이 되게 맞춘다).
웨이퍼 앞 빈 관 길이 L_up 과 총유량은 원문에 없어 훑는다. 결과는 [미규명 가설], 판정 아님. 중간 결과를 /tmp 에 캐시한다.
출력: results/phase2/holleman1993_fig9_xaxis_scan.json   실행: PYTHONPATH=src python3 tools/phase2_holleman_fig9_xaxis_scan.py
"""
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path("/tmp/holleman_xaxis_cache.json")
R = 8.314462618
NM_MIN = 1e9 * 60.0
REF = FlowReference.weerts_eq69()
PRM = gk.weerts_full()
XS = [57.1, 69.4, 82.4, 92.1, 103.3, 108.4]
FLOWS = (88.0, 300.0, 1000.0)
L_UP = (0.0, 0.10, 0.25, 0.50)
BUDGET = float(sys.argv[1]) if len(sys.argv) > 1 else 540.0
cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}


def upstream(p_in, flow, L):
    """빈 관 끝의 몰 유량(6종)과 실란 잔류분율."""
    T, A, P = hl.T_K, np.pi * hl.TUBE_RADIUS_M**2, 2.0 * np.pi * hl.TUBE_RADIUS_M
    F0 = np.zeros(6)
    F0[0] = flow * REF.mol_per_s_per_sccm
    if L == 0.0:
        return F0, 1.0
    s = F0[0]

    def rhs(z, f):
        F = np.clip(f * s, 0.0, None)
        C = F / F.sum() * p_in / (R * T)
        w = gk.homogeneous_production(T, C, PRM)
        sr = gk.surface_rates(T, C, PRM).production
        return (A * w + P * sr) / s

    sol = solve_ivp(rhs, (0.0, L), F0 / s, method="Radau", rtol=1e-8, atol=1e-14)
    F = np.clip(sol.y[:, -1] * s, 0.0, None)
    return F, float(F[0] / F0[0])


def first_wafer(p_in, flow, L, spacing):
    key = f"{p_in:.4f}_{flow}_{L}_{spacing}"
    if key in cache:
        return cache[key]
    F, frac = upstream(p_in, flow, L)
    feed = {s: float(F[i] / REF.mol_per_s_per_sccm) for i, s in enumerate(gk.SPECIES) if F[i] > 0}
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p_in, feed_sccm=feed, geometry=hl.geometry(spacing), flow_reference=REF, nz=24, nr=8, lambda_n2=0.3)
    cache[key] = [float(r.wafer_growth_m_s[0]) * NM_MIN, frac]
    return cache[key]


def p_in_for(x, flow, L):
    """해석 B: 첫 웨이퍼 실란 분압이 x 가 되는 입구 압력."""
    p = x
    for _ in range(6):
        frac = upstream(p, flow, L)[1]
        p = x / frac
    return p


def slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def main():
    t0 = time.time()
    res = []
    for flow in FLOWS:
        for L in L_UP:
            for interp in ("A", "B"):
                if L == 0.0 and interp == "B":
                    continue
                g = {5: [], 15: []}
                fr = []
                for x in XS:
                    pin = x if interp == "A" else p_in_for(x, flow, L)
                    fr.append(x / pin if interp == "B" else upstream(pin, flow, L)[1])
                    for sp in (5, 15):
                        if time.time() - t0 > BUDGET:
                            CACHE.write_text(json.dumps(cache))
                            print("시간 예산 소진, 다시 실행하면 이어서 계산")
                            return
                        g[sp].append(first_wafer(pin, flow, L, sp)[0])
                d = np.array(g[15]) - np.array(g[5])
                X = np.array(XS)
                hi = X >= 69
                ok = hi & (d > 0.2)
                res.append(dict(flow_sccm=flow, L_up_m=L, interp=interp, frac_left=[round(f, 3) for f in fr],
                                G5=[round(v, 2) for v in g[5]], G15=[round(v, 2) for v in g[15]], diff=[round(v, 2) for v in d],
                                order_diff=slope(X[ok], d[ok]) if ok.sum() >= 3 else None,
                                order_G15=slope(X[hi], np.array(g[15])[hi]), order_G5=slope(X[hi], np.array(g[5])[hi])))
    CACHE.write_text(json.dumps(cache))
    out = dict(x_Pa=XS, measured_order_diff=4.7, measured_G15_G5_at_103Pa_nm_min=20.5, results=res,
               note="자료 쪽 값은 docs/phase2_holleman_fig9_order_analysis.md 참조. 판정 아님, [미규명 가설].")
    (ROOT / "results/phase2/holleman1993_fig9_xaxis_scan.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    for r in res:
        print(r["flow_sccm"], r["L_up_m"], r["interp"], "잔류", r["frac_left"][0], r["frac_left"][-1], "차수(G15-G5)", None if r["order_diff"] is None else round(r["order_diff"], 2),
              "G15-G5@108", r["diff"][-1], "차수 G15/G5", round(r["order_G15"], 2), round(r["order_G5"], 2))


if __name__ == "__main__":
    main()
