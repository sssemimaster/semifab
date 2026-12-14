"""Sachs 1992 사전 등록 입력의 일관성(그림 값은 읽지 않음)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import phase2_predict_sachs1992 as m  # noqa: E402


def test_runs_inside_rule_a_pure_silane():
    for name, c in m.RUNS.items():
        p_pa = c["P_mtorr"] / 1000.0 * m.TORR_PA
        assert p_pa <= 35.0 and p_pa <= 133.3, name  # 순수 실란: 분압 = 총압
        assert 863.15 <= m.T_K <= 963.15


def test_flows_sum_and_exhaust_flow_positive():
    for name, c in m.RUNS.items():
        q_exh = m.Q_TOTAL_SCCM - c["q_load"] - c["q_center"]
        assert q_exh > 0, name
    assert m.Q_TOTAL_SCCM - m.RUNS["fig4_optimum"]["q_load"] - m.RUNS["fig4_optimum"]["q_center"] == 65.0


def test_injectors_inside_wafer_section():
    for sens in (None, "pitch_0p61", "load_shift_minus5cm", "load_shift_plus5cm"):
        for name in m.RUNS:
            s = m.SENS[sens] if sens else {}
            pitch = s.get("pitch", m.PITCH_NOMINAL_M)
            L = (m.N_WAFERS - 1) * pitch
            first = m.TUBE_CENTER_M - L / 2.0 + s.get("shift_cm", 0.0) / 100.0
            z_c = m.TUBE_CENTER_M - first
            z_e = m.TUBE_CENTER_M + m.RUNS[name]["x_exh_cm"] / 100.0 - first
            assert 0.0 <= z_c <= L and 0.0 <= z_e <= L, (sens, name)


def test_product_test_wafers_count():
    test_wafers = [20, 26, 35, 45, 55, 65, 75, 85, 95, 105, 115, 124, 130]
    product = [w for w in test_wafers if 26 <= w <= 124]
    assert len(product) == 11 and 11 * len(m.RUNS) == 44
