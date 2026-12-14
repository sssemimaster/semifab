"""docs/phase2_yeckel1989_k1_units.md: Yeckel 1989 의 k1 은 2차 상수(cm3/(mol s))이며, 논문 본문 서술(O'Neal 의 약 5배, Meyerson 의 약 140배)과 맞는지 확인한다."""
import math

R = 8.314462618
T = 896.0
C_01TORR = 0.1 * 133.322 / (R * T) * 1e-6  # mol/cm3, 순수 실란 0.1 torr


def test_second_order_reading_reproduces_papers_own_ratios():
    k_nodis, k_dis = 5.6e7, 3.9e7  # Table III, cm3/(mol s)
    first_order = k_nodis * C_01TORR
    assert abs(first_order / 0.100 - 1) < 0.02
    assert 5.0 < first_order / 1.95e-2 < 5.3  # 논문: "nearly five times" O'Neal
    assert 135 < k_dis * C_01TORR / 5e-4 < 145  # Meyerson & Jasinski 대비 약 140배
    assert k_dis / k_nodis < 0.75  # 디실란 증착을 허용하면 k1 약 30 % 감소


def test_pressure_scaling_to_100pa_is_our_extrapolation():
    k_dis = 3.9e7
    c100 = 100.0 / (R * T) * 1e-6
    assert abs(k_dis * c100 / 0.52 - 1) < 0.02  # 박사논문 환산 0.52 는 선형 압력 외삽
    assert abs(100.0 / 133.322 - 0.75) < 0.01  # 맞춤 압력은 0.1 torr, 환산 압력은 0.75 torr


def test_activation_energy_matches_cobianu_k4_exponent():
    ea = 42 * 4184.0
    assert abs(ea - 175000) / 175000 < 0.01
    literal = 6.0e7 * math.exp(-175000 / (R * T))
    assert 3.5e-3 < literal < 4.0e-3  # 문자 그대로 읽으면 896 K 에서 3.8e-3
