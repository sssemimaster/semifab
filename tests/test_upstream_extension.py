"""상류 빈 관 확장(semifab.upstream_extension)의 검증: 짧은 관 극한, 원소 수지, Holleman 결과와 플러그 근사 일치."""
import json
from pathlib import Path

import numpy as np

from semifab import gas_kinetics as gk
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
KW = dict(feed_sccm={"SiH4": 90.0}, geometry=TubeGeometry.weerts_tempress(), flow_reference=FlowReference.weerts_eq69(),
          params=gk.weerts_full(), nz=16, nr=6)


def test_short_tube_limit_matches_danckwerts_only():
    r0 = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, **KW)
    r1 = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, upstream_length_m=0.005, n_upstream=6, **KW)
    assert abs(r1.y_inlet[0] / r0.y_inlet[0] - 1.0) < 0.02
    assert abs(r1.wafer_growth_m_s.mean() / r0.wafer_growth_m_s.mean() - 1.0) < 0.02


def test_upstream_tube_balances_and_depletes():
    r0 = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, **KW)
    r1 = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, upstream_length_m=0.32, **KW)
    assert r1.si_balance_rel_error < 1e-10 and r1.h_balance_rel_error < 1e-10
    assert r1.y_inlet[0] < r0.y_inlet[0]  # 등온 빈 관은 웨이퍼부 입구 실란을 더 줄인다


def test_default_path_unchanged_by_zero_length():
    a = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, **KW)
    b = simulate_multi(temperature_K=900.0, pressure_Pa=50.0, upstream_length_m=0.0, **KW)
    assert np.array_equal(a.wafer_growth_m_s, b.wafer_growth_m_s)


def test_holleman_plug_approximation_agrees_with_diffusion_model():
    o = json.loads((ROOT / "results/phase2/upstream_entrance_check.json").read_text())
    n = json.loads((ROOT / "results/phase2/upstream_tube_holleman.json").read_text())
    for name in ("기본", "V1", "V2"):
        for flow in ("3000", "10000"):
            k = f"{name} {flow}sccm L=0.32"
            assert abs(n[k]["diff"] / o[k]["diff"] - 1.0) < 0.03, k
            assert abs(n[k]["ratio_131"] / o[k]["ratio_131_first"] - 1.0) < 0.03, k
            assert abs(n[k]["ratio_49"] / o["fig6_49"][k] - 1.0) < 0.03, k
            assert n[k]["si_err"] < 1e-10
