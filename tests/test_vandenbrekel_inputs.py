"""van den Brekel & Bollen 1981 그림 5·6 자료 파일과 split 규칙 확인."""

from semifab.data import load_datasets, load_sources
from semifab.splits import load_splits, rows_for


def _ds(name):
    return {d.id: d for d in load_datasets()}[name]


def test_source_checked():
    s = load_sources()["vandenbrekel_bollen_jcg_1981"]
    assert s["citation_checked"] is True


def test_fig5_h2_and_n2_rows():
    for n in ("vandenbrekel1981_fig5_h2", "vandenbrekel1981_fig5_n2"):
        d = _ds(n)
        assert len(d.rows) == 5 and d.checked is True
        sat = d.column("saturated_region")
        flow = d.column("total_flow")
        assert [f for f, s in zip(flow, sat) if s == 1.0] == [500.0, 750.0, 1000.0]


def test_fig5_saturated_ratio_h2_over_n2():
    h, n = _ds("vandenbrekel1981_fig5_h2"), _ds("vandenbrekel1981_fig5_n2")
    ratios = [a / b for a, b, s in zip(h.column("growth_rate"), n.column("growth_rate"), h.column("saturated_region")) if s == 1.0]
    assert round(sum(ratios) / len(ratios), 3) == 0.948


def test_fig5_h2_splits():
    assert [r[2] for r in rows_for("vandenbrekel1981_fig5_h2", "spent_validation")] == [13.62, 13.74, 13.74]
    assert rows_for("vandenbrekel1981_fig5_h2", "validation_holdout") == []
    assert len(rows_for("vandenbrekel1981_fig5_h2", "shape_only")) == 2


def test_fig6_rows_and_excluded_points():
    d = _ds("vandenbrekel1981_fig6")
    assert len(d.rows) == 20
    flag = d.column("beyond_author_scope")
    pt = d.column("total_pressure")
    x = d.column("sih4_mole_fraction")
    # 제외 규칙(A부 5항): 총압 0.5 이상 곡선에서 몰분율 0.15 이상만
    for p, xx, f in zip(pt, x, flag):
        assert (f == 1.0) == (p >= 0.5 and xx >= 0.15)
    assert len(rows_for("vandenbrekel1981_fig6", "validation_holdout")) == 0  # N2 모델 판정(2026-12-13) 뒤 모두 spent
    assert [r[0] for r in rows_for("vandenbrekel1981_fig6", "spent_validation")] == [1.0, 2.0, 3.0, 6.0, 7.0, 8.0, 12.0, 13.0, 17.0, 18.0, 19.0, 20.0]
    assert len(rows_for("vandenbrekel1981_fig6", "shape_only")) == 8


def test_spent_after_verdict():
    roles = {(g.dataset, g.role) for g in load_splits() if g.dataset.startswith("vandenbrekel1981_")}
    assert ("vandenbrekel1981_fig5_h2", "spent_validation") in roles
    assert ("vandenbrekel1981_fig5_n2", "spent_validation") in roles
    assert rows_for("vandenbrekel1981_fig5_n2", "validation_holdout") == []
