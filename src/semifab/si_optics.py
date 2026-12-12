"""실리콘 적외선 흡수 계수: Timans 1993 띠간격 흡수 모형(식 6–11)과 Sato 자료 맞춤식(식 24).

계수는 data/parameters/optics.yaml 에서만 읽는다. 자유 운반자 흡수 전체 모형(식 12–15)은
고유 운반자 농도 식(Morin & Maita)이 아직 저장소에 없어 넣지 않았다.
"""

from __future__ import annotations

import math
from functools import lru_cache

from semifab.data import load_parameters

K_B_EV = 8.617333262e-5  # eV/K (CODATA 2018)
HC_EV_UM = 1.239841984  # eV·µm


@lru_cache(maxsize=1)
def _p() -> dict[str, float]:
    return {x.id: x.value for x in load_parameters() if x.id.endswith("_timans1993")}


def band_gap_ev(T: float) -> float:
    """식 (11): Eg(T) = Eg(0) − A T² / (B + T)."""
    p = _p()
    return p["si_eg0_timans1993"] - p["si_eg_varshni_A_timans1993"] * T**2 / (p["si_eg_varshni_B_timans1993"] + T)


def _F(x: float, c_sqrt: float, c_quad: float, x0: float) -> float:
    if x <= 0:
        return 0.0
    if x < x0:
        return c_sqrt * math.sqrt(x)
    return c_sqrt * math.sqrt(x) + c_quad * (x - x0) ** 2


def bandgap_absorption(wavelength_um: float, T: float) -> float:
    """식 (6)–(10) 의 합, 1/cm. 포논 흡수(a)·방출(e) 갈래."""
    p = _p()
    E = HC_EV_UM / wavelength_um
    Eg = band_gap_ev(T)
    x0 = p["si_bg_x0_timans1993"]
    total = 0.0
    for i, (cs, cq) in enumerate(
        [
            (p["si_bg_F1_sqrt_timans1993"], p["si_bg_F1_quad_timans1993"]),
            (p["si_bg_F2_sqrt_timans1993"], p["si_bg_F2_quad_timans1993"]),
        ],
        start=1,
    ):
        th = p[f"si_phonon_theta{i}_timans1993"]
        kth = K_B_EV * th
        total += _F(E - Eg + kth, cs, cq, x0) / math.expm1(th / T)
        total += _F(E - Eg - kth, cs, cq, x0) / (-math.expm1(-th / T))
    total /= E
    for i, key in ((3, "si_bg_alpha3_coef_timans1993"), (4, "si_bg_alpha4_coef_timans1993")):
        th = p[f"si_phonon_theta{i}_timans1993"]
        x = E - Eg + K_B_EV * th
        if x >= 0:
            total += p[key] * x**2 / (E * math.expm1(th / T))
    return total


def free_carrier_absorption_sato_fit(wavelength_um: float, T: float) -> float:
    """식 (24): α = 0.175 λ² T^1.5 exp(−7000/T), 1/cm. Sato 1967 자료 맞춤식(비교용)."""
    p = _p()
    return (
        p["si_fc_sato_fit_prefactor_timans1993"]
        * wavelength_um**2
        * T**1.5
        * math.exp(-p["si_fc_sato_fit_temperature_timans1993"] / T)
    )
