"""2단계 사전 등록 예측 (11): Claassen 1982 그림 1~4 웨이퍼 위치별 속도. 규칙: docs/phase2_preregistration_claassen1982_fig1to4.md.
실측 값은 읽지 않는다(조건만 상수). 후보 3개 × α 2개 × 조건. 결과: results/phase2/claassen1982_fig1to4_predictions.csv (웨이퍼별 nm/min).
실행: PYTHONPATH=src python3 tools/phase2_predict_claassen1982_fig1to4.py [작업자수]   (캐시 /tmp/cl14_cache, 이어 돌리기 가능)
"""
import csv
import json
import sys
from multiprocessing import Pool
from pathlib import Path

from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/cl14_cache")
NM = 1e9 * 60.0
P_TOT, Q = 70.0, 1000.0
FLOW = FlowReference.weerts_eq69()
ALPHAS = {"a038": 0.38, "a059": 0.59}
CANDS = {"base": gk.weerts_full, "claassen": gk.weerts_full_kh_claassen, "center": gk.weerts_full_kh_center}
X_GRID = (0.0, 0.25, 0.5, 0.75)
# (조건 이름, 그림, 캐리어/혼합, 실란 Pa, 온도 °C, 웨이퍼 장수, X 또는 None)
CONDS = []
for t in (575, 625, 700):
    for p in (1.64, 0.82):
        CONDS.append((f"f1_H2_p{p}_T{t}", 1, "H2", p, t, 50, None))
for t in (575, 600, 625):
    CONDS.append((f"f2_N2_p0.51_T{t}", 2, "N2", 0.51, t, 50, None))
for x in X_GRID + (0.9953,):
    CONDS.append((f"f3_X{x}", 3, "mix", 0.33, 625, 50, x))
for n in (50, 5):
    CONDS.append((f"f4_H2_p0.41_T700_n{n}", 4, "H2", 0.41, 700, n, None))
    CONDS.append((f"f4_N2_p0.66_T625_n{n}", 4, "N2", 0.66, 625, n, None))


def geom(n, alpha):
    pitch = 0.010 if n == 50 else 0.100
    return TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=pitch, n_wafers=n, boat_area_ratio=alpha,
                        sources=("claassen_jcg_1982",))


def feed(cond):
    _, _, car, p, _, _, x = cond
    xs = p / P_TOT
    if car == "mix":
        h2 = x * 1.0
        return {"SiH4": xs * Q, "H2": h2 * Q, "N2": max(0.0, 1.0 - xs - h2) * Q}
    return {"SiH4": xs * Q, car: (1 - xs) * Q}


def job(args):
    cond, cand, akey = args
    key = f"{cond[0]}_{cand}_{akey}"
    f = CACHE / (key + ".json")
    if f.exists():
        return key, json.loads(f.read_text())
    n = cond[5]
    nz = 50 if n == 50 else 40
    try:
        prm = CANDS[cand]()
        fd = {k: v for k, v in feed(cond).items() if v > 0}
        r = simulate_multi(temperature_K=cond[4] + 273.15, pressure_Pa=P_TOT, feed_sccm=fd, geometry=geom(n, ALPHAS[akey]), flow_reference=FLOW,
                           params=prm, nz=nz, nr=8)
        out = {"ok": True, "wafer_nm_min": [float(v) * NM for v in r.wafer_growth_m_s], "si_err": float(r.si_balance_rel_error),
               "conv_out": float(r.sih4_conversion()[1])}
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "error": repr(e)}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return key, out


def main(workers):
    jobs = [(c, m, a) for c in CONDS for m in CANDS for a in ALPHAS]
    with Pool(workers) as pool:
        res = dict(pool.imap_unordered(job, jobs))
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "claassen1982_fig1to4_predictions.csv", "w", newline="") as fh:
        wr = csv.writer(fh)
        wr.writerow(["condition", "figure", "carrier", "sih4_Pa", "temperature_degC", "n_wafers", "X", "candidate", "alpha_key", "ok", "si_err", "conv_out", "wafer_nm_min"])
        for c in CONDS:
            for m in CANDS:
                for a in ALPHAS:
                    r = res[f"{c[0]}_{m}_{a}"]
                    wr.writerow([c[0], c[1], c[2], c[3], c[4], c[5], c[6], m, a, r["ok"], r.get("si_err", ""), r.get("conv_out", ""),
                                 " ".join(repr(v) for v in r.get("wafer_nm_min", []))])
    bad = [k for k, v in res.items() if not v["ok"]]
    print("done", len(res), "failed", bad)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 2)
