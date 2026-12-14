"""H2 억제 형태 진단 결과(소진 자료, 비블라인드)가 문서에 적은 숫자와 맞는지."""
import json
from pathlib import Path

R = json.loads((Path(__file__).resolve().parents[1] / "results" / "phase2" / "h2_competitive_form_diagnostic.json").read_text(encoding="utf-8"))


def test_point_count_and_forms():
    assert R["n_points"] == 19
    ap = R["all_points"]
    assert ap["comp"]["max_abs_err"] < 0.21
    assert ap["rho"]["max_abs_err"] > 0.80
    assert ap["pH"]["max_abs_err"] > 0.60


def test_cross_source_is_mixed():
    # 한 방향은 경쟁형이 낫고 다른 방향은 pH 형이 낫다: 경쟁형 우세를 주장하지 않는다.
    assert R["holleman_fit_claassen_pred"]["comp"]["max_abs_err"] < R["holleman_fit_claassen_pred"]["pH"]["max_abs_err"]
    assert R["claassen_fit_holleman_pred"]["pH"]["max_abs_err"] < R["claassen_fit_holleman_pred"]["comp"]["max_abs_err"]


def test_wilke_ratio_same_order():
    assert 10.0 < R["wilke_b_over_a_898K"] < 15.0
    assert 20.0 < R["comp_b_over_c"] < 30.0
