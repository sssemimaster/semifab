"""docs/phase2_k1_discrepancy_thesis_check.md: 박사논문 5.5절이 적은 k1 값(RRKM 1.0e-2, 회귀 3.8e-1, 약 40배)을 엔진 매개변수로 재현한다."""
import dataclasses

from semifab import gas_kinetics as gk
from semifab.data import load_parameters


def test_k1_regression_and_rrkm_values_match_thesis_statement():
    r1 = gk.weerts_full().r1
    rrkm_A = {p.id: p.value for p in load_parameters()}["weerts1995_rrkm_gas1_A"]
    k_reg = r1.k(900.0, 100.0)
    k_rrkm = dataclasses.replace(r1, A=rrkm_A).k(900.0, 100.0)
    assert abs(k_reg / 0.38 - 1) < 0.03  # 논문: 3.8e-1 s^-1
    assert abs(k_rrkm / 1.0e-2 - 1) < 0.10  # 논문: 1.0e-2 s^-1
    assert 35 < k_reg / k_rrkm < 38  # '거의 40배'
