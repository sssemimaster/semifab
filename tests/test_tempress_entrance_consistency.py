"""Weerts TEMPRESS 입구 일관성 점검 결과(판정 아님)의 구조 유지 확인."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_tempress_entrance_consistency():
    d = json.loads((ROOT / "results/phase2/tempress_entrance_consistency.json").read_text())
    assert d["L_up_m"] == 0.32
    assert set(d["cases"]) == {"T850_P50", "T900_P50", "T950_P50", "T900_P25"}
    n = sum(e["기본"]["without"]["n"] for e in d["cases"].values())
    assert n == 26
    for e in d["cases"].values():
        assert set(e) == {"기본", "Claassen", "중심", "C1", "V1", "V2"}
    # 850 K 는 입구와 무관하게 어느 후보도 대부분 통과하지 못한다
    for r in d["cases"]["T850_P50"].values():
        assert r["with"]["n_within_15"] <= 1
    # 950 K 입구에서 SiH4 가 상당히 소모된다
    assert d["cases"]["T950_P50"]["기본"]["with"]["sih4_fraction_left_at_wafer"] < 0.7
