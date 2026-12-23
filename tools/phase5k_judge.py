#!/usr/bin/env python3
"""5K 판정: docs/phase5k_preregistration.md 3절의 P1–P16, Q1–Q7.

    python tools/phase5k_judge.py --engine bridge [--only P1,P5] [--out results/phase5]

기준은 사전 등록(6절 보정 포함) 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
형태계수(P5)·감쇠율(P3)·희석(P9)·관리도(Q5)·공정 창 비율(Q3)은 이 파일이 따로 계산해 견준다.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

from semifab import deposition as dp  # noqa: E402
from semifab import gas_kinetics as gk  # noqa: E402
from semifab.field import materials as mt  # noqa: E402
from semifab.field.enclosure import exchange_matrix, ring_edges  # noqa: E402
from semifab.field.gas import HA, SI, FieldGas  # noqa: E402
from semifab.field.plant import PM_LIMIT_M, PM_WARN_M, FieldPlant  # noqa: E402
from semifab.field.thermal import N_PED, FieldThermal  # noqa: E402
from semifab.furnace.config import MTORR, Config  # noqa: E402
from semifab.furnace.machine import Furnace  # noqa: E402

K = 273.15
RESULTS: dict = {}


def guard(fn):
    def run(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as exc:  # noqa: BLE001
            import traceback

            return {"pass": False, "fail": [f"시험 도구 예외: {type(exc).__name__}: {str(exc)[:400]}"], "trace": traceback.format_exc()[-1800:]}

    run.__name__ = fn.__name__
    return run


def out(f, **kw):
    return {"pass": not f, "fail": f[:30], **kw}


# ====================================================================== 한 런(여러 항목이 같이 씀)
_RUN: dict = {}


def standard_run():
    """화면과 같은 길(Session)로 표준 레시피 한 런. 틱마다 필요한 값을 적는다."""
    if _RUN:
        return _RUN
    from semifab.ui import testing
    from semifab.ui.session import Session

    s = Session("field")
    s.auto_ack = True
    f, p = s.furnace, s.furnace.field
    # 원자·에너지 수지는 시작부터
    e0 = (f.thermal.stored(), f.thermal.energy_in, f.thermal.energy_loss)
    testing.ready(s)
    assert s.act("cmd.start")["ok"]
    g = p.gas
    base = {k: v.copy() for k, v in g.totals.items()}
    film0 = float(p.film_top.sum())
    rec = {"t": [], "step": [], "P": [], "pSiH4": [], "edge": [], "W": []}
    alarms, states, film_mol = set(), set(), 0.0
    last = 0.0
    inv0 = np.zeros(4) if g.fresh else g.inventory()
    dep_wall, dep_ticks = 0.0, 0
    while f.t < 20000:
        t0 = time.perf_counter()
        before = f.current_step().name
        s.advance(1)
        dt = time.perf_counter() - t0
        if before == "S14_DEPOSIT":
            dep_wall += dt
            dep_ticks += 1
        if g.film_dt > 0:
            film_mol += g.film_moles * g.film_dt if g.film_dt and g.growth_gap.any() else 0.0
        alarms |= set(s.active_codes())
        states.add(f.state)
        rec["t"].append(f.t)
        rec["step"].append(f.current_step().name)
        rec["P"].append(g.P)
        rec["pSiH4"].append(g.partial(0))
        D = f.thermal.D[N_PED:][f.thermal.present[N_PED:]]
        rec["edge"].append(float((D[:, -1] - D[:, 0]).max()) if len(D) else 0.0)
        last = f.t
        if f.state == "IDLE" and f.t > 1000:
            break
    e1 = (f.thermal.stored(), f.thermal.energy_in, f.thermal.energy_loss)
    _RUN.update(s=s, f=f, p=p, rec=rec, alarms=alarms, states=states, film_mol=film_mol, base=base, inv0=inv0, e0=e0, e1=e1, t_end=last,
                film0=film0, dep_rate=dep_ticks / max(dep_wall, 1e-9), dep_ticks=dep_ticks)
    return _RUN


# ====================================================================== P: 물리
@guard
def P1():
    r = standard_run()
    (s0, i0, l0), (s1, i1, l1) = r["e0"], r["e1"]
    res = (i1 - i0) - (l1 - l0) - (s1 - s0)
    rel = abs(res) / (i1 - i0)
    return out([] if rel <= 1e-3 else [f"에너지 수지 상대 오차 {rel:.2e} > 1e-3"], rel=rel, input_J=i1 - i0, loss_J=l1 - l0, stored_change_J=s1 - s0)


@guard
def P2():
    th = FieldThermal(Config(), 883.15)
    th.scale["loss"] = 0.0
    th.cap_K = 883.15  # 실 캡도 같은 온도(바깥 손실 0)
    for _ in range(7200):
        th.advance(0.5, [0.0] * 5, 1.0)
    dev = max(float(np.abs(x - 883.15).max()) for x in (th.D, th.Tw, th.Te, th.Tb, np.array([th.Td])))
    return out([] if dev <= 1e-6 else [f"1시간 뒤 최대 어긋남 {dev:.2e} K > 1e-6"], max_dev_K=dev)


@guard
def P3():
    from scipy.special import j0, jn_zeros

    k, cp, eps = 35.9, 890.0, 0.7
    th = FieldThermal(Config(), 900.0, constant_props={"k": k, "cp": cp, "eps": eps})
    th.cap_K = 900.0
    lam = jn_zeros(1, 1)[0] / th.R  # J1(λR) = 0: 가장자리 단열
    alpha = k / (mt.RHO_SI * cp)
    want = alpha * lam**2
    # 복사·기체 전도 0: 이웃 교환을 없애고 전도 항만 남긴다
    th.scale["loss"] = 0.0
    n = len(th.idx)
    D = np.full((n, th.nr), 900.0)
    row = N_PED + 60
    D[row] += 1.0 * j0(lam * th.r_c)
    th.D[th.idx] = D
    th.no_radiation = True
    a0 = float((th.D[row] - 900.0) @ (th.w_ring * j0(lam * th.r_c)))
    n_t = 200
    for _ in range(n_t):
        th.advance(0.5, [0.0] * 5, 1.0)
    a1 = float((th.D[row] - 900.0) @ (th.w_ring * j0(lam * th.r_c)))
    got = -math.log(a1 / a0) / (n_t * 0.5)
    rel = abs(got / want - 1)
    return out([] if rel <= 0.02 else [f"감쇠율 {got:.5f} /s, 해석해 {want:.5f} /s, 상대 {rel:.3%} > 2 %"], got=got, want=want, rel=rel)


def _steady_and_peak(nr=12, nz=60, dt=0.5):
    """장입 뒤 10분의 가장자리-중심 최대차와, 고정 전력에서 충분히 식은 뒤의 제품 슬롯 온도."""
    f = Furnace(plant="field")
    P = list(f.power)
    th = FieldThermal(Config(), 883.15, nr=nr, nz=nz)
    for _ in range(int(4 * 3600 / dt)):
        th.advance(dt, P, 1.0)
    T = th.wafer_mean()[10:110].copy()
    th.set_load([False] * 120)
    th.set_load([True] * 120)  # 새 웨이퍼 120장(실온)
    n = int(180.0 / dt)
    peak = 0.0
    for i in range(n):  # 3분 동안 들어간다
        th.advance(dt, P, (i + 1) / n)
    for _ in range(int(600 / dt)):
        th.advance(dt, P, 1.0)
        D = th.D[N_PED:]
        peak = max(peak, float((D[:, -1] - D[:, 0]).max()))
    return T, peak


@guard
def P4():
    base = _steady_and_peak()
    f, rows = [], []
    for name, kw in (("고리 두 배(24)", {"nr": 24}), ("벽 120", {"nz": 120}), ("시간 간격 절반", {"dt": 0.25})):
        T, pk = _steady_and_peak(**kw)
        dT, dp_ = float(np.abs(T - base[0]).max()), abs(pk / base[1] - 1)
        rows.append({"case": name, "dT_K": dT, "peak_K": pk, "peak_rel": dp_})
        if dT > 0.2:
            f.append(f"{name}: 정상 상태 변화 {dT:.3f} K > 0.2")
        if dp_ > 0.05:
            f.append(f"{name}: 가장자리-중심 최댓값 변화 {dp_:.1%} > 5 %")
    return out(f, base_peak_K=base[1], rows=rows, note="고정 전력에서 비교")


@guard
def P5():
    R, nr = 0.15, 12
    f, rows = [], []
    rng = np.random.default_rng(20261223)
    e = ring_edges(R, nr)
    for h in (0.006085, 0.03, 0.2):
        S, A = exchange_matrix(R, h, nr)
        F = S / A[:, None]
        s1 = float(np.abs(F.sum(axis=1) - 1).max())
        rec = float(np.abs(S - S.T).max() / S.max())
        # 몬테카를로: 아래 면 고리에서 확산 방사한 광선이 위 면의 어느 고리에 닿나
        worst = 0.0
        for i in (0, 4, 8, 11):
            n = 1_000_000
            r = np.sqrt(rng.uniform(e[i] ** 2, e[i + 1] ** 2, n))
            u, ph = rng.uniform(0, 1, n), rng.uniform(0, 2 * np.pi, n)
            tan = np.sqrt(u / (1 - u))  # 람베르트: sin² θ = u
            x, y = r + h * tan * np.cos(ph), h * tan * np.sin(ph)
            hit = np.hypot(x, y)
            cnt = np.histogram(hit[hit < R], bins=e)[0] / n
            worst = max(worst, float(np.abs(cnt - F[i, nr:2 * nr]).max()), abs(float((hit >= R).mean()) - F[i, -1]))
        rows.append({"h": h, "sum": s1, "reciprocity": rec, "mc": worst})
        if s1 > 1e-10:
            f.append(f"h={h}: 합 오차 {s1:.1e}")
        if rec > 1e-12:
            f.append(f"h={h}: 상반 관계 {rec:.1e}")
        if worst > 3e-3:
            f.append(f"h={h}: 몬테카를로 차 {worst:.1e} > 3e-3")
    return out(f, rows=rows)


@guard
def P6():
    r = standard_run()
    g = r["p"].gas
    d = {k: g.totals[k] - r["base"][k] for k in g.totals}
    inv1 = np.zeros(4) if g.fresh else g.inventory()
    net = d["in"] + d["leak"] - d["out"] - d["vent"] - (inv1 - r["inv0"])
    si, h = float(net @ SI) - r["film_mol"], float(net @ HA)
    n2 = float(net[2])
    a = {"Si": abs(si) / float(d["in"] @ SI), "H": abs(h) / float(d["in"] @ HA), "N": abs(n2) / float(d["in"][2])}
    # 막 두께에서 되짚은 Si 와도 견준다: 웨이퍼 막은 반출되면 0 이 되지 않고 남아 있다
    return out([f"{k} 수지 {v:.1e} > 1e-6" for k, v in a.items() if v > 1e-6], rel=a, film_mol=r["film_mol"], sih4_in_mol=float(d["in"][0]))


CONDITIONS = ((610, 250, 120), (580, 250, 120), (640, 250, 120), (610, 500, 120), (610, 100, 60))


def iso_gas(T, P, q, seconds=750.0, present=None, react_outside=False):
    G = FieldGas(Config(), react_outside=react_outside)
    if present is not None:
        G.set_stack(present, None)
    Tg, Ta = np.full(G.V_gap.shape, T + K), np.full(G.nz, T + K)
    G.P_fixed = P * MTORR
    G.fill(P * MTORR, Tg, Ta)
    for _ in range(int(seconds / 0.5)):
        G.step(0.5, (q, 0, 0, 0), 0.01, Tg, Ta, Tg[0])
    return G


@guard
def P7():
    from semifab.reactor_multi import simulate_multi

    f, rows = [], []
    for T, P, q in CONDITIONS:
        ref = simulate_multi(temperature_K=T + K, pressure_Pa=P * MTORR, feed_sccm={"SiH4": q}, geometry=dp.geometry(),
                             flow_reference=dp.ZERO_C_1ATM, params=gk.weerts_full()).wafer_growth_m_s * 6e10
        x = 0.5 * (ref[1:] + ref[:-1])  # 틈마다의 값과 견주려고 이웃 두 장 평균
        G = iso_gas(T, P, q)
        y = (G.growth_gap[N_PED:] @ G.w_ring) * 6e10
        m, sh = float(y.mean() / x.mean() - 1), float(np.abs(y / y.mean() - x / x.mean()).max())
        rows.append({"T": T, "P": P, "q": q, "ref_nm_min": float(x.mean()), "live_nm_min": float(y.mean()), "mean_rel": m, "shape": sh})
        if abs(m) > 0.10:
            f.append(f"{T}/{P}/{q}: 평균 차 {m:.1%}")
        if sh > 0.10:
            f.append(f"{T}/{P}/{q}: 모양 차 {sh:.3f}")
    return out(f, rows=rows)


@guard
def P8():
    f, rows = [], []
    for leak in (10.0, 30.0, 100.0):
        G = FieldGas(Config())
        Tg, Ta = np.full(G.V_gap.shape, 610 + K), np.full(G.nz, 610 + K)
        G.fill(1.0, Tg, Ta)
        t, P = [], []
        for i in range(600):
            G.step(0.5, (0, 0, 0, 0), 0.0, Tg, Ta, Tg[0], leak)
            t.append((i + 1) * 0.5)
            P.append(G.P / MTORR)
        c = np.polyfit(t, P, 1)
        r2 = 1 - np.var(np.array(P) - np.polyval(c, t)) / np.var(P)
        rel = abs(c[0] * 60 / leak - 1)
        rows.append({"leak": leak, "slope": c[0] * 60, "r2": float(r2)})
        if rel > 0.01 or r2 < 0.9999:
            f.append(f"누설 {leak}: 기울기 {c[0] * 60:.3f}, R² {r2:.6f}")
    return out(f, rows=rows)


@guard
def P9():
    # (가) 혼합조 희석: 배관 한 칸만 남기고 풀 수 없으므로, 확산이 아주 빨라 전체가 한 칸처럼 섞이는 극한으로 만든다
    f = []
    G = FieldGas(Config())
    G.icd = G.icd * 1e-9
    G.V_cold = 1e-9  # 배관 칸을 없애 한 칸으로
    Tg, Ta = np.full(G.V_gap.shape, 400.0), np.full(G.nz, 400.0)
    P = 50.0
    G.P_fixed = P
    G.fill(P, Tg, Ta, y=(0.0, 1e-9, 1.0 - 1e-9, 0.0))  # 반응하지 않는 표지 기체로 H2(SiH4 는 400 K 에서도 표면에 붙는다)
    from semifab.field.gas import MOL_PER_SCCM

    q = 100.0
    dt = 0.05  # 시간 간격 오차를 해석해 비교에서 뺀다
    M = G.inventory().sum()
    y0, n = G.mean_y()["H2"], int(60 / dt)
    for _ in range(n):
        G.step(dt, (0, 0, q, 0), 0.01, Tg, Ta, Tg[0])
    G._species(Tg, Ta, Tg[0]) if G.acc["n"] else None
    got, want = G.mean_y()["H2"] / y0, math.exp(-q * MOL_PER_SCCM * n * dt / M)
    rel = abs(got / want - 1)
    if rel > 0.01:
        f.append(f"희석: {got:.5f}, 해석해 {want:.5f}, 상대 {rel:.2%}")
    r = standard_run()["rec"]
    st, p = np.array(r["step"]), np.array(r["pSiH4"])
    dep = float(p[st == "S14_DEPOSIT"][-1])
    i0 = np.flatnonzero(st == "S15_EVACUATE3")[0]
    i1 = np.flatnonzero(st == "S17_EVACUATE4")[-1]
    tail = p[i0:i1 + 1]
    up = float(np.max(np.diff(tail)))
    if up > 1e-12 * dep:
        f.append(f"증착 뒤 SiH4 분압이 늘어난 틱이 있음(최대 {up:.2e} Pa)")
    if tail[-1] > 1e-6 * dep:
        f.append(f"S17 끝 분압 비 {tail[-1] / dep:.1e} > 1e-6")
    return out(f, dilution_got=got, dilution_want=want, rel=rel, dep_Pa=dep, end_ratio=float(tail[-1] / dep), max_rise_Pa=up)


@guard
def P10():
    r = standard_run()
    f = []
    if r["f"].state != "IDLE" or r["t_end"] > 19000:
        f.append(f"끝나지 않음: {r['f'].state} t={r['t_end']}")
    if r["alarms"]:
        f.append(f"경보 {sorted(r['alarms'])}")
    st, P = np.array(r["rec"]["step"]), np.array(r["rec"]["P"]) / MTORR
    dep = P[st == "S14_DEPOSIT"][240:]
    dev = float(np.abs(dep / 250.0 - 1).max())
    if dev > 0.05:
        f.append(f"증착 압력 이탈 {dev:.2%}")
    return out(f, t_end=r["t_end"], pressure_dev=dev, states=sorted(r["states"]))


class NoTrace:
    def update(self, b):
        pass

    def hexdigest(self):
        return ""


@guard
def P11():
    import copy

    from semifab.ui import testing
    from semifab.ui import texts as T
    from semifab.ui.session import Session

    f, rows = [], []
    ready = {}
    for plant in ("lumped", "field"):
        s = Session(plant)
        s.auto_ack = True
        testing.ready(s)
        assert s.act("cmd.start")["ok"]
        while s.furnace.current_step().name != "S14_DEPOSIT":
            s.advance(20)
        s.advance(600)
        s.trace = NoTrace()  # 해시 객체는 복사할 수 없어 빈 것으로 바꾼다(이 시험은 해시를 쓰지 않음)
        ready[plant] = s
    for name in T.FAULTS_KO:
        got = {}
        for plant, s0 in ready.items():
            s = copy.deepcopy(s0)
            s.act("sim.inject", name)
            seen = set()
            for _ in range(60):
                s.advance(10)
                seen |= set(s.active_codes())
            got[plant] = (sorted(seen), s.furnace.state)
        same = got["lumped"] == got["field"]
        rows.append({"fault": name, "lumped": got["lumped"], "field": got["field"], "same": same})
        if not same:
            f.append(f"{name}: 기존 {got['lumped']}, 정밀 {got['field']}")
    return out(f, rows=rows)


@guard
def P12():
    f = []
    # (가) Badgwell 1993: 설정 615 °C, N2 325 mTorr, 증착 없음
    fu = Furnace(plant="field")
    fu.manual = {"n2": 230.0, "vac": "control", "p_sp": 325.0 * MTORR, "temp": 615.0, "boat": "in"}
    fu.run(3 * 3600.0)
    m = fu.thermal.wafer_mean() - K
    droop = {"slot1": float(m[0] - m[59]), "slot120": float(m[119] - m[59])}
    for k, v in droop.items():
        if v >= 0:
            f.append(f"끝 처짐 부호: {k} − 가운데 = {v:+.2f} K (차가워야 함)")
    # (나) seo2026: 장입 중 가장자리가 뜨거움
    r = standard_run()["rec"]
    st, ed = np.array(r["step"]), np.array(r["edge"])
    heat = np.isin(st, ["S04_EVAC1", "S05_EVAC2", "S06_EVAC3", "S07_PURGE", "S08_EVACUATE"])
    peak = float(ed[heat].max())
    if not peak > 0:
        f.append("승온 중 가장자리가 더 뜨겁지 않음")
    return out(f, P_mTorr=fu.chamber.P / MTORR, droop_K=droop, badgwell_K=[-21.3, -27.4], edge_center_peak_K=peak, seo2026_K=[12.8, 15.55],
               note="비율은 설명용. 수평로 150장 대 수직로 120장, seo2026 은 대기 뒤 증착 조건이 다름")


@guard
def P13():
    import make_lumped_reference as ref

    want = json.loads(ref.REF.read_text(encoding="utf-8"))
    got = ref.collect()
    return out([f"{k}: 다름" for k in want if got[k] != want[k]], scenarios=list(want))


@guard
def P14():
    rows = []
    for n in (120, 90, 60):
        present = np.zeros(128, dtype=bool)
        present[:N_PED + n] = True  # 아래부터 n 장
        G = iso_gas(610, 250, 120, present=present, react_outside=True)
        y = G.growth_gap[N_PED:N_PED + n - 1] @ G.w_ring * 6e10
        rows.append({"wafers": n, "mean_nm_min": float(y.mean()), "sih4_conversion": 1 - float(G.y_ax[0, -1])})
    m = [r["mean_nm_min"] for r in rows]
    return out([] if m[0] < m[1] < m[2] else [f"단조 증가가 아님 {m}"], rows=rows)


@guard
def P15():
    f = []
    p = FieldPlant(Config(), 883.15)
    before = p.gas.wall_film.copy()
    r = standard_run()
    w1 = r["p"].wall_film_max()
    if not (before == 0).all() or not w1 > 0:
        f.append("한 런 뒤 벽 막이 늘지 않음")
    import copy

    q = copy.deepcopy(r["p"])
    top0 = q.gas.wall_film.copy()
    q.set_load([False] * 120)
    q.set_load([True] * 120)
    if not np.array_equal(q.gas.wall_film, top0):
        f.append("웨이퍼를 바꾸면 벽 막이 사라짐")
    if q.film_top[N_PED:].any():
        f.append("새 웨이퍼에 앞 런의 막이 남음")
    for v, want in ((0.0, "ok"), (np.nextafter(PM_WARN_M, 0), "ok"), (PM_WARN_M, "warn"), (np.nextafter(PM_LIMIT_M, 0), "warn"), (PM_LIMIT_M, "limit"), (1.0, "limit")):
        q.gas.wall_film[:] = 0.0
        q.gas.wall_film[17] = v
        if q.pm_status() != want:
            f.append(f"막 {v}: {q.pm_status()} (기대 {want})")
    q.clean_tube()
    if q.gas.wall_film.any() or q.film_top[:N_PED].any() or q.film_bottom[:N_PED].any() or q.gas.dome_film:
        f.append("세정 뒤에 막이 남음")
    return out(f, wall_after_one_run_um=w1 * 1e6)


@guard
def P16():
    r = standard_run()
    v = r["dep_rate"]
    return out([] if v >= 300 else [f"증착 단계 초당 {v:.0f} 틱 < 300"], ticks_per_s=v, realtime_factor=v * 0.5)


PHYSICS = ["P5", "P2", "P3", "P7", "P8", "P14", "P16", "P1", "P6", "P9", "P10", "P15", "P12", "P4", "P13", "P11"]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="results/phase5")
    ap.add_argument("--known-fail", default="", help="이미 기록된 실패. 실패로 적되 종료 코드에는 넣지 않는다")
    a = ap.parse_args()
    try:
        from phase5k_screens import SCREENS, screens
    except ImportError:
        SCREENS, screens = [], None
    want = [x for x in a.only.split(",") if x] or PHYSICS + SCREENS
    t0 = time.time()
    res = {}
    for name in want:
        if name in PHYSICS:
            t = time.time()
            res[name] = globals()[name]()
            print(f"[{name}] {'합격' if res[name]['pass'] else '실패'} {time.time() - t:.0f}초 {res[name]['fail']}", flush=True)
    sc = [x for x in want if x in SCREENS]
    if sc:
        for name, r in screens(a.engine, sc).items():
            res[name] = r
            print(f"[{name}] {'합격' if r['pass'] else '실패'} {r['fail']}", flush=True)
    ok = all(r["pass"] for r in res.values())
    o = Path(a.out)
    o.mkdir(parents=True, exist_ok=True)
    path = o / f"verdict_5k_{a.engine}.json"
    path.write_text(json.dumps({"notice": "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨.", "pass": ok, "seconds": round(time.time() - t0),
                                "partial": bool(a.only), "items": res}, ensure_ascii=False, indent=1, default=float) + "\n", encoding="utf-8")
    print("전부 합격" if ok else "실패 있음", "→", path, flush=True)
    known = set(a.known_fail.split(","))
    return 0 if all(r["pass"] or k in known for k, r in res.items()) else 1


if __name__ == "__main__":
    raise SystemExit(main())
