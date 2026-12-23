"""정밀 엔진을 퍼니스에 연결한다: 열(FieldThermal) + 가스·막(FieldGas) + 압력계. 제어기·인터록·레시피는 semifab.furnace 그대로."""

from __future__ import annotations

import copy
import json
import math
from pathlib import Path

import numpy as np

from semifab.confidence import Confidence
from semifab.field.gas import FieldGas
from semifab.field.thermal import N_PED, N_WAFERS, FieldThermal
from semifab.furnace.config import P_ATM, Config

WARM_FILE = Path(__file__).with_name("warm_state.json")
TAG = Confidence.UNRESOLVED_HYPOTHESIS  # 방사율·받침·여백 배치가 가정이라 가장 약한 것을 따른다
PM_WARN_M, PM_LIMIT_M = 5.0e-6, 25.0e-6  # 관 벽 막 두께 (US 4657616, US 6706205)


class FieldPlant:
    """Furnace 가 부르는 창구. chamber 로도 쓰인다(P, gauge)."""

    def __init__(self, cfg: Config, T0_K: float, nr: int = 10, nz_wall: int = 60, nz_gas: int = 40) -> None:
        self.cfg = cfg
        self.thermal = FieldThermal(cfg, T0_K, nr=nr, nz=nz_wall)
        self.gas = FieldGas(cfg, nr=nr, nz=nz_gas)
        self.gauge = P_ATM
        self.gauge_gain = 1.0
        nd = N_PED + N_WAFERS
        self.film_top = np.zeros((nd, nr))  # m, 원판 윗면(웨이퍼 앞면)
        self.film_bottom = np.zeros((nd, nr))
        self.runs_since_clean = 0
        self._load_key = None
        self.ticks = 0
        self.set_load(np.ones(N_WAFERS, dtype=bool))

    # ------------------------------------------------------------------ 압력(장비 쪽 이름)
    @property
    def P(self) -> float:
        return self.gas.P

    # ------------------------------------------------------------------ 적재
    def set_load(self, wafers) -> None:
        w = np.asarray(wafers, dtype=bool)
        key = w.tobytes()
        if key == self._load_key:
            return
        th = self.thermal
        arrived = w & ~th.present[N_PED:] if self._load_key is not None else w
        self.film_top[N_PED:][arrived] = 0.0
        self.film_bottom[N_PED:][arrived] = 0.0
        self._load_key = key
        th.set_load(w)
        g = self.gas
        keep = (g.wall_film, g.dome_film, g.totals, g.P)
        if not g.fresh:
            g.totals["vent"] += g.inventory()
        g.set_stack(th.present, th)
        g.wall_film, g.dome_film, g.totals, g.P = keep

    # ------------------------------------------------------------------ 한 틱
    def advance(self, dt: float, power, inserted: float, sih4: float, n2: float, S: float, leak: float, door_open: bool) -> None:
        th, g = self.thermal, self.gas
        th.gas["P"], th.gas["y"] = g.P, g.mean_y() if not g.fresh else {"SiH4": 0.0, "H2": 0.0, "N2": 1.0}
        th.advance(dt, power, inserted)
        if door_open:
            if not g.fresh:
                g.totals["vent"] += g.inventory()
                g.fresh = True
                self._zero_rates()
            g.P = P_ATM
        else:
            D = th.D[th.idx]
            T_gap = 0.5 * (D[1:] + D[:-1])
            T_ax = np.interp(g.zc, th.z_wall, th.Tw)
            if g.fresh:
                g.fill(P_ATM, T_gap, T_ax)
                g.totals["vent"] -= g.inventory()  # 문을 닫을 때 들어 있던 N2
            g.film_dt = 0.0
            g.step(dt, (sih4, 0.0, n2, 0.0), S, T_gap, T_ax, D[-1], leak)
            if g.film_dt > 0.0:  # 조성을 푼 틱에만 막이 쌓인다(밀린 시간만큼 한꺼번에)
                i = th.idx
                self.film_top[i[:-1]] += g.growth_gap * g.film_dt
                self.film_bottom[i[1:]] += g.growth_gap * g.film_dt
                self.film_top[i[-1]] += g.growth_top * g.film_dt
        target = g.P if self.gauge_gain == 1.0 else g.P * self.gauge_gain
        self.gauge = target + (self.gauge - target) * math.exp(-dt / self.cfg.gauge_tau)
        self.ticks += 1

    def _zero_rates(self) -> None:
        g = self.gas
        g.growth_gap = np.zeros_like(g.growth_gap)
        g.growth_wall = np.zeros(g.nz)
        g.growth_top = np.zeros(g.nr)
        g.growth_dome = 0.0

    # ------------------------------------------------------------------ 읽기
    def wafer_growth(self) -> np.ndarray:
        """(120, 고리) 웨이퍼 앞면의 지금 성장 속도 m/s. 없는 웨이퍼는 0."""
        g, i = self.gas, self.thermal.idx
        out = np.zeros((N_PED + N_WAFERS, g.nr))
        if len(g.growth_gap) == len(i) - 1:
            out[i[:-1]] = g.growth_gap
            out[i[-1]] = g.growth_top
        return out[N_PED:]

    def wafer_film(self) -> np.ndarray:
        """(120, 고리) 웨이퍼 앞면 막 두께 m."""
        return self.film_top[N_PED:]

    def wall_film_max(self) -> float:
        return float(self.gas.wall_film.max())

    def pm_status(self) -> str:
        w = self.wall_film_max()
        return "limit" if w >= PM_LIMIT_M else "warn" if w >= PM_WARN_M else "ok"

    def clean_tube(self) -> None:
        """관 세정: 벽·천장·받침의 막을 0 으로."""
        self.gas.wall_film[:] = 0.0
        self.gas.dome_film = 0.0
        self.film_top[:N_PED] = 0.0
        self.film_bottom[:N_PED] = 0.0
        self.runs_since_clean = 0

    # ------------------------------------------------------------------ 예열 상태(대기 정상 상태)의 저장
    def thermal_state(self) -> dict:
        t = self.thermal
        return {"D": t.D.tolist(), "Tw": t.Tw.tolist(), "Te": t.Te.tolist(), "Td": t.Td, "Tb": t.Tb.tolist(),
                "spike": list(t.spike), "profile": list(t.profile)}

    def load_thermal_state(self, s: dict) -> None:
        t = self.thermal
        t.D, t.Tw, t.Te, t.Tb = (np.array(s[k], dtype=float) for k in ("D", "Tw", "Te", "Tb"))
        t.Td, t.spike, t.profile = float(s["Td"]), list(s["spike"]), list(s["profile"])
        t.energy_in = t.energy_loss = 0.0


_FILE_CACHE: dict = {}


def warm_state(key: str):
    if not _FILE_CACHE and WARM_FILE.exists():
        _FILE_CACHE.update(json.loads(WARM_FILE.read_text(encoding="utf-8")))
    s = _FILE_CACHE.get(key)
    return copy.deepcopy(s)
