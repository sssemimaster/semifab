"""소진 자료 전체에 대한 표면 구조 재적합과 출처별 교차 시험 (사전 등록: docs/phase2_preregistration_cross_source_refit.md).

독립 검증이 아니다. 보고 이름은 '교차 출처 일관성'. 결과를 판정·채택에 쓰지 않는다.
실행: PYTHONPATH=src python3 tools/phase2_cross_source_refit.py
"""
from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml
from scipy.optimize import least_squares

from semifab import gas_kinetics as gk

R = 8.314462618
T0 = 898.15
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/phase2/cross_source_refit.json"
BASE = gk.weerts_full()
KH0 = float(BASE.KH(T0))
SOURCES = ["claassen", "holleman", "vdbrekel", "weerts"]


def rows(name):
    return yaml.safe_load((ROOT / f"data/datasets/{name}.yaml").read_text())["dataset"]["rows"]


def make_rate(f, E5, s, dHH):
    ah = KH0 * s * np.exp(dHH / (R * T0))

    def rate(T, pS, pH=0.0):
        p = replace(BASE, k5=BASE.k5 * f * np.exp(-E5 / R * (1 / T - 1 / T0)), AH=ah, dHH=dHH)
        C = np.zeros(6)
        C[0] = pS / (R * T)
        C[5] = pH / (R * T)
        return float(gk.surface_rates(T, C, p).si_growth)

    return rate


def ea(rate, pS, tc, pH=0.0):
    T = np.array(tc, dtype=float) + 273.15
    return float(-R * np.polyfit(1 / T, np.log([rate(t, pS, pH) for t in T]), 1)[0] / 1e3)


# ---------- 자료에서 목표량 만들기 (규모 무관) ----------
def build_targets():
    f5n, f5h, f6 = rows("claassen1982_fig5_n2"), rows("claassen1982_fig5_h2"), rows("claassen1982_fig6")
    f7, f8 = rows("claassen1982_fig7_h2"), rows("claassen1982_fig8_n2")
    t = {s: [] for s in SOURCES}
    # Claassen: 그림 8 N2 0.51 Pa E_a
    r = [x for x in f8 if x[1] == 0.51]
    x = 1 / (np.array([a[2] for a in r]) + 273.15)
    ea51 = float(-R * np.polyfit(x, np.log([a[3] for a in r]), 1)[0] / 1e3)
    t["claassen"].append(("ea_n2_0.51", ea51))
    # 그림 5 N2 모양
    ref = [a for a in f5n if a[1] == 0.73][0][2]
    for a in f5n[:6]:
        if a[1] != 0.73:
            t["claassen"].append(("shape_n2", (a[1], a[2] / ref)))
    # 그림 7 H2 E_a
    for pS, g in ((0.41, 153.0), (0.82, 162.0), (3.3, 178.0)):
        rr = [a for a in f7 if abs(a[1] - pS) < 0.02]
        r2 = [a for a in rr]
        x = 1 / (np.array([a[2] for a in r2]) + 273.15)
        g_data = float(-R * np.polyfit(x, np.log([a[3] for a in r2]), 1)[0] / 1e3)
        t["claassen"].append(("ea_h2", (pS, [a[2] for a in r2], g_data)))
    # 그림 6
    g0 = f6[0][2]
    for a in f6[1:]:
        t["claassen"].append(("fig6", (a[1], a[2] / g0)))
    # 그림 5 H2/N2
    lp = np.log([a[1] for a in f5n[:6]])
    lg = np.log([a[2] for a in f5n[:6]])
    for a in f5h[:6]:
        if f5n[0][1] <= a[1] <= f5n[5][1]:
            t["claassen"].append(("h2_over_n2", (a[1], a[2] / float(np.exp(np.interp(np.log(a[1]), lp, lg))))))
    # Holleman 그림 7
    h7 = rows("holleman1993_fig7")
    d100 = {a[0]: a[2] for a in h7 if a[1] == 100}
    for Tc in (650, 675, 700):
        t["holleman"].append(("dT_ratio", (Tc, d100[Tc] / d100[625])))
    for a in h7:
        if a[0] == 625 and a[1] in (25, 50, 150):
            t["holleman"].append(("dH_shape", (a[1], a[2] / d100[625])))
    h5 = [a for a in rows("holleman1993_fig5_region1") if a[1] == 0]
    r2 = np.mean([a[2] for a in h5 if a[0] == 2.0])
    pts = {}
    for a in h5:
        pts.setdefault(a[0], []).append(a[2])
    for p_, v in pts.items():
        if p_ != 2.0:
            t["holleman"].append(("shape_h5", (p_, float(np.mean(v)) / float(r2))))
    # van den Brekel 그림 5 포화 영역
    hh, nn = rows("vandenbrekel1981_fig5_h2"), rows("vandenbrekel1981_fig5_n2")
    for a, b in zip(hh, nn):
        if a[3] == 1:
            t["vdbrekel"].append(("vdb", a[2] / b[2]))
    # Weerts 3.6
    for ps in (25 * 2.6 / 6.3, 50 * 2.6 / 6.3):
        t["weerts"].append(("weerts", (ps, 1.20)))
    return t


TARGETS = build_targets()


