"""TEMPRESS 850 K·50 Pa 에서 후보 V1(`vacancy_free_intermediates`)·V2(+`vacancy_free_disilane`)의 축 방향 모양과 수준 (진단, 검증 아님).

V1/V2 는 개발에 소진 자료를 썼으므로 어떤 값도 검증 근거가 아니다(docs/phase2_vacancy_free_candidate.md). 기본 모델은 바꾸지 않는다.
출력: results/phase2/tempress_v12_shape.json
"""
import json
from dataclasses import replace

import numpy as np

from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

G, W = TubeGeometry.weerts_tempress(), FlowReference.weerts_eq69()
base = gk.weerts_full()
variants = {"base": base, "V1": replace(base, vacancy_free_intermediates=True),
            "V2": replace(base, vacancy_free_intermediates=True, vacancy_free_disilane=True)}
exp_mean = {850: 0.120, 900: 0.304, 950: 0.664}
exp_slope = {850: 1.198, 900: 1.034, 950: 0.700}
out = {"note": "진단, 검증 아님. 실측 평균·기울기는 weerts1996_fig2(spent).", "rows": []}
for T in (850, 900, 950):
    for name, prm in variants.items():
        r = simulate_multi(temperature_K=T, pressure_Pa=50.0, feed_sccm={"SiH4": 90}, geometry=G, flow_reference=W, params=prm, nz=30, nr=12)
        g = r.wafer_growth_m_s * 1e9
        row = dict(T_K=T, variant=name, mean_nm_s=round(float(g.mean()), 4), exp_mean_nm_s=exp_mean[T],
                   mean_over_exp=round(float(g.mean() / exp_mean[T]), 3),
                   last_over_first=round(float(g[-1] / g[0]), 3), exp_last_over_first=exp_slope[T])
        out["rows"].append(row); print(row)
json.dump(out, open("results/phase2/tempress_v12_shape.json", "w"), ensure_ascii=False, indent=1)
