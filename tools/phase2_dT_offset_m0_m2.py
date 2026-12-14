"""웨이퍼 온도 오프셋 ΔT 로 평균 수준을 맞출 때 M0 대 M2 (사전 등록: docs/phase2_preregistration_dT_offset_m0_m2.md). 독립 검증 아님."""
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase2_reactor_consistency_m2 as rc  # noqa: E402
from semifab import sematech28 as sm  # noqa: E402
from semifab import uq_sematech28 as uq  # noqa: E402

SEM_DT = (-15.0, 0.0, 15.0)
SAC_DT = (-30.0, -15.0, 0.0)
CAND = ("M0", "M2")


def job(a):
    kind, cand, key, dT = a
    f = rc.CACHE / f"dT_{kind}_{cand}_{key}_{dT:+.0f}.json"
    if dT == 0.0 and (rc.CACHE / f"{kind}_{cand}_{key}.json").exists():
        return a, json.loads((rc.CACHE / f"{kind}_{cand}_{key}.json").read_text())
    if f.exists():
        return a, json.loads(f.read_text())
    if kind == "sem":
        out = [float(v) for v in uq.growth_at_monitors(uq.run_case(sm.conditions()[key], params=rc.CAND[cand](), grid=rc.SEM_GRID, extra_K=dT))]
    else:
        rc.sp.T_K = 898.15 + dT
        out = rc.sp.run_case((cand, key, None))["growth_A_min"]
    f.write_text(json.dumps(out))
    return a, out


def zero(dTs, gs):
    c = np.polyfit(dTs, gs, 2)
    roots = [r.real for r in np.roots(c) if abs(r.imag) < 1e-9]
    lo, hi = min(dTs), max(dTs)
    inside = [r for r in roots if lo - 1e-9 <= r <= hi + 1e-9]
    if inside:
        return float(min(inside, key=abs)), False
    r = min(roots, key=lambda x: min(abs(x - lo), abs(x - hi))) if roots else float("nan")
    return float(r), True


def main():
    rc.CACHE.mkdir(exist_ok=True)
    conds = sm.conditions()
    jobs = [("sem", c, i, d) for c in CAND for i in range(len(conds)) for d in SEM_DT]
    jobs += [("sac", c, r, d) for c in CAND for r in rc.sp.RUNS for d in SAC_DT]
    with ProcessPoolExecutor(max_workers=2) as ex:
        res = dict(ex.map(job, jobs))
    ds = yaml.safe_load(open(rc.ROOT / "data/datasets/badgwell1992_jes_table4.yaml"))["dataset"]
    meas_run = {int(r[0]): np.array(r[5:], dtype=float) for r in ds["rows"]}
    idx = [rc.WAFERS.index(n) for n in rc.INTERIOR]
    sd = yaml.safe_load(open(rc.ROOT / "data/datasets/sachs1992_figs4_7.yaml"))["dataset"]
    names = {4: "fig4_optimum", 5: "fig5_exp1", 6: "fig6_exp2", 7: "fig7_exp6"}
    sm_ = {(names[int(f)], int(w)): float(v) for f, w, v in sd["rows"]}
    out = {"note": "ΔT 오프셋 평균 맞춤. 소진 자료, 독립 검증 아님."}
    for cand in CAND:
        gsem = []
        for d in SEM_DT:
            ls = []
            for i, c in enumerate(conds):
                meas = np.mean([meas_run[r] for r in c.runs], axis=0)
                mod = np.array(res[("sem", cand, i, d)])
                ls += list(np.log(mod[idx] / meas[idx]))
            gsem.append(float(np.mean(ls)))
        gsac = []
        for d in SAC_DT:
            ls = [np.log(res[("sac", cand, run, d)][w - 1] / sm_[(run, w)]) for run in rc.sp.RUNS for w in rc.JUDGED]
            gsac.append(float(np.mean(ls)))
        zs, es = zero(SEM_DT, gsem)
        zc, ec = zero(SAC_DT, gsac)
        out[cand] = {"sematech": {"dT": list(SEM_DT), "mean_ln": gsem, "dT_star": zs, "extrapolated": es, "matches_measured_5K": abs(zs) <= 5, "warn_gt20K": abs(zs) > 20},
                     "sachs": {"dT": list(SAC_DT), "mean_ln": gsac, "dT_star": zc, "extrapolated": ec, "warn_gt20K": abs(zc) > 20}}
        out[cand]["explained_together"] = bool(not out[cand]["sematech"]["warn_gt20K"] and not out[cand]["sachs"]["warn_gt20K"] and out[cand]["sematech"]["matches_measured_5K"])
    (rc.OUT / "dT_offset_m0_m2.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
