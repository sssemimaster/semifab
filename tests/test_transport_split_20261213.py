"""2026-12-13 밤 수송 분해·그림 6 조사 결과가 저장된 결과와 문서에서 유지되는지 확인한다. 판정이 아니다."""
import json
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results" / "phase2"


def _load(n):
    return json.loads((RES / n).read_text(encoding="utf-8"))


def test_zero_d_kinetics_exceeds_engine_and_pair_scaling_is_irrelevant():
    r = _load("zero_d_vs_engine.json")["results"]
    d1, d145 = r["기본 x1.0"]["diff"][4], r["기본 x14.5"]["diff"][4]
    assert 6.0 < d1 < 10.0 and abs(d145 - d1) / d1 < 0.05
    assert r["V2 x1.0"]["diff"][4] > r["V1 x1.0"]["diff"][4] > d1


def test_engine_gap_excess_grows_as_diffusivity_shrinks():
    d = _load("diffusivity_scan.json")
    for name in ("base", "V1"):
        diff = [d[f"{name} D x{f}"]["15"] - d[f"{name} D x{f}"]["5"] for f in (10.0, 1.0, 0.1, 0.01)]
        assert diff == sorted(diff)
    assert d["base D x1.0"]["15"] - d["base D x1.0"]["5"] < 2.0


def test_engine_never_reaches_fig6_edge_enhancement():
    d = _load("holleman1993_fig6_flow_scan.json")
    assert max(max(v["first"], v["mid"]) for v in d.values()) < 1.2
    probe = _load("holleman1993_fig6_uniformity_probe.json")
    assert probe["data_ratio"]["131.0"] > 3.5
    for row in probe["engine"].values():
        assert row["131.0"]["ratio_first"] < 1.0 and row["49.4"]["ratio_first"] < 1.2


def test_new_source_registered_as_reference():
    src = yaml.safe_load((ROOT / "data" / "sources.yaml").read_text(encoding="utf-8"))
    src = src.get("sources", src)
    assert src["griffiths_nilson_sand96_8614"]["planned_use"] == ["reference"]
    assert src["griffiths_nilson_sand96_8614"]["citation_checked"] is False
