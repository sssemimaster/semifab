"""조사 (판정 아님, 복사본에서만 변경): 환형(틈 밖) 구역의 중간체 생성·소멸을 바꾸면 그림 6 의 가장자리/중심 비(자료 49 Pa 1.47, 131 Pa 3.98)와
간격 초과분 G15-G5 @103 Pa(자료 약 21 nm/min)가 같이 움직이는지 본다. 바꾸는 것: 보트·벽 면적비 α(환형 면적/부피), SiH4 → SiH2 기상 속도 배율 f(A1 만 곱함).
엔진·저장소 매개변수는 그대로이고 복사본(`dataclasses.replace`)만 쓴다. 보트 면적비 기준값은 `holleman1993.boat_area_ratio()`(캡션 면적/부피에서 역산한 유도값).
결과는 [미규명 가설]이며 어느 조합도 보정값이 아니다. 출력: results/phase2/annulus_sensitivity.json   실행: PYTHONPATH=src python3 tools/phase2_annulus_sensitivity.py
"""
import json
from dataclasses import replace
from pathlib import Path

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
REF = FlowReference.weerts_eq69()
ALPHAS = (0.0, hl.boat_area_ratio(), 2.0, 5.0)
FACTORS = (1.0, 3.0, 10.0)


def run(prm, p_si, p_tot, sp, alpha):
    feed = {"SiH4": 3000.0}
    if p_si < p_tot - 1.0:
        feed["N2"] = 3000.0 * (p_tot - p_si) / p_si
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p_tot, feed_sccm=feed, geometry=hl.geometry(sp, alpha), flow_reference=REF, params=prm, nz=24, nr=8, lambda_n2=0.3)
    mid = len(r.center_growth_cells_m_s) // 2
    return dict(ratio_mid=float(r.edge_growth_cells_m_s[mid] / r.center_growth_cells_m_s[mid]), ratio_first=float(r.edge_growth_cells_m_s[0] / r.center_growth_cells_m_s[0]),
                g0=float(r.wafer_growth_m_s[0]) * 6e10)


def main():
    out = []
    for name, base in (("기본", gk.weerts_full()), ("V1", gk.weerts_full_vacancy_free())):
        for a in ALPHAS:
            for f in FACTORS:
                prm = replace(base, r1=replace(base.r1, A=base.r1.A * f))
                e131 = run(prm, 131.0, 133.0, 10, a)
                e49 = run(prm, 49.4, 133.0, 10, a)
                g15 = run(prm, 103.3, 103.3, 15, a)["g0"]
                g5 = run(prm, 103.3, 103.3, 5, a)["g0"]
                row = dict(surface=name, alpha=round(a, 3), k1_factor=f, edge_center_131=round(e131["ratio_mid"], 3), edge_center_131_first=round(e131["ratio_first"], 3),
                           edge_center_49=round(e49["ratio_mid"], 3), G15=round(g15, 2), G5=round(g5, 2), diff103=round(g15 - g5, 2))
                out.append(row)
                print(row, flush=True)
    res = dict(data=dict(edge_center_131=3.98, edge_center_49=1.47, diff103=21), alpha_derived=hl.boat_area_ratio(), rows=out, note="복사본에서만 변경, 판정 아님, [미규명 가설]")
    (ROOT / "results/phase2/annulus_sensitivity.json").write_text(json.dumps(res, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
