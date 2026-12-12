"""2단계 사전 등록 예측 (4): U.T. 반응기 성장 속도 공칭값과 95 % 띠 (16개 위치). 성장 속도 실측은 읽지 않는다.
출력: results/phase2/ut1992_predictions.csv, ..._meta.json   실행: PYTHONPATH=src python3 tools/phase2_predict_ut1992.py
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import uq_ut1992 as uq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
N_SAMPLES = 64
SEED = 20261214


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = uq.propagate(n_samples=N_SAMPLES, seed=SEED)
    with open(OUT / "ut1992_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["boat_position", "growth_nominal_A_min", "growth_lo95_A_min", "growth_hi95_A_min", "growth_grid100x16_A_min",
                    "growth_grid25x8_A_min", "growth_gas_phase_off_A_min"])
        for k, p in enumerate(r.pos):
            w.writerow([repr(float(p)), repr(float(r.nominal[k])), repr(float(r.lo95[k])), repr(float(r.hi95[k])),
                        repr(float(r.nominal_fine_grid[k])), repr(float(r.coarse[k])), repr(float(r.gas_off[k]))])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    mid = slice(len(r.nonuniformity_nominal) // 5, -(len(r.nonuniformity_nominal) // 5))
    meta = {
        "generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": N_SAMPLES, "seed": SEED,
        "model": "semifab.reactor_multi.simulate_multi, gas_kinetics.weerts_full(), U.T. 형상(표 4), 온도: 표 III 프로파일 가정",
        "grid_nominal": [50, 16], "grid_samples": [25, 8], "grid_fine": [100, 16],
        "grid_fine_vs_nominal_max_rel": float(np.max(np.abs(r.nominal_fine_grid / r.nominal - 1.0))),
        "sensitivity_rel_to_coarse_nominal": r.sensitivity,
        "model_nonuniformity_median_interior_(max-min)/(max+min)": float(np.median(r.nonuniformity_nominal[mid])),
        "model_nonuniformity_gas_off_median_interior": float(np.median(r.nonuniformity_gas_off[mid])),
        "gas_off_mean_growth_ratio_over_nominal": float(r.gas_off.mean() / r.nominal.mean()),
        "numpy": np.__version__, "python": sys.version.split()[0],
    }
    (OUT / "ut1992_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
