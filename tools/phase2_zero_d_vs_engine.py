"""조사 (판정 아님, spent_validation 자료 조건 사용): Holleman 구조 0차원 읽기(G15-G5 약 14 nm/min)와 우리 엔진(1.4 nm/min)의 약 10배 차이가
수송(틈 확산) 때문인지, 표면(빈 자리 요구·부착 상수) 때문인지, 기상 상수(Si2H6 ⇌ SiH2 + SiH4 쌍) 때문인지 가른다.
우리 반응 모형(`gas_kinetics`)을 0차원 정상상태(SiH4 고정, H2 = 0, 단위 부피당 표면적 S)로 풀어 엔진·Holleman 읽기와 같은 조건(625 °C, 순수 SiH4, S=138·244 1/m)에서 비교한다.
구성요소를 하나씩 바꾼다: 표면(기본 / V1 빈 자리 불요 중간체 / V2 + 디실란) × Si2H6 쌍 속도 배율(1, 14.5; 정방향·역방향을 같이 곱해 평형상수 불변).
배율 14.5 는 표 II(Holleman 898 K, 100 Pa) k6(Si2H6)=7.8e2 s^-1 대 우리 값 약 54 s^-1 의 비(우리 엔진 값의 압력 의존을 포함해 그 압력에서 계산)다.
모델 매개변수·엔진은 바꾸지 않는다(복사본에서만 바꿈). 결과는 [미규명 가설], 판정 아님.
출력: results/phase2/zero_d_vs_engine.json   실행: PYTHONPATH=src python3 tools/phase2_zero_d_vs_engine.py
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk

ROOT = Path(__file__).resolve().parents[1]
R, T = 8.314462618, 898.15
XS = [57.1, 69.4, 82.4, 92.1, 103.3, 108.4]
NM_MIN = 1e9 * 60.0


def solve(p, S, prm):
    C4 = p / (R * T)

    def full(c):
        return np.array([C4, c[0], c[1], c[2], c[3], 0.0])

    def rhs(t, c):
        C = full(np.clip(c, 0.0, None))
        w = gk.homogeneous_production(T, C, prm)
        s = gk.surface_rates(T, C, prm).production
        return (w + S * s)[1:5]

    sol = solve_ivp(rhs, (0.0, 5.0), np.zeros(4), method="Radau", rtol=1e-8, atol=1e-30)
    c = np.clip(sol.y[:, -1], 0.0, None)
    ref = gk.homogeneous_production(T, full(c), prm)
    resid = np.abs(rhs(0, c)).max() / max(abs(ref[1:5]).max(), 1e-30)
    sr = gk.surface_rates(T, full(c), prm)
    return float(sr.growth_m_s(prm)) * NM_MIN, float(resid), sr.global_rates * prm.m_si / prm.rho_si * NM_MIN


def slope(x, y):
    return float(np.polyfit(np.log(x), np.log(y), 1)[0])


def main():
    base = gk.weerts_full()
    surf = {"기본": base, "V1": gk.weerts_full_vacancy_free(), "V2": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True)}
    res = {}
    for sname, sp in surf.items():
        for scale in (1.0, 14.5):
            prm = replace(sp, r2r=replace(sp.r2r, A=sp.r2r.A * scale))
            g15 = [solve(p, 138.0, prm) for p in XS]
            g5 = [solve(p, 244.0, prm) for p in XS]
            G15 = np.array([v[0] for v in g15]); G5 = np.array([v[0] for v in g5]); d = G15 - G5
            X = np.array(XS); hi = (X >= 69) & (d > 0.2)
            key = f"{sname} x{scale}"
            res[key] = dict(G15=G15.round(2).tolist(), G5=G5.round(2).tolist(), diff=d.round(2).tolist(), max_resid=max(v[1] for v in g15 + g5),
                            order_diff=slope(X[hi], d[hi]) if hi.sum() >= 3 else None,
                            paths_103_15mm_nm_min=dict(zip(("SiH4", "SiH2", "Si2H6", "H3SiSiH", "H2SiSiH2"), [round(float(x), 2) for x in g15[4][2]])))
            print(key, "G15@103", round(G15[4], 2), "G5@103", round(G5[4], 2), "차이", round(d[4], 2), "차수", res[key]["order_diff"] and round(res[key]["order_diff"], 2), "잔차", f"{res[key]['max_resid']:.1e}")
    ref = json.load(open(ROOT / "results/phase2/variant_order_fit.json")) if (ROOT / "results/phase2/variant_order_fit.json").exists() else {}
    out = dict(x_Pa=XS, results=res, note="0차원(SiH4 고정, H2=0). 엔진 값은 docs/phase2_spent_data_clues.md·variant_order_fit 참조. 판정 아님.")
    (ROOT / "results/phase2/zero_d_vs_engine.json").write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8")


if __name__ == "__main__":
    main()
