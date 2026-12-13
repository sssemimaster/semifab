"""원인 조사(검증 아님): 맨 표면 실란 흡착 속도 상수 k5(Weerts 가 TST 로 추정, 표 5.6 불확도 밖에 고정)를 바꾸면
Claassen 1982 그림 5 N2 캐리어(625 °C, 70 Pa)의 낮은 분압 수준·차수가 어떻게 달라지는지 본다.
자료는 이미 spent_validation 이라 여기서 맞는 값을 골라 모델에 넣지 않는다. 다음 사전 등록에 쓸 방향·크기만 얻는다.
실행: PYTHONPATH=src python3 tools/phase2_k5_sensitivity_claassen_fig5.py   (캐시 /tmp/k5sens_cache)
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.data import load_datasets  # noqa: F401  (자료 읽기 확인용)
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/k5sens_cache")
NM = 1e9 * 60.0
P_TOT, Q, T = 70.0, 1000.0, 625 + 273.15
DATA = [(0.095, 0.853), (0.143, 1.29), (0.214, 1.82), (0.375, 3.20), (0.73, 4.86), (4.3, 9.25)]  # 점 1–6 (점 7 은 중합 범위)
SCALES = (1.0, 0.5, 0.25)
FLOW = FlowReference.weerts_eq69()


def geom(alpha):
    return TubeGeometry(tube_radius_m=0.060, wafer_radius_m=0.0381, wafer_pitch_m=0.010, n_wafers=11, boat_area_ratio=alpha,
                        sources=("claassen_jcg_1982", "vandenbrekel_bollen_jcg_1981"))


def run(p_si, f, alpha):
    key = f"{p_si}_{f}_{alpha:.3f}"
    fp = CACHE / (key + ".json")
    if fp.exists():
        return json.loads(fp.read_text())["w0"]
    xs = p_si / P_TOT
    base = gk.weerts_full()
    prm = replace(base, k5=base.k5 * f)
    r = simulate_multi(temperature_K=T, pressure_Pa=P_TOT, feed_sccm={"SiH4": xs * Q, "N2": (1 - xs) * Q}, geometry=geom(alpha),
                       flow_reference=FLOW, params=prm, nz=24, nr=8)
    w = float(r.wafer_growth_m_s[0]) * NM
    CACHE.mkdir(parents=True, exist_ok=True)
    fp.write_text(json.dumps({"w0": w}))
    return w


def main():
    res = {"scales": list(SCALES), "points": [], "note": "원인 조사. 모델 변경 아님."}
    alphas = {"a0": 0.0, "a1504": hl.boat_area_ratio()}
    for p_si, d in DATA:
        row = {"sih4_Pa": p_si, "data": d}
        for an, a in alphas.items():
            for f in SCALES:
                row[f"{an}_f{f}"] = run(p_si, f, a)
        res["points"].append(row)
        print(row, flush=True)
    for an in alphas:
        for f in SCALES:
            rel = [r[f"{an}_f{f}"] / r["data"] - 1 for r in res["points"]]
            ps = np.log([r["sih4_Pa"] for r in res["points"][:5]])
            ws = np.log([r[f"{an}_f{f}"] for r in res["points"][:5]])
            ds = np.log([r["data"] for r in res["points"][:5]])
            res[f"{an}_f{f}_rel_err"] = [round(x, 3) for x in rel]
            res[f"{an}_f{f}_order_0p1_to_0p73Pa"] = float(np.polyfit(ps, ws, 1)[0])
            res["data_order_0p1_to_0p73Pa"] = float(np.polyfit(ps, ds, 1)[0])
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "k5_sensitivity_claassen1982_fig5.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
