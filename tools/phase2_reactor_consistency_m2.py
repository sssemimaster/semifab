"""동결 후보 M2 와 기본 M0 의 전체 반응기 소진 자료 일관성 (사전 등록: docs/phase2_preregistration_reactor_consistency_m2.md).

독립 검증이 아니다. 실행(2코어, 십수 분): PYTHONPATH=src nohup python3 tools/phase2_reactor_consistency_m2.py &
"""
from __future__ import annotations

import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import phase2_predict_sachs1992 as sp  # noqa: E402
from semifab import gas_kinetics as gk  # noqa: E402
from semifab import sematech28 as sm  # noqa: E402
from semifab import uq_sematech28 as uq  # noqa: E402

OUT = ROOT / "results/phase2"
CACHE = Path("/tmp/m2_reactor_cache")
CAND = {"M0": gk.weerts_full, "M2": gk.weerts_full_m2_refit}
SEM_GRID = (24, 8)
SACHS_GRID = (75, 8)
WAFERS = (1, 13, 26, 51, 76, 101, 126, 138, 150)
INTERIOR = (13, 26, 51, 76, 101, 126, 138)
JUDGED = [26, 35, 45, 55, 65, 75, 85, 95, 105, 115, 124]
TOL = 0.15
sp.GRID = SACHS_GRID
sp.CANDIDATES = {k: v for k, v in CAND.items()}


def job(a):
    kind, cand, key = a
    f = CACHE / f"{kind}_{cand}_{key}.json"
    if f.exists():
        return a, json.loads(f.read_text())
    if kind == "sem":
        r = uq.run_case(sm.conditions()[key], params=CAND[cand](), grid=SEM_GRID)
        out = [float(v) for v in uq.growth_at_monitors(r)]
    else:
        d = sp.run_case((cand, key, None))
        out = d["growth_A_min"]
    f.write_text(json.dumps(out))
    return a, out


def metrics():
    CACHE.mkdir(exist_ok=True)
    conds = sm.conditions()
    jobs = [("sem", c, i) for c in CAND for i in range(len(conds))] + [("sac", c, r) for c in CAND for r in sp.RUNS]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = dict(ex.map(job, jobs))
    ds = yaml.safe_load(open(ROOT / "data/datasets/badgwell1992_jes_table4.yaml"))["dataset"]
    meas_run = {int(r[0]): np.array(r[5:], dtype=float) for r in ds["rows"]}
    levels = {"T": {600.0: -1, 615.0: 0, 630.0: 1}, "x": {0.2: -1, 0.6: 0, 1.0: 1}, "F": {130.0: -1, 230.0: 0, 330.0: 1}, "P": {150.0: -1, 325.0: 0, 500.0: 1}}
    out = {"note": "소진 자료 반응기 일관성. 독립 검증 아님. 판정·채택 아님.", "sem_grid": SEM_GRID, "sachs_grid": SACHS_GRID}
    idx = [WAFERS.index(n) for n in INTERIOR]
    mid = [WAFERS.index(51), WAFERS.index(76)]
    for cand in CAND:
        rel, ln_mid, codes, xs, cond_rows = [], [], [], [], []
        for i, c in enumerate(conds):
            meas = np.mean([meas_run[r] for r in c.runs], axis=0)
            mod = np.array(res[("sem", cand, i)])
            e = (mod - meas) / meas
            rel.append(e[idx])
            ln_mid.append(float(np.log(mod[mid].mean() / meas[mid].mean())))
            codes.append([levels["T"][c.temperature_set_degC], levels["x"][c.sih4_mole_fraction], levels["F"][c.total_flow_sccm], levels["P"][c.pressure_mTorr]])
            xs.append(c.sih4_mole_fraction)
            cond_rows.append({"runs": list(c.runs), "x": c.sih4_mole_fraction, "mean_rel_error": float(np.mean(e[idx]))})
        rel = np.array(rel)
        beta = np.linalg.lstsq(np.column_stack([np.ones(len(codes)), np.array(codes, float)]), np.array(ln_mid), rcond=None)[0]
        xs = np.array(xs)
        out.setdefault("sematech", {})[cand] = {
            "n_points": int(rel.size), "within_15pct": int((np.abs(rel) <= TOL).sum()), "frac_within_15pct": float((np.abs(rel) <= TOL).mean()),
            "median_signed": float(np.median(rel)),
            "mean_signed_by_x": {str(x): float(rel[xs == x].mean()) for x in (0.2, 0.6, 1.0)},
            "beta_T_x_F_P": [float(b) for b in beta[1:]], "conditions": cond_rows}
        sd = yaml.safe_load(open(ROOT / "data/datasets/sachs1992_figs4_7.yaml"))["dataset"]
        names = {4: "fig4_optimum", 5: "fig5_exp1", 6: "fig6_exp2", 7: "fig7_exp6"}
        sm_ = {(names[int(f)], int(w)): float(v) for f, w, v in sd["rows"]}
        errs, per = [], {}
        for run in sp.RUNS:
            g = res[("sac", cand, run)]
            e = [(g[w - 1] - sm_[(run, w)]) / sm_[(run, w)] for w in JUDGED]
            errs += e
            per[run] = float(np.mean([g[w - 1] for w in JUDGED]) / np.mean([sm_[(run, w)] for w in JUDGED]))
        out.setdefault("sachs", {})[cand] = {"n_points": len(errs), "within_15pct": int(sum(abs(x) <= TOL for x in errs)),
                                            "frac_within_15pct": float(np.mean([abs(x) <= TOL for x in errs])),
                                            "median_signed": float(np.median(errs)), "mean_ratio_by_run": per}
    d_sem = out["sematech"]["M2"]["frac_within_15pct"] - out["sematech"]["M0"]["frac_within_15pct"]
    d_sac = out["sachs"]["M2"]["frac_within_15pct"] - out["sachs"]["M0"]["frac_within_15pct"]
    out["name"] = "반응기 일관성 지지" if (d_sem >= 0.10 and d_sac >= 0) else ("지지 못함" if (d_sem <= 0 and d_sac <= 0) else "엇갈림")
    out["delta_frac_sematech"], out["delta_frac_sachs"] = d_sem, d_sac
    return out


if __name__ == "__main__":
    o = metrics()
    (OUT / "reactor_consistency_m2.json").write_text(json.dumps(o, indent=1, ensure_ascii=False))
    print(o["name"], o["delta_frac_sematech"], o["delta_frac_sachs"])
