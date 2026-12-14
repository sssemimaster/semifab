"""조사 (판정 아님, spent_validation 자료 사용): 850 K 불일치(Weerts TEMPRESS)를 '모델에 없는 추가(병렬) 표면 경로' H3 로 설명하려면 그 경로가 만족해야 하는 조건을 계산한다.
입력은 `results/phase2/investigation_weerts1996.json` 의 50 Pa 세 온도 평균(실측·같은 z 의 모델)이다. 병렬 경로 e(T) 를 모델에 더해 세 온도 모두 실측의 ±15 % 안에 들게 하려면
 850 K: e ≥ 실측/1.15 − 모델,  900·950 K: e ≤ 실측/0.85 − 모델  (e ≥ 0, 즉 모델 값이 이미 ±15 % 안이면 아래쪽은 0)
이다. 아레니우스 e(T)=e850·exp(−Ea_e/R (1/T − 1/850)) 일 때 허용되는 Ea_e 범위를 구한다. 실측 불확도는 반영하지 않았다(점수 8·8·5개 평균만 사용). 모델·매개변수는 바꾸지 않는다.
출력: results/phase2/850k_additive_path_bound.json   실행: PYTHONPATH=src python3 tools/phase2_850k_additive_path_bound.py
"""
import json
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618


def main():
    c = json.load(open(ROOT / "results/phase2/investigation_weerts1996.json"))["cases"]
    T = {850: "T850_P50", 900: "T900_P50", 950: "T950_P50"}
    meas = {t: c[k]["meas_mean_nm_s"] for t, k in T.items()}
    mod = {t: c[k]["model_mean_at_z_nm_s"] for t, k in T.items()}
    lo850 = max(0.0, meas[850] / 1.15 - mod[850])
    hi = {t: meas[t] / 0.85 - mod[t] for t in (900, 950)}
    lo = {t: max(0.0, meas[t] / 1.15 - mod[t]) for t in (900, 950)}
    # e850 를 하한에서 상한까지(실측/0.85 - 모델) 훑으며 허용 Ea_e 구간을 구한다
    hi850 = meas[850] / 0.85 - mod[850]
    ok = []
    for e850 in np.linspace(lo850, hi850, 60):
        for Ea in np.arange(-100.0, 251.0, 1.0):
            e = {t: e850 * np.exp(-Ea * 1e3 / R * (1.0 / t - 1.0 / 850.0)) for t in (900, 950)}
            if all(lo[t] - 1e-12 <= e[t] <= hi[t] + 1e-12 for t in (900, 950)):
                ok.append((float(e850), float(Ea)))
    ok = np.array(ok)
    out = dict(meas=meas, model=mod, e850_min_nm_s=lo850, e850_min_over_model850=lo850 / mod[850], e900_max_nm_s=hi[900], e950_max_nm_s=hi[950],
               e950_min_nm_s=lo[950], e900_min_nm_s=lo[900],
               allowed_Ea_kJ_mol=None if len(ok) == 0 else [float(ok[:, 1].min()), float(ok[:, 1].max())],
               allowed_e850_nm_s=None if len(ok) == 0 else [float(ok[:, 0].min()), float(ok[:, 0].max())],
               note="실측 불확도 미반영, 세 온도 평균만 사용. [계산 유도]. 판정 아님.")
    (ROOT / "results/phase2/850k_additive_path_bound.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
