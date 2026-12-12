"""2단계 판정: 고정 예측(results/phase2/weerts_tempress_predictions.csv)과 Weerts 1996 실측(weerts1996_fig2) 비교.

기준은 docs/phase2_preregistration.md 1.3 절 그대로. 모델은 다시 계산하지 않고 고정 예측 파일만 읽는다.
출력: results/phase2/weerts1996_verdict.json, results/phase2/weerts1996_verdict.csv
"""
import csv, json
from pathlib import Path
import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
TOL = 0.15


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/weerts1996_fig2.yaml"))["dataset"]
    pred = list(csv.DictReader(open(OUT / "weerts_tempress_predictions.csv")))
    rows, excluded = [], []
    for T, p, z, g in ds["rows"]:
        case = f"T{T:.0f}_P{p:.0f}"
        r = [x for x in pred if x["case"] == case]
        zz = np.array([float(x["z_reactor_m"]) for x in r])
        nom, lo, hi = (np.array([float(x[k]) for x in r]) for k in ("growth_nominal_nm_s", "growth_lo95_nm_s", "growth_hi95_nm_s"))
        if not (zz.min() - 1e-12 <= z <= zz.max() + 1e-12):
            excluded.append([case, z, g]); continue
        m, l, h = (float(np.interp(z, zz, a)) for a in (nom, lo, hi))
        rows.append(dict(case=case, z=z, meas=g, model=m, lo95=l, hi95=h, rel=(m - g) / g,
                         overlap=bool(g * 0.95 <= h and g * 1.05 >= l)))
    ok = all(abs(r["rel"]) <= TOL for r in rows)
    cases = {}
    for c in sorted({r["case"] for r in rows}):
        rr = [r for r in rows if r["case"] == c]
        a = np.array([r["rel"] for r in rr]); zs = np.array([r["z"] for r in rr])
        ms = np.array([r["meas"] for r in rr]); md = np.array([r["model"] for r in rr])
        o = np.argsort(zs)
        cases[c] = dict(n=len(rr), mean_rel=float(a.mean()), max_abs_rel=float(np.abs(a).max()),
                        slope_sign_same=bool(np.sign(ms[o][-1] - ms[o][0]) == np.sign(md[o][-1] - md[o][0])),
                        overlap_fraction=float(np.mean([r["overlap"] for r in rr])))
    nz = np.array([float(x["growth_nominal_nm_s"]) for x in pred])
    res = dict(criterion="all points |model-meas|/meas <= 0.15", n_points=len(rows), n_excluded_outside=len(excluded),
               excluded=excluded, passed=bool(ok), max_abs_rel=float(max(abs(r["rel"]) for r in rows)),
               n_fail=int(sum(abs(r["rel"]) > TOL for r in rows)), per_case=cases,
               overlap_fraction_all=float(np.mean([r["overlap"] for r in rows])))
    (OUT / "weerts1996_verdict.json").write_text(json.dumps(res, ensure_ascii=False, indent=1) + "\n")
    with open(OUT / "weerts1996_verdict.csv", "w", newline="") as f:
        w = csv.writer(f); w.writerow(["case", "z_m", "measured_nm_s", "model_nm_s", "lo95", "hi95", "rel_dev", "within_15pct", "band_overlaps_meas5pct"])
        for r in rows:
            w.writerow([r["case"], r["z"], r["meas"], repr(r["model"]), repr(r["lo95"]), repr(r["hi95"]), repr(r["rel"]), abs(r["rel"]) <= TOL, r["overlap"]])
    print(json.dumps(res, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
