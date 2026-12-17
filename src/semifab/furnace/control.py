"""PI 제어기와 이득 공식 (docs/phase3_preregistration.md 2절). 이득은 공식으로만 정한다."""

from __future__ import annotations

from semifab.furnace.config import MTORR, SCCM, Config
from semifab.furnace.plant import Thermal

DESIGN_T_K = 610.0 + 273.15
DESIGN_SIH4 = 120.0
DESIGN_P = 250.0 * MTORR
SPIKE_DEAD = 10.0
PRESSURE_DEAD = 0.6


class PI:
    """위치형 PI + 조건부 적분(포화된 방향으로는 적분하지 않음)."""

    def __init__(self, Kc: float, tau_i: float, lo: float, hi: float) -> None:
        self.Kc, self.tau_i, self.lo, self.hi = Kc, tau_i, lo, hi
        self.I = 0.0
        self.out = 0.0

    def update(self, e: float, dt: float, block: int = 0) -> float:
        trial = self.I + self.Kc * e * dt / self.tau_i
        u = self.Kc * e + trial
        winding = (u > self.hi and e > 0) or (u < self.lo and e < 0) or block * e > 0
        if not winding:
            self.I = trial
        self.out = min(max(self.Kc * e + self.I, self.lo), self.hi)
        return self.out


def temperature_gains(cfg: Config) -> dict:
    G = 4.0 * Thermal(cfg, DESIGN_T_K).rad_et * DESIGN_T_K**3
    inner = (cfg.C_elem / (2 * SPIKE_DEAD), min(cfg.C_elem / G, 8 * SPIKE_DEAD))
    tau1 = (cfg.C_tube + cfg.C_load) / G
    theta_o = 2 * SPIKE_DEAD + 30.0
    outer = (tau1 / (2 * theta_o), min(tau1, 8 * theta_o))
    return {"G_ET": G, "tau1": tau1, "inner": inner, "outer": outer}


def pressure_gains(cfg: Config) -> tuple[float, float]:
    Q = DESIGN_SIH4 * SCCM
    S_eff = Q / (DESIGN_P - cfg.pump_ultimate)
    S = cfg.pump_speed
    C = 1.0 / (1.0 / S_eff - 1.0 / S)
    dS_du = (S / (S + C)) ** 2 * (cfg.c_max - cfg.c_min)
    tau1 = cfg.volume / S_eff
    k = -(DESIGN_P - cfg.pump_ultimate) * dS_du / S_eff
    tau_c = cfg.stroke_time
    Kc = tau1 / (abs(k) * (tau_c + PRESSURE_DEAD))
    return Kc, min(tau1, 4 * (tau_c + PRESSURE_DEAD))

