"""data/ 폴더가 규칙을 지키는지 검사한다. 규칙을 어기면 CI 가 실패한다."""

import shutil
from pathlib import Path

import pytest
import yaml

from semifab.data import DATA_DIR, DataRuleError, load_datasets, load_parameters, load_sources

EV_IN_J_PER_MOL = 96485.33212  # 1 eV × 아보가드로 수 (CODATA 2018 정확값에서 계산)


def test_repository_data_passes_rules():
    params = load_parameters()
    assert params, "파라미터가 하나도 없습니다"


def test_every_source_is_used_or_planned():
    sources = load_sources()
    items = [*load_parameters(), *load_datasets()]
    used = {x.source for x in items} | {x.original_source for x in items if x.original_source}
    for key, src in sources.items():
        assert key in used or src.get("planned_use"), f"출처 {key} 가 쓰이지도, 쓸 계획도 없습니다"


def test_checked_values_need_locator():
    for p in load_parameters():
        if p.checked:
            assert p.locator


def test_activation_energies_from_two_sources_agree_roughly():
    """독립된 두 출처의 겉보기 활성화 에너지가 같은 규모인지 본다 (데이터 입력 실수 잡기용)."""
    by_id = {p.id: p for p in load_parameters()}
    ea_gieske_ev = by_id["sih4_poly_ea_gieske1977"].value / EV_IN_J_PER_MOL
    ea_kamins_ev = by_id["sih4_poly_ea_liao_kamins"].value
    assert abs(ea_gieske_ev - ea_kamins_ev) / ea_kamins_ev < 0.2


def _copy_data(tmp_path: Path) -> Path:
    dst = tmp_path / "data"
    shutil.copytree(DATA_DIR, dst)
    return dst


def _mutate(path: Path, fn) -> None:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    fn(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")


@pytest.mark.parametrize(
    "mutation, message",
    [
        (lambda d: d["parameters"][0].update(source="nope"), "출처"),
        (lambda d: d["parameters"][0].update(unit="furlong"), "단위"),
        (lambda d: d["parameters"][0].update(use="fit_anything"), "use"),
        (lambda d: d["parameters"][0].update(checked=True, locator=None), "locator"),
        (lambda d: d["parameters"][0].update(value=[2, 1]), "범위"),
        (lambda d: d["parameters"][0].pop("source"), "누락"),
        (lambda d: d["parameters"].append(dict(d["parameters"][0])), "중복"),
    ],
)
def test_rule_violations_are_caught(tmp_path, mutation, message):
    data = _copy_data(tmp_path)
    _mutate(data / "parameters" / "kinetics.yaml", mutation)
    with pytest.raises(DataRuleError, match=message):
        load_parameters(data)
