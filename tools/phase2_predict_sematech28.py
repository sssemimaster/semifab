"""2단계 사전 등록 예측 (5): SEMATECH 28런(독립 조건 26개)의 모니터 웨이퍼 9장 성장 속도. 성장 속도 실측은 읽지 않는다.
출력: results/phase2/sematech28_predictions.csv, ..._meta.json   실행: PYTHONPATH=src python3 tools/phase2_predict_sematech28.py
중간 결과는 /tmp/sematech28_cache 에 저장해 중단 뒤 이어 돌릴 수 있다(결과는 같다).
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import sematech28 as sm
from semifab import uq_sematech28 as uq

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
SEED = 20261215
CACHE = Path("/tmp/sematech28_cache")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    r = uq.predict_all(seed=SEED, cache=CACHE)
    wafers = sm.MONITOR_WAFERS
    head = ["runs", "temperature_set_degC", "sih4_mole_fraction", "total_flow_sccm", "pressure_mTorr", "has_uq"]
    for tag in ("nominal", "gas_off", "lo95", "hi95"):
        head += [f"{tag}_w{n}_A_min" for n in wafers]
    with open(OUT / "sematech28_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for i, c in enumerate(r["conditions"]):
            has = i in r["uq_index"]
            row = ["+".join(map(str, c.runs)), c.temperature_set_degC, c.sih4_mole_fraction, c.total_flow_sccm, c.pressure_mTorr, has]
            row += [repr(float(v)) for v in r["nominal"][i]] + [repr(float(v)) for v in r["gas_off"][i]]
            if has:
                k = r["uq_index"].index(i)
                row += [repr(float(v)) for v in r["lo95"][k]] + [repr(float(v)) for v in r["hi95"][k]]
            else:
                row += [""] * (2 * len(wafers))
            w.writerow(row)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    meta = {
        "generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": uq.N_SAMPLES, "seed": SEED,
        "uq_runs": list(uq.UQ_RUNS), "grid_nominal": list(uq.GRID_NOMINAL), "grid_samples": list(uq.GRID_SAMPLES),
        "monitor_wafers": list(wafers), "n_conditions": len(r["conditions"]),
        "model": "semifab.reactor_multi.simulate_multi, gas_kinetics.weerts_full(), 라이너 없는 SEMATECH 형상, 온도: 표 III 프로파일 + (설정−615) K",
        "numpy": np.__version__, "python": sys.version.split()[0],
    }
    (OUT / "sematech28_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
