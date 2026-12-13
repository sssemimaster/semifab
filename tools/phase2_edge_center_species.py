"""조사 (판정 아님): 엔진이 만드는 가장자리와 중심의 성장 속도를 경로(SiH4, SiH2, Si2H6, H3SiSiH, H2SiSiH2)별로 나누고, 가장자리(환형 조성) 대 중심(틈 안쪽)의 몰분율을 비교한다.
엔진의 가장자리 값은 틈 가장자리 경계 조건 = 환형 조성(`y_annulus`)에서 표면 속도를 계산한 값이고 중심은 틈 안쪽 첫 두 셀의 r=0 외삽이다.
그림 6 조건(133 Pa 총압, 131 Pa 순수 SiH4, 625 °C, 10 mm). 모델·매개변수는 바꾸지 않는다. 결과는 [계산 유도], 판정 아님.
출력: results/phase2/edge_center_species.json   실행: PYTHONPATH=src python3 tools/phase2_edge_center_species.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
REF = FlowReference.weerts_eq69()
R, NM_MIN = 8.314462618, 6e10
PATHS = ("SiH4", "SiH2", "Si2H6", "H3SiSiH", "H2SiSiH2")


def paths(prm, y6, ctot):
    C = np.clip(np.asarray(y6) * ctot, 0.0, None)
    ga = gk.surface_rates(hl.T_K, C, prm).global_rates
    mr = prm.m_si / prm.rho_si * NM_MIN
    # 성장 기여: ra(SiH4), rb(SiH2), rg(Si2H6), rd·re(Si2H4 이성질체)는 Si 원자 2 개
    return dict(zip(PATHS, [float(ga[0] * mr), float(ga[1] * mr), float(ga[2] * mr), float(2 * ga[3] * mr), float(2 * ga[4] * mr)]))


def main():
    out = {}
    for name, prm in (("기본", gk.weerts_full()), ("V1", gk.weerts_full_vacancy_free())):
        for flow in (300.0, 3000.0):
            r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=133.0, feed_sccm={"SiH4": flow}, geometry=hl.geometry(10), flow_reference=REF, params=prm, nz=24, nr=8, lambda_n2=0.3)
            mid = r.y_annulus.shape[0] // 2
            ctot = 133.0 / (R * hl.T_K)
            ya = r.y_annulus[mid][:6]
            yw = r.y_interwafer[mid]  # (nr, NS)
            yc = ((9.0 * yw[0] - yw[1]) / 8.0)[:6]
            pe, pc = paths(prm, ya, ctot), paths(prm, yc, ctot)
            out[f"{name} F{flow:g}"] = dict(
                mole_fraction_edge=dict(zip(PATHS[:1] + ("SiH2", "Si2H6", "H3SiSiH", "H2SiSiH2", "H2"), [float(v) for v in ya])),
                mole_fraction_center=dict(zip(PATHS[:1] + ("SiH2", "Si2H6", "H3SiSiH", "H2SiSiH2", "H2"), [float(v) for v in yc])),
                growth_edge_nm_min=pe, growth_center_nm_min=pc, ratio=sum(pe.values()) / sum(pc.values()))
            print(name, flow, "비", round(out[f"{name} F{flow:g}"]["ratio"], 3), "가장자리", {k: round(v, 2) for k, v in pe.items()}, "중심", {k: round(v, 2) for k, v in pc.items()})
            print("   몰분율 가장자리", {k: f"{v:.2e}" for k, v in out[f"{name} F{flow:g}"]["mole_fraction_edge"].items()})
            print("   몰분율 중심    ", {k: f"{v:.2e}" for k, v in out[f"{name} F{flow:g}"]["mole_fraction_center"].items()})
    (ROOT / "results/phase2/edge_center_species.json").write_text(json.dumps(dict(rows=out, note="판정 아님, [계산 유도]"), indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
