"""2단계 사전 등록 예측 (6): Holleman & Verweij 1993 의 수소 억제(그림 7)와 영역 1 비고갈 성장 속도(그림 5).
실측 값은 읽지 않는다(조건 열만 읽음). 실행: PYTHONPATH=src python3 tools/phase2_predict_holleman1993.py

계산: 비고갈 극한(기체 조성 = 공급 조성, 하류 소모 없음)의 표면 성장 속도 하나를 직접 부른다.
  r(T, p_SiH4, p_H2) = gas_kinetics.surface_rates(T, C, prm).growth_m_s(prm),  C = [SiH4, 0, 0, 0, 0, H2] = p/(R T)
기상 반응 생성물(SiH2, Si2H6 …)은 0 으로 둔다(영역 1 에서 논문이 무시할 수 있다고 쓴 가정, 사전 등록 문서 2절).
Δ(1/r) = 1/r(p_H2) − 1/r(0) [min/nm].
불확실성: gas_kinetics.sample_full(24, seed) 의 표본 24개(회귀된 다섯 값만 흔듦)로 95 % 띠(표본 2.5·97.5 분위). 온도 ±3 K 는 보고만(판정 안 씀).
출력: results/phase2/holleman1993_predictions.csv, holleman1993_predictions_meta.json
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import yaml

from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
SEED = 20261216
N_SAMPLES = 24
R = 8.314462618
NM_MIN = 1e9 * 60.0  # m/s → nm/min


def rate_nm_min(T_K: float, p_sih4: float, p_h2: float, prm) -> float:
    c = np.array([p_sih4 / (R * T_K), 0.0, 0.0, 0.0, 0.0, p_h2 / (R * T_K)])
    return float(gk.surface_rates(T_K, c, prm).growth_m_s(prm)) * NM_MIN


def delta_inv(T_K: float, p_sih4: float, p_h2: float, prm) -> float:
    return 1.0 / rate_nm_min(T_K, p_sih4, p_h2, prm) - 1.0 / rate_nm_min(T_K, p_sih4, 0.0, prm)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    d7 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig7.yaml"))["dataset"]
    d5 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig5_region1.yaml"))["dataset"]
    p_si7 = float(d7["fixed_conditions"]["sih4_partial_pressure_Pa"])
    t5 = float(d5["fixed_conditions"]["temperature_degC"]) + 273.15
    nom = gk.weerts_full()
    samples = gk.sample_full(N_SAMPLES, seed=SEED, base=nom)
    rows = []
    for tC, ph2, _ in d7["rows"]:  # 세 번째 열(실측)은 읽지 않는다
        T = float(tC) + 273.15
        v = delta_inv(T, p_si7, float(ph2), nom)
        s = np.array([delta_inv(T, p_si7, float(ph2), q) for q in samples])
        rows.append(["fig7", tC, p_si7, ph2, repr(v), repr(float(np.percentile(s, 2.5))), repr(float(np.percentile(s, 97.5))),
                     repr(delta_inv(T - 3.0, p_si7, float(ph2), nom)), repr(delta_inv(T + 3.0, p_si7, float(ph2), nom))])
    for psi, ph2, _ in d5["rows"]:
        v = rate_nm_min(t5, float(psi), float(ph2), nom)
        s = np.array([rate_nm_min(t5, float(psi), float(ph2), q) for q in samples])
        rows.append(["fig5", 625, psi, ph2, repr(v), repr(float(np.percentile(s, 2.5))), repr(float(np.percentile(s, 97.5))),
                     repr(rate_nm_min(t5 - 3.0, float(psi), float(ph2), nom)), repr(rate_nm_min(t5 + 3.0, float(psi), float(ph2), nom))])
    with open(OUT / "holleman1993_predictions.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["figure", "temperature_degC", "sih4_Pa", "h2_Pa", "nominal", "lo95", "hi95", "T_minus3K", "T_plus3K"])
        w.writerows(rows)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    meta = {"generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "n_samples": N_SAMPLES, "seed": SEED,
            "quantity_fig7": "delta_inverse_growth_rate [min/nm] = 1/r(pH2) - 1/r(0)", "quantity_fig5": "growth_rate [nm/min]",
            "model": "gas_kinetics.weerts_full() 의 surface_rates 를 비고갈 극한(기상 중간체 0)에서 직접 계산",
            "numpy": np.__version__, "python": sys.version.split()[0]}
    (OUT / "holleman1993_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
