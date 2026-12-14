"""Holleman 1993 그림 9: 15 mm 와 5 mm 간격 성장 속도 차(간격에 민감한 초과분)의 압력 차수를 자료와 동결 모델에서 비교한다.
자료는 spent_validation 이므로 원인 조사용이며 모델 검증 근거가 아니다. 출력: results/phase2/holleman1993_fig9_order_analysis.json"""
import csv
import json
import pathlib

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
BINS = [57, 69, 82, 92, 103, 108]


def slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def main():
    rows = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig9.yaml", encoding="utf-8"))["dataset"]["rows"]

    def binned(sp):
        out = {}
        for p, _pt, s, _av, g in rows:
            if s != sp:
                continue
            b = min(BINS, key=lambda x: abs(x - p))
            if abs(b - p) < 3:
                out.setdefault(b, []).append((p, g))
        return {b: (float(np.mean([x[0] for x in v])), float(np.mean([x[1] for x in v]))) for b, v in out.items()}

    m15, m5 = binned(15), binned(5)
    pred = list(csv.DictReader(open(ROOT / "results/phase2/holleman1993_fig9_predictions.csv")))

    def mod(sp, key):
        return {float(r["sih4_Pa"]): float(r[key]) for r in pred if float(r["spacing_mm"]) == sp}

    w15, w5, g15 = mod(15, "w0_flow3000"), mod(5, "w0_flow3000"), mod(15, "w0_gasoff_flow3000")
    common = [b for b in BINS if b in m15 and b in m5]
    P = np.array([m15[b][0] for b in common])
    D = np.array([m15[b][1] - m5[b][1] for b in common])
    near = lambda d, p: min(d, key=lambda x: abs(x - p))
    MD = np.array([w15[near(w15, p)] - w5[near(w5, p)] for p in P])
    MG = np.array([w15[near(w15, p)] - g15[near(g15, p)] for p in P])
    sel = [i for i in range(len(P)) if P[i] >= 69 and D[i] > 0]
    rng = np.random.default_rng(20261213)
    sl = []
    for _ in range(5000):
        d = np.array([m15[b][1] * (1 + rng.normal(0, 0.07)) - m5[b][1] * (1 + rng.normal(0, 0.07)) for b in common])
        s = [i for i in range(len(P)) if P[i] >= 69 and d[i] > 0]
        if len(s) >= 4:
            sl.append(slope(P[s], d[s]))
    hi = P >= 69
    out = {
        "p_sih4_Pa": P.tolist(), "meas_diff_15_minus_5": D.tolist(), "model_diff_15_minus_5": MD.tolist(),
        "model_gas_contribution_15mm": MG.tolist(),
        "order_meas_diff_69_108": slope(P[sel], D[sel]),
        "order_meas_diff_mc_median": float(np.median(sl)), "order_meas_diff_mc_16_84": [float(x) for x in np.percentile(sl, [16, 84])],
        "order_model_diff_69_108": slope(P[hi], MD[hi]), "order_model_gas_69_108": slope(P[hi], MG[hi]),
        "note": "측정 15 mm·5 mm 값은 저자가 식 [1]로 외삽한 비고갈 값이며 세로 읽기 오차 7 %를 가정해 몬테카를로(시드 20261213, 5000회).",
    }
    (ROOT / "results/phase2/holleman1993_fig9_order_analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in out.items() if k.startswith("order")}, indent=1))


if __name__ == "__main__":
    main()
