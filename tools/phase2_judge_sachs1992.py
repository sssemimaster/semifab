"""Sachs 1992 사전 등록 판정 (docs/phase2_preregistration_sachs1992.md 4절). 규칙은 값을 보기 전에 고정했다."""
from __future__ import annotations

import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
JUDGED = [26, 35, 45, 55, 65, 75, 85, 95, 105, 115, 124]
DECISION_CANDS = ["base", "claassen", "center", "c1"]
REF_CANDS = ["v1", "v2"]
TOL = 0.15


def load_meas():
    d = yaml.safe_load((ROOT / "data" / "datasets" / "sachs1992_figs4_7.yaml").read_text(encoding="utf-8"))["dataset"]
    m = {}
    names = {4: "fig4_optimum", 5: "fig5_exp1", 6: "fig6_exp2", 7: "fig7_exp6"}
    for fig, w, v in d["rows"]:
        m[(names[int(fig)], int(w))] = float(v)
    return m


def load_pred(fname):
    p = defaultdict(dict)
    for r in csv.DictReader(open(OUT / fname)):
        p[(r["candidate"], r["run"], r["variant"])][int(r["wafer"])] = float(r["growth_A_min"])
    return p


def judge(pred, meas, cand, variant=""):
    runs = sorted({k[0] for k in meas})
    per_run, errs = {}, []
    for run in runs:
        e = [(pred[(cand, run, variant)][w] - meas[(run, w)]) / meas[(run, w)] for w in JUDGED]
        per_run[run] = dict(passed=int(sum(abs(x) <= TOL for x in e)), n=len(e), mean_signed=float(np.mean(e)))
        errs += e
    n = len(errs)
    need = math.ceil(2 * n / 3)
    npass = int(sum(abs(x) <= TOL for x in errs))
    med = float(np.median(errs))
    return dict(n=n, passed=npass, need=need, median_signed=med, min=float(min(errs)), max=float(max(errs)),
                verdict_pass=bool(npass >= need and abs(med) <= TOL), per_run=per_run)


def main():
    meas, pred, sens = load_meas(), load_pred("sachs1992_predictions.csv"), load_pred("sachs1992_sensitivity.csv")
    res = {"main": {c: judge(pred, meas, c) for c in DECISION_CANDS + REF_CANDS}, "sensitivity_base": {}}
    for (c, run, var) in sens:
        if c == "base" and var not in res["sensitivity_base"]:
            res["sensitivity_base"][var] = judge(sens, meas, "base", var)
    # 보고용: 더미 구간 20, 130 번
    dummy = {}
    for c in DECISION_CANDS:
        dummy[c] = {run: {w: round((pred[(c, run, "")][w] - meas[(run, w)]) / meas[(run, w)], 3) for w in (20, 130)}
                    for run in sorted({k[0] for k in meas})}
    res["dummy_wafers_rel_error"] = dummy
    # 측정 평균 대비 예측 평균(웨이퍼 26–124)
    res["mean_ratio_pred_over_meas"] = {c: {run: round(float(np.mean([pred[(c, run, "")][w] for w in JUDGED]) /
                                                              np.mean([meas[(run, w)] for w in JUDGED])), 3)
                                            for run in sorted({k[0] for k in meas})} for c in DECISION_CANDS + REF_CANDS}
    # 모양만(각 실험에서 예측/측정 평균으로 나눈 뒤 ±15 %): 보고용, 판정 아님
    shape = {}
    for c in DECISION_CANDS:
        e = []
        for run in sorted({k[0] for k in meas}):
            r = np.mean([pred[(c, run, "")][w] for w in JUDGED]) / np.mean([meas[(run, w)] for w in JUDGED])
            e += [(pred[(c, run, "")][w] / r - meas[(run, w)]) / meas[(run, w)] for w in JUDGED]
        shape[c] = dict(passed=int(sum(abs(x) <= TOL for x in e)), n=len(e), max_abs=float(max(abs(x) for x in e)))
    res["shape_only_report_not_verdict"] = shape
    (OUT / "sachs1992_verdict.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    for c, v in res["main"].items():
        print(c, f"{v['passed']}/{v['n']} (need {v['need']}) median {v['median_signed']:+.3f} range {v['min']:+.2f}..{v['max']:+.2f}",
              "PASS" if v["verdict_pass"] else "FAIL", {r: f"{x['passed']}/{x['n']}" for r, x in v["per_run"].items()})
    print("mean ratio", res["mean_ratio_pred_over_meas"])
    print("shape-only", shape)
    for k, v in res["sensitivity_base"].items():
        print("sens", k, f"{v['passed']}/{v['n']} median {v['median_signed']:+.3f}", "PASS" if v["verdict_pass"] else "FAIL")
    print("dummy", dummy["base"])


if __name__ == "__main__":
    main()
