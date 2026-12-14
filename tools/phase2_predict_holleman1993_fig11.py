"""2단계 사전 등록 예측 (11): Holleman & Verweij 1993 그림 11 (625 °C He 캐리어, 총압 500·1000 Pa, 간격 5·15 mm).
사전 등록: docs/phase2_preregistration_holleman1993_fig11.md. 성장 속도 열은 읽지 않는다(조건 열만).
실행: PYTHONPATH=src python3 tools/phase2_predict_holleman1993_fig11.py  (중간 결과 /tmp/holleman_fig11_cache, 이어 돌리기 가능, 결과는 같다)
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.data import load_datasets
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi, without_gas_phase

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/holleman_fig11_cache")
SEED = 20261220
N_SAMPLES = 8
NM_MIN = 1e9 * 60.0
GRID_FINE, GRID_COARSE = (40, 12), (24, 8)
FLOW_REF = FlowReference.weerts_eq69()
SIH4_SCCM = 3000.0
LAMBDA_PRIMARY = 0.3  # He 기본값(엔진 LAMBDA_HE_DEFAULT 와 같다)


def conditions():
    ds = {d.id: d for d in load_datasets()}["holleman1993_fig11"]
    seen = {}
    for row in ds.rows:  # 열 0..2 (분압, 총압, 간격)만 사용
        seen.setdefault((float(row[0]), float(row[1]), int(row[2])), None)
    return list(seen)


def run(cond, sih4, grid, *, lam=LAMBDA_PRIMARY, prm=None, tag=""):
    p, pt, sp = cond
    key = f"{p}_{pt}_{sp}_{sih4}_{grid[0]}x{grid[1]}_lam{lam}_{tag}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    try:
        res = simulate_multi(temperature_K=hl.T_K, pressure_Pa=pt, feed_sccm={"SiH4": sih4, "He": sih4 * (pt - p) / p},
                             geometry=hl.geometry(sp), flow_reference=FLOW_REF, params=prm, nz=grid[0], nr=grid[1], lambda_he=lam)
        out = {"ok": True, "w0": float(res.wafer_growth_m_s[0]) * NM_MIN, "si_err": float(res.si_balance_rel_error), "resid": float(res.residual_norm)}
    except Exception as e:  # noqa: BLE001 — 수렴 실패는 기록하고 판정에서 통과로 세지 않는다
        out = {"ok": False, "error": repr(e)[:200]}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    nom = gk.weerts_full()
    off = without_gas_phase(nom)
    samples = gk.sample_full(N_SAMPLES, seed=SEED, base=nom)
    rows = []
    for c in conditions():
        r = {"sih4_Pa": c[0], "total_Pa": c[1], "spacing_mm": c[2]}
        o = run(c, SIH4_SCCM, GRID_FINE)
        r["w0"], r["ok"], r["si_err"] = (o.get("w0", "") if o["ok"] else ""), o["ok"], (o.get("si_err", "") if o["ok"] else "")
        for name, kw in (("w0_sih4_300", dict(sih4=300.0, grid=GRID_FINE)), ("w0_coarse", dict(sih4=SIH4_SCCM, grid=GRID_COARSE)),
                         ("w0_lam0", dict(sih4=SIH4_SCCM, grid=GRID_FINE, lam=0.0)), ("w0_lam1", dict(sih4=SIH4_SCCM, grid=GRID_FINE, lam=1.0)),
                         ("w0_gasoff", dict(sih4=SIH4_SCCM, grid=GRID_COARSE, prm=off, tag="gasoff"))):
            oo = run(c, **kw)
            r[name] = oo.get("w0", "") if oo["ok"] else ""
        vals = []
        for k, q in enumerate(samples):
            oq = run(c, SIH4_SCCM, GRID_COARSE, prm=q, tag=f"s{k}")
            if oq["ok"]:
                vals.append(oq["w0"])
        r["n_uq_ok"] = len(vals)
        r["lo95_coarse"] = float(np.percentile(vals, 2.5)) if len(vals) >= 4 else ""
        r["hi95_coarse"] = float(np.percentile(vals, 97.5)) if len(vals) >= 4 else ""
        rows.append(r)
    with open(OUT / "holleman1993_fig11_predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    meta = {"generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "seed": SEED, "n_samples": N_SAMPLES,
            "grids": {"fine": GRID_FINE, "coarse": GRID_COARSE}, "sih4_sccm": SIH4_SCCM, "lambda_he": LAMBDA_PRIMARY,
            "n_wafers": hl.N_WAFERS, "boat_area_ratio": hl.boat_area_ratio(),
            "model": "reactor_multi.simulate_multi + gas_kinetics.weerts_full(), 898.15 K 등온, He 캐리어, 첫 웨이퍼 성장 속도",
            "numpy": np.__version__, "python": sys.version.split()[0]}
    (OUT / "holleman1993_fig11_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
