"""TEMPRESS 850/900/950 K·50 Pa 에서 엔진의 성장 경로별(SiH4 직접, SiH2, Si2H6, Si2H4 이성질체) 축 방향 기여 (조사용, 모델 변경 없음).

질문: 850 K 실측의 축 방향 상승(+20 %)을 만들 수 있는 '하류로 갈수록 늘어나는 기여'가 엔진에 있는가, 있다면 크기는?
출력: results/phase2/tempress_path_profile.json
"""
import json

import numpy as np
import yaml

from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

G, W = TubeGeometry.weerts_tempress(), FlowReference.weerts_eq69()
exp = yaml.safe_load(open("data/datasets/weerts1996_fig2.yaml"))["dataset"]["rows"]
out = {"note": "조사용. 모델·매개변수 변경 없음. 격자 30×12 (고정 예측과 같음).", "cases": []}
for T in (850, 900, 950):
    r = simulate_multi(temperature_K=T, pressure_Pa=50.0, feed_sccm={"SiH4": 90}, geometry=G, flow_reference=W, nz=30, nr=12)
    z = 0.32 + r.wafer_z_m
    tot = r.wafer_growth_m_s * 1e9
    # 경로 기여를 웨이퍼 위치로 보간 (셀 → 웨이퍼)
    zc = 0.32 + r.z_cells_m - r.z_cells_m[0] if False else None
    paths = r.growth_paths_cells_m_s * 1e9  # (nz, 4) nm/s, 셀 값
    zc = r.z_cells_m
    pw = np.stack([np.interp(r.wafer_z_m, zc, paths[:, k]) for k in range(4)], axis=1)
    e = sorted((x[2], x[3]) for x in exp if x[0] == T and x[1] == 50)
    ez = np.array([a for a, _ in e]); eg = np.array([b for _, b in e])
    case = dict(
        T_K=T, newton_iterations=int(r.newton_iterations), si_balance_rel_error=float(r.si_balance_rel_error),
        z_first_last=[round(float(z[0]), 3), round(float(z[-1]), 3)],
        total_first_last_nm_s=[round(float(tot[0]), 4), round(float(tot[-1]), 4)],
        total_last_over_first=round(float(tot[-1] / tot[0]), 3),
        exp_last_over_first=round(float(eg[-1] / eg[0]), 3),
        path_first_nm_s=dict(zip(["SiH4", "SiH2", "Si2H6", "Si2H4"], [round(float(v), 4) for v in pw[0]])),
        path_last_nm_s=dict(zip(["SiH4", "SiH2", "Si2H6", "Si2H4"], [round(float(v), 4) for v in pw[-1]])),
        intermediate_fraction_first=round(float(pw[0, 1:].sum() / pw[0].sum()), 3),
        intermediate_fraction_last=round(float(pw[-1, 1:].sum() / pw[-1].sum()), 3),
        y_annulus_SiH4_first_last=[round(float(r.y_annulus[0, 0]), 4), round(float(r.y_annulus[-1, 0]), 4)],
        y_annulus_inter_first_last={n: [float(f"{r.y_annulus[0, i]:.3e}"), float(f"{r.y_annulus[-1, i]:.3e}")]
                                    for n, i in (("SiH2", 1), ("Si2H6", 2), ("H2", 5))},
    )
    out["cases"].append(case)
    print(json.dumps(case, ensure_ascii=False))
json.dump(out, open("results/phase2/tempress_path_profile.json", "w"), ensure_ascii=False, indent=1)
