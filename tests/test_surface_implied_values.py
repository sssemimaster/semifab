"""모델이 내포한 표면 값 점검 (docs/phase2_candidate_search_20261213.md 6절). 문헌과 다른 값이 있으면 알아채려는 용도이며 합격 기준이 아니다."""
import math

import numpy as np

from semifab import gas_kinetics as gk

R = 8.314462618


def _s0(T):
    p = gk.weerts_full()
    vbar = math.sqrt(8 * R * T / (math.pi * 0.03212))
    return p.k5 * p.site_density / (vbar / 4)


def test_bare_surface_sticking_near_greve_value():
    """맨 표면 점착 확률이 898 K 에서 2.3e-3. Greve UHV/CVD 리뷰의 4e-3(다른 탈착 값으로 맞춘 값) 과 2배 안."""
    assert 1.5e-3 < _s0(898.0) < 3.0e-3


def test_rsc_independent_of_flux_at_1313K_and_decreasing_at_983K():
    """Buss 1988 초록: 1040 °C 에서 플럭스 무관, 710 °C 에서 플럭스에 따라 감소. 모델도 같은 방향이다(크기 비교는 아님)."""
    p = gk.weerts_full()

    def rsc(T, pa):
        c = pa / (R * T)
        th = float(gk.vacant_fraction(T, np.array([c, 0, 0, 0, 0, 0.0]), p))
        return th**2

    assert abs(rsc(1313.0, 10.0) / rsc(1313.0, 1e-3) - 1) < 0.01
    assert rsc(983.0, 10.0) / rsc(983.0, 1e-3) < 0.6


def test_h2_desorption_below_surface_science_values():
    """898 K 에서 모델 k13 은 Höfer·Si(100) 58 kcal/mol 값보다 5–9배 작다(Sandia 값보다는 큼)."""
    k_model = gk.weerts_full().k13(898.0)
    k_hofer = 2.0e15 * math.exp(-2.48 * 96485.33212 / (R * 898.0))
    k_si100 = 5.5e15 * math.exp(-58 * 4184 / (R * 898.0))
    assert 4 < k_hofer / k_model < 6
    assert 7 < k_si100 / k_model < 10


def test_kh_center_scale_from_lab_values():
    """중앙 후보의 A_H 배율 = 연구실 K 기하 평균 / 모델 K. 숫자가 문서(docs/phase2_consensus_reference.md 7절)와 같아야 한다."""
    labs = [0.006, 0.0085, 0.03, 0.04, 0.35]
    gm = math.exp(sum(math.log(v) for v in labs) / len(labs))
    assert abs(gm - 0.02925) < 1e-4
    assert abs(gk.KH_CENTER_SCALE - gm / 0.46) < 1e-6
    assert gk.weerts_full_kh_center().AH == gk.weerts_full().AH * gk.KH_CENTER_SCALE
    assert gk.weerts_full_kh_center().dHH == gk.weerts_full().dHH
