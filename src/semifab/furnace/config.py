"""장비 상수. (자료) = data/ 의 값, (가정) = 설계 가정. docs/phase3_preregistration.md 1절."""

from __future__ import annotations

import math
from dataclasses import dataclass
from functools import lru_cache

from semifab.data import load_datasets, load_parameters

NOTICE = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."

SIGMA = 5.670374419e-8
TORR = 101325.0 / 760.0
MTORR = TORR / 1000.0
P_ATM = 101325.0
P_ATM_SWITCH = 101000.0
T_GAS = 293.15
SCCM = P_ATM * 1e-6 / 60.0 * T_GAS / 273.15  # Pa·m³/s (가정: 0 °C 표준)


@lru_cache(maxsize=None)
def _data():
    return {p.id: p for p in load_parameters()}, {d.id: d for d in load_datasets()}


def _interp(table, x):
    """(x, y) 표의 선형 보간. 범위 밖은 끝값."""
    if x <= table[0][0]:
        return table[0][1]
    for (x0, y0), (x1, y1) in zip(table, table[1:]):
        if x <= x1:
            return y0 + (y1 - y0) * (x - x0) / (x1 - x0)
    return table[-1][1]


@dataclass(frozen=True)
class Recipe:
    sih4_sccm: float = 120.0
    temperature_C: float = 610.0
    pressure_mTorr: float = 250.0
    dep_time_s: float = 1800.0
    # 4A: 구역별 보정 (U, CU, C, CL, L) [K]. 공정 온도 단계에서만 적용한다
    zone_offset_C: tuple = (0.0, 0.0, 0.0, 0.0, 0.0)

    def valid(self) -> bool:
        zones_ok = len(self.zone_offset_C) == 5 and all(
            abs(o) <= 20.0 and 400.0 <= self.temperature_C + o <= 700.0 for o in self.zone_offset_C
        )
        return zones_ok and (
            0.0 <= self.sih4_sccm <= 200.0
            and 400.0 <= self.temperature_C <= 700.0
            and 50.0 <= self.pressure_mTorr <= 1000.0
            and self.dep_time_s > 0.0
        )


class Config:
    zones = 5
    volume = 0.17  # m³ (가정)
    soft_conductance = 3.0e-3  # m³/s (가정)
    soft_above = 10.0 * TORR  # (가정)
    gauge_tau = 0.1  # s (가정)
    mfc_delay = 0.1  # s (가정)
    mfc_tau = 0.2  # s (가정)
    sih4_full_scale = 200.0
    n2_full_scale = 20000.0
    leak_normal_mTorr_min = 1.0  # (가정)
    leak_limit_mTorr_min = 10.0  # (자료 US4897360)
    boat_travel = 1500.0  # mm (가정)

    r_wafer = 0.15
    r_tube_out = 0.21  # (가정)
    r_elem = 0.24  # (가정)
    r_ins_out = 0.40  # (가정)
    eps_tube = 0.7  # (가정)
    eps_wafer = 0.7  # (가정)
    eps_gap = 0.5  # (가정)
    end_thickness = 0.15  # m (가정)
    room_h = 10.0  # W/(m²K) (가정)
    T_room = 298.15  # (가정)
    element_mass = 8.0  # kg (가정)
    insulation_density = 200.0
    insulation_cp = 1000.0  # (가정)
    quartz_density = 2200.0  # (가정)
    wall_thickness = 0.01  # m, 두 벽 합 (가정)
    boat_mass = 1.0  # kg (가정)
    power_max = 10000.0  # W/구역 (가정)
    spike_tau = 10.0  # s (가정)
    profile_tau = 30.0  # s (가정)
    spike_trim = 50.0  # K
    overtemp_C = 900.0  # (가정)
    tc_window_C = (400.0, 750.0)  # (가정)
    sih4_pressure_limit = 1.0 * TORR  # (가정)
    ramp_C_per_min = 10.0
    # 3b (docs/phase3b_preregistration.md), revision 2 에서만 쓴다
    reference_tau = 300.0  # s, 목표 궤적 감속 시간 상수 (가정)
    reference_snap = 0.1  # K
    break_command_W = 100.0  # (가정)
    break_ratio = 0.5  # (가정)
    short_excess_W = 500.0  # (가정)

    def __init__(self) -> None:
        p, d = _data()
        v = lambda key: p[key].value
        self.pump_speed = float(v("edwards_ih160_speed")) / 3600.0
        self.pump_ultimate = float(v("edwards_ih160_ultimate_pressure")) * TORR
        lo, hi = v("mks253b_kf40_conductance")
        self.c_min, self.c_max = lo * 1e-3, hi * 1e-3
        self.stroke_time = float(v("mks253b_full_stroke_time"))
        self.boat_speed = float(v("m220_boat_speed")) / 60.0
        self.alarm_hold_s = float(v("m220_alarm_branch_delay"))
        self.alarm_abort_s = float(v("m220_alarm_abort_delay"))
        self.eps_elem = float(v("kanthal_apm_emissivity_oxidized"))
        self.r_liner = float(v("a412_liner_diameter")) / 2000.0
        self.height = float(v("a412_model_domain_height")) / 1000.0 / self.zones
        self.k_ins_table = sorted((r[1], r[2]) for r in d["fibrothal_fiber_k"].rows if r[0] == 1.0)
        self.k_quartz_table = list(d["fused_silica_k_heraeus"].rows)

        H = self.height
        cp_kanthal = _interp(list(d["kanthal_apm_cp"].rows), 610.0) * 1000.0
        cp_si = _interp(list(d["si_cp_janaf"].rows), 610.0 + 273.15) / 28.085e-3
        cp_quartz = float(v("fused_silica_mean_cp_0_900C_heraeus"))
        m_ins = math.pi * (self.r_ins_out**2 - self.r_elem**2) * H * self.insulation_density
        self.C_elem = self.element_mass * cp_kanthal + 0.5 * m_ins * self.insulation_cp
        self.C_tube = 2 * math.pi * 0.2 * self.wall_thickness * H * self.quartz_density * cp_quartz
        wafers = 120 // self.zones
        m_si = math.pi * self.r_wafer**2 * 0.775e-3 * 2329.0 * wafers
        self.C_load = m_si * cp_si + self.boat_mass * cp_quartz

    def k_ins(self, T_K: float) -> float:
        return _interp(self.k_ins_table, T_K - 273.15)

    def k_quartz(self, T_K: float) -> float:
        return _interp(self.k_quartz_table, T_K - 273.15)
