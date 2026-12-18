"""4A 장비 상수. (자료) = data/ 의 값, (계산), (가정). docs/phase4a_preregistration.md 2–3절."""

from __future__ import annotations

from semifab.data import load_parameters

BOAT_SLOTS = 120  # 1번이 맨 아래 (가정)
MONITOR_SLOTS = (13, 37, 61, 85, 108)  # (가정)
DUMMY_BOTTOM = 7  # 1–7번 (가정)
DUMMY_TOP_FROM = 113  # 113–120번 (가정)


def slot_kind(slot: int) -> str:
    """보트 칸의 표준 종류."""
    if slot <= DUMMY_BOTTOM or slot >= DUMMY_TOP_FROM:
        return "dummy"
    return "monitor" if slot in MONITOR_SLOTS else "product"


class EquipmentConfig:
    foup_move_s = 30.0  # (가정)
    foup_open_s = 20.0  # (가정)
    foup_close_s = 10.0  # (가정)
    efs_limit_sccm = 500.0  # (가정)
    gas_warn_ppm = 2.5  # (자료 MIT 관행: 기준의 절반)
    cooling_low = 10.0  # L/min (가정)
    cooling_normal = 12.0  # (가정)
    tool_exhaust_low = 120.0  # m³/h (가정)
    n2_low_psig = 20.0  # (가정)
    cda_normal_psig = 80.0  # (가정)
    cda_low_psig = 60.0  # (가정)
    sih4_mg_per_sccm_min = 1.433  # (계산) 32.12 g/mol / 22414 cm³/mol

    def __init__(self) -> None:
        p = {x.id: x for x in load_parameters()}
        v = lambda key: p[key].value
        self.carrier_slots = int(v("us8979469_carrier_slots"))
        # (계산) 150장을 2포크로 옮긴 시간 → 1회 이동 시간
        self.move_s = float(v("us8979469_two_fork_150_wafer_time")) / (150 / 2)
        self.openers = int(v("us8510790_pod_openers"))
        self.load_ports = int(v("alpha303i_listing_load_ports"))
        self.stocker = int(v("alpha303i_listing_stocker_carriers"))
        self.forks = int(v("alpha303i_listing_forks"))
        self.product_wafers = int(v("alpha303i_listing_product_wafers"))
        self.cylinder_kg = float(v("matheson_sih4_cylinder_fill"))
        self.cylinder_full_psig = float(v("matheson_sih4_cylinder_pressure")[1])
        self.cylinder_change_psig = float(v("smc_sih4_cylinder_change_pressure"))
        self.delivery_psig = float(v("tempress_lpcvd_delivery_pressure"))
        self.n2_normal_psig = float(v("tempress_n2_regulator_pressure"))
        self.gas_trip_ppm = float(v("aiga_silane_alarm_level"))
        self.exhaust_loss_s = float(v("us7109131_exhaust_loss_delay"))
        self.tool_exhaust_normal = float(v("svcs_vertical_exhaust_flow"))
