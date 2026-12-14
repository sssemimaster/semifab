"""판정 (11): Claassen 1982 그림 1~4. 규칙은 docs/phase2_preregistration_claassen1982_fig1to4.md (정정 H절 포함). 이 스크립트를 실행하기 전에 커밋한다.
입력: results/phase2/claassen1982_fig1to4_predictions.csv (값 읽기 전 고정), data/datasets/claassen1982_fig{1,2,3,4}_*.yaml.
출력: results/phase2/claassen1982_fig1to4_verdict.json, ..._points.csv. 실행: PYTHONPATH=src python3 tools/phase2_judge_claassen1982_fig1to4.py
"""
import csv
import json
import math
from pathlib import Path

import numpy as np
import yaml

ROOT = Path(__file__).resolve().parents[1]
R = ROOT / "results" / "phase2"
DS = ROOT / "data" / "datasets"
TOL_SHAPE, TOL_D, TOL_D_FLAT, FLAT = 0.15, 0.2, 0.3, 0.1
LN_ABS = math.log(1.9)
Z = (5, 15, 25, 35, 45)
CANDS = ("base", "claassen", "center")
ALPHAS = ("a038", "a059")
X_GRID = (0.0, 0.25, 0.5, 0.75, 0.9953)
K_BAND = (0.006, 0.4)


def rows(name):
    return yaml.safe_load((DS / f"claassen1982_{name}.yaml").read_text(encoding="utf-8"))["dataset"]["rows"]


def load_pred():
    out = {}
    for r in csv.DictReader(open(R / "claassen1982_fig1to4_predictions.csv")):
        out[(r["condition"], r["candidate"], r["alpha_key"])] = np.array([float(v) for v in r["wafer_nm_min"].split()])
    return out


