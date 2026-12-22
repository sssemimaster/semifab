#!/usr/bin/env python3
"""5J-1 판정: docs/phase5j1_preregistration.md 2절의 J1–J12(+보정 8의 J13), NO_ENGINE_EFFECT, ERRORS.

    python tools/phase5j1_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록(5절 보정 포함) 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다. 판정은 1회.
브리지 방식: 판정 프로그램의 엔진이 페이지가 읽는 엔진 그 자체다.
계측 지점표·자연 스플라인·균일도 식은 이 파일이 따로 가진 사본이며 semifab.wafer_temperature 의 것을 가져다 쓰지 않는다.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
import types
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402
import phase5f_judge as F  # noqa: E402
import phase5h_judge as H  # noqa: E402
from semifab import deposition as dp  # noqa: E402
from semifab import wafer_temperature as wt  # noqa: E402
from semifab.ui import api, testing  # noqa: E402

BANNER = H.BANNER
PHONE, LAPTOP, DESKTOP = (390, 844), (1366, 768), (1920, 1200)
guard, jd = F.guard, F.jd
K = 273.15
PITCH = dp.geometry().wafer_pitch_m
LP = wt.LayerParams(pitch_m=PITCH)
ZONES = {
    "a_isothermal_610": (883.15,) * 5,
    "b_offsets": tuple(883.15 + d for d in (5.0, 2.5, 0.0, -2.5, -5.0)),
    "c_U_plus20": (903.15, 883.15, 883.15, 883.15, 883.15),
}
BANDS = "반응기 간 규모 띠 −33 %…+38 %"


def progress(name, ok, t0):
    print("[진행]", name, "합격" if ok else "실패", round(time.time() - t0), "초", flush=True)


def eng():
    return api._engine()


# ====================================================================== J1
@guard
def j1() -> dict:
    f, rows = [], []
    for name, z in ZONES.items():
        for fe in (0.0, 0.5):
            a = wt.solve_axial(z, wt.LayerParams(f_end=fe, pitch_m=PITCH))
            net = abs(float(a.band_gain_W.sum() + a.cap_gain_W.sum()))
            den = max(float(np.abs(a.band_gain_W).sum()), 1.0)  # 보정 4: 분모 바닥 1 W (등온이면 허용 절댓값 1e-8 W)
            rows.append({"zones": name, "f_end": fe, "rel": net / den, "net_W": net, "band_abs_W": den})
            if net > 1e-8 * den:
                f.append(f"{name}, f_end={fe}: 순 열량 {net:.3e} W > 1e-8 × {den:.3e}")
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== J2
@guard
def j2() -> dict:
    f = []
    fld = wt.solve_field(ZONES["a_isothermal_610"], wt.LayerParams(f_end=0.0, pitch_m=PITCH))
    dT = float(np.abs(fld.wafer_T_K - 883.15).max())
    th = float(np.abs(fld.theta_K).max())
    if dT > 1e-6:
        f.append(f"등온·f_end=0 에서 웨이퍼-관 온도 차 최대 {dT:.3e} K > 1e-6")
    if th > 1e-6:
        f.append(f"등온·f_end=0 에서 ΔT(z,r) 최대 {th:.3e} K > 1e-6")
    rep = wt.solve_field(ZONES["a_isothermal_610"], LP)
    return {"pass": not f, "fail": f, "max_T_diff_K": dT, "max_theta_K": th,
            "report_f_end_0.5": {"slot1_minus_slot60_K": float(rep.wafer_T_K[0] - rep.wafer_T_K[59]),
                                 "slot120_minus_slot60_K": float(rep.wafer_T_K[-1] - rep.wafer_T_K[59])}}


# ====================================================================== J3
@guard
def j3() -> dict:
    f, info = [], {}
    # (a) 최대 원리
    for name, z in ZONES.items():
        for fe in (0.0, 0.5):
            a = wt.solve_axial(z, wt.LayerParams(f_end=fe, pitch_m=PITCH))
            lo = min(float(a.T_tube_K.min()), *a.cap_K)
            hi = max(float(a.T_tube_K.max()), *a.cap_K)
            if a.T_K.min() < lo - 1e-9 or a.T_K.max() > hi + 1e-9:
                f.append(f"(a) {name} f_end={fe}: 웨이퍼 온도 {a.T_K.min():.6f}…{a.T_K.max():.6f} 가 [{lo:.6f}, {hi:.6f}] 밖")
    # (b) C +10 K, (c) L +10 K
    base = np.array(ZONES["b_offsets"])
    t0 = wt.solve_axial(base, LP).T_K
    up_c = base.copy(); up_c[2] += 10.0
    dc = wt.solve_axial(up_c, LP).T_K - t0
    info["C_plus10"] = {"min": float(dc.min()), "max": float(dc.max())}
    if dc.min() < -1e-9:
        f.append(f"(b) 구역 C +10 K 에서 줄어든 슬롯이 있음: 최소 {dc.min():.3e}")
    if dc.max() > 10.0 + 1e-6:
        f.append(f"(b) 증가량 최대 {dc.max():.6f} K > 10 K")
    up_l = base.copy(); up_l[4] += 10.0
    dl = wt.solve_axial(up_l, LP).T_K - t0
    info["L_plus10"] = {"slot12": float(dl[11]), "slot108": float(dl[107])}
    if not dl[11] > dl[107]:
        f.append(f"(c) 구역 L +10 K: 슬롯 12 증가 {dl[11]:.4e} 가 슬롯 108 증가 {dl[107]:.4e} 보다 크지 않음")
    return {"pass": not f, "fail": f, "info": info}


# ====================================================================== J4
def own_mean_theta(rc, th, R):
    vol = rc * (R / len(rc))
    return float((th * vol).sum() / vol.sum())


@guard
def j4() -> dict:
    f, worst, checked = [], 0.0, 0
    for name in ("a_isothermal_610", "c_U_plus20"):
        fld = wt.solve_field(ZONES[name], LP)
        ax = fld.axial
        for i in range(wt.SLOTS):
            q, h = float(ax.band_gain_W[i]), float(ax.neighbor_conductance_W_K[i])
            r, th = wt.solve_radial(q, h, LP)
            an = wt.radial_analytic(r, q, h, LP)
            amp = float(np.abs(an).max())
            if amp <= 1e-6:
                continue
            checked += 1
            err = float(np.abs(th - an).max()) / amp
            worst = max(worst, err)
            if err > 1e-3:
                f.append(f"{name} 슬롯 {i + 1}: 해석해와 상대 오차 {err:.3e} > 1e-3")
            # 열량: 가장자리로 들어온 열량 = 면으로 나간 열량 (면 나감 = ∫(H'θ + Q/(πR²)) dA)
            R = LP.wafer_radius_m
            vol = r * (R / len(r)) * 2.0 * math.pi
            loss = float(((h / (math.pi * R * R)) * th * vol).sum() + q / (math.pi * R * R) * vol.sum())
            if abs(loss - q) > 1e-6 * abs(q):
                f.append(f"{name} 슬롯 {i + 1}: 열량 차이 상대 {abs(loss - q) / abs(q):.3e} > 1e-6")
    return {"pass": not f, "fail": f[:20], "worst_rel_err": worst, "slots_checked": checked}


# ====================================================================== J5
BADGWELL = [(1, 591.4), (6, 606.6), (13, 610.5), (26, 611.8), (76, 612.7), (126, 611.6), (138, 608.9), (148, 597.7), (150, 585.3)]


@guard
def j5() -> dict:
    f = []
    fld = wt.solve_field((615.0 + K,) * 5, LP)
    T = fld.wafer_T_K - K
    rows = []
    for k, meas in BADGWELL:
        slot = int(round(1 + (k - 1) * 119 / 149))
        rows.append({"badgwell_slot": k, "model_slot": slot, "measured_C": meas, "model_C": round(float(T[slot - 1]), 3),
                     "measured_minus_center": round(meas - 612.7, 2), "model_minus_center": round(float(T[slot - 1] - T[round(1 + 75 * 119 / 149) - 1]), 3)})
    mid = T[round(1 + 75 * 119 / 149) - 1]
    if not (T[0] < mid and T[-1] < mid):
        f.append("양 끝 슬롯이 중앙보다 낮지 않음(부호)")
    d1, d150 = float(T[0] - mid), float(T[-1] - mid)
    return {"pass": not f, "fail": f, "rows": rows,
            "droop_model_slot1_K": d1, "droop_model_slot120_K": d150, "droop_measured_slot1_K": -21.3, "droop_measured_slot150_K": -27.4,
            "ratio_model_over_measured_slot1": d1 / -21.3, "ratio_model_over_measured_slot150": d150 / -27.4,
            "note": "설명 비교, 검증 아님. 수평로·150장·615 °C 측정과 수직로·120장 모델은 조건이 다르다. 합불은 부호만."}


# ====================================================================== J6
def load_old_dp():
    """5J 이전(병합 8021756) 증착 엔진 원문 사본. CI 에서는 git 기록이 없을 수 있어 파일로 둔다(내용은 그 커밋의 원문 그대로)."""
    src = (ROOT / "tools" / "reference" / "deposition_before_5j.py").read_text(encoding="utf-8")
    mod = types.ModuleType("dp_old_main")
    sys.modules["dp_old_main"] = mod
    exec(compile(src, "deposition_before_5j.py", "exec"), mod.__dict__)  # noqa: S102
    return mod


def conds():
    z0 = (883.15,) * 5
    z1 = (893.15, 883.15, 883.15, 883.15, 883.15)
    return {"c1_uniform_33Pa": (z0, 33.33, 120.0, 0.0), "c2_U_plus10": (z1, 33.33, 120.0, 0.0), "c3_66Pa": (z0, 66.66, 80.0, 0.0)}


@guard
def j6() -> dict:
    f, rows = [], {}
    old = load_old_dp()
    for name, (z, p, q, n2) in conds().items():
        new = dp.solve(dp.bucket(dp.Condition(z, p, q, n2)))
        ref = old.solve(old.bucket(old.Condition(z, p, q, n2)))
        same = bool(np.array_equal(new.wafer_growth_m_s, ref.wafer_growth_m_s) and np.array_equal(new.profile_m_s, ref.profile_m_s)
                    and np.array_equal(new.growth_cells_m_s, ref.growth_cells_m_s))
        rows[name] = {"bit_identical": same}
        if not same:
            f.append(f"{name}: 끔 상태가 5J 이전 엔진과 비트 단위로 같지 않음")
    # 켜짐 + 등온 + f_end=0 → 기존과 상대 차이 ≤ 1e-6
    c = dp.bucket(dp.Condition((883.15,) * 5, 33.33, 120.0, 0.0))
    ref = old.solve(old.bucket(old.Condition((883.15,) * 5, 33.33, 120.0, 0.0)))
    on = dp.solve_layer(c, params=wt.LayerParams(f_end=0.0, pitch_m=PITCH))
    rel = float(np.max(np.abs(on.wafer_growth_m_s - ref.wafer_growth_m_s) / np.abs(ref.wafer_growth_m_s)))
    rows["layer_on_isothermal_f_end0_max_rel_diff"] = rel
    if rel > 1e-6:
        f.append(f"켜짐 + 등온 + f_end=0: 기존과 최대 상대 차이 {rel:.3e} > 1e-6")
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== J7 (판정 도구 자체 구현)
OWN_REL = {"9": [0.0] + [0.45] * 4 + [0.85] * 4, "49": [0.0] + [0.2] * 6 + [0.4] * 12 + [0.6] * 12 + [0.8] * 18}
OWN_PRODUCT = range(11, 111)


def natural_spline(x, y, xq):
    x, y, xq = np.asarray(x, float), np.asarray(y, float), np.asarray(xq, float)
    n = len(x)
    h = np.diff(x)
    A = np.zeros((n, n))
    b = np.zeros(n)
    A[0, 0] = A[-1, -1] = 1.0
    for i in range(1, n - 1):
        A[i, i - 1], A[i, i], A[i, i + 1] = h[i - 1], 2.0 * (h[i - 1] + h[i]), h[i]
        b[i] = 3.0 * ((y[i + 1] - y[i]) / h[i] - (y[i] - y[i - 1]) / h[i - 1])
    c = np.linalg.solve(A, b)
    out = np.empty_like(xq)
    for k, v in enumerate(xq):
        i = min(max(int(np.searchsorted(x, v, side="right")) - 1, 0), n - 2)
        d = v - x[i]
        bb = (y[i + 1] - y[i]) / h[i] - h[i] * (2.0 * c[i] + c[i + 1]) / 3.0
        dd = (c[i + 1] - c[i]) / (3.0 * h[i])
        out[k] = y[i] + bb * d + c[i] * d * d + dd * d ** 3
    return out


def own_uniformity(v):
    v = np.asarray(v, float)
    mean = v.mean()
    return {"range_pct": (v.max() - v.min()) / (v.max() + v.min()) * 100.0, "sigma_pct": math.sqrt(((v - mean) ** 2).mean()) / mean * 100.0, "mean": float(mean)}


def own_vm(prof, r_mm, thick):
    reff = 0.15 - 0.003
    out = {}
    for kind, rel in OWN_REL.items():
        rr = np.array(rel) * reff * 1000.0
        out[kind] = {s: own_uniformity(natural_spline(r_mm, prof[s - 1], rr)) for s in OWN_PRODUCT}
    out["w2w"] = own_uniformity([thick[s - 1] for s in OWN_PRODUCT])
    return out


@guard
def j7() -> dict:
    f, info = [], {}
    c = dp.bucket(dp.Condition((883.15,) * 5, 33.33, 120.0, 0.0))
    row = dp.solve(c)
    prof = row.profile_m_s * 1800.0 * 1e9
    thick = row.wafer_growth_m_s * 1800.0 * 1e9
    r_mm = row.r_m * 1000.0
    mine = own_vm(prof, r_mm, thick)
    vm = wt.virtual_metrology(prof, r_mm, thick)
    worst = 0.0
    for kind in ("9", "49"):
        for s in OWN_PRODUCT:
            a, b = vm["sites"][kind]["per_slot"][s], mine[kind][s]
            for key in ("range_pct", "sigma_pct", "mean"):
                worst = max(worst, abs(a[key] - b[key]) / max(abs(b[key]), 1e-300))
    for key in ("range_pct", "sigma_pct", "mean"):
        worst = max(worst, abs(vm["wafer_to_wafer"][key] - mine["w2w"][key]) / max(abs(mine["w2w"][key]), 1e-300))
    info["worst_rel_diff"] = worst
    if worst > 1e-9:
        f.append(f"(a) 도구가 읽은 값과 판정 도구 자체 계산이 상대 {worst:.3e} 차이 > 1e-9")
    # (b) 더미를 바꿔도 같음, 제품 하나를 바꾸면 다름
    p2, t2 = prof.copy(), thick.copy()
    for s in list(range(1, 11)) + list(range(111, 121)):
        p2[s - 1] *= 1.7
        t2[s - 1] *= 1.7
    vm2 = wt.virtual_metrology(p2, r_mm, t2)
    if jd(vm2["sites"]) != jd(vm["sites"]) or jd(vm2["wafer_to_wafer"]) != jd(vm["wafer_to_wafer"]):
        f.append("(b) 더미 슬롯 값을 바꿨더니 제품 균일도가 달라짐")
    p3, t3 = prof.copy(), thick.copy()
    p3[39] *= 1.3
    t3[39] *= 1.3
    vm3 = wt.virtual_metrology(p3, r_mm, t3)
    if jd(vm3["wafer_to_wafer"]) == jd(vm["wafer_to_wafer"]) or jd(vm3["sites"]["9"]["per_slot"][40]) == jd(vm["sites"]["9"]["per_slot"][40]):
        f.append("(b) 제품 슬롯 값을 바꿨는데 결과가 같음")
    # (c) 보고
    info["report_9_vs_49_mean_range_pct"] = [vm["sites"]["9"]["mean_range_pct"], vm["sites"]["49"]["mean_range_pct"]]
    info["site_counts"] = [len(wt.site_radii_m("9")), len(wt.site_radii_m("49"))]
    if info["site_counts"] != [9, 49]:
        f.append(f"계측점 수가 9·49 가 아님: {info['site_counts']}")
    return {"pass": not f, "fail": f, "info": info}


# ====================================================================== J11
@guard
def j11() -> dict:
    f = []
    calls = []

    def spy(c, **kw):
        calls.append(c)
        return "stub"

    calc = dp.Calculator(spy)
    for t in (883.15, 883.20, 883.249):  # 0.2 K 묶음 안
        calc.row(dp.bucket(dp.Condition((t,) * 5, 33.33, 120.0, 0.0)))
    calc.row(dp.bucket(dp.Condition((883.15,) * 5, 33.33, 120.0, 0.0)))
    if len(calls) != 1:
        f.append(f"같은 묶음에서 계산이 {len(calls)}번 일어남(1번이어야 함)")
    t0 = time.time()
    wt.solve_field(ZONES["b_offsets"], LP)
    one = time.time() - t0
    t0 = time.time()
    wt.variant_range(ZONES["b_offsets"], LP)
    rng = time.time() - t0
    return {"pass": not f, "fail": f, "calls": len(calls), "report_seconds_one_field": round(one, 4), "report_seconds_variant_range": round(rng, 4)}


# ====================================================================== J13 (보정 8)
@guard
def j13() -> dict:
    f = []
    c = dp.bucket(dp.Condition((883.15,) * 5, 33.33, 120.0, 0.0))
    t0 = time.time()
    r48 = dp.solve_layer(c)
    s48 = time.time() - t0
    g = r48.wafer_growth_m_s * 1800.0 * 1e9
    prod = g[10:110]
    if prod.min() < 0.0:
        f.append(f"켜짐·등온 610 °C 에서 제품 슬롯 두께 최소 {prod.min():.4f} nm < 0")
    t0 = time.time()
    r96 = dp.solve_layer(c, nz=96)
    s96 = time.time() - t0
    g96 = r96.wafer_growth_m_s * 1800.0 * 1e9
    rel = np.abs(g96[10:110] - g[10:110]) / np.maximum(np.abs(g96[10:110]), 1e-12)
    return {"pass": not f, "fail": f, "report": {"min_all_slots_nm": float(g.min()), "min_product_nm": float(prod.min()), "dummy_negative_slots": [int(i + 1) for i in np.where(g < 0)[0]],
                                                 "nz48_vs_nz96_product_slot_rel_diff_max": float(rel.max()), "nz48_vs_nz96_rel_diff_median": float(np.median(rel)),
                                                 "seconds_nz48": round(s48, 1), "seconds_nz96": round(s96, 1)}}


# ====================================================================== J8 (화면 모델, 파이썬 쪽)
def feed(s, zone_T_K):
    """두께 워커가 받는 기록을 엔진 세션에 직접 넣는다(페이지가 읽는 그 세션)."""
    s.recorder.seconds.clear()
    s.recorder.out_of_scope = False
    s.recorder.add("증착", dp.Condition(tuple(zone_T_K), 33.33, 120.0, 0.0), 1800.0, 120)
    s.version += 1


def run_deposit_worker():
    p = api.call("deposit", "update", api.call("engine", "payload", {}))
    while p["done"] < p["total"]:
        p = api.call("deposit", "work", {})
    return p


@guard
def j8() -> dict:
    f, counts = [], {"rows": 0, "tables": 0, "charts": 0}
    api.call("engine", "reset")
    api.call("deposit", "reset")
    s = eng()
    testing.ready(s)
    feed(s, ZONES["b_offsets"])
    run_deposit_worker()  # 꺼짐
    off = api.call("deposit", "view", {"screen": "result", "slot": 61})
    if any(b.get("id", "").startswith("layer.") for b in off["blocks"]):
        f.append("꺼짐인데 웨이퍼 온도 패널이 있음")
    s.act("layer.toggle")
    run_deposit_worker()
    for slot in (61, 5):
        v = api.call("deposit", "view", {"screen": "result", "slot": slot})
        for b in v["blocks"]:
            if b["type"] == "kv":
                for r in b["rows"]:
                    rid = r["id"]
                    if rid.startswith("layer."):
                        counts["rows"] += 1
                        if not r.get("conf"):
                            f.append(f"슬롯 {slot} {rid}: 확신도 꼬리표 없음")
                        if "범위" not in r["value"]:
                            f.append(f"슬롯 {slot} {rid}: 범위 없음 ({r['value']})")
                    elif rid.startswith("vm."):
                        counts["rows"] += 1
                        if not r.get("conf"):
                            f.append(f"슬롯 {slot} {rid}: 확신도 꼬리표 없음")
                        if BANDS not in r["value"]:
                            f.append(f"슬롯 {slot} {rid}: 규모 띠 없음 ({r['value']})")
            elif b["type"] == "table" and b["id"] == "vm.table9":
                counts["tables"] += 1
                for rw in b["rows"]:
                    if BANDS not in rw[-1] or "[" not in rw[-1]:
                        f.append(f"슬롯 {slot} vm.table9: 꼬리표·범위 없음 ({rw[-1]})")
            elif b["type"] == "chart" and b["id"].startswith("layer."):
                counts["charts"] += 1
                if not b.get("conf"):
                    f.append(f"슬롯 {slot} {b['id']}: 차트 확신도 없음")
    if counts["rows"] < 20:
        f.append(f"새 값 행이 너무 적음({counts['rows']}): 패널이 안 나옴?")
    # 장면 상태
    st = api.call("engine", "scene_state", {})
    w = st.get("wafer_T")
    if not w or "error" in w or not all(k in w for k in ("T_C", "T_min_C", "T_max_C", "tag")) or len(w["T_C"]) != 120:
        f.append(f"장면 상태 wafer_T 가 온전하지 않음: {str(w)[:200]}")
    s.act("layer.toggle")
    if api.call("engine", "scene_state", {}).get("wafer_T") is not None:
        f.append("꺼짐에서 wafer_T 가 None 이 아님")
    return {"pass": not f, "fail": f[:20], "counts": counts}


# ====================================================================== 브라우저 쪽
COLOR_SLOTS = [1, 3, 6, 11, 13, 37, 60, 85, 108, 114, 118, 120]
RES_LAYOUT_JS = """() => {
  const out = [];
  const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 1 && r.height > 1 && cs.display !== 'none' && cs.visibility !== 'hidden'; };
  const add = (id, e) => { const r = e.getBoundingClientRect(); out.push({ id, x: r.left, y: r.top, w: r.width, h: r.height }); };
  document.querySelectorAll('#screen [data-control="layer.toggle"]').forEach((e) => { if (vis(e)) add('button:layer.toggle', e); });
  document.querySelectorAll('#screen .block').forEach((e) => {
    const ids = (e.dataset.id ? [e.dataset.id] : []).concat([...e.querySelectorAll('[data-id]')].map((x) => x.dataset.id));
    const nid = ids.find((i) => /^(layer|vm)\\./.test(i));
    const hasToggle = !!e.querySelector('[data-control="layer.toggle"]');
    if ((nid || hasToggle) && vis(e)) add('block:' + (nid || 'layer.toggle'), e);
  });
  const de = document.documentElement;
  return { boxes: out, overflow: de.scrollWidth - de.clientWidth, text: document.getElementById('screen').innerText };
}"""


def overlaps(boxes):
    out = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if a["id"] == "button:layer.toggle" and b["id"] == "block:layer.toggle" or b["id"] == "button:layer.toggle" and a["id"] == "block:layer.toggle":
                continue
            w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if w > 0 and h > 0 and w * h > 4.0:
                out.append((a["id"], b["id"], round(w * h, 1)))
    return out


def wait_dep(pg, timeout=900_000):
    pg.wait_for_function("(()=>{const d=__test.depStatus(); return d && d.total>0 && d.done===d.total;})()", timeout=timeout)


def engine_snapshot(s):
    snap = s.internals(False)
    snap.pop("version", None)
    return jd({"i": snap, "h": s.header()})


@guard
def j9(rig, texts) -> dict:
    """열 보기: 스위치 켜짐이면 웨이퍼 색이 엔진 값, 꺼짐이면 기존 보간."""
    f, info = [], {}
    api.call("engine", "reset")
    api.call("deposit", "reset")
    pg = H.open_page(rig, DESKTOP)
    s = eng()
    testing.ready(s)
    th = s.furnace.thermal
    hot = [883.15 + d for d in (5.0, 2.5, 0.0, -2.5, -5.0)]
    th.E[:], th.T[:], th.W[:] = [t + 20 for t in hot], hot[:], hot[:]
    H.sync(pg)
    pg.evaluate("(()=>{const S=__test.scene3d(); S.look.setMode('heat'); for(let i=0;i<70;i++) S.frame(1/60); S.render();})()")
    off = pg.evaluate("(()=>{const L=__test.scene3d().look; return {src:L.waferSource(), t:L.waferTempAt(60), u:L.waferUniform().use, heater:L.heatColor('heater.z3')};})()")
    info["off"] = off
    if off["src"] != "보간" or off["t"] is not None or off["u"] != 0:
        f.append(f"꺼짐인데 열 보기가 엔진 값을 씀: {off}")
    H.cmp_color("꺼짐: 히터 구역 3", off["heater"], hot[2] - K, f)
    s.act("layer.toggle")
    H.sync(pg)
    pg.evaluate("(()=>{const S=__test.scene3d(); S.look.setMode('heat'); for(let i=0;i<70;i++) S.frame(1/60); S.render();})()")
    st = api.call("engine", "scene_state", {})["wafer_T"]
    if not st or "T_C" not in st:
        f.append(f"켜짐인데 장면 상태에 wafer_T 없음: {str(st)[:200]}")
        pg2 = pg
    else:
        on = pg.evaluate("(()=>{const L=__test.scene3d().look; return {src:L.waferSource(), u:L.waferUniform(), colors:%s.map(n=>L.waferColorAt(n)), y1:L.slotWorldY(1), y120:L.slotWorldY(120), legend:(document.querySelector('.look-legend')||{}).innerText||''};})()" % json.dumps(COLOR_SLOTS))
        info["on"] = {"src": on["src"], "use": on["u"]["use"]}
        if on["src"] != "엔진" or on["u"]["use"] != 1:
            f.append(f"켜짐인데 열 보기가 엔진 값을 안 씀: {on['src']}, use={on['u']['use']}")
        worst = 0.0
        for n, hexc in zip(COLOR_SLOTS, on["colors"]):
            d = H.cmp_color(f"슬롯 {n}", hexc, st["T_C"][n - 1], f)
            worst = max(worst, d)
        info["worst_channel_diff_255"] = worst
        if max(abs(a - b) for a, b in zip(on["u"]["t"], st["T_C"])) > 1e-9:
            f.append("셰이더 온도표가 엔진 값과 다름")
        if abs(on["u"]["y"][0] - on["y1"]) > 1e-6 or abs(on["u"]["y"][1] - on["y120"]) > 1e-6:
            f.append(f"셰이더 슬롯 높이 {on['u']['y']} 가 슬롯 1·120 세계 높이 {on['y1']}, {on['y120']} 와 다름")
        if not on["y120"] > on["y1"]:
            f.append("슬롯 120 이 슬롯 1 보다 위가 아님")
        if "엔진 복사 계산값" not in on["legend"]:
            f.append("범례에 웨이퍼 색 출처 글이 없음")
        texts.append(on["legend"])
    pg.evaluate("(()=>{const S=__test.scene3d(); S.look.setMode('solid');})()")
    errs = list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
    rig.close_page(pg)
    s.act("layer.toggle")  # 다시 꺼짐
    return {"pass": not f, "fail": f[:20], "info": info, "errors": errs}


@guard
def j10_j12(rig, size, texts) -> dict:
    """결과 화면 패널: 단추 크기·겹침·가로 넘침 (J10), 조작 전후 엔진 상태 (J12)."""
    f, info = [], {}
    api.call("engine", "reset")
    api.call("deposit", "reset")
    pg = F.new_page(rig, size, "scene=0")
    s = eng()
    testing.ready(s)
    th = s.furnace.thermal
    hot = [883.15 + d for d in (5.0, 2.5, 0.0, -2.5, -5.0)]
    th.E[:], th.T[:], th.W[:] = [t + 20 for t in hot], hot[:], hot[:]
    feed(s, hot)
    before = engine_snapshot(s)
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.go('result')")
    pg.evaluate("__test.pushDeposit()")
    wait_dep(pg)
    pg.evaluate("__test.go('result')")
    pg.wait_for_selector('#screen [data-control="layer.toggle"]', timeout=120_000)
    lay0 = pg.evaluate(RES_LAYOUT_JS)
    info["off_boxes"] = len(lay0["boxes"])
    btn = [b for b in lay0["boxes"] if b["id"] == "button:layer.toggle"]
    if not btn:
        f.append("꺼짐: 스위치 단추가 안 보임")
    pg.click('#screen [data-control="layer.toggle"]', timeout=120_000)
    pg.evaluate("(async () => { await __test.refresh(); await __test.pushDeposit(); })()")
    wait_dep(pg)
    pg.evaluate("__test.go('result')")
    pg.wait_for_selector('#screen [data-id="layer.t.mid"]', timeout=900_000)
    lay = pg.evaluate(RES_LAYOUT_JS)
    info["on_boxes"] = len(lay["boxes"])
    ids = {b["id"] for b in lay["boxes"]}
    for need in ("button:layer.toggle", "block:layer.t.mid", "block:vm.wiw9", "block:layer.chart", "block:layer.radial", "block:vm.table9"):
        if need not in ids:
            f.append(f"켜짐: {need} 가 화면에 안 보임")
    for b in lay["boxes"]:
        if b["id"].startswith("button:") and b["h"] < 39.5:
            f.append(f"단추 {b['id']} 높이 {b['h']:.1f} < 40")
    for o in overlaps(lay["boxes"]):
        f.append(f"겹침 {o}")
    if lay["overflow"] > 0:
        f.append(f"가로 넘침 {lay['overflow']}")
    texts.append(lay["text"])
    # 스위치 켜짐에서도 엔진 값은 같음, 다시 끄면 처음과 같음
    mid = engine_snapshot(s)
    if mid != before:
        f.append("스위치 켜짐에서 히터·압력·유량·상태·경보 값이 달라짐(J12)")
    pg.click('#screen [data-control="layer.toggle"]', timeout=120_000)
    pg.evaluate("(async () => { await __test.refresh(); await __test.pushDeposit(); })()")
    pg.wait_for_function("!document.querySelector('#screen [data-id=\"layer.t.mid\"]')", timeout=300_000)
    after = engine_snapshot(s)
    if after != before:
        f.append("스위치를 켰다 껐더니 엔진 상태가 처음과 다름(J12)")
    if s.wafer_layer:
        f.append("스위치가 꺼지지 않음")
    errs = list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
    rig.close_page(pg)
    return {"pass": not f, "fail": f[:20], "info": info, "errors": errs}


@guard
def j10_text(texts) -> dict:
    bag = {}
    for t in texts:
        for w in J.latin_words(t):
            if not J.allowed(w):
                bag[w] = bag.get(w, 0) + 1
    return {"pass": not bag, "fail": [f"허용 목록 밖 영어: {bag}"] if bag else []}


@guard
def j10_static() -> dict:
    import re

    bad = []
    for p in (ROOT / "web").glob("*.js"):
        txt = p.read_text(encoding="utf-8")
        if re.search(r"5\.67\d*e-8|5\.670374|\bSIGMA\b|\*\*\s*4\b|Math\.pow\([^)]*,\s*4\s*\)", txt):
            bad.append(p.name)
    return {"pass": not bad, "fail": [f"물리 계산 흔적: {bad}"] if bad else []}


# ====================================================================== 본체
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5J-1", "items": {}}
    it = res["items"]
    t0 = time.time()
    for name, fn in (("J1", j1), ("J2", j2), ("J3", j3), ("J4", j4), ("J5", j5), ("J11", j11), ("J7", j7), ("J6", j6), ("J13", j13), ("J8", j8)):
        it[name] = fn()
        progress(name, it[name]["pass"], t0)
    rig = J.Rig(args.engine)
    errs, texts = [], []
    try:
        it["J9"] = j9(rig, texts)
        errs += it["J9"].get("errors", [])
        progress("J9", it["J9"]["pass"], t0)
        res10 = {}
        for nm, size in (("phone", PHONE), ("laptop", LAPTOP), ("desktop", DESKTOP)):
            res10[nm] = j10_j12(rig, size, texts)
            errs += res10[nm].get("errors", []) if isinstance(res10[nm], dict) else []
            progress("J10/J12 " + nm, res10[nm]["pass"], t0)
        t10 = j10_text(texts)
        st = j10_static()
        it["J10"] = {"pass": all(v["pass"] for v in res10.values()) and t10["pass"] and st["pass"],
                     "fail": [f"{k}: {x}" for k, v in res10.items() for x in v["fail"] if "(J12)" not in x] + t10["fail"] + st["fail"], "sizes": res10}
        j12f = [f"{k}: {x}" for k, v in res10.items() for x in v["fail"] if "(J12)" in x]
        it["J12"] = {"pass": not j12f, "fail": j12f}
        it["NO_ENGINE_EFFECT"] = it["J12"]
    finally:
        rig.close()
    it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = out / f"verdict_5j1_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:1800]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    print(BANNER)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
