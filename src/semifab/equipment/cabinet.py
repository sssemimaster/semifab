"""SiH4 가스 캐비닛과 설비. docs/phase4a_preregistration.md 3절."""

from __future__ import annotations

from semifab.equipment.config import EquipmentConfig


class Cabinet:
    def __init__(self, cfg: EquipmentConfig) -> None:
        self.cfg = cfg
        self.mass_kg = cfg.cylinder_kg
        self.cylinder_open = False
        self.av_open = False
        self.efs_tripped = False
        self.locks: set[str] = set()  # 인터록이 공압 밸브를 닫고 잠근 이유
        self.door_open = False
        self.ppm = 0.0
        self.exhaust_lost_since: float | None = None
        self.exhaust_tripped = False
        self.line_break = 0.0  # 배관 파단 유량 [sccm]
        self.cooling = cfg.cooling_normal
        self.tool_exhaust = cfg.tool_exhaust_normal
        self.n2_psig = cfg.n2_normal_psig
        self.cda_psig = cfg.cda_normal_psig
        self.emo = False

    @property
    def pressure_psig(self) -> float:
        return self.cfg.cylinder_full_psig * self.mass_kg / self.cfg.cylinder_kg  # (가정) 남은 질량에 비례

    @property
    def supply_ok(self) -> bool:
        return (
            self.cylinder_open
            and self.av_open
            and not self.efs_tripped
            and not self.locks
            and self.pressure_psig > self.cfg.delivery_psig
        )

    def causes(self) -> set[str]:
        """지금 남아 있는 차단 원인."""
        c = self.cfg
        out = set()
        if self.exhaust_lost_since is not None:
            out.add("CAB_EXHAUST")
        if self.ppm >= c.gas_trip_ppm:
            out.add("GAS_LEAK")
        if self.n2_psig < c.n2_low_psig:
            out.add("N2_LOW")
        if self.cda_psig < c.cda_low_psig:
            out.add("CDA_LOW")
        if self.line_break > 0.0:
            out.add("EXCESS_FLOW")
        if self.emo:
            out.add("EMO")
        return out

    def _lock(self, code: str) -> None:
        self.locks.add(code)
        self.av_open = False

    def update(self, t: float, mfc_flow: float) -> None:
        """인터록 I13–I15, I18–I20. 같은 틱에 작동한다."""
        c = self.cfg
        if self.exhaust_lost_since is not None and t - self.exhaust_lost_since + 1e-9 >= c.exhaust_loss_s:
            self.exhaust_tripped = True
            self._lock("CAB_EXHAUST")
        if self.ppm >= c.gas_trip_ppm:
            self._lock("GAS_LEAK")
        if self.cylinder_open and self.av_open and mfc_flow + self.line_break > c.efs_limit_sccm:
            self.efs_tripped = True  # I15
        if self.n2_psig < c.n2_low_psig:
            self._lock("N2_LOW")
        if self.cda_psig < c.cda_low_psig:
            self._lock("CDA_LOW")
        if self.emo:
            self._lock("EMO")

    def reset(self) -> None:
        """차단 복귀: 원인이 사라진 잠김만 푼다. 밸브는 작업자가 다시 연다."""
        left = self.causes()
        self.locks &= left
        if "EXCESS_FLOW" not in left:
            self.efs_tripped = False
        if "CAB_EXHAUST" not in left:
            self.exhaust_tripped = False

    def open_av(self) -> bool:
        if self.locks or self.efs_tripped:
            return False
        self.av_open = True
        return True

    def consume(self, sccm: float, dt: float) -> None:
        self.mass_kg = max(0.0, self.mass_kg - sccm * dt / 60.0 * self.cfg.sih4_mg_per_sccm_min * 1e-6)

    def utility_low(self) -> bool:
        return self.cooling < self.cfg.cooling_low or self.tool_exhaust < self.cfg.tool_exhaust_low
