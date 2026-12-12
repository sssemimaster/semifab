"""Kleijn 1991 학위논문(Weerts 1995 가 전송 물성을 인용한 자료)과 우리 전송 물성의 대조.

목적: 산업 사례 입구 가장자리 불균일도 불일치(test_reactor_multi 의 strict xfail)의 후보에서
'원저자와 다른 전송 물성'을 지울 수 있는지 확인한다. 아무 값도 맞추려고 고치지 않는다.
"""

import numpy as np
import pytest

from semifab import reactor_multi as rm
from semifab.data import load_parameters
from semifab.reactor1d import FlowReference, TubeGeometry
from semifab.transport import omega11

PRM = {p.id: p for p in load_parameters()}


def _v(pid):
    return float(PRM[pid].value)


# Kleijn 부록 C 화학종 → 우리 매개변수 키(같아야 하는 값들)
_SAME = {
    "sih2": ["sih2_lj_{}_chemkin"],
    "si2h6": ["si2h6_lj_{}_chemkin"],
    "si2h4": ["h3sisih_lj_{}_chemkin", "h2sisih2_lj_{}_chemkin"],  # 원문은 Si2H4 한 줄, 이성질체 구분 없음
    "sih4": ["sih4_lj_{}_svehla", "sih4_lj_{}_chemkin"],
    "h2": ["h2_lj_{}_svehla"],
}

_RANGES = [("0p3_1", 0.3, 1.0), ("1_3", 1.0, 3.0), ("3_10", 3.0, 10.0), ("10_30", 10.0, 30.0)]


def kleijn_omega_d(t):
    """Kleijn 부록 D 의 Ω_D(T*) 구간별 3차 다항식(원문 그대로, 구간 경계에서 연속이 아님)."""
    t = float(t)
    for rng, lo, hi in _RANGES:
        if lo <= t < hi or (rng == "10_30" and t == 30.0):
            a = [_v(f"kleijn1991_omegaD_{rng}_a{k}") for k in range(4)]
            return a[0] + a[1] * t + a[2] * t ** 2 + a[3] * t ** 3
    raise ValueError(f"T*={t} 는 Kleijn 다항식 범위(0.3–30) 밖")


@pytest.mark.parametrize("species", sorted(_SAME))
def test_kleijn_lj_values_equal_ours(species):
    """원저자가 쓴 LJ 값과 우리 값이 숫자 그대로 같다 → LJ 값은 불일치 원인이 아니다."""
    for key in _SAME[species]:
        assert _v(f"kleijn1991_{species}_lj_sigma") == _v(key.format("sigma"))
        assert _v(f"kleijn1991_{species}_lj_epsilon") == _v(key.format("epsilon"))


def test_kleijn_omega_d_close_to_neufeld():
    """Kleijn 다항식은 Neufeld 식과 0.3–30 전 범위에서 0.8 % 안 (조사: 최대 0.78 %, T*≈11.3).

    850–950 K 에서 우리 화학종 쌍의 T* 는 2.8–10.7 이다.
    """
    ts = np.linspace(0.3, 30.0, 2000)
    rel = np.array([kleijn_omega_d(t) / float(omega11(t)) - 1 for t in ts])
    assert np.abs(rel).max() < 8e-3
    # 원문 다항식에는 구간 경계 불연속이 있다(T*=10 에서 약 0.7 %). 원문 그대로 둔다
    a9 = [_v(f"kleijn1991_omegaD_3_10_a{k}") for k in range(4)]
    left = sum(a9[k] * 10.0 ** k for k in range(4))
    assert abs(kleijn_omega_d(10.0) / left - 1) == pytest.approx(6.8e-3, abs=1e-3)


def _kleijn_patched_matrix(original):
    eps = {s: _v(rm._LJ_KEYS[s][1]) for s in rm.gk.SPECIES}

    def patched(T, p):
        D, tag, src = original(T, p)
        D = D.copy()
        for i, a in enumerate(rm.gk.SPECIES):
            for j, b in enumerate(rm.gk.SPECIES):
                if i != j:
                    t = T / np.sqrt(eps[a] * eps[b])
                    D[i, j] *= float(omega11(t)) / kleijn_omega_d(t)  # D ∝ 1/Ω_D
        return D, tag, src + ("kleijn_thesis_1991",)
    return patched


def test_kleijn_collision_integral_does_not_explain_edge_gap(monkeypatch):
    """Ω_D 를 Kleijn 다항식으로 바꿔도 산업 사례 입구 가장자리 불균일도는 0.01 %p 안에서만 움직인다.

    원문과의 차이는 약 2 %p 이므로 충돌 적분 근사의 차이로는 설명되지 않는다(조사 결과, 맞춤 아님).
    격자는 비용 때문에 test_reactor_multi 의 case65 보다 거칠다(비교는 같은 격자끼리).
    """
    geo = TubeGeometry(
        tube_radius_m=_v("weerts1995_case65_tube_radius"), wafer_radius_m=_v("weerts1995_case65_wafer_radius"),
        wafer_pitch_m=_v("weerts1995_case65_wafer_spacing"), n_wafers=int(_v("weerts1995_case65_n_wafers")),
        boat_area_ratio=0.0, sources=("weerts_thesis_1995",))
    kw = dict(temperature_K=_v("weerts1995_case65_temperature"), pressure_Pa=_v("weerts1995_case65_pressure"),
              feed_sccm={"SiH4": _v("weerts1995_case65_sih4_flow")}, geometry=geo,
              flow_reference=FlowReference.weerts_eq69(), nz=30, nr=16)
    base = rm.simulate_multi(**kw)
    monkeypatch.setattr(rm, "diffusivity_matrix", _kleijn_patched_matrix(rm.diffusivity_matrix))
    alt = rm.simulate_multi(**kw)
    d_edge = 100 * (alt.edge_nonuniformity_cells() - base.edge_nonuniformity_cells())
    assert np.abs(d_edge).max() < 0.01
    assert np.abs(alt.wafer_growth_m_s / base.wafer_growth_m_s - 1).max() < 2e-3
