"""입구 이중 계산 점검 결과 유지 확인(판정 아님)."""
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_double_counting_check():
    d = json.loads((ROOT / "results/phase2/entrance_double_counting_check.json").read_text())
    # TEMPRESS: Danckwerts 단계가 빈 관(0.32 m)보다 항상 더 소모한다 = 빈 관을 따로 붙이면 이중 계산
    for name, cases in d["tempress"].items():
        assert len(cases) == 4, name
        for c, v in cases.items():
            assert v["danckwerts_y_sih4"] < v["plug_y_sih4"], (name, c)
    # 기본 후보는 Weerts 1996 CES 그림 4 에서 읽은 값(약 0.9/0.71/0.43, ±0.02 보다 넉넉히 ±0.04)과 맞는다
    b = d["tempress"]["기본"]
    for c, ref in (("T850_P50", 0.90), ("T900_P50", 0.71), ("T950_P50", 0.43)):
        assert abs(b[c]["danckwerts_y_sih4"] - ref) < 0.04, c
    # Holleman 103 Pa: Danckwerts 단계가 약하고 빈 관이 더 소모한다(이중 계산 확인 안 됨)
    for name, v in d["holleman"].items():
        assert v["danckwerts_y_sih4"] > v["plug_y_sih4"], name
