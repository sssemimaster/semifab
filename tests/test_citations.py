"""인용 기록이 data/ 와 맞는지, 인용 연결 규칙이 지켜지는지 검사한다."""

import shutil
from pathlib import Path

import pytest
import yaml

from semifab.citations import render_citations
from semifab.data import DATA_DIR, DataRuleError, load_parameters, load_sources

DOC = Path(__file__).resolve().parents[1] / "docs" / "citations.md"


def test_citations_doc_is_up_to_date():
    assert DOC.read_text(encoding="utf-8") == render_citations(), (
        "docs/citations.md 가 data/ 와 다릅니다. `python -m semifab.citations > docs/citations.md` 로 다시 만드세요."
    )


def test_every_source_with_values_appears_in_doc():
    text = render_citations()
    for p in load_parameters():
        assert f"`{p.id}`" in text


def test_secondary_citation_points_to_primary():
    by_id = {p.id: p for p in load_parameters()}
    assert by_id["sih4_rsc_625c_lpcvd_buss_via_sand89"].original_source == "buss_jap_1988"


def test_paywalled_sources_say_how_to_get_them():
    for key, src in load_sources().items():
        if src["access"] == "paywalled":
            assert src.get("how_to_get"), f"{key}: 유료 출처에 how_to_get 이 없습니다"


def _copy(tmp_path: Path) -> Path:
    dst = tmp_path / "data"
    shutil.copytree(DATA_DIR, dst)
    return dst


def _edit(path: Path, fn) -> None:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    fn(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")


def test_unknown_cited_source_is_caught(tmp_path):
    data = _copy(tmp_path)
    _edit(data / "sources.yaml", lambda d: d["sources"]["gieske_1977"].update(cites=["nope"]))
    with pytest.raises(DataRuleError, match="cites"):
        load_sources(data)


def test_unknown_planned_use_is_caught(tmp_path):
    data = _copy(tmp_path)
    _edit(data / "sources.yaml", lambda d: d["sources"]["gieske_1977"].update(planned_use=["anything"]))
    with pytest.raises(DataRuleError, match="planned_use"):
        load_sources(data)


@pytest.mark.parametrize("orig, message", [("nope", "sources.yaml 에 없음"), ("gieske_1977", "같음")])
def test_bad_original_source_is_caught(tmp_path, orig, message):
    data = _copy(tmp_path)
    _edit(data / "parameters" / "kinetics.yaml", lambda d: d["parameters"][0].update(original_source=orig))
    with pytest.raises(DataRuleError, match=message):
        load_parameters(data)
