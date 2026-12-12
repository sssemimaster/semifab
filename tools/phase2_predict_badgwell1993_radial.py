"""2단계 사전 등록 예측 (3): Badgwell 1993 웨이퍼 안 두께 불균일 공칭값과 95 % 띠 (모니터 웨이퍼 30장).

입력과 가정은 docs/phase2_preregistration_badgwell1993_fig13.md. 두께 불균일 실측은 읽지 않는다
(읽는 것은 표 III 웨이퍼 온도, 형상 매개변수, 모니터 웨이퍼 위치뿐).
출력: results/phase2/badgwell1993_radial_predictions.csv, ..._meta.json

실행: PYTHONPATH=src python3 tools/phase2_predict_badgwell1993_radial.py
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import uq_badgwell_radial as uq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
N_SAMPLES = 64
SEED = 20261213


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    r = uq.propagate(n_samples=N_SAMPLES, seed=SEED)
    with open(OUT / "badgwell1993_radial_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["wafer_number", "sigma_T_model_K", "N_model_pct", "N_lo95_pct", "N_hi95_pct", "N_model_ddof0_pct",
                    "N_coarse_grid_pct", "N_without_radial_T_pct"])
        for k, wn in enumerate(r.wafer_number):
            w.writerow([repr(float(wn)), repr(float(r.sigma_T_nominal_K[k])), repr(float(r.n_nominal[k])),
                        repr(float(r.lo95[k])), repr(float(r.hi95[k])), repr(float(r.n_nominal_ddof0[k])),
                        repr(float(r.n_coarse[k])), repr(float(r.n_nominal_no_radial_T[k]))])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    grid_diff = np.abs(r.n_coarse / r.n_nominal - 1.0)
    meta = {
        "generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": N_SAMPLES, "seed": SEED,
        "model": "semifab.reactor_multi.simulate_multi (축 방향 + 반경 방향 온도장 + 옆 주입), gas_kinetics.weerts_full()",
        "grid_nominal": list(r.grid_nominal), "grid_samples": list(r.grid_samples),
        "grid_diff_nominal_vs_samples_max_rel": float(grid_diff.max()),
        "grid_diff_by_wafer_rel": [float(x) for x in grid_diff],
        "band": "2.5–97.5 백분위, 공칭값을 포함하도록 넓힘",
        "sensitivity_rel_to_coarse_nominal_by_wafer": r.sensitivity,
        "wafers_with_sigma_T_ge_0p6K": [float(x) for x in r.wafer_number[r.sigma_T_nominal_K >= 0.6]],
        "numpy": np.__version__, "python": sys.version.split()[0],
    }
    (OUT / "badgwell1993_radial_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
