"""조사 (판정 아님, spent 자료 사용): Holleman 1993 그림 10(N2 캐리어)을 원문이 적은 실제 유량 상한(총유량 < 1 slm)과 웨이퍼 앞 기상 반응으로 다시 돌린다.

기존 판정(`docs/phase2_preregistration_holleman1993_fig10.md`)은 비고갈 대용으로 SiH4 3000 sccm(N2 는 같은 몰분율 비율)을 썼다.
원문(p.2089)은 "500·1000 Pa 실험에서 총유량을 1 slm 아래로 유지"한다고 적고, 그림 4 설명은 500 Pa·40 Pa 실란 62 sccm(총유량 약 775 sccm),
1000 Pa·40 Pa 실란 40 sccm(약 1000 sccm)을 적는다. 그래서 총유량 500·1000 sccm 두 값으로 훑는다(실란 = 총유량 × p_SiH4/P_tot).
웨이퍼 앞 구간은 `phase2_investigate_holleman1993_upstream.py` 와 같은 방식(등온 빈 관, 벽 반응만)에 N2 를 넣었다. 길이 L_up 은 원문에 없어 훑는다.
모델·매개변수는 바꾸지 않는다. 결과는 [미규명 가설], 판정 아님. 중간 결과를 /tmp 에 캐시해 이어 돌릴 수 있다.
실행: PYTHONPATH=src python3 tools/phase2_holleman_fig10_realflow.py   (시간 예산 안에서 멈추고 다시 실행하면 이어 계산)
"""
import csv
import json
import sys
import time
from pathlib import Path

import numpy as np
from scipy.integrate import solve_ivp

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.data import load_datasets
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
CACHE = Path("/tmp/holleman_fig10_realflow_cache")
R = 8.314462618
NM_MIN = 1e9 * 60.0
REF = FlowReference.weerts_eq69()
PRM = gk.weerts_full()
LAM = 0.3
TOTAL_SCCM = (500.0, 1000.0)
L_UP_M = (0.0, 0.15, 0.30)
BUDGET_S = float(sys.argv[1]) if len(sys.argv) > 1 else 520.0


def upstream(p_sih4, p_tot, total_sccm, L):
    """웨이퍼 앞 등온 빈 관 끝의 몰 유량 [mol/s]: (6종, N2)."""
    T, A, P = hl.T_K, np.pi * hl.TUBE_RADIUS_M**2, 2.0 * np.pi * hl.TUBE_RADIUS_M
    Ftot0 = total_sccm * REF.mol_per_s_per_sccm
    F0 = np.zeros(7)
    F0[0] = Ftot0 * p_sih4 / p_tot
    F0[6] = Ftot0 - F0[0]
    if L == 0.0:
        return F0
    scale = Ftot0

    def rhs(z, f):
        F = np.clip(f * scale, 0.0, None)
        C = F / F.sum() * p_tot / (R * T)
        w = gk.homogeneous_production(T, C[:6], PRM, c_inert=C[6], lambda_inert=LAM)
        s = gk.surface_rates(T, C[:6], PRM).production
        out = np.zeros(7)
        out[:6] = (A * w + P * s) / scale
        return out

    sol = solve_ivp(rhs, (0.0, L), F0 / scale, method="Radau", rtol=1e-8, atol=1e-14)
    return np.clip(sol.y[:, -1] * scale, 0.0, None)


def first_wafer(cond, total_sccm, L):
    p, pt, sp = cond
    key = f"{p}_{pt}_{sp}_{total_sccm}_{L}"
    f = CACHE / (key + ".json")
    if f.exists():
        return json.loads(f.read_text())
    F = upstream(p, pt, total_sccm, L)
    feed = {s: float(F[i] / REF.mol_per_s_per_sccm) for i, s in enumerate(gk.SPECIES) if F[i] > 0}
    feed["N2"] = float(F[6] / REF.mol_per_s_per_sccm)
    try:
        res = simulate_multi(temperature_K=hl.T_K, pressure_Pa=pt, feed_sccm=feed, geometry=hl.geometry(sp), flow_reference=REF,
                             nz=24, nr=8, lambda_n2=LAM)
        out = {"ok": True, "w0": float(res.wafer_growth_m_s[0]) * NM_MIN, "sih4_left": float(F[0] / (total_sccm * REF.mol_per_s_per_sccm * p / pt)),
               "inter_frac": float(F[1:5].sum() / max(F[0:5].sum(), 1e-30))}
    except Exception as e:  # noqa: BLE001
        out = {"ok": False, "error": repr(e)[:160]}
    CACHE.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(out))
    return out


def main():
    ds = {d.id: d for d in load_datasets()}["holleman1993_fig10"]
    meas = {}
    for r in ds.rows:
        meas.setdefault((float(r[0]), float(r[1]), int(r[2])), []).append(float(r[4]))
    conds = sorted(meas, key=lambda c: (c[1], c[2], c[0]))
    t0 = time.time()
    todo = [(c, tot, L) for tot in TOTAL_SCCM for L in L_UP_M for c in conds]
    done = 0
    for c, tot, L in todo:
        if time.time() - t0 > BUDGET_S:
            break
        first_wafer(c, tot, L)
        done += 1
    missing = [(c, tot, L) for c, tot, L in todo if not (CACHE / f"{c[0]}_{c[1]}_{c[2]}_{tot}_{L}.json").exists()]
    print(f"이번 실행 계산 {done}건, 남은 {len(missing)}건 / 전체 {len(todo)}")
    if missing:
        return
    rows = []
    for tot in TOTAL_SCCM:
        for L in L_UP_M:
            errs = {5: [], 15: []}
            for c in conds:
                m = float(np.mean(meas[c]))
                g = first_wafer(c, tot, L)
                w = g["w0"] if g["ok"] else float("nan")
                rows.append(dict(total_sccm=tot, L_up_m=L, sih4_Pa=c[0], total_Pa=c[1], spacing_mm=c[2], meas=round(m, 2), model=round(w, 2),
                                 rel_err=round(w / m - 1, 3), sih4_left=round(g.get("sih4_left", float("nan")), 3),
                                 inter_frac=round(g.get("inter_frac", float("nan")), 3)))
                errs[c[2]].append(w / m - 1)
            print(f"총유량 {tot:5.0f} L_up {L:4.2f}: 평균 오차 5 mm {np.nanmean(errs[5]):+.2f}, 15 mm {np.nanmean(errs[15]):+.2f}, ±15 % 안 점(조건 {len(conds)}) "
                  f"{sum(abs(e) <= 0.15 for v in errs.values() for e in v)}")
    with open(OUT / "holleman1993_fig10_realflow_scan.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)


if __name__ == "__main__":
    main()
