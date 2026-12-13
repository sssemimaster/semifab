"""Holleman 1993 그림 9·10: 간격에 민감한 초과분 G15-G5 를 p_SiH4^a * p_tot^b 로 맞춰 자료와 동결 모델의 차수를 비교한다.
자료는 spent_validation 이라 원인 조사용이다(검증 근거 아님). 출력: results/phase2/holleman1993_fig9_10_order_fit.json"""
import csv
import json
import pathlib

import numpy as np
import yaml

ROOT = pathlib.Path(__file__).resolve().parents[1]
NOISE = 0.07


def load(name):
    return yaml.safe_load(open(ROOT / f"data/datasets/{name}.yaml", encoding="utf-8"))["dataset"]["rows"]


def main():
    meas = []
    for name in ["holleman1993_fig9", "holleman1993_fig10"]:
        for p, pt, sp, _av, g in load(name):
            meas.append((name, p, pt, sp, g))
    model = {}
    for fn, key, tag in [("holleman1993_fig9_predictions.csv", "w0_flow3000", "9"), ("holleman1993_fig10_predictions.csv", "w0", "10")]:
        for r in csv.DictReader(open(ROOT / "results/phase2" / fn)):
            pt = float(r.get("total_Pa", r["sih4_Pa"]))
            model[(tag, round(float(r["sih4_Pa"]), 1), round(pt), int(float(r["spacing_mm"])))] = float(r[key])
    rows = []
    for n, p, pt, sp, g in meas:
        if sp != 15 or p < 29:
            continue
        c = sorted((abs(p2 - p), p2, g2) for n2, p2, pt2, sp2, g2 in meas if n2 == n and sp2 == 5 and abs(pt2 - pt) < 5 and abs(p2 - p) < 3)
        if not c:
            continue
        tag = "9" if n.endswith("9") else "10"
        m15 = [v for (t, pp, ptt, s), v in model.items() if t == tag and s == 15 and abs(pp - p) < 0.6 and abs(ptt - pt) < 8]
        m5 = [v for (t, pp, ptt, s), v in model.items() if t == tag and s == 5 and abs(pp - c[0][1]) < 0.6 and abs(ptt - pt) < 8]
        if not m15 or not m5:
            continue
        rows.append((p, pt, g, c[0][2], m15[0] - m5[0]))
    P = np.array([r[0] for r in rows]); T = np.array([r[1] for r in rows])
    G15 = np.array([r[2] for r in rows]); G5 = np.array([r[3] for r in rows]); MD = np.array([r[4] for r in rows])

    def fit(d, mask):
        X = np.column_stack([np.ones(mask.sum()), np.log(P[mask]), np.log(T[mask])])
        return np.linalg.lstsq(X, np.log(d[mask]), rcond=None)[0]

    rng = np.random.default_rng(20261213)
    A, B = [], []
    for _ in range(5000):
        d = G15 * (1 + rng.normal(0, NOISE, len(G15))) - G5 * (1 + rng.normal(0, NOISE, len(G5)))
        m = d > 0.5
        if m.sum() >= 12:
            b = fit(d, m)
            A.append(b[1]); B.append(b[2])
    bm = fit(MD, MD > 0)
    out = {
        "n_pairs": len(rows),
        "meas_order_p_sih4_median_16_84": [float(np.median(A))] + [float(x) for x in np.percentile(A, [16, 84])],
        "meas_order_p_total_median_16_84": [float(np.median(B))] + [float(x) for x in np.percentile(B, [16, 84])],
        "model_order_p_sih4": float(bm[1]), "model_order_p_total": float(bm[2]),
        "note": "초과분 G15-G5(>0.5 nm/min 만 사용). 그림 9 는 p_tot=p_SiH4 라 두 차수가 서로 얽힌다(공선성), 몬테카를로 구간으로 읽는다. 시드 20261213, 5000회, 세로 읽기 오차 7 % 가정.",
    }
    (ROOT / "results/phase2/holleman1993_fig9_10_order_fit.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
