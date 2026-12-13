"""2단계 사전 등록 예측 (10): Claassen 1982 그림 7(H2)·8(N2) 첫 웨이퍼 G(0) 대 온도. 규칙: docs/phase2_preregistration_claassen1982_fig78.md.
실측 성장 속도는 읽지 않는다(조건만 상수로 적었고 tests/test_claassen_fig78.py 가 자료 파일의 조건 열과 같은지 확인한다).
모델 둘: 기본(f = 1)과 후보(A_H 에 1/54.8 곱, tools/phase2_calibrate_kh_claassen.py 결과). α = 0 과 1.504. 격자 (24, 8).
실행: PYTHONPATH=src python3 tools/phase2_predict_claassen1982_fig78.py   (캐시 /tmp/cl78_cache, 이어 돌리기 가능)
"""
import csv
import json
import subprocess
from dataclasses import replace
from pathlib import Path

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/cl78_cache")
NM = 1e9 * 60.0
P_TOT, Q = 70.0, 1000.0
F_CAND = 1.0 / 54.77225575051659
GRID = (24, 8)
FLOW = FlowReference.weerts_eq69()
# (그림, point, 캐리어, 실란 분압 Pa, 온도 °C)
POINTS = (
    (7, 1, "H2", 3.3, 700), (7, 2, "H2", 3.3, 625), (7, 3, "H2", 3.3, 575),
    (7, 4, "H2", 19, 625), (7, 5, "H2", 19, 575), (7, 6, "H2", 19, 525),
    (7, 7, "H2", 0.82, 700), (7, 8, "H2", 0.82, 625), (7, 9, "H2", 0.82, 575),
    (7, 10, "H2", 0.41, 700), (7, 11, "H2", 0.41, 625), (7, 12, "H2", 0.41, 575),
    (8, 1, "N2", 19, 625), (8, 2, "N2", 19, 575), (8, 3, "N2", 19, 525),
    (8, 4, "N2", 0.51, 625), (8, 5, "N2", 0.51, 600), (8, 6, "N2", 0.51, 575), (8, 7, "N2", 0.51, 550),
    (8, 8, "N2", 0.21, 625), (8, 9, "N2", 0.21, 575),
)
MODELS = {"base": 1.0, "cand": F_CAND}
ALPHAS = {"a0": 0.0, "a1504": None}


def geom(alpha):
    a = hl.boat_area_ratio() if alpha is None else alpha
    return TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=0.010, n_wafers=11, boat_area_ratio=a,
                        sources=("claassen_jcg_1982", "vandenbrekel_bollen_jcg_1981"))


def run(pt, model, akey):
    fig, point, carrier, p_si, t_c = pt
    key = f"f{fig}_p{point}_{model}_{akey}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    xs = p_si / P_TOT
    feed = {"SiH4": xs * Q, carrier: (1 - xs) * Q}
    prm = replace(gk.weerts_full(), AH=gk.weerts_full().AH * MODELS[model])
    try:
        r = simulate_multi(temperature_K=t_c + 273.15, pressure_Pa=P_TOT, feed_sccm=feed, geometry=geom(ALPHAS[akey]), flow_reference=FLOW,
                           params=prm, nz=GRID[0], nr=GRID[1])
        out = {"ok": True, "w0": float(r.wafer_growth_m_s[0]) * NM, "si_err": float(r.si_balance_rel_error), "conv_out": r.sih4_conversion()[1]}
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "error": repr(e)}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def main():
    rows = []
    for pt in POINTS:
        d = {"fig": pt[0], "point": pt[1], "carrier": pt[2], "sih4_pressure_Pa": pt[3], "temperature_degC": pt[4]}
        for m in MODELS:
            for a in ALPHAS:
                r = run(pt, m, a)
                d[f"w0_{m}_{a}"] = r.get("w0", float("nan"))
                d[f"ok_{m}_{a}"] = r["ok"]
        rows.append(d)
        print(pt, {k: round(v, 3) for k, v in d.items() if k.startswith("w0")}, flush=True)
    OUT.mkdir(parents=True, exist_ok=True)
    with open(OUT / "claassen1982_fig78_predictions.csv", "w", newline="") as fh:
        wr = csv.DictWriter(fh, fieldnames=list(rows[0]))
        wr.writeheader()
        wr.writerows(rows)
    commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
    dirty = bool(subprocess.run(["git", "status", "--porcelain", "--", "tools", "src", "data"], cwd=ROOT, capture_output=True, text=True).stdout.strip())
    (OUT / "claassen1982_fig78_predictions_meta.json").write_text(json.dumps(
        {"script": Path(__file__).name, "git_commit": commit, "tree_dirty_in_tools_src_data": dirty, "f_candidate": F_CAND, "grid": GRID,
         "alpha_values": {"a0": 0.0, "a1504": hl.boat_area_ratio()}}, indent=2))


if __name__ == "__main__":
    main()
