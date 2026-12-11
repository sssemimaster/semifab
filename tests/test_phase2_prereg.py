"""2단계 사전 등록(docs/phase2_preregistration.md)의 고정 상태를 지킨다.

- 미리 저장한 예측 파일의 공칭값이 지금 코드로 다시 계산한 값과 같아야 한다(모델이 바뀌면 깨진다).
- 예측을 만드는 코드는 검증 보류 실측을 읽지 않는다.
"""

import csv
import json
from pathlib import Path

import numpy as np
import pytest

from semifab import uq_reactor
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.reactor_multi import simulate_multi

ROOT = Path(__file__).resolve().parents[1]
PRED = ROOT / "results" / "phase2" / "weerts_tempress_predictions.csv"
META = ROOT / "results" / "phase2" / "weerts_tempress_predictions_meta.json"


def _rows():
    with open(PRED) as f:
        return list(csv.DictReader(f))


def test_prediction_file_shape_and_band():
    rows = _rows()
    assert len(rows) == 4 * 30
    for r in rows:
        lo, nom, hi = float(r["growth_lo95_nm_s"]), float(r["growth_nominal_nm_s"]), float(r["growth_hi95_nm_s"])
        assert 0 < lo <= nom <= hi
    meta = json.loads(META.read_text())
    assert meta["n_samples"] == 64 and meta["grid_nominal"] == [60, 20]
    assert {c["case"] for c in meta["cases"]} == {"T850_P50", "T900_P50", "T950_P50", "T900_P25"}


@pytest.mark.parametrize("T,p", [(850, 50), (900, 50), (950, 50), (900, 25)])
def test_frozen_nominal_reproduces(T, p):
    rows = [r for r in _rows() if r["case"] == f"T{T}_P{p}"]
    frozen = np.array([float(r["growth_nominal_nm_s"]) for r in rows])
    res = simulate_multi(temperature_K=T, pressure_Pa=p, feed_sccm={"SiH4": 90}, geometry=TubeGeometry.weerts_tempress(),
                         flow_reference=FlowReference.weerts_eq69(), nz=60, nr=20)
    assert np.allclose(res.wafer_growth_m_s * 1e9, frozen, rtol=1e-9, atol=0)
    z = np.array([float(r["z_reactor_m"]) for r in rows])
    assert z[0] == pytest.approx(0.32) and z[-1] == pytest.approx(0.61)


def test_prediction_code_does_not_read_holdout():
    for path in (ROOT / "tools" / "phase2_predictions.py", ROOT / "src" / "semifab" / "uq_reactor.py"):
        text = path.read_text(encoding="utf-8")
        assert "load_datasets" not in text
        assert "weerts1996_fig2" not in text.replace("실측(weerts1996_fig2)은 읽지 않는다", "")


def test_input_uncertainty_values():
    u = uq_reactor.tempress_input_uncertainty(900.0, 90.0)
    assert u.temperature_uniformity_K == 1.0
    assert u.thermocouple_K == pytest.approx(0.004 * 626.85)
    assert u.pressure_rel == pytest.approx(0.005)
    assert u.flow_rel == pytest.approx(0.01 * 200 / 90)
    assert u.tube_radius_range_m == pytest.approx((0.066, 0.0675))
    assert uq_reactor.tempress_input_uncertainty(900.0, 90.0, 2).thermocouple_K == pytest.approx(0.0075 * 626.85)


def test_propagation_smoke_temperature_dominates():
    """작은 격자·표본 2개로 경로만 확인. 온도 민감도가 다른 실험 조건 입력보다 크다."""
    r = uq_reactor.propagate_tempress(temperature_K=900.0, pressure_Pa=50.0, sih4_sccm=90.0, n_samples=2,
                                      grid_nominal=(20, 8), grid_samples=(16, 8))
    s = {k: max(abs(a), abs(b)) for k, (a, b) in r.sensitivity_rel.items()}
    assert s["temperature"] > 5 * max(s["pressure"], s["flow"], s["tube_radius"])
    assert np.all(r.lo95_m_s <= r.nominal_growth_m_s) and np.all(r.nominal_growth_m_s <= r.hi95_m_s)
