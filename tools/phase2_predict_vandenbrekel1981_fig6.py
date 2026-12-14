"""2단계 사전 등록 예측 (9): van den Brekel & Bollen 1981 그림 6, N2 캐리어 11점 (validation_holdout).
사전 등록: docs/phase2_preregistration_vandenbrekel1981_n2.md. 실측 성장 속도는 읽지 않는다(조건만 상수로 적었고,
tests/test_vandenbrekel_n2.py 가 이 상수가 자료 파일의 조건 열과 같은지 확인한다).
실행: PYTHONPATH=src python3 tools/phase2_predict_vandenbrekel1981_fig6.py  (중간 결과는 /tmp/vdb1981n2_cache, 이어 돌리기 가능)
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/vdb1981n2_cache")
SEED = 20261218
N_SAMPLES = 8
NM_MIN = 1e9 * 60.0
T_K = 625.0 + 273.15
TORR = 101325.0 / 760.0
LAMBDA_PRIMARY = 0.3
GRID_FINE, GRID_COARSE = (40, 12), (24, 8)
TUBE_RADIUS_M, WAFER_RADIUS_M, PITCH_M, N_WAFERS = 0.060, 0.0381, 0.010, 11
FLOW_REF = FlowReference.weerts_eq69()
# (point, 총압 Torr, 총유량 sccm, 읽은 실란 몰분율, 이름값 몰분율) — 판정 대상 11점
POINTS = (
    (1, 0.75, 1000, 0.0273, 0.025), (2, 0.75, 1000, 0.0527, 0.05), (3, 0.75, 1000, 0.1057, 0.10),
    (6, 0.50, 1000, 0.0257, 0.025), (7, 0.50, 1000, 0.0527, 0.05),
    (12, 0.50, 400, 0.0514, 0.05), (13, 0.50, 400, 0.1033, 0.10),
    (17, 0.10, 400, 0.0510, 0.05), (18, 0.10, 400, 0.1029, 0.10), (19, 0.10, 400, 0.2033, 0.20), (20, 0.10, 400, 0.3045, 0.30),
)
ALPHAS = {"a0": 0.0, "a1504": None}  # None → holleman1993.boat_area_ratio()


def geom(alpha):
    a = hl.boat_area_ratio() if alpha is None else alpha
    return TubeGeometry(tube_radius_m=TUBE_RADIUS_M, wafer_radius_m=WAFER_RADIUS_M, wafer_pitch_m=PITCH_M, n_wafers=N_WAFERS,
                        boat_area_ratio=a, sources=("vandenbrekel_bollen_jcg_1981",))


def run(pt, akey, grid, *, lam=LAMBDA_PRIMARY, qmul=1.0, nominal_x=False, prm=None, tag=""):
    point, pt_torr, q, x_read, x_nom = pt
    x = x_nom if nominal_x else x_read
    qq = q * qmul
    key = f"p{point}_{akey}_{grid[0]}x{grid[1]}_lam{lam}_q{qmul}_{'nom' if nominal_x else 'read'}_{tag}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    try:
        res = simulate_multi(temperature_K=T_K, pressure_Pa=pt_torr * TORR, feed_sccm={"SiH4": x * qq, "N2": (1 - x) * qq},
                             geometry=geom(ALPHAS[akey]), flow_reference=FLOW_REF, params=prm, nz=grid[0], nr=grid[1], lambda_n2=lam)
        out = {"ok": True, "w0": float(res.wafer_growth_m_s[0]) * NM_MIN, "si_err": float(res.si_balance_rel_error),
               "resid": float(res.residual_norm), "conv_out": res.sih4_conversion()[1]}
    except Exception as e:  # noqa: BLE001 — 실패도 기록한다
        out = {"ok": False, "error": repr(e)}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def main():
    rows = []
    sample = gk.sample_full(N_SAMPLES, seed=SEED)
    for pt in POINTS:
        point = pt[0]
        d = {"point": point, "total_pressure_Torr": pt[1], "total_flow_sccm": pt[2], "x_read": pt[3], "x_nominal": pt[4]}
        for ak in ALPHAS:
            r = run(pt, ak, GRID_FINE)
            d[f"w0_{ak}"] = r.get("w0", float("nan"))
            d[f"ok_{ak}"] = r["ok"]
            d[f"si_err_{ak}"] = r.get("si_err", float("nan"))
            d[f"conv_out_{ak}"] = r.get("conv_out", float("nan"))
        d["w0_coarse_a0"] = run(pt, "a0", GRID_COARSE).get("w0", float("nan"))
        for lam in (0.0, 1.0):
            d[f"w0_a0_lam{lam}"] = run(pt, "a0", GRID_FINE, lam=lam).get("w0", float("nan"))
        d["w0_a0_q10"] = run(pt, "a0", GRID_FINE, qmul=10.0).get("w0", float("nan"))
        d["w0_a0_nominal_x"] = run(pt, "a0", GRID_FINE, nominal_x=True).get("w0", float("nan"))
        uq = [run(pt, "a0", GRID_COARSE, prm=p, tag=f"uq{i}").get("w0", float("nan")) for i, p in enumerate(sample)]
        d["uq_min"], d["uq_max"] = float(np.nanmin(uq)), float(np.nanmax(uq))
        rows.append(d)
        print(point, {k: (round(v, 3) if isinstance(v, float) else v) for k, v in d.items() if k.startswith("w0")}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "vandenbrekel1981_fig6_predictions.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "tools", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    (OUT / "vandenbrekel1981_fig6_predictions_meta.json").write_text(json.dumps({
        "script": Path(__file__).name, "git_commit": commit, "tree_dirty_in_tools_src_data": dirty, "lambda_n2": LAMBDA_PRIMARY,
        "grid_fine": GRID_FINE, "grid_coarse": GRID_COARSE, "temperature_K": T_K, "n_samples": N_SAMPLES, "seed": SEED,
        "alpha_values": {"a0": 0.0, "a1504": hl.boat_area_ratio()}}, indent=2))


if __name__ == "__main__":
    sys.exit(main())
