"""2단계 (Holleman 1993) 판정 허용 범위를 실측만으로 계산해 고정한다. 모델은 부르지 않는다.

docs/phase2_preregistration_holleman1993.md 4절의 공식 그대로:
- 온도마다 ln Δ(1/r) 대 ln p_H2 직선(기울기 자유) 맞춤, 잔차 표준편차 s_T (자유도 n−2)
- 수준 허용: u_T = sqrt(ln(1.15)^2 + ln(1.05)^2 + s_T^2)
- 기울기 허용: max(0.25, 2·SE_기울기)
- a_T = 점별 Δ/p_H2 의 기하 평균, ln a_T 대 1/T 직선의 기울기로 겉보기 에너지 E (kJ/mol) 와 SE, 허용 max(25, 2·SE)
- M4: 영역 1 N2 점을 같은 p_SiH4 끼리 평균(산술)한 7개 값과 ±15 %
출력: results/phase2/holleman1993_data_stats.json
"""
import json
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
R = 8.314462618


def main():
    d7 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig7.yaml"))["dataset"]["rows"]
    d5 = yaml.safe_load(open(ROOT / "data/datasets/holleman1993_fig5_region1.yaml"))["dataset"]["rows"]
    res: dict = {"fig7": {}, "fig5": {}}
    temps = sorted({r[0] for r in d7})
    lnA, invT = [], []
    for T in temps:
        rows = [r for r in d7 if r[0] == T]
        x = np.log([r[1] for r in rows])
        y = np.log([r[2] for r in rows])
        n = len(rows)
        A = np.vstack([x, np.ones(n)]).T
        (m, c), *_ = np.linalg.lstsq(A, y, rcond=None)
        resid = y - (m * x + c)
        s = float(np.sqrt(np.sum(resid**2) / (n - 2)))
        sxx = float(np.sum((x - x.mean()) ** 2))
        se_m = s / np.sqrt(sxx)
        a = float(np.exp(np.mean(np.log([r[2] / r[1] for r in rows]))))
        u = float(np.sqrt(np.log(1.15) ** 2 + np.log(1.05) ** 2 + s**2))
        res["fig7"][str(int(T))] = {
            "n": n, "slope": float(m), "slope_se": float(se_m), "slope_tol": float(max(0.25, 2 * se_m)),
            "resid_std_ln": s, "a_geomean_min_per_nm_per_Pa": a, "level_u": u,
            "level_band": [float(np.exp(-u)), float(np.exp(u))],
        }
        lnA.append(np.log(a))
        invT.append(1.0 / (T + 273.15))
    lnA, invT = np.array(lnA), np.array(invT)
    A = np.vstack([invT, np.ones(len(invT))]).T
    (m, c), *_ = np.linalg.lstsq(A, lnA, rcond=None)
    resid = lnA - (m * invT + c)
    s = float(np.sqrt(np.sum(resid**2) / (len(invT) - 2)))
    se_m = s / np.sqrt(np.sum((invT - invT.mean()) ** 2))
    E = float(m * R / 1000.0)
    se_E = float(se_m * R / 1000.0)
    res["fig7"]["E_app_kJ_mol"] = {"value": E, "se": se_E, "tol": float(max(25.0, 2 * se_E))}
    n2 = [r for r in d5 if r[1] == 0]
    ps = sorted({r[0] for r in n2})
    means = {str(p): float(np.mean([r[2] for r in n2 if r[0] == p])) for p in ps}
    res["fig5"]["n2_region1_means_nm_min"] = means
    res["fig5"]["h2_100Pa_rows"] = [r for r in d5 if r[1] == 100]
    OUT.mkdir(parents=True, exist_ok=True)
    json.dump(res, open(OUT / "holleman1993_data_stats.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(res, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
