"""원인 조사(판정 아님, 개발용): 반응성 중간체가 빈 자리 없이 흡착하는 후보 구조(gas_kinetics.vacancy_free_*)를
이미 소진된 자료(Holleman 그림 9~11 대표 8조건)와 Weerts 1996 Tempress 4조건(회귀 점검)에서 기본 모델과 비교한다.
소진 자료는 개발에 썼으므로 이 후보의 검증 자격을 주지 않는다. 결과: results/phase2/vacancy_free_dev.json
실행: PYTHONPATH=src python3 tools/phase2_vacancy_free_dev.py  (2코어 약 2분)"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.data import load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
NM = 1e9 * 60
VARIANTS = {"base": gk.weerts_full(), "vf": gk.weerts_full_vacancy_free(),
            "vf_si2h6": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True)}
# (실란 분압, 총압, 간격) -> 읽은 비고갈 성장 속도 중간값 [nm/min] (그림 9 순수 실란 103 Pa 는 48~55·27~32 의 중간)
HOL = {(102.8, 102.8, 15): 50.0, (102.8, 102.8, 5): 29.5, (22.1, 500, 15): 21.6, (22.1, 500, 5): 15.9, (47.5, 500, 15): 56.1,
       (47.5, 500, 5): 38.6, (47.5, 200, 15): 30.2, (47.5, 200, 5): 21.8}


def hol(c, prm):
    p, pt, sp = c
    feed = {"SiH4": 3000.0} if p == pt else {"SiH4": 3000.0, "N2": 3000.0 * (pt - p) / p}
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=pt, feed_sccm=feed, geometry=hl.geometry(sp), flow_reference=FlowReference.weerts_eq69(),
                       params=prm, nz=24, nr=8, lambda_n2=0.3)
    return float(r.wafer_growth_m_s[0] * NM)


def main():
    out = {"note": "개발용·소진 자료, 검증 아님", "holleman": {}, "weerts_tempress": {}}
    for n, prm in VARIANTS.items():
        out["holleman"][n] = {str(c): hol(c, prm) for c in HOL}
    out["holleman"]["data_read"] = {str(c): v for c, v in HOL.items()}
    P = {p.id: p for p in load_parameters()}
    q, z0 = float(P["weerts1996_tempress_sih4_flow"].value), float(P["weerts1996_tempress_first_wafer"].value)
    ds = yaml.safe_load(open(ROOT / "data/datasets/weerts1996_fig2.yaml"))["dataset"]["rows"]
    for T, p in [(850, 50), (900, 50), (950, 50), (900, 25)]:
        pts = [(z, g) for TT, pp, z, g in ds if TT == T and pp == p]
        e = {}
        for n, prm in VARIANTS.items():
            r = simulate_multi(temperature_K=float(T), pressure_Pa=float(p), feed_sccm={"SiH4": q}, geometry=TubeGeometry.weerts_tempress(),
                               flow_reference=FlowReference.weerts_eq69(), params=prm, nz=30, nr=12)
            rel = [(np.interp(z, z0 + r.wafer_z_m, r.wafer_growth_m_s * 1e9) - g) / g for z, g in pts]
            e[n] = {"mean_rel": float(np.mean(rel)), "max_abs_rel": float(np.max(np.abs(rel)))}
        out["weerts_tempress"][f"T{T}_P{p}"] = e
    (ROOT / "results/phase2/vacancy_free_dev.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for n in VARIANTS:
        d = out["holleman"][n]
        rel = [d[str(c)] / HOL[c] - 1 for c in HOL]
        print(n, "Holleman 8조건 평균 오차 %+.2f 절대평균 %.2f" % (np.mean(rel), np.mean(np.abs(rel))))


if __name__ == "__main__":
    main()
