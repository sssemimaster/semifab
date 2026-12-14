"""M2 항 분해(H2only, k5only). 사전 등록: docs/phase2_preregistration_m2_ablation.md. 독립 검증 아님."""
from dataclasses import replace
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import phase2_reactor_consistency_m2 as rc  # noqa: E402
from semifab import gas_kinetics as gk  # noqa: E402


def h2only():
    m2, b = gk.weerts_full_m2_refit(), gk.weerts_full()
    return replace(b, AH=m2.AH, dHH=m2.dHH)


def k5only():
    m2, b = gk.weerts_full_m2_refit(), gk.weerts_full()
    return replace(b, k5=m2.k5, Ea5=m2.Ea5, T_ref5=m2.T_ref5)


if __name__ == "__main__":
    rc.CAND.update({"H2only": h2only, "k5only": k5only})
    rc.sp.CANDIDATES.update(rc.CAND)
    o = rc.metrics()
    base0 = o["sematech"]["M0"]["within_15pct"]
    sac0 = o["sachs"]["M0"]["median_signed"]
    o["reading"] = {}
    for c in ("M2", "H2only", "k5only"):
        d_sem = o["sematech"][c]["within_15pct"] - base0
        d_sac = o["sachs"][c]["median_signed"] - sac0
        sup = d_sem >= 18 and abs(o["sachs"][c]["median_signed"]) <= abs(sac0) + 0.05
        o["reading"][c] = {"sem_gain_points": d_sem, "sachs_median_change": d_sac, "makes_sem_improvement": d_sem >= 35,
                           "makes_sachs_worsening": d_sac >= 0.29, "name": "반응기 일관성 지지" if sup else "엇갈림 또는 지지 못함"}
    o.pop("name", None)
    (rc.OUT / "m2_ablation.json").write_text(json.dumps(o, indent=1, ensure_ascii=False))
    print(json.dumps(o["reading"], ensure_ascii=False))
