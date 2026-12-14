"""툴루즈 그룹 4편 출처 등록 점검(2026-12-13): 값은 데이터셋이 아니라 문서에만 있고 사전 등록하지 않았다."""
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
IDS = {
    "duverneuil_couderc_jes_1992": ("doi:10.1149/1.2069189", False),
    "azzaro_duverneuil_couderc_jes_1992": ("doi:10.1149/1.2069190", False),
    "azzaro_duverneuil_couderc_mmp_1992": ("doi:10.1080/10426919208947399", True),
    "gueye_et_al_jp4_1991": ("doi:10.1051/jp4:1991207", True),
}


def _sources():
    raw = yaml.safe_load((ROOT / "data" / "sources.yaml").read_text(encoding="utf-8"))
    return raw.get("sources", raw)


def test_registered_with_checked_flags():
    src = _sources()
    for sid, (doi, checked) in IDS.items():
        assert src[sid]["identifier"] == doi
        assert src[sid]["citation_checked"] is checked
        assert src[sid]["planned_use"] == ["reference"]


def test_not_used_as_validation_data():
    splits = (ROOT / "data" / "splits.yaml").read_text(encoding="utf-8")
    assert "azzaro" not in splits.lower()
    assert not list((ROOT / "data" / "datasets").glob("*azzaro*"))
