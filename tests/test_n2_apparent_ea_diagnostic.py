"""N2 겉보기 활성화 에너지 진단 결과가 문서의 숫자와 같은지(소진 자료 진단, 판정 아님)."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/n2_apparent_ea_diagnostic.json").read_text())


def test_engine_order_ea_tradeoff():
    rows = {r["pS_Pa"]: r for r in R["base_order_vs_Ea"]}
    assert rows[0.51]["Ea_kJ_798_898K"] < 150 and rows[0.51]["order_898K"] > 0.4
    assert rows[25]["Ea_kJ_798_898K"] > 175 and rows[25]["order_898K"] < 0.1
    assert abs(R["data"]["Ea_0.51Pa"] - 194) < 1


def test_k5_barrier_fixes_n2_but_breaks_h2():
    s = {x["E5_kJ"]: x for x in R["k5_scan_level_matched_at_0.51Pa"]}
    assert 185 < s[200.0]["Ea_0.51"] < 200 and 185 < s[200.0]["Ea_0.21"] < 200
    assert abs(s[200.0]["order_0.51"] - 0.65) < 0.02
    h2 = {(x["pS"], x["model"]): x["Ea"] for x in R["h2_carrier_with_k5_barrier"]}
    assert all(h2[(p, "KH")] < 180 for p in (0.41, 0.82, 3.3))
    assert all(h2[(p, "KH+k5(E200)")] > 300 for p in (0.41, 0.82, 3.3))


def test_weerts_region_rate_drop():
    w = R["weerts_region_ratio_cand_over_base"]
    assert 0.85 < w["900K_25Pa"] < 0.95 and w["873K_5Pa"] < 0.75
