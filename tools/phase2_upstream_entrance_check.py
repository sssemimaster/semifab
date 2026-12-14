"""조사 (판정 아님): 엔진은 첫 웨이퍼 앞 환형 구역을 순수 SiH4 로 시작한다. 실험(Holleman 1993)은 가열된 입구 관을 먼저 지난다
(본문: 입구 영역의 유효 표면적 1200 cm², 관 안지름 12 cm → 관벽 길이 환산 약 0.32 m). 이 빈 관 구간을 엔진 앞에 붙여
(구간 끝 조성을 첫 웨이퍼 공급 조성으로) 간격 초과분 G15-G5 @103 Pa(자료 약 21)와 가장자리/중심 @131 Pa(자료 3.98)가 어떻게 달라지는지 본다.
입구 길이는 본문 값(1200 cm²)에서 환산한 것이고 맞추기용이 아니다. 유량은 원문 그림 설명에 있는 3000 sccm(및 10000 sccm 감도). 판정 아님. [미규명 가설]
출력: results/phase2/upstream_entrance_check.json   실행: PYTHONPATH=src python3 tools/phase2_upstream_entrance_check.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618
REF = FlowReference.weerts_eq69()
L_ENTRANCE = 0.12 / (2.0 * np.pi * hl.TUBE_RADIUS_M)  # 1200 cm² → m
VARIANTS = {"기본": gk.weerts_full(), "V1": gk.weerts_full_vacancy_free(), "V2": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True)}


def upstream(prm, p, flow, L, n2=0.0):
    """빈 관 끝의 몰 유량 (6종). n2: 같이 흐르는 N2 유량 [sccm] (제3체로만 작용, 효율 0.3)."""
    T, A, P = hl.T_K, np.pi * hl.TUBE_RADIUS_M**2, 2.0 * np.pi * hl.TUBE_RADIUS_M
    F0 = np.zeros(6)
    F0[0] = flow * REF.mol_per_s_per_sccm
    if L == 0.0:
        return F0
    s = F0[0]
    FN = n2 * REF.mol_per_s_per_sccm

    def rhs(z, f):
        F = np.clip(f * s, 0.0, None)
        C = F / (F.sum() + FN) * p / (R * T)
        cin = FN / (F.sum() + FN) * p / (R * T)
        return (A * gk.homogeneous_production(T, C[:6] if C.size > 6 else C, prm, c_inert=cin, lambda_inert=0.3) + P * gk.surface_rates(T, C, prm).production) / s

    sol = solve_ivp(rhs, (0.0, L), F0 / s, method="Radau", rtol=1e-8, atol=1e-14)
    return np.clip(sol.y[:, -1] * s, 0.0, None)


def sim(prm, p, flow, L, spacing, n2=0.0):
    F = upstream(prm, p, flow, L, n2)
    feed = {s: float(F[i] / REF.mol_per_s_per_sccm) for i, s in enumerate(gk.SPECIES) if F[i] > 0}
    if n2 > 0:
        feed["N2"] = n2
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p, feed_sccm=feed, geometry=hl.geometry(spacing), flow_reference=REF, params=prm, nz=24, nr=8, lambda_n2=0.3)
    return r, F[0] / (flow * REF.mol_per_s_per_sccm)


def main():
    out = {"L_entrance_m": L_ENTRANCE}
    for name, prm in VARIANTS.items():
        for flow in (3000.0, 10000.0):
            for L in (0.0, L_ENTRANCE):
                key = f"{name} {flow:g}sccm L={L:.2f}"
                g = {}
                for sp in (5, 15):
                    r, frac = sim(prm, 103.3, flow, L, sp)
                    g[sp] = float(r.wafer_growth_m_s[0]) * 6e10
                r10, frac = sim(prm, 131.0, flow, L, 10)
                ratio = float(r10.edge_growth_cells_m_s[0] / r10.center_growth_cells_m_s[0])
                out[key] = dict(G5=g[5], G15=g[15], diff=g[15] - g[5], ratio_131_first=ratio, sih4_remaining=frac)
                print(key, {k: round(v, 3) for k, v in out[key].items()}, flush=True)
    # 그림 6 의 49 Pa 점(총압 133 Pa, N2 희석)과 입구 길이 감도(V2)
    out["fig6_49"] = {}
    for name, prm in VARIANTS.items():
        for flow in (3000.0, 10000.0):
            for L in (0.0, L_ENTRANCE):
                n2 = flow * (133.0 - 49.4) / 49.4
                r, frac = sim(prm, 133.0, flow, L, 10, n2)
                out["fig6_49"][f"{name} {flow:g}sccm L={L:.2f}"] = float(r.edge_growth_cells_m_s[0] / r.center_growth_cells_m_s[0])
                print("49Pa", name, flow, round(L, 2), round(out["fig6_49"][f"{name} {flow:g}sccm L={L:.2f}"], 3), flush=True)
    out["length_scan_V2"] = {}
    for L in (0.0, 0.1, 0.2, L_ENTRANCE, 0.5):
        rr = {}
        for sp in (5, 15):
            r, _ = sim(VARIANTS["V2"], 103.3, 3000.0, L, sp)
            rr[sp] = float(r.wafer_growth_m_s[0]) * 6e10
        r10, _ = sim(VARIANTS["V2"], 131.0, 3000.0, L, 10)
        out["length_scan_V2"][f"{L:.2f}"] = dict(diff=rr[15] - rr[5], ratio_131_first=float(r10.edge_growth_cells_m_s[0] / r10.center_growth_cells_m_s[0]))
        print("L", round(L, 2), {k: round(v, 3) for k, v in out["length_scan_V2"][f"{L:.2f}"].items()}, flush=True)
    out["data"] = dict(gap_nm_min=21.0, ratio_131=3.98, ratio_49=1.47)
    (ROOT / "results/phase2/upstream_entrance_check.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
