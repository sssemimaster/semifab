"""2단계 사전 등록 예측 (8): van den Brekel & Bollen 1981 그림 5, H2 캐리어, 625 °C, 총압 0.5 Torr, 실란 몰분율 0.1.
사전 등록: docs/phase2_preregistration_vandenbrekel1981.md (A·B 부). 실측 값은 읽지 않는다(조건만 상수로 적었다).
실행: PYTHONPATH=src python3 tools/phase2_predict_vandenbrekel1981.py
중간 결과는 /tmp/vdb1981_cache 에 저장해 중단 뒤 이어 돌릴 수 있다(결과는 같다).

계산: semifab.reactor_multi.simulate_multi, gas_kinetics.weerts_full(), 등온 898.15 K, 총압 0.5 Torr, 공급 SiH4 0.1·Q + H2 0.9·Q.
읽는 값: 첫 웨이퍼 면 평균 성장 속도(nm/min). 판정 유량 500·750·1000 sccm, 감도 3000·10000 sccm.
α(보트·벽 면적비) = 0 과 Holleman 유도값(1.504) 둘 다. 격자 판정 (40, 12), 감도 (24, 8)·(80, 16). 매개변수 표본 8개 95 % 띠는 보고용.
M2 용 R_model: 모델 표면 속도식(gas_kinetics.surface_rates)에 실란 농도(공급 분압 6.666 Pa)와 H2 농도(59.99 Pa)를 넣었을 때와 H2 = 0 으로 했을 때의 si_growth 비.
보고용 추가: 같은 실란 분압·유량에서 H2 없이(총압 6.666 Pa, 순수 SiH4 0.1·Q) simulate_multi 로 얻은 첫 웨이퍼 값(H2 없는 대응 사례, 판정 아님).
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
from semifab.reactor_multi import simulate_multi, without_gas_phase

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/vdb1981_cache")
SEED = 20261218
N_SAMPLES = 8
NM_MIN = 1e9 * 60.0
R_GAS = 8.314462618
T_K = 625.0 + 273.15
P_TOT_PA = 0.5 * 101325.0 / 760.0
X_SIH4 = 0.1
FLOWS_JUDGED = (500.0, 750.0, 1000.0)
FLOWS_SENS = (3000.0, 10000.0)
GRID_FINE, GRID_COARSE, GRID_CHECK = (40, 12), (24, 8), (80, 16)
TUBE_RADIUS_M, WAFER_RADIUS_M, PITCH_M, N_WAFERS = 0.060, 0.0381, 0.010, 11
ALPHAS = {"a0": 0.0, "a1504": None}  # None → holleman1993.boat_area_ratio()
FLOW_REF = FlowReference.weerts_eq69()


def geom(alpha):
    a = hl.boat_area_ratio() if alpha is None else alpha
    return TubeGeometry(tube_radius_m=TUBE_RADIUS_M, wafer_radius_m=WAFER_RADIUS_M, wafer_pitch_m=PITCH_M, n_wafers=N_WAFERS,
                        boat_area_ratio=a, sources=("vandenbrekel_bollen_jcg_1981",))


def run(q, akey, grid, prm=None, tag="", h2=True):
    key = f"q{q}_{akey}_{grid[0]}x{grid[1]}_{tag}_{'h2' if h2 else 'noh2'}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    feed = {"SiH4": X_SIH4 * q, "H2": (1 - X_SIH4) * q} if h2 else {"SiH4": X_SIH4 * q}
    p = P_TOT_PA if h2 else X_SIH4 * P_TOT_PA
    try:
        res = simulate_multi(temperature_K=T_K, pressure_Pa=p, feed_sccm=feed, geometry=geom(ALPHAS[akey]), flow_reference=FLOW_REF,
                             params=prm, nz=grid[0], nr=grid[1])
        out = {"ok": True, "w0": float(res.wafer_growth_m_s[0]) * NM_MIN, "w3": float(res.wafer_growth_m_s[3]) * NM_MIN,
               "si_err": float(res.si_balance_rel_error), "resid": float(res.residual_norm)}
    except Exception as e:  # noqa: BLE001  수렴 실패는 기록하고 판정에서 통과로 세지 않는다
        out = {"ok": False, "error": repr(e)[:200]}
    f.write_text(json.dumps(out))
    return out


def surface_factor(prm):
    """H2 억제 비(모델 표면 속도식만): 실란 6.666 Pa 에 H2 59.99 Pa 를 더했을 때 / H2 = 0."""
    c = np.zeros(len(gk.SPECIES))
    c[gk.I["SiH4"]] = X_SIH4 * P_TOT_PA / (R_GAS * T_K)
    g0 = float(gk.surface_rates(T_K, c, prm).si_growth)
    c[gk.I["H2"]] = (1 - X_SIH4) * P_TOT_PA / (R_GAS * T_K)
    g1 = float(gk.surface_rates(T_K, c, prm).si_growth)
    return g1 / g0, g0, g1


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    CACHE.mkdir(parents=True, exist_ok=True)
    nom = gk.weerts_full()
    off = without_gas_phase(nom)
    samples = gk.sample_full(N_SAMPLES, seed=SEED, base=nom)
    rows = []
    for akey in ALPHAS:
        for q in FLOWS_JUDGED + FLOWS_SENS:
            r = {"alpha": akey, "flow_sccm": q, "judged": q in FLOWS_JUDGED}
            o = run(q, akey, GRID_FINE)
            r["ok"] = o["ok"]
            r["w0_h2"] = o.get("w0", "") if o["ok"] else ""
            r["w3_h2"] = o.get("w3", "") if o["ok"] else ""
            r["si_err"] = o.get("si_err", "") if o["ok"] else ""
            oc = run(q, akey, GRID_COARSE)
            r["w0_coarse"] = oc.get("w0", "") if oc["ok"] else ""
            og = run(q, akey, GRID_COARSE, prm=off, tag="gasoff")
            r["w0_gasoff_coarse"] = og.get("w0", "") if og["ok"] else ""
            on = run(q, akey, GRID_COARSE, h2=False)
            r["w0_noh2_samepsih4_coarse"] = on.get("w0", "") if on["ok"] else ""
            if q == 1000.0:
                ox = run(q, akey, GRID_CHECK)
                r["w0_grid80x16"] = ox.get("w0", "") if ox["ok"] else ""
            else:
                r["w0_grid80x16"] = ""
            vals = []
            if q in FLOWS_JUDGED:
                for k, sm in enumerate(samples):
                    oq = run(q, akey, GRID_COARSE, prm=sm, tag=f"s{k}")
                    if oq["ok"]:
                        vals.append(oq["w0"])
            r["n_uq_ok"] = len(vals)
            r["lo95_coarse"] = float(np.percentile(vals, 2.5)) if len(vals) >= 4 else ""
            r["hi95_coarse"] = float(np.percentile(vals, 97.5)) if len(vals) >= 4 else ""
            rows.append(r)
    head = list(rows[0].keys())
    with open(OUT / "vandenbrekel1981_predictions.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=head)
        w.writeheader()
        w.writerows(rows)
    rm, g0, g1 = surface_factor(nom)
    fac = [surface_factor(sm)[0] for sm in samples]
    m2 = {"R_model_nominal": rm, "si_growth_noH2_mol_m2_s": g0, "si_growth_withH2_mol_m2_s": g1,
          "R_model_samples": fac, "R_model_lo95": float(np.percentile(fac, 2.5)), "R_model_hi95": float(np.percentile(fac, 97.5))}
    sha = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    meta = {"generated_from_commit": sha, "working_tree_dirty_src_or_data": dirty, "seed": SEED, "n_samples": N_SAMPLES,
            "grids": {"fine": GRID_FINE, "coarse": GRID_COARSE, "check": GRID_CHECK}, "flows_judged": list(FLOWS_JUDGED),
            "flows_sensitivity": list(FLOWS_SENS), "n_wafers": N_WAFERS, "alphas": {"a0": 0.0, "a1504": hl.boat_area_ratio()},
            "pressure_Pa": P_TOT_PA, "x_sih4": X_SIH4, "temperature_K": T_K, "M2": m2,
            "model": "reactor_multi.simulate_multi + gas_kinetics.weerts_full(), 898.15 K 등온, 총압 0.5 Torr, SiH4 0.1 Q + H2 0.9 Q, 첫 웨이퍼 성장 속도",
            "numpy": np.__version__, "python": sys.version.split()[0]}
    (OUT / "vandenbrekel1981_predictions_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1) + "\n")


if __name__ == "__main__":
    main()
