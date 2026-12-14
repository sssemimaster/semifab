"""일관성 점검 (판정 아님): Weerts TEMPRESS Junior 실측에 입구 빈 관(첫 웨이퍼 앞 0.32 m)을 넣은 계산.

규칙: docs/phase2_preregistration_entrance_rule.md '규칙 확장'(원문이 적은 길이 사용, 길이 튜닝 없음).
- 길이 L_up = 첫 웨이퍼 위치 0.32 m (weerts1996_tempress_first_wafer, 혼합부 제외 표 값), 관 반지름은 TubeGeometry.weerts_tempress().
- 후보 6개(기본, Claassen, 중심, C1, V1, V2)에 똑같이 적용한다.
- 자료(weerts1996_fig2)는 이미 판정에 쓴 자료라서 이 결과는 검증이 아니라 일관성 점검이다.
출력: results/phase2/tempress_entrance_consistency.json
"""
import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
R_GAS = 8.314462618
REF = FlowReference.weerts_eq69()
Q_SCCM = 90.0
L_UP = 0.32
CONDITIONS = [(850.0, 50.0), (900.0, 50.0), (950.0, 50.0), (900.0, 25.0)]
CANDIDATES = {
    "기본": gk.weerts_full(),
    "Claassen": gk.weerts_full_kh_claassen(),
    "중심": gk.weerts_full_kh_center(),
    "C1": gk.weerts_full_c1_thermo(),
    "V1": gk.weerts_full_vacancy_free(),
    "V2": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True),
}
GEOM = TubeGeometry.weerts_tempress()


def upstream(prm, T, p, L):
    """빈 관 끝의 몰 유량 (6종), 순수 SiH4 공급."""
    R_t = GEOM.tube_radius_m
    A, P = np.pi * R_t**2, 2.0 * np.pi * R_t
    F0 = np.zeros(6)
    F0[0] = Q_SCCM * REF.mol_per_s_per_sccm
    if L == 0.0:
        return F0
    s = F0[0]

    def rhs(z, f):
        F = np.clip(f * s, 0.0, None)
        C = F / F.sum() * p / (R_GAS * T)
        return (A * gk.homogeneous_production(T, C, prm) + P * gk.surface_rates(T, C, prm).production) / s

    sol = solve_ivp(rhs, (0.0, L), F0 / s, method="Radau", rtol=1e-8, atol=1e-14)
    return np.clip(sol.y[:, -1] * s, 0.0, None)


def growth(prm, T, p, L):
    F = upstream(prm, T, p, L)
    feed = {s: float(F[i] / REF.mol_per_s_per_sccm) for i, s in enumerate(gk.SPECIES) if F[i] > 0}
    r = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm=feed, geometry=GEOM, flow_reference=REF, params=prm, nz=24, nr=8)
    return r.wafer_z_m + L_UP, r.wafer_growth_m_s * 1e9, float(F[0] / (Q_SCCM * REF.mol_per_s_per_sccm))


def main():
    ds = yaml.safe_load(open(ROOT / "data/datasets/weerts1996_fig2.yaml"))["dataset"]
    out = {"L_up_m": L_UP, "dataset": "weerts1996_fig2 (소진, 일관성 점검)", "cases": {}}
    for T, p in CONDITIONS:
        pts = [(z, g) for TT, pp, z, g in ds["rows"] if TT == T and pp == p]
        zm = np.array([z for z, _ in pts])
        gm = np.array([g for _, g in pts])
        entry = {}
        for name, prm in CANDIDATES.items():
            res = {}
            for tag, L in (("without", 0.0), ("with", L_UP)):
                z, g, sih4_left = growth(prm, T, p, L)
                mod = np.interp(zm, z, g)
                rel = (mod - gm) / gm
                res[tag] = {"mean_rel": float(rel.mean()), "max_abs_rel": float(np.abs(rel).max()),
                            "n_within_15": int((np.abs(rel) <= 0.15).sum()), "n": int(len(rel)), "sih4_fraction_left_at_wafer": sih4_left}
            entry[name] = res
        out["cases"][f"T{T:.0f}_P{p:.0f}"] = entry
        print(f"T={T} p={p} 완료", flush=True)
    (ROOT / "results/phase2/tempress_entrance_consistency.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n")
    for c, e in out["cases"].items():
        for n, r in e.items():
            w, v = r["without"], r["with"]
            print(f"{c:10s} {n:8s} 없음 평균 {w['mean_rel']:+.3f} 최대 {w['max_abs_rel']:.3f} ({w['n_within_15']}/{w['n']}) | 있음 평균 {v['mean_rel']:+.3f} 최대 {v['max_abs_rel']:.3f} ({v['n_within_15']}/{v['n']}) SiH4남음 {v['sih4_fraction_left_at_wafer']:.3f}")


if __name__ == "__main__":
    main()
