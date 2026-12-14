"""2단계 사전 등록 예측: Sachs 외 1992 의 규칙 A 영역 안 4개 실험(그림 4–7)의 웨이퍼별 성장 속도.

입력과 가정은 docs/phase2_preregistration_sachs1992.md. 이 스크립트는 그림 값을 읽지 않는다.
읽는 것은 본문 표 I·II 의 조건(압력, 세 주입구 유량, 주입구 위치)과 장비 치수뿐이다.
출력: results/phase2/sachs1992_predictions.csv, sachs1992_sensitivity.csv, sachs1992_predictions_meta.json

실행: PYTHONPATH=src python3 tools/phase2_predict_sachs1992.py   (2코어에서 수십 분)
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"

TORR_PA = 133.322368
T_K = 625.0 + 273.15  # 설정 온도(세 구역 모두), 표 I 아래 본문
LINER_ID_M = 0.214  # 본문 II-A
WAFER_R_M = 0.075  # 150 mm(6 inch) 웨이퍼, 본문 II-A
N_WAFERS = 150
PITCH_NOMINAL_M = 0.0048  # 중심 간격 0.48 cm, 본문 II-A (논문 모델도 균일 간격으로 둔다, 각주 10)
PITCH_ALT_M = 0.1525 / 25.0  # 민감도: 보트 15.25 cm / 25장, 보트가 맞붙는다고 둔 평균 간격 [계산 유도]
TUBE_LENGTH_M = 2.248  # 본문 II-A, 중심 = 1.124 m
TUBE_CENTER_M = TUBE_LENGTH_M / 2.0
Q_TOTAL_SCCM = 150.0  # Q_load + Q_center + Q_source = 150 sccm (본문 III-A)

# (그림, 표 I 실험 번호 또는 이름, 압력 mtorr, 로드 주입구 sccm, 가운데 주입구 sccm, 배기 주입구 위치 cm(가운데 기준))
RUNS = {
    "fig5_exp1": dict(fig=5, P_mtorr=200.0, q_load=30.0, q_center=40.0, x_exh_cm=17.5),
    "fig6_exp2": dict(fig=6, P_mtorr=200.0, q_load=45.0, q_center=55.0, x_exh_cm=22.5),
    "fig7_exp6": dict(fig=7, P_mtorr=250.0, q_load=60.0, q_center=40.0, x_exh_cm=22.5),
    "fig4_optimum": dict(fig=4, P_mtorr=200.0, q_load=45.0, q_center=40.0, x_exh_cm=22.5),
}

CANDIDATES = {
    "base": lambda: gk.weerts_full(),
    "claassen": lambda: gk.weerts_full_kh_claassen(),
    "center": lambda: gk.weerts_full_kh_center(),
    "c1": lambda: gk.weerts_full_c1_thermo(),
    "v1": lambda: gk.weerts_full_vacancy_free(),
    "v2": lambda: replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True),
}

GRID = (150, 8)
# 민감도(공칭 후보 base 만): 입력 해석 중 원문에 없는 것이 결과를 얼마나 움직이는지 보인다. 판정에는 쓰지 않는다.
SENS = {
    "pitch_0p61": dict(pitch=PITCH_ALT_M),
    "flowref_293K": dict(flow_ref_T=293.15),
    "load_shift_minus5cm": dict(shift_cm=-5.0),
    "load_shift_plus5cm": dict(shift_cm=5.0),
    "grid_75x8": dict(grid=(75, 8)),
}


def run_case(args):
    cand, run, sens = args
    cfg = RUNS[run]
    s = SENS[sens] if sens else {}
    pitch = s.get("pitch", PITCH_NOMINAL_M)
    geom = TubeGeometry(tube_radius_m=LINER_ID_M / 2.0, wafer_radius_m=WAFER_R_M, wafer_pitch_m=pitch,
                        n_wafers=N_WAFERS, boat_area_ratio=0.0, sources=("sachs_prueger_guerrieri_1992",))
    L = geom.wafer_section_length_m
    # 웨이퍼 적재를 관 중심에 가운데 정렬한다고 해석(원문에 적재 위치 없음). 첫 웨이퍼 z = 0.
    z_first_tube = TUBE_CENTER_M - L / 2.0 + s.get("shift_cm", 0.0) / 100.0
    z_center_inj = TUBE_CENTER_M - z_first_tube
    z_exh_inj = TUBE_CENTER_M + cfg["x_exh_cm"] / 100.0 - z_first_tube
    q_exh = Q_TOTAL_SCCM - cfg["q_load"] - cfg["q_center"]
    inj = ((z_center_inj, {"SiH4": cfg["q_center"]}), (z_exh_inj, {"SiH4": q_exh}))
    fr = FlowReference.from_conditions(s.get("flow_ref_T", 273.15), 101325.0)
    grid = s.get("grid", GRID)
    r = simulate_multi(temperature_K=T_K, pressure_Pa=cfg["P_mtorr"] / 1000.0 * TORR_PA,
                       feed_sccm={"SiH4": cfg["q_load"]}, geometry=geom, flow_reference=fr,
                       params=CANDIDATES[cand](), nz=grid[0], nr=grid[1], injectors=inj)
    nm_s = np.asarray(r.wafer_growth_m_s, dtype=float) * 1e9
    return dict(cand=cand, run=run, sens=sens or "", wafer_z_m=[float(z) for z in r.wafer_z_m],
                growth_A_min=[float(v * 10.0 * 60.0) for v in nm_s], si_balance=float(r.si_balance_rel_error),
                z_center_inj_m=z_center_inj, z_exh_inj_m=z_exh_inj, q_exhaust=q_exh)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    jobs = [(c, run, None) for c in CANDIDATES for run in RUNS]
    jobs += [("base", run, s) for s in SENS for run in RUNS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(run_case, jobs))
    for fname, sel in (("sachs1992_predictions.csv", lambda d: d["sens"] == ""),
                       ("sachs1992_sensitivity.csv", lambda d: d["sens"] != "")):
        with open(OUT / fname, "w", newline="") as f:
            w = csv.writer(f)
            w.writerow(["candidate", "run", "variant", "wafer", "z_wafer_section_m", "growth_A_min"])
            for d in res:
                if not sel(d):
                    continue
                zs, gs = d["wafer_z_m"], d["growth_A_min"]
                for k, (z, g) in enumerate(zip(zs, gs)):
                    w.writerow([d["cand"], d["run"], d["sens"], k + 1, repr(z), repr(g)])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data", "tools"], cwd=ROOT,
                                capture_output=True, text=True).stdout.strip())
    meta = {
        "generated_from_commit": sha, "working_tree_dirty_src_data_tools": dirty, "grid": list(GRID),
        "model": "semifab.reactor_multi.simulate_multi (등온 898.15 K, 옆 주입 2곳, 웨이퍼 앞 가열 관 없음)",
        "runs": RUNS, "sensitivity_variants": {k: {kk: (list(vv) if isinstance(vv, tuple) else vv) for kk, vv in v.items()}
                                              for k, v in SENS.items()},
        "max_si_balance_rel_error": max(d["si_balance"] for d in res),
        "injector_positions_m": {d["run"]: [d["z_center_inj_m"], d["z_exh_inj_m"], d["q_exhaust"]]
                                 for d in res if d["cand"] == "base" and d["sens"] == ""},
        "numpy": np.__version__, "python": sys.version.split()[0],
    }
    (OUT / "sachs1992_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
