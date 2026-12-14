"""진단(판정 아님, 모델 변경 없음): 실측 평균에 맞추려면 표면 속도 상수에 일률 배율이 얼마나 필요한가를 반응기별로 모은다.
Sachs 1992 에서 나온 질문 ‘배율이 반응기·압력과 무관한가’를 소진 자료(Badgwell 그림 12, Holleman 그림 5 영역 1)로 본다.
배율은 보정값이 아니며 어떤 후보도 만들지 않는다. 이 자료들은 모두 spent_validation 이다.
실행: PYTHONPATH=src:tools python3 tools/phase2_rate_scale_across_reactors.py   출력: results/phase2/rate_scale_across_reactors.json
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from semifab import badgwell as bw
from semifab import gas_kinetics as gk
from semifab import uq_badgwell


ROOT = Path(__file__).resolve().parents[1]
R = 8.314462618


def scaled(p, which, s):
    if which == "A13":
        return replace(p, A13=p.A13 * s)
    return replace(p, A13=p.A13 * s, k5=p.k5 * s, k6=p.k6 * s, k7=p.k7 * s, k8=p.k8 * s, k9=p.k9 * s)


def bisect(f, target, lo=0.05, hi=3.0, n=20):
    for _ in range(n):
        mid = 0.5 * (lo + hi)
        if f(mid) > target:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


def _badgwell_one(which):
    d = yaml.safe_load((ROOT / "data/datasets/badgwell1993_fig12.yaml").read_text(encoding="utf-8"))["dataset"]
    pos = np.array([r[0] for r in d["rows"]])
    meas = np.array([r[1] for r in d["rows"]])
    idx = np.round(pos * 149).astype(int)  # 0 = 첫 웨이퍼, 1 = 150번째 (원문 가로축 무차원 위치)
    base = gk.weerts_full()
    target = float(np.mean(meas))

    def g(s):  # 격자 40x8: 75x8 과 내부 웨이퍼 차이 0.1 % 안쪽(첫 웨이퍼만 다름), 계산 시간 때문에 낮춤
        r = uq_badgwell.run_case(params=scaled(base, which, s), grid=(40, 8))
        return r.wafer_growth_m_s[idx] * 1e10 * 60.0
    s_prev, g_prev = 1.0, g(1.0)
    ratio1 = float(np.mean(g_prev)) / target
    s_cur = 1.0 / ratio1  # 첫 추정: 선형
    for _ in range(4):  # 로그 공간 할선법
        g_cur = g(s_cur)
        m_cur = float(np.mean(g_cur))
        if abs(m_cur / target - 1.0) < 0.003:
            break
        a = np.log(m_cur / float(np.mean(g_prev))) / np.log(s_cur / s_prev) if s_cur != s_prev else 1.0
        s_prev, g_prev = s_cur, g_cur
        s_cur = s_cur * (target / m_cur) ** (1.0 / max(a, 0.2))
    g_cur = g(s_cur)
    e = (g_cur - meas) / meas
    return which, dict(scale=round(float(s_cur), 3), mean_model_over_meas_at_scale1=round(ratio1, 3),
                       mean_match_residual=round(float(np.mean(g_cur)) / target - 1.0, 4), interior_shape_max_abs=round(float(np.max(np.abs(e[3:-3]))), 3))


def badgwell():
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(max_workers=2) as ex:
        return dict(ex.map(_badgwell_one, ("A13", "surface_all")))


def holleman_region1():
    d = yaml.safe_load((ROOT / "data/datasets/holleman1993_fig5_region1.yaml").read_text(encoding="utf-8"))["dataset"]
    T = 625.0 + 273.15
    base = gk.weerts_full()
    res = {}
    rows = [r for r in d["rows"] if float(r[1]) == 0.0]
    for which in ("A13", "surface_all"):
        ratios = []
        for psi, ph2, v in rows:
            def rate(s, psi=psi, ph2=ph2):
                c = np.array([psi / (R * T), 0, 0, 0, 0, ph2 / (R * T)])
                p = scaled(base, which, s)
                return float(gk.surface_rates(T, c, p).growth_m_s(p)) * 1e9 * 60.0
            s = bisect(rate, float(v))
            ratios.append((float(psi), round(rate(1.0) / float(v), 3), round(s, 3)))
        sc = np.array([x[2] for x in ratios])
        res[which] = dict(points_sih4_Pa_model_over_meas_scale=ratios, scale_geomean=round(float(np.exp(np.mean(np.log(sc)))), 3),
                          scale_min_max=[round(float(sc.min()), 3), round(float(sc.max()), 3)])
    return res


def main():
    sachs = json.loads((ROOT / "results/phase2/sachs1992_rate_decomposition.json").read_text(encoding="utf-8"))
    out = {
        "sachs1992": {k: dict(A13=v["scale_to_match_mean_diagnostic"]["A13"]["scale"], surface_all=v["scale_to_match_mean_diagnostic"]["surface_all"]["scale"])
                      for k, v in sachs.items()},
        "badgwell1993_fig12": badgwell(),
        "holleman1993_fig5_region1_undepleted_0D": holleman_region1(),
    }
    (ROOT / "results/phase2/rate_scale_across_reactors.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
