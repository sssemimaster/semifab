"""2단계 사전 등록 예측: TEMPRESS 4개 조건의 웨이퍼별 성장 속도 공칭값과 95 % 띠를 만든다.

실측(weerts1996_fig2)은 읽지 않는다. 조건은 Weerts CES 1996 표 1(850·900·950 K @ 50 Pa, 900 K @ 25 Pa, SiH4 90 Nml/min)이다.
출력: results/phase2/weerts_tempress_predictions.csv, results/phase2/weerts_tempress_predictions_meta.json

실행: PYTHONPATH=src python3 tools/phase2_predictions.py  (2코어에서 약 10분)
"""

from __future__ import annotations

import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import uq_reactor
from semifab.data import load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CONDITIONS = [(850.0, 50.0), (900.0, 50.0), (950.0, 50.0), (900.0, 25.0)]
N_SAMPLES = 64
SEED = 20261212


def main() -> int:
    prm = {p.id: p for p in load_parameters()}
    q = float(prm["weerts1996_tempress_sih4_flow"].value)
    z0 = float(prm["weerts1996_tempress_first_wafer"].value)
    OUT.mkdir(parents=True, exist_ok=True)
    rows, meta_cases = [], []
    for T, p in CONDITIONS:
        r = uq_reactor.propagate_tempress(temperature_K=T, pressure_Pa=p, sih4_sccm=q, n_samples=N_SAMPLES, seed=SEED)
        # 열전대 등급 2 (민감도만): 온도 반폭을 등급 2 로 바꿨을 때 웨이퍼 평균의 변화
        u2 = uq_reactor.tempress_input_uncertainty(T, q, thermocouple_class=2)
        g, W = TubeGeometry.weerts_tempress(), FlowReference.weerts_eq69()
        m0 = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": q}, geometry=g, flow_reference=W,
                            nz=r.grid_samples[0], nr=r.grid_samples[1]).wafer_growth_m_s.mean()
        cls2 = [float(simulate_multi(temperature_K=T + s * u2.temperature_halfwidth_K, pressure_Pa=p, feed_sccm={"SiH4": q},
                                     geometry=g, flow_reference=W, nz=r.grid_samples[0], nr=r.grid_samples[1])
                      .wafer_growth_m_s.mean() / m0 - 1) for s in (-1, 1)]
        for k in range(len(r.nominal_wafer_z_m)):
            rows.append([f"T{T:.0f}_P{p:.0f}", T, p, k + 1, z0 + r.nominal_wafer_z_m[k],
                         r.nominal_growth_m_s[k] * 1e9, r.lo95_m_s[k] * 1e9, r.hi95_m_s[k] * 1e9])
        meta_cases.append({
            "case": f"T{T:.0f}_P{p:.0f}", "temperature_K": T, "pressure_Pa": p, "sih4_sccm": q,
            "inputs": {"temperature_uniformity_K": r.inputs.temperature_uniformity_K,
                       "thermocouple_class1_K": r.inputs.thermocouple_K, "pressure_rel": r.inputs.pressure_rel,
                       "flow_rel": r.inputs.flow_rel, "tube_radius_range_m": list(r.inputs.tube_radius_range_m)},
            "sensitivity_mean_growth_rel": {k: list(v) for k, v in r.sensitivity_rel.items()},
            "thermocouple_class2": {"temperature_halfwidth_K": u2.temperature_halfwidth_K, "mean_growth_rel": cls2},
            "grid_rel_diff_max": r.grid_rel_diff_max,
        })
        print(f"T={T} p={p} 완료", flush=True)
    with open(OUT / "weerts_tempress_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["case", "temperature_K", "pressure_Pa", "wafer", "z_reactor_m", "growth_nominal_nm_s",
                    "growth_lo95_nm_s", "growth_hi95_nm_s"])
        for row in rows:
            w.writerow([row[0], row[1], row[2], row[3]] + [repr(float(x)) for x in row[4:]])
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True,
                                text=True).stdout.strip())
    meta = {"generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": N_SAMPLES, "seed": SEED,
            "model": "semifab.reactor_multi.simulate_multi, gas_kinetics.weerts_full() (gas4 판독 0)",
            "grid_nominal": [60, 20], "grid_samples": [30, 12], "band": "2.5–97.5 백분위, 공칭값을 포함하도록 넓힘",
            "numpy": np.__version__, "python": sys.version.split()[0], "cases": meta_cases}
    (OUT / "weerts_tempress_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
