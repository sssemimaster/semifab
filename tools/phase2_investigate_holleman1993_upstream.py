"""조사 (판정 아님): 웨이퍼 앞 구간에서 미리 생기는 기상 중간체가 Holleman 1993 그림 9(spent_validation)의 모델 부족을 설명할 수 있는가.
모델·매개변수는 바꾸지 않는다. 웨이퍼 앞에 길이 L_up 의 등온 빈 관(웨이퍼·보트 없음, 벽 반응만)을 두고
 dF_i/dz = A ω_i + P s_i  (엔진 환형 구역과 같은 식에서 웨이퍼 항을 뺀 것, 기체 6종)
를 풀어, 끝의 조성을 simulate_multi 의 공급(feed_sccm)으로 넘긴다. 첫 웨이퍼 성장 속도를 L_up·유량별로 기록한다.
L_up·유량은 원문에 없는 값이라 훑어 본다(판정 기준 아님, 결과는 [미규명 가설]).
출력: results/phase2/holleman1993_fig9_upstream_scan.csv   실행: PYTHONPATH=src python3 tools/phase2_investigate_holleman1993_upstream.py
"""
import csv
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
R = 8.314462618
NM_MIN = 1e9 * 60.0
REF = FlowReference.weerts_eq69()
PRM = gk.weerts_full()
CONDS = [(38.1, 5), (82.4, 15), (82.5, 5), (108.4, 15), (108.4, 5)]
L_UP_M = (0.0, 0.10, 0.25, 0.50)
FLOWS = (30.0, 88.0, 300.0)


def upstream(p_Pa: float, flow_sccm: float, L: float, with_wall: bool = True) -> np.ndarray:
    """끝 지점의 성분별 몰 유량 [mol/s] (SPECIES 순서)."""
    T = hl.T_K
    A = np.pi * hl.TUBE_RADIUS_M**2
    P = 2.0 * np.pi * hl.TUBE_RADIUS_M if with_wall else 0.0
    F0 = np.zeros(len(gk.SPECIES))
    F0[0] = flow_sccm * REF.mol_per_s_per_sccm
    if L == 0.0:
        return F0
    scale = F0[0]

    def rhs(z, f):
        F = np.clip(f * scale, 0.0, None)
        C = F / F.sum() * p_Pa / (R * T)
        w = gk.homogeneous_production(T, C, PRM)
        s = gk.surface_rates(T, C, PRM).production
        return (A * w + P * s) / scale

    sol = solve_ivp(rhs, (0.0, L), F0 / scale, method="Radau", rtol=1e-8, atol=1e-14)
    return np.clip(sol.y[:, -1] * scale, 0.0, None)


def first_wafer(p_Pa: float, spacing: int, F: np.ndarray, flow_sccm: float) -> float:
    feed = {s: float(F[i] / REF.mol_per_s_per_sccm) for i, s in enumerate(gk.SPECIES) if F[i] > 0}
    res = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p_Pa, feed_sccm=feed, geometry=hl.geometry(spacing),
                         flow_reference=REF, nz=40, nr=12)
    return float(res.wafer_growth_m_s[0]) * NM_MIN


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rows = []
    for fl in FLOWS:
        for p, sp in CONDS:
            for L in L_UP_M:
                F = upstream(p, fl, L)
                sih4_left = float(F[0] / (fl * REF.mol_per_s_per_sccm))
                try:
                    g = first_wafer(p, sp, F, fl)
                except Exception as e:  # noqa: BLE001
                    g = float("nan")
                    print("실패", p, sp, fl, L, repr(e)[:80])
                rows.append([fl, p, sp, L, sih4_left, float(F[1:5].sum() / F[0:5].sum()), g])
                print(rows[-1], flush=True)
    with open(OUT / "holleman1993_fig9_upstream_scan.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["flow_sccm", "sih4_Pa", "spacing_mm", "L_up_m", "sih4_remaining_frac", "intermediate_Si_frac_of_feed_species", "first_wafer_growth_nm_min"])
        w.writerows(rows)


if __name__ == "__main__":
    main()
