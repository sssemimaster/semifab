"""조사 (판정 아님, spent_validation): 그림 9 의 같은 조건 반복 점 흩어짐에서 점당 잡음을 추정하고, 간격 초과분 G15-G5 의 압력 차수 불확도를 다시 구한다.
앞의 몬테카를로(`phase2_holleman_fig9_order_analysis.py`)는 세로 읽기 오차만 보고 7 % 를 썼다. 반복 점 차이는 실험 흩어짐까지 담는다.
출력: results/phase2/holleman1993_fig9_noise_check.json   실행: PYTHONPATH=src python3 tools/phase2_holleman_fig9_noise_check.py
"""
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
BINS = [57, 69, 82, 92, 103, 108]


def slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def main():
    rows = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig9.yaml", encoding="utf-8"))["dataset"]["rows"]
    groups = {}
    for p, _pt, s, _av, g in rows:
        b = min(BINS + [38], key=lambda x: abs(x - p))
        groups.setdefault((s, b), []).append((p, g))
    lr = [np.log(v[0][1] / v[1][1]) for v in groups.values() if len(v) == 2]
    sd = float(np.sqrt(np.mean(np.square(lr)) / 2.0))
    out = {"replicate_pairs": len(lr), "replicate_abs_log_ratio": [round(abs(x), 3) for x in lr], "per_point_sd_rel": round(sd, 3)}
    P = {s: {b: (np.mean([x[0] for x in v]), np.mean([x[1] for x in v])) for (ss, b), v in groups.items() if ss == s} for s in (5, 15)}
    common = [b for b in BINS if b in P[5] and b in P[15]]
    X = np.array([P[15][b][0] for b in common])
    rng = np.random.default_rng(20261214)
    for label, noise in (("7%(앞 분석)", 0.07), (f"반복 점 추정 {sd*100:.1f}%", sd)):
        sl = []
        for _ in range(8000):
            # 반복이 둘인 조건은 평균이라 잡음이 1/sqrt(n) 로 줄어든다
            d = np.array([P[15][b][1] * np.exp(rng.normal(0, noise / np.sqrt(len(groups[(15, b)])))) - P[5][b][1] * np.exp(rng.normal(0, noise / np.sqrt(len(groups[(5, b)])))) for b in common])
            s = [i for i in range(len(X)) if X[i] >= 69 and d[i] > 0.2]
            if len(s) >= 4:
                sl.append(slope(X[s], d[s]))
        sl = np.array(sl)
        out[label] = {"n_valid": int(len(sl)), "order_median": round(float(np.median(sl)), 2), "order_16_84": [round(float(v), 2) for v in np.percentile(sl, [16, 84])],
                      "order_5_95": [round(float(v), 2) for v in np.percentile(sl, [5, 95])],
                      "P(order<=2.6)": round(float(np.mean(sl <= 2.6)), 3), "P(order<=1.9)": round(float(np.mean(sl <= 1.9)), 3)}
    (ROOT / "results/phase2/holleman1993_fig9_noise_check.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")
    print(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
