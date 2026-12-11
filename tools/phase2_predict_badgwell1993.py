"""2단계 사전 등록 예측: Badgwell 1993 퍼니스의 웨이퍼별 성장 속도 공칭값과 95 % 띠 (150장).

입력과 가정은 docs/phase2_preregistration_badgwell1993.md. 성장 속도 실측은 읽지 않는다
(읽는 것은 표 III 웨이퍼 온도와 형상 매개변수뿐).
출력: results/phase2/badgwell1993_predictions.csv, ..._meta.json

실행: PYTHONPATH=src python3 tools/phase2_predict_badgwell1993.py  (2코어에서 약 30분)
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import badgwell as bw
from semifab import uq_badgwell

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
N_SAMPLES = 64
SEED = 20261212


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = uq_badgwell.propagate(n_samples=N_SAMPLES, seed=SEED)
    g = bw.geometry()
    t_nom = bw.z_profile(g)(r.wafer_z_m)
    with open(OUT / "badgwell1993_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wafer", "z_wafer_section_m", "temperature_nominal_K", "growth_nominal_nm_s", "growth_lo95_nm_s",
                    "growth_hi95_nm_s", "growth_nominal_A_min"])
        for k in range(150):
            w.writerow([k + 1, repr(float(r.wafer_z_m[k])), repr(float(t_nom[k])), repr(float(r.nominal[k] * 1e9)),
                        repr(float(r.lo95[k] * 1e9)), repr(float(r.hi95[k] * 1e9)), repr(float(r.nominal[k] * 1e10 * 60))])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    meta = {
        "generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": N_SAMPLES, "seed": SEED,
        "model": "semifab.reactor_multi.simulate_multi (축 방향 온도 + 옆 주입), gas_kinetics.weerts_full() (gas4 판독 0)",
        "grid_nominal": list(r.grid_nominal), "grid_samples": list(r.grid_samples),
        "grid_note": "표본 격자는 계산 시간 때문에 사전 등록 2.4 의 75×8 대신 30×8 로 낮췄다 (등록 문서 7절 참조)",
        "interior_grid_diff_max_wafers_6_145": r.interior_grid_diff_max,
        "edge_grid_diff_max_wafers_1_5_and_146_150": r.edge_grid_diff_max,
        "band": "2.5–97.5 백분위, 공칭값을 포함하도록 넓힘",
        "sensitivity_mean_growth_rel": {k: list(v) for k, v in r.sensitivity_rel.items()},
        "temperature_nominal_K_min_max": [float(t_nom.min()), float(t_nom.max())],
        "numpy": np.__version__, "python": sys.version.split()[0],
    }
    (OUT / "badgwell1993_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
