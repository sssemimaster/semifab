"""환형 구역 민감도 조사 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

RES = Path(__file__).resolve().parents[1] / "results" / "phase2"


def test_no_variant_reaches_fig6_edge_ratio_and_base_never_exceeds_one():
    d = json.loads((RES / "annulus_sensitivity.json").read_text(encoding="utf-8"))
    rows = d["rows"]
    assert len(rows) == 24
    assert max(r["edge_center_131"] for r in rows) < 1.4 < d["data"]["edge_center_131"]
    assert max(r["edge_center_131"] for r in rows if r["surface"] == "기본") < 1.0


def test_small_annulus_area_raises_edge_ratio_for_v1():
    rows = [r for r in json.loads((RES / "annulus_sensitivity.json").read_text(encoding="utf-8"))["rows"] if r["surface"] == "V1" and r["k1_factor"] == 1.0]
    by = {r["alpha"]: r["edge_center_131"] for r in rows}
    ks = sorted(by)
    assert [by[k] for k in ks] == sorted(by.values(), reverse=True)
