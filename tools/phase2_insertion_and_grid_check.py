"""조사 (판정 아님, 복사본에서만 변경): (가) Si2H6 ⇌ SiH2 + SiH4 쌍 속도(우리 값이 Holleman 표 II 보다 약 14.5배 작음, 평형상수 불변)를 14.5배로 올린 복사본에서
그림 6 가장자리/중심 비와 G15-G5 @103 Pa 가 움직이는지, (나) 반경 격자(nr = 8, 16, 24)를 촘촘히 해도 가장자리/중심 비가 같은지(격자 수렴) 본다.
조건: 625 °C, 총압 133 Pa, 131 Pa 순수·49 Pa N2 희석, 10 mm, 3000 sccm(비고갈 대용). 결과는 [계산 유도], 판정 아님.
출력: results/phase2/insertion_and_grid_check.json   실행: PYTHONPATH=src python3 tools/phase2_insertion_and_grid_check.py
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


def run(prm, p_si, p_tot, sp, nr):
    feed = {"SiH4": 3000.0}
    if p_si < p_tot - 1.0:
        feed["N2"] = 3000.0 * (p_tot - p_si) / p_si
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=p_tot, feed_sccm=feed, geometry=hl.geometry(sp), flow_reference=REF, params=prm, nz=24, nr=nr, lambda_n2=0.3)
    m = len(r.center_growth_cells_m_s) // 2
    return float(r.edge_growth_cells_m_s[m] / r.center_growth_cells_m_s[m]), float(r.wafer_growth_m_s[0]) * 6e10


def main():
    out = {}
    for name, base in (("기본", gk.weerts_full()), ("V1", gk.weerts_full_vacancy_free())):
        for sc in (1.0, 14.5):
            prm = replace(base, r2r=replace(base.r2r, A=base.r2r.A * sc))
            row = dict(edge_131=run(prm, 131.0, 133.0, 10, 8)[0], edge_49=run(prm, 49.4, 133.0, 10, 8)[0])
            g15, g5 = run(prm, 103.3, 103.3, 15, 8)[1], run(prm, 103.3, 103.3, 5, 8)[1]
            row.update(G15=g15, G5=g5, diff103=g15 - g5)
            out[f"{name} 쌍x{sc}"] = row
            print(name, sc, {k: round(v, 3) for k, v in row.items()}, flush=True)
    grid = {}
    for name, prm in (("기본", gk.weerts_full()), ("V1", gk.weerts_full_vacancy_free())):
        for nr in (8, 16, 24):
            grid[f"{name} nr{nr}"] = dict(edge_131=run(prm, 131.0, 133.0, 10, nr)[0], edge_49=run(prm, 49.4, 133.0, 10, nr)[0])
            print(name, "nr", nr, {k: round(v, 3) for k, v in grid[f"{name} nr{nr}"].items()}, flush=True)
    (ROOT / "results/phase2/insertion_and_grid_check.json").write_text(json.dumps(dict(insertion=out, grid=grid, data=dict(edge_131=3.98, edge_49=1.47, diff103=21), note="복사본에서만 변경, 판정 아님"), indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
