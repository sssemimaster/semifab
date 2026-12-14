"""후보 C1(H2 흡착 평형을 문헌 열역학으로 다시 세운 쌍)이 계산 스크립트와 일치하고 기본 모델을 건드리지 않는지 확인한다."""
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import phase2_c_surface_explore as ex  # noqa: E402
import phase2_c_thermo_kh as th  # noqa: E402

from semifab import gas_kinetics as gk  # noqa: E402


def test_frozen_pair_matches_recomputation():
    A, dH = th.c1_pair()
    assert np.isclose(gk.C1_AH, A, rtol=1e-9) and np.isclose(gk.C1_DHH, dH, rtol=1e-9)


def test_default_model_unchanged_and_only_AH_dHH_differ():
    base, c1 = gk.weerts_full(), gk.weerts_full_c1_thermo()
    assert np.isclose(base.AH, 8.99e-18, rtol=1e-3) and np.isclose(base.dHH, -360.6e3, rtol=1e-3)
    for f in base.__dataclass_fields__:
        if f not in ("AH", "dHH"):
            assert getattr(base, f) == getattr(c1, f), f


def test_c1_hydrogen_inhibition_inside_lab_band_and_ea_in_lab_range():
    c1 = gk.weerts_full_c1_thermo()
    assert 0.006 <= ex.kh_eff(c1) <= 0.4
    for curve, temps in ex.CURVES.items():
        if curve[0] == "H2":
            assert 126.0 <= ex.ea(c1, curve[0], curve[1], temps) <= 223.0, curve


def test_thermo_pair_is_physically_ordered():
    # 흡착이 발열이고 K 가 온도에 따라 줄어든다.
    assert gk.C1_DHH < 0
    c1 = gk.weerts_full_c1_thermo()
    assert c1.KH(798.15) > c1.KH(973.15)
