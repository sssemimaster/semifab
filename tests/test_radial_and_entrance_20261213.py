"""Holleman 구조 반경 풀이와 입구 관 구간 조사 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "phase2"
rad = json.loads((R / "holleman1993_radial_structure.json").read_text(encoding="utf-8"))
ent = json.loads((R / "upstream_entrance_check.json").read_text(encoding="utf-8"))


def test_radial_structure_brackets_gap_but_not_edge():
    rows = rad["fig6"]
    gaps = [r["gap_diff"] for r in rows]
    assert min(gaps) < rad["data"]["gap_nm_min"] < max(gaps)
    assert max(r["131Pa"]["ratio"] for r in rows) < 0.5 * rad["data"]["ratio_131"]


def test_reading_choices_do_not_matter_much():
    for s_name in ("환형=엔진 140", "환형=관벽만"):
        rr = [r for r in rad["fig6"] if r["s_ann"] == s_name]
        assert max(r["131Pa"]["ratio"] for r in rr) - min(r["131Pa"]["ratio"] for r in rr) < 0.1


def test_engine_constants_swap_does_not_remove_gap():
    sw = rad["swap"]
    assert sw["환형=관벽만 | 삽입+Si2H6 분해 엔진값"]["gap"] > 0.8 * sw["환형=관벽만 | Holleman 전부"]["gap"]


def test_entrance_helps_v1_v2_but_not_base():
    assert ent["기본 3000sccm L=0.32"]["diff"] < 3.0
    assert ent["V2 3000sccm L=0.32"]["diff"] > 1.4 * ent["V2 3000sccm L=0.00"]["diff"]
    assert ent["V2 3000sccm L=0.32"]["ratio_131_first"] > 2.5 > ent["V2 3000sccm L=0.00"]["ratio_131_first"]


def test_entrance_length_insensitive_and_not_within_15_percent_everywhere():
    ls = ent["length_scan_V2"]
    d = [v["diff"] for k, v in ls.items() if float(k) >= 0.1]
    assert max(d) - min(d) < 1.0
    assert ent["fig6_49"]["V2 3000sccm L=0.32"] > 1.15 * ent["data"]["ratio_49"]  # 49 Pa 은 ±15 % 를 못 맞춘다
