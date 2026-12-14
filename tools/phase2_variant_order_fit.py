"""원인 조사(판정 아님): V1/V2 후보가 Holleman 그림 9·10 의 간격 민감 초과분 G15-G5 에서 실측 차수(a=2.5, b=1.6, 합 4.1)에 닿는지
같은 19쌍 조건에서 엔진을 돌려 본다. 소진 자료라 후보의 검증 자격은 없다. 결과: results/phase2/variant_order_fit.json (캐시 /tmp/variant_order_cache.json, 이어 돌릴 수 있음)
실행: PYTHONPATH=src python3 tools/phase2_variant_order_fit.py"""
import json
import time
from dataclasses import replace
from pathlib import Path

import numpy as np
import yaml

from semifab import gas_kinetics as gk
from semifab import holleman1993 as hl
from semifab.reactor1d import FlowReference
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
CACHE = Path("/tmp/variant_order_cache.json")
NM = 1e9 * 60
VARIANTS = {"base": gk.weerts_full(), "vf": gk.weerts_full_vacancy_free(),
            "vf_si2h6": replace(gk.weerts_full_vacancy_free(), vacancy_free_disilane=True)}


def conditions():
    rows = []
    for name in ["holleman1993_fig9", "holleman1993_fig10"]:
        rows += [(p, pt, sp, g) for p, pt, sp, _av, g in yaml.safe_load(open(ROOT / f"data/datasets/{name}.yaml", encoding="utf-8"))["dataset"]["rows"]]
    pairs = []
    for p, pt, sp, g in rows:
        if sp != 15 or p < 29:
            continue
        c = sorted((abs(p2 - p), p2, g2) for p2, pt2, sp2, g2 in rows if sp2 == 5 and abs(pt2 - pt) < 5 and abs(p2 - p) < 3)
        if c:
            pairs.append((p, pt, g, c[0][2], c[0][1]))
    return pairs


def run(p, pt, sp, prm):
    feed = {"SiH4": 3000.0} if abs(p - pt) < 0.5 else {"SiH4": 3000.0, "N2": 3000.0 * (pt - p) / p}
    r = simulate_multi(temperature_K=hl.T_K, pressure_Pa=pt, feed_sccm=feed, geometry=hl.geometry(sp), flow_reference=FlowReference.weerts_eq69(),
                       params=prm, nz=24, nr=8, lambda_n2=0.3)
    return float(r.wafer_growth_m_s[0] * NM)


def main():
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    pairs = conditions()
    t0 = time.time()
    for n, prm in VARIANTS.items():
        for p, pt, g15, g5, p5 in pairs:
            for sp, pp in [(15, p), (5, p5)]:
                k = f"{n}|{pp:.1f}|{pt:.0f}|{sp}"
                if k in cache:
                    continue
                if time.time() - t0 > 520:
                    CACHE.write_text(json.dumps(cache)); print("시간 한도, 다시 실행하면 이어 돌린다"); return
                cache[k] = run(pp, pt, sp, prm)
    CACHE.write_text(json.dumps(cache))
    out = {"n_pairs": len(pairs), "variants": {}}
    for n in VARIANTS:
        P = np.array([r[0] for r in pairs]); T = np.array([r[1] for r in pairs])
        D = np.array([cache[f"{n}|{p:.1f}|{pt:.0f}|15"] - cache[f"{n}|{p5:.1f}|{pt:.0f}|5"] for p, pt, _g, _h, p5 in pairs])
        m = D > 0.3
        X = np.column_stack([np.ones(m.sum()), np.log(P[m]), np.log(T[m])])
        b = np.linalg.lstsq(X, np.log(D[m]), rcond=None)[0]
        out["variants"][n] = {"order_p_sih4": float(b[1]), "order_p_total": float(b[2]), "n_used": int(m.sum()),
                              "diff_nm_min": [round(float(x), 2) for x in D]}
    out["conditions_p_sih4_Pa"] = [r[0] for r in pairs]; out["conditions_p_total_Pa"] = [r[1] for r in pairs]
    out["meas_diff_nm_min"] = [round(r[2] - r[3], 2) for r in pairs]
    (ROOT / "results/phase2/variant_order_fit.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({n: (v["order_p_sih4"], v["order_p_total"], v["n_used"]) for n, v in out["variants"].items()}, indent=1))


if __name__ == "__main__":
    main()
