"""후보 구조(빈 자리 불요 중간체 흡착): 기본값은 기존 식과 같고, 켜면 중간체 속도가 θ 와 무관하다."""
import numpy as np

from semifab import gas_kinetics as gk

T = 898.15
C = np.array([1.2e-2, 3e-7, 4e-5, 2e-9, 1e-9, 4e-4])  # SiH4, SiH2, Si2H6, H3SiSiH, H2SiSiH2, H2 [mol/m³]


def test_default_is_off_and_matches_legacy_formula():
    p = gk.weerts_full()
    assert p.vacancy_free_intermediates is False and p.vacancy_free_disilane is False
    th = gk.vacant_fraction(T, C, p)
    s = gk.surface_rates(T, C, p)
    L = p.site_density
    ref = [p.k5 * C[0] * th**2 * L, p.k6 * C[1] * th * L, p.k7 * C[2] * th * L, p.k8 * C[3] * th**2 * L, p.k9 * C[4] * th**2 * L]
    assert np.allclose(s.global_rates, ref, rtol=1e-14, atol=0)


def test_candidate_intermediate_rates_do_not_depend_on_theta():
    p = gk.weerts_full_vacancy_free()
    s = gk.surface_rates(T, C, p)
    L = p.site_density
    assert np.isclose(s.global_rates[1], p.k6 * C[1] * L, rtol=1e-14)
    assert np.isclose(s.global_rates[3], p.k8 * C[3] * L, rtol=1e-14)
    assert np.isclose(s.global_rates[4], p.k9 * C[4] * L, rtol=1e-14)
    assert np.isclose(s.global_rates[2], p.k7 * C[2] * s.theta * L, rtol=1e-14)  # Si2H6 는 이 후보에서는 그대로


def test_candidate_surface_balance_and_si_conservation():
    for p in (gk.weerts_full_vacancy_free(), gk.weerts_full_vacancy_free().__class__(**{**gk.weerts_full_vacancy_free().__dict__, "vacancy_free_disilane": True})):
        s = gk.surface_rates(T, C, p)
        # Si 원자: 기체에서 사라진 Si = 성장 (Si2H6 반응은 SiH4 를 되돌려 주므로 production 에 이미 반영)
        si = float(np.dot(gk.SI_ATOMS, s.production))
        assert np.isclose(-si, s.si_growth, rtol=1e-12)
        h = float(np.dot(gk.H_ATOMS, s.production))
        assert abs(h) < 1e-12 * abs(s.production).max()


def test_no_surface_vacancy_use_when_only_free_intermediates():
    # 빈 자리가 필요한 종이 없고 H2 가 없으면 θ = 1
    p = gk.weerts_full_vacancy_free()
    from dataclasses import replace
    p2 = replace(p, vacancy_free_disilane=True)
    C0 = np.array([0.0, 3e-7, 0.0, 2e-9, 1e-9, 0.0])
    assert float(gk.vacant_fraction(T, C0, p2)) == 1.0
