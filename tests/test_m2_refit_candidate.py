"""후보 M2(소진 자료 재적합)가 json 과 일치하고, 기본 모델은 k5 활성화 에너지 필드 추가로 바뀌지 않는지."""
import json
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk

R = 8.314462618


def test_matches_refit_json():
    p = json.loads((Path(__file__).resolve().parents[1] / "results/phase2/cross_source_refit.json").read_text())["full_fit"]["M2"]["params"]
    assert gk.M2_F == p["f"] and abs(gk.M2_E5 / 1e3 - p["E5_kJ"]) < 1e-9 and gk.M2_S == p["s_KH"] and abs(gk.M2_DHH / 1e3 - p["dHH_kJ"]) < 1e-9


def test_candidate_equals_refit_script_rates():
    import sys
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
    import phase2_cross_source_refit as m

    p = gk.weerts_full_m2_refit()
    rate = m.make_rate(gk.M2_F, gk.M2_E5, gk.M2_S, gk.M2_DHH)
    for T, pS, pH in ((898.15, 0.5, 0.0), (850.0, 3.0, 40.0), (940.0, 10.0, 5.0)):
        C = np.array([pS, 0, 0, 0, 0, pH]) / (R * T)
        assert abs(float(gk.surface_rates(T, C, p).si_growth) / rate(T, pS, pH) - 1) < 1e-9


def test_default_model_unchanged_by_ea5_field():
    b = gk.weerts_full()
    assert b.Ea5 == 0.0 and b.k5_at(800.0) == b.k5
