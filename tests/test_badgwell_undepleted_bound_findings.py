"""docs/phase2_badgwell_undepleted_bound.md 의 수치가 저장된 결과와 맞는지 확인한다(계산은 tools/phase2_badgwell_undepleted_bound.py)."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "phase2" / "badgwell_undepleted_bound.json"


def _load():
    return json.loads(R.read_text())


def test_badgwell_bound_is_not_binding():
    b = _load()["badgwell_fig12"]
    lo, hi = b["meas_over_bound_range_all"]
    assert 0.64 <= lo and hi <= 0.84  # 실측이 상한을 넘는 웨이퍼 없음
    lo, hi = b["meas_over_bound_range_mid"]
    assert 0.65 <= lo and hi <= 0.66
    assert all(x["meas_over_bound"] < 1 for x in b["rows"])
    assert len(b["rows"]) == 30


def test_lin_ratio_rises_with_flow_in_both_temperature_groups():
    rows = _load()["lin_1_12"]
    for lo_T, hi_T in ((870, 900), (920, 930)):
        g = sorted((r for r in rows if lo_T <= r["T_K"] <= hi_T), key=lambda r: r["Q_sccm"])
        by_q = {}
        for r in g:
            by_q.setdefault(r["Q_sccm"], []).append(r["ratio_col"])
        qs = sorted(by_q)
        means = [sum(by_q[q]) / len(by_q[q]) for q in qs]
        assert all(b > a for a, b in zip(means, means[1:]))


def test_tempress_850K_measured_rises_but_model_flat():
    s = {(x["T_K"], x["P_Pa"]): x for x in _load()["tempress_shape"]}
    a = s[(850, 50)]
    assert 1.15 < a["exp_last_over_first"] < 1.25
    assert 0.95 < a["model_last_over_first"] < 1.02
    assert s[(950, 50)]["exp_last_over_first"] < 0.75
