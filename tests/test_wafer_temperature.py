"""5J-1 웨이퍼 온도층 단위 시험 (판정은 tools/phase5j1_judge.py, 여기는 코드 실수 확인용)."""

import numpy as np
import pytest

from semifab import wafer_temperature as wt

Z = (883.15,) * 5
P0 = wt.LayerParams(pitch_m=0.0085)


def test_isothermal_exact_without_end_cap_droop():
    f = wt.solve_field(Z, wt.LayerParams(f_end=0.0, pitch_m=0.0085))
    assert np.abs(f.wafer_T_K - 883.15).max() < 1e-6
    assert np.abs(f.theta_K).max() < 1e-6


def test_energy_conservation_and_max_principle():
    z = (900.0, 890.0, 880.0, 885.0, 895.0)
    for fe in (0.0, 0.5):
        f = wt.solve_field(z, wt.LayerParams(f_end=fe, pitch_m=0.0085))
        a = f.axial
        assert abs(a.band_gain_W.sum() + a.cap_gain_W.sum()) <= 1e-8 * np.abs(a.band_gain_W).sum() + 1e-12
        assert f.wafer_T_K.min() >= min(min(z), *a.cap_K) - 1e-9
        assert f.wafer_T_K.max() <= max(z) + 1e-9


def test_radial_matches_analytic_solution():
    f = wt.solve_field(Z, P0)
    i = 2
    q, h = float(f.axial.band_gain_W[i]), float(f.axial.neighbor_conductance_W_K[i])
    r, th = wt.solve_radial(q, h, P0)
    assert np.abs(th - wt.radial_analytic(r, q, h, P0)).max() <= 1e-3 * np.abs(th).max()


def test_monotone_zone_response():
    base = wt.solve_field(Z, P0).wafer_T_K
    up = wt.solve_field((883.15,) * 4 + (893.15,), P0).wafer_T_K - base
    assert up.min() >= -1e-9 and up.max() <= 10.0 + 1e-6 and up[11] > up[107]


def test_virtual_metrology_excludes_dummies():
    r_mm = np.linspace(0, 150, 18)
    prof = np.tile(100.0 + 0.001 * r_mm**2, (120, 1))
    a = wt.virtual_metrology(prof, r_mm)
    prof2 = prof.copy()
    prof2[:10] *= 0.1
    prof2[110:] *= 3.0
    assert wt.virtual_metrology(prof2, r_mm)["sites"]["9"]["mean_range_pct"] == a["sites"]["9"]["mean_range_pct"]
    prof3 = prof.copy()
    prof3[40] *= 1.5
    assert wt.virtual_metrology(prof3, r_mm)["sites"]["49"]["per_slot"][41]["mean"] != a["sites"]["49"]["per_slot"][41]["mean"]
    assert len(wt.site_radii_m("9")) == 9 and len(wt.site_radii_m("49")) == 49


def test_no_physics_in_web_js():
    import pathlib, re

    for p in pathlib.Path("web").glob("*.js"):
        txt = p.read_text(encoding="utf-8")
        assert not re.search(r"5\.67\d*e-8|5\.67037", txt), p