def at_z(vals, n, z, shift=0):
    """50장: 웨이퍼 j 는 z = j cm → 인덱스 z−1+shift. 5장: 슬롯 5, 15, … 는 모델 웨이퍼 1..5."""
    return float(vals[(z - 5) // 10] if n == 5 else vals[z - 1 + shift])


def shape(q):
    q = np.asarray(q, float)
    g = float(np.exp(np.mean(np.log(q))))
    return g, q / g - 1.0


def slope_delta(vals):
    s = np.polyfit(np.array(Z, float), np.log(vals), 1)[0]
    return float(s * (Z[-1] - Z[0]))


def model_curve(pred, cond, cand, a, n=50, shift=0):
    v = pred[(cond, cand, a)]
    return np.array([at_z(v, n, z, shift) for z in Z])


def x_curve(pred, x, cand, a, shift=0):
    xs = np.array(X_GRID)
    xc = min(x, X_GRID[-1])
    out = []
    for z in Z:
        lg = [math.log(at_z(pred[(f"f3_X{g}", cand, a)], 50, z, shift)) for g in X_GRID]
        out.append(math.exp(float(np.interp(xc, xs, lg))))
    return np.array(out)


def curves():
    """(이름, 그림, 조건 키, 자료 값 5개, 장수) 목록."""
    out = []
    d = {}
    for p, t, z, g in rows("fig1_h2"):
        d.setdefault((p, t), []).append(g)
    for (p, t), g in d.items():
        out.append((f"fig1_H2_p{p}_T{t}", 1, ("cond", f"f1_H2_p{p}_T{t}"), g, 50))
    d = {}
    for p, t, z, g in rows("fig2_n2"):
        d.setdefault((p, t), []).append(g)
    for (p, t), g in d.items():
        out.append((f"fig2_N2_p{p}_T{t}", 2, ("cond", f"f2_N2_p{p}_T{t}"), g, 50))
    d = {}
    for x, z, g in rows("fig3_mix"):
        d.setdefault(x, []).append(g)
    for x, g in d.items():
        out.append((f"fig3_X{x}", 3, ("x", x), g, 50))
    d = {}
    for p, t, n, z, g in rows("fig4_wafers"):
        d.setdefault((p, t, n), []).append(g)
    for (p, t, n), g in d.items():
        car = "H2" if t == 700 else "N2"
        out.append((f"fig4_{car}_p{p}_T{t}_n{n}", 4, ("cond", f"f4_{car}_p{p}_T{t}_n{n}"), g, n))
    return out


def main():
    pred = load_pred()
    cvs = curves()
    res = {c: {a: {"curves": {}} for a in ALPHAS} for c in CANDS}
    pts = []
    for cand in CANDS:
        for a in ALPHAS:
            for name, fig, key, data, n in cvs:
                mod = x_curve(pred, key[1], cand, a) if key[0] == "x" else model_curve(pred, key[1], cand, a, n)
                data = np.array(data, float)
                q = mod / data
                g, e = shape(q)
                inner = e[1:-1]
                p1 = bool(np.max(np.abs(inner)) <= TOL_SHAPE)
                dd, dm = slope_delta(data), slope_delta(mod)
                dpass = abs(dm - dd) <= TOL_D if abs(dd) >= FLAT else abs(dm) <= TOL_D_FLAT
                sens = {}
                if n == 50 and key[0] != "x":
                    for sh in (-1, 1):
                        m2 = model_curve(pred, key[1], cand, a, n, sh)
                        sens[str(sh)] = float(np.max(np.abs(shape(m2 / data)[1][1:-1])))
                rec = {"fig": fig, "n_wafers": n, "g_model_over_data": g, "shape_err": [float(v) for v in e], "P1_max_inner": float(np.max(np.abs(inner))), "P1_pass": p1,
                       "P2_end_points_report": [float(e[0]), float(e[-1])], "delta_data": dd, "delta_model": dm, "D_pass": bool(dpass),
                       "abs_ln_max": float(np.max(np.abs(np.log(q)))), "abs_all_within_1.9": bool(np.max(np.abs(np.log(q))) <= LN_ABS), "P1_shift_sensitivity_max_inner": sens,
                       "model": [float(v) for v in mod], "data": [float(v) for v in data]}
                res[cand][a]["curves"][name] = rec
                for z, mv, dv in zip(Z, mod, data):
                    pts.append([cand, a, name, z, round(float(mv), 4), dv, round(float(mv / dv), 4)])
    # 수소 억제 X (그림 3 첫 점)
    for cand in CANDS:
        for a in ALPHAS:
            d3 = {x: g for x, g in [(k, v) for k, v in zip(*[[r[0] for r in rows("fig3_mix") if r[1] == 5], [r[2] for r in rows("fig3_mix") if r[1] == 5]])]}
            xr = {}
            for x in d3:
                mx = float(x_curve(pred, x, cand, a)[0])
                m0 = float(x_curve(pred, 0.0, cand, a)[0])
                rm, rd = mx / m0, d3[x] / d3[0.0]
                p_h2 = x * 70.0
                rho = p_h2 / 0.33
                k_model = (1.0 / rm - 1.0) / rho if x > 0 and rho > 0 else None
                k_data = (1.0 / rd - 1.0) / rho if x > 0 and rho > 0 else None
                xr[str(x)] = {"ratio_model": rm, "ratio_data": rd, "ratio_model_over_data": rm / rd, "K_model": k_model, "K_data": k_data}
            ok = all(abs(math.log(v["ratio_model_over_data"])) <= LN_ABS and (v["K_model"] is None or K_BAND[0] <= v["K_model"] <= K_BAND[1]) for k, v in xr.items() if k != "0.0")
            res[cand][a]["X"] = {"points": xr, "X_pass": bool(ok)}
    summary = {}
    for cand in CANDS:
        s = {}
        for a in ALPHAS:
            cs = res[cand][a]["curves"]
            main = {k: v for k, v in cs.items() if v["n_wafers"] == 50}
            s[a] = {"P1_pass": sum(v["P1_pass"] for v in main.values()), "n_curves_P1": len(main),
                    "D_pass": sum(v["D_pass"] for v in main.values()),
                    "X_pass": res[cand][a]["X"]["X_pass"], "abs_within_1.9_curves": sum(v["abs_all_within_1.9"] for v in main.values()),
                    "median_g": float(np.median([v["g_model_over_data"] for v in main.values()]))}
        worst = {"P1_pass": min(s[a]["P1_pass"] for a in ALPHAS), "D_pass": min(s[a]["D_pass"] for a in ALPHAS), "X_pass": all(s[a]["X_pass"] for a in ALPHAS),
                 "abs_within_1.9_curves": min(s[a]["abs_within_1.9_curves"] for a in ALPHAS)}
        n = s[ALPHAS[0]]["n_curves_P1"]
        # 후보 판정(사전 등록 E절): P1 전부, D 전부, X (Claassen 후보는 X 가 독립이 아니라 제외)
        verdict = bool(worst["P1_pass"] == n and worst["D_pass"] == n and (worst["X_pass"] or cand == "claassen"))
        summary[cand] = {"per_alpha": s, "worse_alpha": worst, "n_curves": n, "verdict_pass": verdict}
    out = {"rules": "docs/phase2_preregistration_claassen1982_fig1to4.md (E, H절)", "summary": summary, "detail": res}
    (R / "claassen1982_fig1to4_verdict.json").write_text(json.dumps(out, indent=1, ensure_ascii=False))
    with open(R / "claassen1982_fig1to4_points.csv", "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["candidate", "alpha", "curve", "z_cm", "model_nm_min", "data_nm_min", "ratio"])
        w.writerows(pts)
    print(json.dumps(summary, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
