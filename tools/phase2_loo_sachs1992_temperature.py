"""Sachs 1992 실험 하나 빼기(웨이퍼 온도 차이 1개 보정). 규칙: docs/phase2_preregistration_sachs1992_loo_temperature.md (계산 전 고정).
실행: PYTHONPATH=src:tools python3 tools/phase2_loo_sachs1992_temperature.py   출력: results/phase2/sachs1992_loo_temperature.json
"""
from __future__ import annotations

import json
import math
import subprocess
from concurrent.futures import ProcessPoolExecutor
from functools import lru_cache
from pathlib import Path

import numpy as np

import phase2_loo_sachs1992 as L
import phase2_temperature_offset_equivalent as T

ROOT = Path(__file__).resolve().parents[1]
TOL = 0.15
LO, HI, N_BISECT = -80.0, 10.0, 12


@lru_cache(maxsize=None)
def growth(run, dT):
    return tuple(float(v) for v in T.sachs_growth(run, dT))


def fit_dT(train, meas):
    target = float(np.mean([meas[(r, w)] for r in train for w in L.JUDGED]))
    lo, hi = LO, HI
    for _ in range(N_BISECT):
        mid = round(0.5 * (lo + hi), 6)
        if float(np.mean([np.mean(growth(r, mid)) for r in train])) > target:
            hi = mid
        else:
            lo = mid
    return round(0.5 * (lo + hi), 6)


def fold(held):
    meas = L.load_meas()
    train = [r for r in L.RUNS if r != held]
    dT = fit_dT(train, meas)
    m = np.array([meas[(held, w)] for w in L.JUDGED])
    e = (np.array(growth(held, dT)) - m) / m
    tr = {}
    for r in train:
        mr = np.array([meas[(r, w)] for w in L.JUDGED])
        tr[r] = float(np.mean((np.array(growth(r, dT)) - mr) / mr))
    return dict(held_out=held, dT_K=dT, rel_errors=[float(x) for x in e], training_mean_signed_error=tr)


def main():
    with ProcessPoolExecutor(max_workers=2) as ex:
        folds = list(ex.map(fold, L.RUNS))
    errs = np.array([x for f in folds for x in f["rel_errors"]])
    n = len(errs)
    need = math.ceil(2 * n / 3)
    npass = int(np.sum(np.abs(errs) <= TOL))
    med = float(np.median(errs))
    out = dict(n=n, passed=npass, need=need, median_signed=med, min=float(errs.min()), max=float(errs.max()),
               verdict_pass=bool(npass >= need and abs(med) <= TOL), folds=folds,
               generated_from_commit=subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    (ROOT / "results/phase2/sachs1992_loo_temperature.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(f"{npass}/{n} (need {need}) median {med:+.3f} range {errs.min():+.3f}..{errs.max():+.3f}", "PASS" if out["verdict_pass"] else "FAIL",
          {f["held_out"]: (f["dT_K"], round(float(np.mean(f["rel_errors"])), 3)) for f in folds})


if __name__ == "__main__":
    main()
