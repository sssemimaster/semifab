"""그림 7·8 예측 스크립트의 조건 상수가 자료 파일과 같은지."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from semifab.data import load_datasets  # noqa: E402


def test_conditions_match_datasets():
    import phase2_predict_claassen1982_fig78 as sc
    ds = {d.id: d for d in load_datasets()}
    for fig, name in ((7, "claassen1982_fig7_h2"), (8, "claassen1982_fig8_n2")):
        d = ds[name]
        by = {int(p): (a, t) for p, a, t in zip(d.column("point"), d.column("sih4_pressure"), d.column("temperature"))}
        mine = {pt[1]: (pt[3], pt[4]) for pt in sc.POINTS if pt[0] == fig}
        assert by == mine


def test_verdict_rows_are_spent():
    from semifab.splits import rows_for
    for name in ("claassen1982_fig7_h2", "claassen1982_fig8_n2"):
        assert rows_for(name, "validation_holdout") == []
        assert len(rows_for(name, "spent_validation")) > 0


def test_kh_claassen_candidate_changes_only_ah():
    from dataclasses import fields
    from semifab import gas_kinetics as gk
    a, b = gk.weerts_full(), gk.weerts_full_kh_claassen()
    diff = [f.name for f in fields(a) if getattr(a, f.name) is not getattr(b, f.name) and getattr(a, f.name) != getattr(b, f.name)]
    assert diff == ["AH"]
    assert abs(b.AH / a.AH - 1 / 54.77225575051659) < 1e-12
