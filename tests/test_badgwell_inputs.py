"""Badgwell 1993 모델 입력(src/semifab/badgwell.py)과 사전 등록 규칙 시험."""
from pathlib import Path

import numpy as np
import pytest

from semifab import badgwell as bw

ROOT = Path(__file__).resolve().parents[1]


def test_geometry_and_injectors():
    g = bw.geometry()
    assert g.tube_radius_m == pytest.approx(0.145) and g.n_wafers == 150 and g.wafer_pitch_m == pytest.approx(0.00479)
    assert bw.geometry("tube").tube_radius_m == pytest.approx(0.16)
    z1, z2 = bw.injector_positions_m()
    assert z1 == pytest.approx(1.14 - 0.744) and z2 == pytest.approx(1.36 - 0.744)
    assert bw.PRESSURE_PA == pytest.approx(24.0, rel=1e-4)


def test_wafer_temperatures_exclude_bad_tc():
    wt = bw.wafer_temperatures()
    assert len(wt.wafer_number) == 11 and wt.n_tc[wt.wafer_number == 148][0] == 8
    assert wt.mean_degC.max() < 615.0 and wt.mean_degC[wt.wafer_number == 76][0] == pytest.approx(612.7, abs=0.05)


def test_profile_values_from_registration():
    g = bw.geometry()
    T = bw.z_profile(g)(np.arange(150) * g.wafer_pitch_m)
    assert T.min() == pytest.approx(843.46, abs=0.05) and T.max() == pytest.approx(870.88, abs=0.05)
    assert np.count_nonzero(T >= 863.0) == 141  # 사전 등록 6절 표


def test_profile_outside_table_raises():
    with pytest.raises(ValueError):
        bw.wafer_temperatures().profile_K()(np.array([0.5]))


def test_prediction_code_does_not_read_growth_measurements():
    for path in (ROOT / "src" / "semifab" / "badgwell.py", ROOT / "src" / "semifab" / "uq_badgwell.py",
                 ROOT / "tools" / "phase2_predict_badgwell1993.py"):
        text = path.read_text(encoding="utf-8")
        assert "fig12" not in text and "fig13" not in text, path.name
