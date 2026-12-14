"""2단계 판정 (9): van den Brekel & Bollen 1981 그림 6 (N2 캐리어) 11점. 규칙: docs/phase2_preregistration_vandenbrekel1981_n2.md B부.
입력: results/phase2/vandenbrekel1981_fig6_predictions.csv, data/datasets/vandenbrekel1981_fig6.yaml(validation_holdout 11점).
출력: results/phase2/vandenbrekel1981_fig6_verdict.json. 규칙을 바꾸지 않는다.
"""
import csv
import json
import math
from pathlib import Path

from semifab.data import load_datasets
from semifab.splits import rows_for

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase2"
REL, ABS = 0.15, 0.5


def tol(d):
    return REL * d + ABS


def main():
    ds = {d.id: d for d in load_datasets()}["vandenbrekel1981_fig6"]
    pts, gr = ds.column("point"), ds.column("growth_rate")
    meas = {int(p): g for p, g in zip(pts, gr)}
    hold = {int(r[0]) for r in rows_for("vandenbrekel1981_fig6", "validation_holdout")}
    pred = {int(r["point"]): r for r in csv.DictReader(open(OUT / "vandenbrekel1981_fig6_predictions.csv"))}
    assert hold == set(pred), (hold, set(pred))
    rows = []
    for p in sorted(hold):
        r, d = pred[p], meas[p]
        m0, m1 = float(r["w0_a0"]), float(r["w0_a1504"])
        e0, e1 = m0 - d, m1 - d
        ok = abs(e0) <= tol(d) and abs(e1) <= tol(d)
        rows.append({"point": p, "total_pressure_Torr": float(r["total_pressure_Torr"]), "total_flow_sccm": float(r["total_flow_sccm"]),
                     "x_read": float(r["x_read"]), "data": d, "model_a0": m0, "model_a1504": m1, "tol": tol(d),
                     "err_a0": e0, "err_a1504": e1, "rel_a0": e0 / d, "rel_a1504": e1 / d, "pass": bool(ok),
                     "report": {k: float(r[k]) for k in ("w0_a0_lam0.0", "w0_a0_lam1.0", "w0_a0_q10", "w0_a0_nominal_x", "uq_min", "uq_max")}})
    n_pass = sum(x["pass"] for x in rows)
    # 보고용: 곡선별 몰분율 의존 (양 끝 점 사이 로그–로그 기울기)
    curves = {}
    for x in rows:
        curves.setdefault((x["total_pressure_Torr"], x["total_flow_sccm"]), []).append(x)
    shape = []
    for key, v in sorted(curves.items()):
        v.sort(key=lambda t: t["x_read"])
        a, b = v[0], v[-1]
        dx = math.log(b["x_read"] / a["x_read"])
        shape.append({"pressure_Torr": key[0], "flow_sccm": key[1], "n_points": len(v),
                      "slope_data": math.log(b["data"] / a["data"]) / dx, "slope_model_a0": math.log(b["model_a0"] / a["model_a0"]) / dx})
    rel_all = [x["rel_a0"] for x in rows]
    verdict = {"rule": f"|model-data| <= {REL}*data + {ABS} nm/min, 두 α 모두, 11점 모두", "n_points": len(rows), "n_pass": n_pass,
               "overall_pass": n_pass == len(rows), "mean_rel_err_a0": sum(rel_all) / len(rel_all),
               "rel_err_range_a0": [min(rel_all), max(rel_all)], "points": rows, "shape": shape}
    (OUT / "vandenbrekel1981_fig6_verdict.json").write_text(json.dumps(verdict, indent=2, ensure_ascii=False))
    print(f"통과 {n_pass}/{len(rows)}  전체 {'통과' if verdict['overall_pass'] else '실패'}  평균 상대 오차(α=0) {verdict['mean_rel_err_a0']:+.1%}")
    for x in rows:
        print(f"점 {x['point']:2d} Pt {x['total_pressure_Torr']} Q {x['total_flow_sccm']:.0f} x {x['x_read']:.4f}: 자료 {x['data']:.2f} 모델 {x['model_a0']:.2f}/{x['model_a1504']:.2f} "
              f"({x['rel_a0']:+.0%}/{x['rel_a1504']:+.0%}) 허용 ±{x['tol']:.2f} {'통과' if x['pass'] else '실패'}")
    for s in shape:
        print(f"곡선 {s['pressure_Torr']} Torr {s['flow_sccm']:.0f} sccm: 기울기 자료 {s['slope_data']:.2f} 모델 {s['slope_model_a0']:.2f}")


if __name__ == "__main__":
    main()
