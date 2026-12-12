"""2단계 사전 등록 예측 (7): Holleman & Verweij 1993 그림 9 (625 °C 순수 실란, 웨이퍼 간격 5·15 mm, 비고갈 성장 속도).
성장 속도 실측은 읽지 않는다(조건만 읽음). 실행: PYTHONPATH=src python3 tools/phase2_predict_holleman1993_fig9.py
중간 결과는 /tmp/holleman_fig9_cache 에 저장해 중단 뒤 이어 돌릴 수 있다(결과는 같다).

계산: semifab.reactor_multi.simulate_multi, gas_kinetics.weerts_full(), 등온 898.15 K, 총압 = 실란 분압, 순수 SiH4 공급.
비고갈 극한의 대용: 공급 유량을 크게 해(판정 3000 sccm) 웨이퍼 구간 안 소모를 줄이고 첫 웨이퍼(z = 0)의 웨이퍼 면 평균 성장 속도를 읽는다.
유량 감도(88, 1000, 3000, 10000 sccm), 격자 감도, 기상 끈 변형, 매개변수 표본 8개 95 % 띠는 보고용이다.
"""
import csv
import json
import subprocess
import sys
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi, without_gas_phase

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/holleman_fig9_cache")
SEED = 20261217
N_SAMPLES = 8
NM_MIN = 1e9 * 60.0
GRID_FINE, GRID_COARSE, GRID_CHECK = (40, 12), (24, 8), (80, 16)
FLOW_REF = FlowReference.weerts_eq69()


def run(c: hl.Condition, flow: float, grid, prm=None, tag="") -> dict:
    key = f"{c.sih4_Pa}_{c.spacing_mm}_{flow}_{grid[0]}x{grid[1]}_{tag}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    try:
        res = simulate_multi(temperature_K=hl.T_K, pressure_Pa=c.pressure_Pa, feed_sccm={"SiH4": flow}, geometry=hl.geometry(c.spacing_mm),
                             flow_reference=FLOW_REF, params=prm, nz=grid[0], nr=grid[1])
        out = {"ok": True, "w0": float(res.wafer_growth_m_s[0]) * NM_MIN, "w3": float(res.wafer_growth_m_s[3]) * NM_MIN,
               "si_err": float(res.si_balance_rel_error), "resid": float(res.residual_norm)}
    except Exception as e:  # noqa: BLE001  수렴 실패는 기록하고 판정에서 통과로 세지 않는다
        out = {"ok": False, "error": repr(e)[:200]}
    f.write_text(json.dumps(out))
    return out


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    conds = hl.conditions()
    nom = gk.weerts_full()
    off = without_gas_phase(nom)
    samples = gk.sample_full(N_SAMPLES, seed=SEED, base=nom)
    rows = []
    for c in conds:
        r = {"sih4_Pa": c.sih4_Pa, "spacing_mm": c.spacing_mm}
        for fl in hl.FLOWS_SCCM:
            o = run(c, fl, GRID_FINE)
            r[f"w0_flow{int(fl)}"] = o.get("w0", "") if o["ok"] else ""
            r[f"ok_flow{int(fl)}"] = o["ok"]
        o3 = run(c, hl.FLOW_CRITERION_SCCM, GRID_FINE)
        r["w3_flow3000"] = o3.get("w3", "") if o3["ok"] else ""
        r["si_err_flow3000"] = o3.get("si_err", "") if o3["ok"] else ""
        oc = run(c, hl.FLOW_CRITERION_SCCM, GRID_COARSE)
        r["w0_coarse_flow3000"] = oc.get("w0", "") if oc["ok"] else ""
        og = run(c, hl.FLOW_CRITERION_SCCM, GRID_COARSE, prm=off, tag="gasoff")
        r["w0_gasoff_flow3000"] = og.get("w0", "") if og["ok"] else ""
        vals = []
        for k, q in enumerate(samples):
            oq = run(c, hl.FLOW_CRITERION_SCCM, GRID_COARSE, prm=q, tag=f"s{k}")
            if oq["ok"]:
                vals.append(oq["w0"])
        r["n_uq_ok"] = len(vals)
        r["lo95_coarse_flow3000"] = float(np.percentile(vals, 2.5)) if len(vals) >= 4 else ""
        r["hi95_coarse_flow3000"] = float(np.percentile(vals, 97.5)) if len(vals) >= 4 else ""
        if c.sih4_Pa in (82.4, 82.5, 108.4):
            ox = run(c, hl.FLOW_CRITERION_SCCM, GRID_CHECK)
            r["w0_grid80x16_flow3000"] = ox.get("w0", "") if ox["ok"] else ""
        else:
            r["w0_grid80x16_flow3000"] = ""
        rows.append(r)
    head = list(rows[0].keys())
    with open(OUT / "holleman1993_fig9_predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(rows)
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    meta = {"generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "seed": SEED, "n_samples": N_SAMPLES,
            "grids": {"fine": GRID_FINE, "coarse": GRID_COARSE, "check": GRID_CHECK}, "flows_sccm": list(hl.FLOWS_SCCM),
            "criterion_flow_sccm": hl.FLOW_CRITERION_SCCM, "n_wafers": hl.N_WAFERS, "boat_area_ratio": hl.boat_area_ratio(),
            "model": "reactor_multi.simulate_multi + gas_kinetics.weerts_full(), 898.15 K 등온, 총압 = 실란 분압, 순수 SiH4, 첫 웨이퍼 성장 속도",
            "numpy": np.__version__, "python": sys.version.split()[0]}
    (OUT / "holleman1993_fig9_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
