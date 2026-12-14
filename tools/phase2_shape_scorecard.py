"""웨이퍼 위치 경향 지표 (docs/phase2_consensus_reference.md 6절): 프로파일 배율(기하 평균)을 뺀 모양 오차. 설명용(자료는 spent).
입력은 results/phase2 의 기존 판정 CSV 이며 모델은 다시 돌리지 않는다."""
import csv
import json
from collections import defaultdict
from pathlib import Path

import numpy as np

R = Path(__file__).resolve().parents[1] / "results" / "phase2"
TOL = 0.15


def score(q, edge):
    q = np.asarray(q, float)
    g = float(np.exp(np.mean(np.log(q))))
    e = q / g - 1
    edge = np.asarray(edge, bool)
    inner = ~edge
    out = {"n": len(q), "g": g, "max_all": float(np.max(np.abs(e))),
           "max_inner": float(np.max(np.abs(e[inner]))) if inner.any() else None,
           "rms_inner": float(np.sqrt(np.mean(e[inner] ** 2))) if inner.any() else None}
    out["pass_inner"] = bool(out["max_inner"] is not None and out["max_inner"] <= TOL)
    out["pass_all"] = bool(out["max_all"] <= TOL)
    return out


def main():
    res = {}
    rows = list(csv.DictReader(open(R / "badgwell1993_verdict.csv")))
    res["badgwell1993_fig12"] = score([float(r["model_A_min"]) / float(r["measured_A_min"]) for r in rows], [r["edge_wafer"] == "True" for r in rows])
    rows = list(csv.DictReader(open(R / "ut1992_verdict.csv")))
    res["ut1992_fig9"] = score([float(r["model_nominal"]) / float(r["measured_mean"]) for r in rows], [r["interior"] != "True" for r in rows])
    rows = list(csv.DictReader(open(R / "weerts1996_verdict.csv")))
    by = defaultdict(list)
    for r in rows:
        by[r["case"]].append(float(r["model_nm_s"]) / float(r["measured_nm_s"]))
    for c, q in by.items():
        res[f"weerts_tempress_{c}"] = score(q, [False] * len(q))
    rows = list(csv.DictReader(open(R / "sematech28_verdict.csv")))
    keys = [k for k in rows[0] if k.startswith("rel_error_w")]
    for r in rows:
        ks = [k for k in keys if r[k] != ""]
        q = [1 + float(r[k]) for k in ks]
        edge = [k in ("rel_error_w1", "rel_error_w150") for k in ks]
        res[f"sematech28_runs_{r['runs']}"] = score(q, edge)
    summ = {}
    for fam in ("badgwell1993_fig12", "ut1992_fig9", "weerts_tempress", "sematech28"):
        items = [v for k, v in res.items() if k.startswith(fam)]
        summ[fam] = {"profiles": len(items), "pass_inner": sum(v["pass_inner"] for v in items), "pass_all": sum(v["pass_all"] for v in items),
                     "g_range": [round(min(v["g"] for v in items), 3), round(max(v["g"] for v in items), 3)],
                     "median_max_inner": round(float(np.median([v["max_inner"] for v in items if v["max_inner"] is not None])), 3)}
    out = {"tolerance": TOL, "note": "설명용(자료 spent). g = 프로파일 배율(모델/실측 기하 평균)", "summary": summ, "profiles": res}
    (R / "shape_scorecard.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(summ, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
