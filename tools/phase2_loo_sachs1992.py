"""Sachs 1992 의 장비 1개 계수 전이 시험(실험 하나 빼기 4회). 규칙: docs/phase2_preregistration_sachs1992_loo.md (값을 계산하기 전에 고정).

각 fold: 3개 실험(훈련)의 판정 구간(웨이퍼 26–124번 11장) 실측 평균이 엔진 평균과 같아지도록 표면 속도 상수 전부(A13, k5–k9)에 곱하는
배율 s 하나를 정하고, 그 s 로 남긴 실험 1개를 예측한다. 점 판정은 ±15 %.
실행: PYTHONPATH=src:tools python3 tools/phase2_loo_sachs1992.py   출력: results/phase2/sachs1992_loo.json
"""
from __future__ import annotations

import json
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml

import phase2_predict_sachs1992 as P
import phase2_sachs_rate_decomposition as D
from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
RUNS = ["fig4_optimum", "fig5_exp1", "fig6_exp2", "fig7_exp6"]
JUDGED = D.JUDGED
TOL = 0.15
WHICH = {"primary": "surface_all", "report_only": "A13"}  # 판정은 primary 로만 한다
NAMES = {4: "fig4_optimum", 5: "fig5_exp1", 6: "fig6_exp2", 7: "fig7_exp6"}


def load_meas():
    d = yaml.safe_load((ROOT / "data/datasets/sachs1992_figs4_7.yaml").read_text(encoding="utf-8"))["dataset"]
    m = {}
    for fig, w, v in d["rows"]:
        m[(NAMES[int(fig)], int(w))] = float(v)
    return m


@lru_cache(maxsize=None)
def growth(run, which, s):
    r, _ = D.run(run, params=D.scaled(gk.weerts_full(), which, s))
    zw = [(w - 1) * P.PITCH_NOMINAL_M for w in JUDGED]
    return tuple(float(v) for v in np.interp(zw, r.z_cells_m, r.growth_cells_m_s) * 1e10 * 60.0)


def fit_scale(train, which, meas):
    target = float(np.mean([meas[(r, w)] for r in train for w in JUDGED]))
    lo, hi = 0.05, 1.5
    for _ in range(14):
        mid = 0.5 * (lo + hi)
        pooled = float(np.mean([np.mean(growth(r, which, round(mid, 6))) for r in train]))
        if pooled > target:
            hi = mid
        else:
            lo = mid
    return round(0.5 * (lo + hi), 6)


def fold(args):
    held, which = args
    meas = load_meas()
    train = [r for r in RUNS if r != held]
    s = fit_scale(train, which, meas)
    g = np.array(growth(held, which, s))
    m = np.array([meas[(held, w)] for w in JUDGED])
    e = (g - m) / m
    tr = {r: float(np.mean((np.array(growth(r, which, s)) - np.array([meas[(r, w)] for w in JUDGED])) / np.array([meas[(r, w)] for w in JUDGED]))) for r in train}
    return dict(held_out=held, which=which, scale=s, rel_errors=[float(x) for x in e], training_mean_signed_error=tr)


def main():
    jobs = [(h, w) for w in WHICH.values() for h in RUNS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = list(ex.map(fold, jobs))
    out = {}
    for tag, which in WHICH.items():
        fr = [r for r in res if r["which"] == which]
        errs = np.array([x for r in fr for x in r["rel_errors"]])
        n = len(errs)
        need = math.ceil(2 * n / 3)
        npass = int(np.sum(np.abs(errs) <= TOL))
        med = float(np.median(errs))
        out[tag] = dict(which=which, n=n, passed=npass, need=need, median_signed=med, min=float(errs.min()), max=float(errs.max()),
                        verdict_pass=bool(npass >= need and abs(med) <= TOL), folds=fr)
        print(tag, which, f"{npass}/{n} (need {need}) median {med:+.3f} range {errs.min():+.3f}..{errs.max():+.3f}",
              "PASS" if out[tag]["verdict_pass"] else "FAIL", {r["held_out"]: (r["scale"], round(float(np.mean(np.abs(r["rel_errors"]))), 3)) for r in fr})
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    out["generated_from_commit"] = sha
    (ROOT / "results/phase2/sachs1992_loo.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
