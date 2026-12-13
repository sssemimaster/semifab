"""docs/phase2_cobianu1997_data_check.md 의 수치가 저장된 결과·데이터와 맞는지 확인한다(자료 대 자료, 모델 미실행)."""
import json
from pathlib import Path

R = Path(__file__).resolve().parents[1] / "results" / "phase2" / "cobianu1997_data_check.json"


def test_spacing_dependence_appears_only_at_high_pressure_and_grows_with_temperature():
    d = json.loads(R.read_text())["spacing_ratios"]
    assert d["550C_20Pa"]["60_over_6"] == 1.0 and d["500C_20Pa"]["60_over_6"] == 1.0
    assert d["500C_100Pa"]["60_over_6"] < d["550C_100Pa"]["60_over_6"]
    assert 1.1 < d["500C_100Pa"]["60_over_6"] < 1.25 and 1.3 < d["550C_100Pa"]["60_over_6"] < 1.4


def test_activation_energies():
    d = json.loads(R.read_text())
    assert 135 < d["Ea_20Pa_kJmol"] < 150  # 논문 서술 146
    e = d["Ea_spacing_excess_100Pa_kJmol"]
    assert 200 < e["p16"] < e["median"] < e["p84"] < 300


def test_paper_k4_sits_near_weerts_rrkm_not_regression_if_read_as_per_second():
    k = json.loads(R.read_text())["k4_vs_weerts"]
    assert abs(k["773K"]["cobianu_k4"] / k["773K"]["weerts_rrkm_100Pa"] - 1) < 0.05
    assert 1 / 3 < k["823K"]["cobianu_k4"] / k["823K"]["weerts_rrkm_100Pa"] < 3
    for t in ("773K", "823K", "896K"):
        assert k[t]["weerts_regression_100Pa"] / k[t]["cobianu_k4"] > 30
