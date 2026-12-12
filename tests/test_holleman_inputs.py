"""Holleman & Verweij 1993 데이터셋(그림 7·5 영역 1)과 사전 등록 입력 점검. 모델은 부르지 않는다."""
import json
from pathlib import Path

import numpy as np

from semifab.data import load_datasets
from semifab.splits import load_splits, rows_for

ROOT = Path(__file__).resolve().parents[1]


def _ds(name):
    return next(d for d in load_datasets() if d.id == name)


def test_fig7_shape_and_units():
    d = _ds("holleman1993_fig7")
    assert len(d.rows) == 17
    assert d.units["delta_inverse_growth_rate"] == "min/nm"
    assert sorted({r[0] for r in d.rows}) == [625, 650, 675, 700]
    # 같은 온도에서 H2 분압이 오르면 Δ(1/r)도 오른다(읽은 값의 단조성)
    for t in (625, 650, 675, 700):
        v = [r[2] for r in d.rows if r[0] == t]
        assert v == sorted(v)
    assert d.checked is True


def test_fig5_region1_rows():
    d = _ds("holleman1993_fig5_region1")
    n2 = [r for r in d.rows if r[1] == 0]
    h2 = [r for r in d.rows if r[1] == 100]
    assert len(n2) == 8 and len(h2) == 3
    assert max(r[0] for r in n2) <= 5.4
    # 같은 p_SiH4 에서 수소를 넣으면 성장 속도가 내려간다
    assert h2[0][2] < np.interp(h2[0][0], [r[0] for r in n2], [r[2] for r in n2])


def test_fig7_fig8_consistency_of_100pa_points():
    """그림 8 의 네 점(85, 55, 22, 9.5 ×1e6 min/m)이 그림 7 의 100 Pa 점과 같은 값이다(둘 다 이미지로 읽음)."""
    d = _ds("holleman1993_fig7")
    got = {r[0]: r[2] * 1e3 for r in d.rows if r[1] == 100}
    for t, ref in {625: 85, 650: 55, 675: 22, 700: 9.5}.items():
        assert abs(got[t] - ref) / ref < 0.08


def test_holleman_splits_validation_holdout_until_verdict():
    for name in ("holleman1993_fig7", "holleman1993_fig5_region1"):
        assert [g.role for g in load_splits() if g.dataset == name] == ["validation_holdout"]
        assert rows_for(name, "validation_holdout") != []


def test_data_stats_frozen_file_matches_formulas():
    p = ROOT / "results" / "phase2" / "holleman1993_data_stats.json"
    j = json.loads(p.read_text())
    for t in ("625", "650", "675", "700"):
        u = j["fig7"][t]["level_u"]
        lo, hi = j["fig7"][t]["level_band"]
        assert abs(np.log(hi) - u) < 1e-12 and abs(np.log(lo) + u) < 1e-12
        assert u >= np.sqrt(np.log(1.15) ** 2 + np.log(1.05) ** 2) - 1e-12
    assert j["fig7"]["E_app_kJ_mol"]["tol"] >= 25.0
    assert len(j["fig5"]["n2_region1_means_nm_min"]) == 7
