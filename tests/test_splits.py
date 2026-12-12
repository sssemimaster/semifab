import shutil
from pathlib import Path

import pytest
import yaml

from semifab.data import DATA_DIR, DataRuleError
from semifab.splits import load_splits, rows_for


def test_splits_load_and_cover_all_validation_sets():
    groups = load_splits()
    assert any(g.role == "validation_holdout" for g in groups)


def test_lin_split_is_half_and_half():
    cal = rows_for("lin1990_table5_1", "calibration_allowed")
    hold = rows_for("lin1990_table5_1", "validation_holdout")
    assert [r[0] for r in cal] == list(range(1, 13))
    assert [r[0] for r in hold] == list(range(13, 25))
    # 두 그룹이 같은 조건 범위를 덮는다: 압력·온도·유량의 최소·최대가 10% 안
    for col in (1, 2, 3):
        a = [r[col] for r in cal]
        b = [r[col] for r in hold]
        assert abs(min(a) - min(b)) <= 0.1 * min(b)
        assert abs(max(a) - max(b)) <= 0.1 * max(b)


def test_no_kinetics_calibration_allowed():
    for g in load_splits():
        assert set(g.calibrate_only) <= {"wafer_temperature_offset"}


def _copy(tmp_path: Path) -> Path:
    dst = tmp_path / "data"
    shutil.copytree(DATA_DIR, dst)
    return dst


def _edit(path: Path, fn) -> None:
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    fn(doc)
    path.write_text(yaml.safe_dump(doc, allow_unicode=True), encoding="utf-8")


def test_reject_kinetic_calibration(tmp_path):
    d = _copy(tmp_path)

    def f(doc):
        doc["splits"][0]["groups"][0]["calibrate_only"] = ["sih4_poly_ea"]

    _edit(d / "splits.yaml", f)
    with pytest.raises(DataRuleError):
        load_splits(d)


def test_reject_run_in_two_groups(tmp_path):
    d = _copy(tmp_path)

    def f(doc):
        doc["splits"][0]["groups"][0]["rows"].append(13)

    _edit(d / "splits.yaml", f)
    with pytest.raises(DataRuleError):
        load_splits(d)


def test_reject_missing_validation_set(tmp_path):
    d = _copy(tmp_path)

    def f(doc):
        doc["splits"] = [e for e in doc["splits"] if e["dataset"] != "weerts1996_fig2"]

    _edit(d / "splits.yaml", f)
    with pytest.raises(DataRuleError):
        load_splits(d)


def test_weerts1996_fig2_spent_after_first_verdict():
    """2026-12-12 첫 판정 실패 뒤 weerts1996_fig2 는 spent_validation 이다. 더는 검증 보류가 아니다."""
    groups = [g for g in load_splits() if g.dataset == "weerts1996_fig2"]
    assert [g.role for g in groups] == ["spent_validation"]
    assert rows_for("weerts1996_fig2", "validation_holdout") == []


def test_badgwell1993_fig12_and_fig13_spent_after_verdicts():
    assert [g.role for g in load_splits() if g.dataset == "badgwell1993_fig12"] == ["spent_validation"]
    assert rows_for("badgwell1993_fig12", "validation_holdout") == []
    assert [g.role for g in load_splits() if g.dataset == "badgwell1993_fig13"] == ["spent_validation"]


def test_ut1992_spent_after_verdict():
    for ds in ("aiche1992_ut_fig9", "aiche1992_ut_fig10"):
        assert [g.role for g in load_splits() if g.dataset == ds] == ["spent_validation"]
        assert rows_for(ds, "validation_holdout") == []


def test_sematech28_spent_after_verdict():
    for ds in ("badgwell1992_jes_table4", "badgwell1992_jes_table5"):
        assert [g.role for g in load_splits() if g.dataset == ds] == ["spent_validation"]
        assert rows_for(ds, "validation_holdout") == []