def residuals(rate, source):
    out = []
    for kind, v in TARGETS[source]:
        if kind == "ea_n2_0.51":
            out.append(np.log(ea(rate, 0.51, [550, 575, 600, 625]) / v))
        elif kind == "shape_n2":
            p_, tgt = v
            out.append(np.log(rate(T0, p_) / rate(T0, 0.73) / tgt))
        elif kind == "ea_h2":
            pS, tcs, tgt = v
            out.append(np.log(ea(rate, pS, tcs, 70 - pS) / tgt))
        elif kind == "fig6":
            X, tgt = v
            out.append(np.log(rate(T0, 0.41, 70 * X) / rate(T0, 0.41, 0.0) / tgt))
        elif kind == "h2_over_n2":
            p_, tgt = v
            out.append(np.log(rate(T0, p_, 70 - p_) / rate(T0, p_, 0.0) / tgt))
        elif kind == "dT_ratio":
            Tc, tgt = v

            def d(Tk):
                return 1 / rate(Tk, 5.0, 100.0) - 1 / rate(Tk, 5.0, 0.0)

            out.append(np.log(d(Tc + 273.15) / d(898.15) / tgt))
        elif kind == "dH_shape":
            ph, tgt = v

            def d(pH):
                return 1 / rate(898.15, 5.0, pH) - 1 / rate(898.15, 5.0, 0.0)

            out.append(np.log(d(ph) / d(100.0) / tgt))
        elif kind == "shape_h5":
            p_, tgt = v
            out.append(np.log(rate(898.15, p_) / rate(898.15, 2.0) / tgt))
        elif kind == "vdb":
            pS = 0.05 * 133.322368
            out.append(np.log(rate(898.15, pS, 0.45 * 133.322368) / rate(898.15, pS, 0.0) / v))
        elif kind == "weerts":
            ps, tgt = v
            out.append(np.log(rate(912.0, ps, 0.5 * ps) / rate(912.0, ps, 1.25 * ps) / tgt))
    return np.array(out)


# ---------- 매개변수화 ----------
LO = np.array([np.log(0.05), 0.0, np.log(1 / 500), -4.5])
HI = np.array([np.log(3.0), 3.0, np.log(5.0), 0.0])
X0 = np.array([0.0, 0.0, 0.0, BASE.dHH / 1e5])


def unpack(x, model):
    f, E5 = np.exp(x[0]), x[1] * 1e5
    if model == "M1":
        return f, E5, 1.0, BASE.dHH
    return f, E5, float(np.exp(x[2])), x[3] * 1e5


def loss_vec(x, model, sources):
    rate = make_rate(*unpack(x, model))
    return np.concatenate([residuals(rate, s) / np.sqrt(len(TARGETS[s])) for s in sources])


def fit(model, sources, seed=0, nstart=10):
    free = [0, 1] if model == "M1" else [0, 1, 2, 3]
    rng = np.random.default_rng(seed)
    starts = [X0.copy()] + [LO + rng.random(4) * (HI - LO) for _ in range(nstart - 1)]
    best = None
    for x0 in starts:
        def fun(z):
            x = X0.copy()
            x[free] = z
            return loss_vec(x, model, sources)

        try:
            r = least_squares(fun, x0[free], bounds=(LO[free], HI[free]), max_nfev=60)
        except Exception:  # noqa: BLE001 - 수렴 실패 시작점은 건너뜀
            continue
        if best is None or r.cost < best[0]:
            x = X0.copy()
            x[free] = r.x
            best = (float(r.cost), x)
    return best


def describe(x, model):
    f, E5, s, dHH = unpack(x, model)
    at_bound = bool(np.any((x[[0, 1] if model == "M1" else [0, 1, 2, 3]] <= LO[[0, 1] if model == "M1" else [0, 1, 2, 3]] + 1e-3)
                           | (x[[0, 1] if model == "M1" else [0, 1, 2, 3]] >= HI[[0, 1] if model == "M1" else [0, 1, 2, 3]] - 1e-3)))
    return {"f": float(f), "E5_kJ": float(E5 / 1e3), "s_KH": float(s), "dHH_kJ": float(dHH / 1e3), "at_bound": at_bound}


def per_source_stats(rate_params, source):
    res = residuals(make_rate(*rate_params), source)
    a = np.abs(res)
    return {"n": int(len(a)), "median_abs_ln": float(np.median(a)), "max_abs_ln": float(a.max()), "residuals": [float(v) for v in res]}


def main():
    out = {"note": "소진 자료 재적합·교차 시험. 독립 검증 아님. 판정·채택 아님.", "n_targets": {s: len(TARGETS[s]) for s in SOURCES}}
    m0 = (1.0, 0.0, 1.0, BASE.dHH)
    out["M0_all_sources"] = {s: per_source_stats(m0, s) for s in SOURCES}
    out["full_fit"] = {}
    for model in ("M1", "M2"):
        cost, x = fit(model, SOURCES)
        p = (*unpack(x, model),)
        out["full_fit"][model] = {"cost": cost, "params": describe(x, model), "per_source": {s: per_source_stats(p, s) for s in SOURCES}}
    out["cross"] = {}
    for held in SOURCES:
        train = [s for s in SOURCES if s != held]
        out["cross"][held] = {"M0": per_source_stats(m0, held)}
        for model in ("M1", "M2"):
            cost, x = fit(model, train)
            p = (*unpack(x, model),)
            out["cross"][held][model] = {"train_cost": cost, "params": describe(x, model), "held_out": per_source_stats(p, held)}
        print("done", held, flush=True)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
