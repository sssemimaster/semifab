"""탐색(판정 아님): Sandia(Ho 1994) 기상+표면 메커니즘을 Cantera 완전혼합 CSTR(등온 898.15 K)로 돌려
분압 기울기와 총압 비를 본다. Si3H8 반응(기상 2 + 표면 1)을 끈 경우와 비교한다.
반응기 모형이 반응로 엔진(웨이퍼 틈 확산)과 달라 절대값은 의미가 없고, 무차원 기울기·비만 본다.
결과: results/phase2/explore_sandia_cstr.json. 사용: PYTHONPATH=src python3 tools/explore_sandia_cstr.py"""
import json
import warnings
from pathlib import Path

import cantera as ct
import numpy as np

warnings.filterwarnings("ignore")
ROOT = Path(__file__).resolve().parents[1]
F = str(ROOT / "data/mechanisms/sandia_silane_ho1994.yaml")
T = 898.15
g = ct.Solution(F, "gas")
bulk = ct.Solution(F, "SI_bulk")
s = ct.Interface(F, "SILICON", [g, bulk])


def rate(psih4, ptot, tau, av, inert="HE"):
    g.TPX = T, ptot, {"SIH4": psih4 / ptot, inert: 1 - psih4 / ptot}
    s.TP = T, ptot
    s.coverages = {"SI(S)": 1.0}
    r = ct.IdealGasReactor(g, clone=False, energy="off")
    r.volume = 1e-3
    ct.ReactorSurface(s, r, A=av * r.volume)
    mfc = ct.MassFlowController(ct.Reservoir(g), r, mdot=r.mass / tau)
    ct.PressureController(r, ct.Reservoir(g), primary=mfc, K=1e-5)
    ct.ReactorNet([r]).advance(40 * tau)
    return float(s.get_net_production_rates(bulk)[0])  # kmol/m2/s (상대값만 쓴다)


def switch(off):
    for ph in (g, s):
        for i, rx in enumerate(ph.reactions()):
            if "SI3H8" in rx.equation:
                ph.set_multiplier(0.0 if off else 1.0, i)


out = {"note": "탐색용 CSTR, 절대값 무의미. 기울기=ln r 대 ln p_SiH4, ptot_ratio=r(500 Pa)/r(200 Pa) at 47.5 Pa", "cases": {}}
for label, off in (("sandia_full", False), ("si3h8_off", True)):
    switch(off)
    for av, tau in ((2.0, 1.0), (5.0, 0.3)):
        ps = [10, 20, 30, 47.5]
        res = {pt: [rate(p, pt, tau, av) for p in ps] for pt in (200, 500, 1000)}
        out["cases"][f"{label}_AV{av}_tau{tau}"] = {
            "slopes": {pt: float(np.polyfit(np.log(ps), np.log(v), 1)[0]) for pt, v in res.items()},
            "ptot_ratio_500_over_200": res[500][-1] / res[200][-1],
            "ptot_ratio_1000_over_500": res[1000][-1] / res[500][-1],
        }
(ROOT / "results/phase2/explore_sandia_cstr.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
for k, v in out["cases"].items():
    print(k, {a: round(b, 2) for a, b in v["slopes"].items()}, round(v["ptot_ratio_500_over_200"], 2), round(v["ptot_ratio_1000_over_500"], 2))
