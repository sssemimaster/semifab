"""장비 상태 기계, 레시피 단계, 인터록, 경보, 고장 (docs/phase3_preregistration.md 3–5절)."""

from __future__ import annotations

import copy
import json
import math
from dataclasses import dataclass

from semifab.furnace import control
from semifab.furnace.config import MTORR, NOTICE, P_ATM_SWITCH, SCCM, TORR, Config, Recipe
from semifab.furnace.plant import MFC, Boat, Chamber, Thermal, Throttle

STATES = ("INIT", "IDLE", "SETUP", "READY", "EXECUTING", "PAUSE", "ALARM_HOLD", "ABORTING")
COMMANDS = ("initialize", "select_recipe", "start", "hold", "resume", "abort", "ack", "reset")
TABLE = {
    ("INIT", "initialize"): "IDLE",
    ("IDLE", "select_recipe"): "SETUP",
    ("IDLE", "abort"): "ABORTING",
    ("IDLE", "reset"): "IDLE",
    ("SETUP", "abort"): "IDLE",
    ("READY", "select_recipe"): "SETUP",
    ("READY", "start"): "EXECUTING",
    ("READY", "abort"): "IDLE",
    ("READY", "reset"): "READY",
    ("EXECUTING", "hold"): "PAUSE",
    ("EXECUTING", "abort"): "ABORTING",
    ("EXECUTING", "ack"): "EXECUTING",
    ("PAUSE", "resume"): "EXECUTING",
    ("PAUSE", "abort"): "ABORTING",
    ("ALARM_HOLD", "resume"): "EXECUTING",
    ("ALARM_HOLD", "abort"): "ABORTING",
    ("ABORTING", "ack"): "ABORTING",
}
CRITICAL = ("PUMP_FAIL", "EXHAUST_FAIL", "OVERTEMP", "HEATER_SHORT", "GAS_LEAK", "CAB_EXHAUST")
RESTART_ON_RESUME = ("LEAK_FAIL", "VAC_FAIL", "TEMP_TIMEOUT", "PRESS_TIMEOUT", "BACKFILL_TIMEOUT")


@dataclass(frozen=True)
class Step:
    name: str
    sih4: bool
    n2: float
    vac: str  # "closed" | "open" | "control"
    boat: str | None  # "in" | "out" | None
    temp: str  # "standby" | "process"
    kind: str  # 종료 조건 종류
    seconds: float = 0.0


def _s(name, sih4, n2, vac, boat, temp, kind, seconds=0.0):
    return Step(name, sih4, n2, vac, boat, temp, kind, seconds)


RECIPE_STEPS = (
    _s("S01_BOAT_OUT", False, 10000, "closed", "out", "standby", "boat_out"),
    _s("S02_LOAD_WAIT", False, 10000, "closed", "out", "standby", "ack"),
    _s("S03_BOAT_IN", False, 10000, "closed", "in", "standby", "door"),
    _s("S04_EVAC1", False, 1000, "open", "in", "standby", "time", 60),
    _s("S05_EVAC2", False, 0, "open", "in", "standby", "time", 300),
    _s("S06_EVAC3", False, 0, "open", "in", "standby", "vacuum", 300),
    _s("S07_PURGE", False, 1000, "open", "in", "standby", "time", 300),
    _s("S08_EVACUATE", False, 0, "open", "in", "standby", "time", 300),
    _s("S09_LEAKCHECK", False, 0, "closed", "in", "standby", "leak", 120),
    _s("S10_EVACUATE2", False, 0, "open", "in", "standby", "time", 30),
    _s("S11_TEMP_STABILIZE", False, 0, "open", "in", "process", "temperature", 7200),
    _s("S12_SET_GASFLOWS", True, 0, "open", "in", "process", "time", 60),
    _s("S13_SET_PRESSURE", True, 0, "control", "in", "process", "pressure", 600),
    _s("S14_DEPOSIT", True, 0, "control", "in", "process", "deposit"),
    _s("S15_EVACUATE3", False, 0, "open", "in", "process", "time", 300),
    _s("S16_PURGE2", False, 1000, "open", "in", "process", "time", 300),
    _s("S17_EVACUATE4", False, 0, "open", "in", "process", "time", 300),
    _s("S18_READY_WAIT", False, 0, "open", "in", "process", "ack"),
    _s("S19_BACKFILL", False, 10000, "closed", "in", "standby", "backfill", 660),
    _s("S20_UNLOAD_OUT", False, 10000, "closed", "out", "standby", "boat_out"),
    _s("S21_UNLOAD_WAIT", False, 10000, "closed", "out", "standby", "ack"),
    _s("S22_UNLOAD_IN", False, 10000, "closed", "in", "standby", "door"),
)
ABORT_STEPS = (
    _s("AB0_SECURE", False, 10000, "closed", "in", "standby", "door"),
    _s("AB1_EVAC", False, 0, "open", "in", "standby", "time", 900),
    _s("AB2_PURGE", False, 1000, "open", "in", "standby", "time", 900),
    _s("AB3_EVAC", False, 0, "open", "in", "standby", "time", 300),
    _s("AB4_READY", False, 0, "open", "in", "standby", "ack"),
    _s("AB5_BACKFILL", False, 10000, "closed", "in", "standby", "backfill", 660),
)
IDLE_STEP = _s("IDLE", False, 0, "closed", None, "standby", "none")

_WARM: dict = {}


class Furnace:
    def __init__(self, dt: float = 0.5, standby_C: float = 610.0, cfg: Config | None = None, warmup_s: float = 4 * 3600.0,
                 revision: int = 2, plant: str = "lumped"):
        """revision=1: 3단계 첫 판(수정 전), revision=2: 히터 감시 + 목표 궤적·앞먹임.
        plant="lumped": 3단계의 뭉친 모형(기본), "field": 5K 정밀 엔진(semifab.field). 제어기·인터록은 같다."""
        if plant not in ("lumped", "field"):
            raise ValueError(f"모르는 장비 모형: {plant}")
        self._default_cfg = cfg is None
        self.cfg = cfg or Config()
        self.dt = dt
        self.standby_C = standby_C
        self.revision = revision
        c = self.cfg
        self.t = 0.0
        self.plant = plant
        self.field = None
        self.mfc_gain = 1.0  # 5K: SiH4 실제 유량 = 표시 × 이 값
        self.chamber = Chamber(c)
        self.throttle = Throttle(c)
        self.boat = Boat(c)
        self.thermal = Thermal(c, standby_C + 273.15)
        if plant == "field":
            from semifab.field import FieldPlant  # 기존 모형만 쓸 때는 부르지 않는다

            self.field = FieldPlant(c, standby_C + 273.15)
            self.chamber, self.thermal = self.field, self.field.thermal
        self.mfc_sih4 = MFC(c.sih4_full_scale, c.mfc_delay, c.mfc_tau)
        self.mfc_n2 = MFC(c.n2_full_scale, c.mfc_delay, c.mfc_tau)

        g = control.temperature_gains(c)
        self.inner = [control.PI(*g["inner"], 0.0, c.power_max) for _ in range(c.zones)]
        self.outer = [control.PI(*g["outer"], -c.spike_trim, c.spike_trim) for _ in range(c.zones)]
        self.press = control.PI(*control.pressure_gains(c if self.field is None else self._hot_cfg()), 0.0, 1.0)
        self.zone_ref = [standby_C] * c.zones  # 구역별 목표 궤적
        self.zone_model = [standby_C] * c.zones  # profile 지연을 통과시킨 목표 (rev 1 은 궤적 그대로)
        self.zone_ff = [0.0] * c.zones  # spike 설정값 앞먹임 [K]
        self.hooks = None  # 4A: 장비 확장 (semifab.equipment.Tool). None 이면 3단계 그대로
        self.probe = None  # 4B: 틱 끝에 상태를 읽기만 한다 (semifab.deposition.Recorder)
        self.tau_ff = g["tau1"]
        self.power_ref = [0.0] * c.zones  # 인터록까지 적용한 SCR 지령
        self.heater_break = False
        self.short_since: list[float | None] = [None] * c.zones
        self.contactor_reason: list[str | None] = [None] * c.zones
        self.power_cmd = [0.0] * c.zones
        self.power = [0.0] * c.zones
        self._next_temp = 0.0
        self._next_press = 0.0
        self._press_active = False

        self.state = "IDLE"
        self.recipe = Recipe()
        self.step_index: int | None = None
        self.abort_index: int | None = None
        self.step_time = 0.0
        self.stable_for = 0.0
        self.armed_for = 0.0
        self.leak_start: tuple[float, float] | None = None
        self.leak_rate: float | None = None
        self.leak_passed = False
        self.ack_flag = False
        self.since: dict[str, float] = {}
        self.latched: set[str] = set()
        self.contactor_open = [False] * c.zones
        self.faults: dict = {}
        self.manual: dict | None = None
        self.sih4_override = False  # 시험용: 단계와 무관하게 SiH4 를 요청
        self.sih4_valve = False
        self.vac_open = False
        self.soft_open = False
        self.flow_sih4 = 0.0  # 챔버로 들어간 구간 평균 유량 [sccm]
        self.flow_n2 = 0.0
        self.decision: dict = {}
        self.events: list[dict] = []
        if self.field is not None:
            self._warm_field(warmup_s)
        elif warmup_s:
            self._warmup(warmup_s)

    # ------------------------------------------------------------------ 5K 정밀 엔진
    def _hot_cfg(self) -> Config:
        """압력 제어 이득 공식에 넣을 상수: 부피만 뜨거운 관의 유효 부피(몰수/압력)로 바꾼다. 공식은 그대로."""
        g = self.field.gas
        v = g.V_gap.sum() + g.V_cell.sum()
        hot = copy.copy(self.cfg)
        hot.volume = float(g.V_cold + v * 293.15 / (self.standby_C + 273.15))
        return hot

    def empty_boat(self) -> None:
        """장비(Tool)에 붙일 때: 웨이퍼 없는 보트가 관 안에 있는 대기 상태로 시작한다."""
        self.field.set_load([False] * 120)
        self._warm_field(4 * 3600.0, "-empty")

    def _warm_field(self, seconds: float, suffix: str = "") -> None:
        """대기 온도 정상 상태. 저장된 상태(warm_state.json)가 있으면 읽고, 없으면 직접 돌린다."""
        from semifab.field.plant import warm_state

        s = warm_state(f"{self.standby_C:g}{suffix}") if self._default_cfg else None
        if s is not None:
            self.field.load_thermal_state(s["thermal"])
            for pi, v in zip(self.inner + self.outer, s["pi"]):
                pi.I, pi.out = v
            self.power_cmd, self.power = list(s["power_cmd"]), list(s["power"])
            return
        for _ in range(int(round(seconds / self.dt))):
            self.tick()
        self.t = self._next_temp = self._next_press = 0.0
        self.thermal.energy_in = self.thermal.energy_loss = 0.0

    def warm_snapshot(self) -> dict:
        return {"thermal": self.field.thermal_state(), "pi": [[p.I, p.out] for p in self.inner + self.outer],
                "power_cmd": list(self.power_cmd), "power": list(self.power)}

    # ------------------------------------------------------------------ 초기 정상 상태
    def _warmup(self, seconds: float) -> None:
        key = (self.dt, self.standby_C, seconds, self.revision)
        if key not in _WARM or not self._default_cfg:
            for _ in range(int(round(seconds / self.dt))):
                self.tick()
            _WARM[key] = copy.deepcopy((self.thermal, self.inner, self.outer, self.power_cmd, self.power))
        self.thermal, self.inner, self.outer, self.power_cmd, self.power = copy.deepcopy(_WARM[key])
        self.thermal.cfg = self.cfg
        self.t = self._next_temp = self._next_press = 0.0
        self.thermal.energy_in = self.thermal.energy_loss = 0.0

    # ------------------------------------------------------------------ 센서
    @property
    def powered(self) -> bool:
        return "power_fail" not in self.faults and "emo" not in self.faults

    # 가운데 구역(C)의 값. 구역 보정이 없으면 모든 구역이 같다
    @property
    def temp_ref(self) -> float:
        return self.zone_ref[2]

    @property
    def temp_model(self) -> float:
        return self.zone_model[2]

    @property
    def ff(self) -> float:
        return self.zone_ff[2]

    def zone_target(self, i: int) -> float:
        """공정 온도 단계에서 구역 i 의 목표 [°C]."""
        return self.recipe.temperature_C + self.recipe.zone_offset_C[i]

    def read_tc(self, which: str, i: int) -> float | None:
        if self.faults.get("tc_break") == (i, which):
            return None
        v = getattr(self.thermal, which)[i] - 273.15
        drift = self.faults.get("tc_drift")
        if drift is not None and which == "profile" and drift[0] == i:
            v += drift[1]  # 5K: 열전대가 어긋나 읽음
        return v

    def current_step(self) -> Step:
        if self.state == "ABORTING":
            return ABORT_STEPS[self.abort_index]
        if self.state in ("EXECUTING", "PAUSE", "ALARM_HOLD"):
            return RECIPE_STEPS[self.step_index]
        return IDLE_STEP

    # ------------------------------------------------------------------ 명령
    def _log(self, kind: str, **kw) -> None:
        self.events.append({"t": round(self.t, 3), "kind": kind, **kw})

    def _blocking(self) -> bool:
        pump = "pump_stop" in self.faults or "exhaust_fail" in self.faults
        tc = any(self.read_tc(w, i) is None for w in ("spike", "profile") for i in range(self.cfg.zones))
        return pump or tc or any(self.contactor_open) or self.heater_break or not self.powered

    def command(self, name: str, recipe: Recipe | None = None) -> bool:
        new = TABLE.get((self.state, name))
        if new is None:
            return False
        if self.hooks is not None and not self.hooks.allow(name):
            return False
        if name == "initialize" and not self.powered:
            return False
        if name == "select_recipe":
            recipe = recipe or Recipe()
            if not recipe.valid():
                return False
            self.recipe = recipe
        if name == "start" and self.latched:
            return False
        if name == "ack":
            step = self.current_step()
            if step.kind != "ack":
                return False
            self.ack_flag = True
        if name == "resume" and self.state == "ALARM_HOLD":
            if self._blocking():
                return False
            if self.latched.intersection(RESTART_ON_RESUME):
                self._reset_step_clock()
            self.latched.clear()  # resume 를 경보 확인으로 본다
            self.since.clear()
        if name == "resume":
            self.armed_for = 0.0
        if name == "reset":
            self._reset_alarms()
        old, self.state = self.state, new
        if name == "start":
            self.step_index = 0
            self._reset_step_clock()
        if name == "abort" and new == "ABORTING":
            self._enter_abort()
        if new == "IDLE" and name == "abort":
            self.step_index = None
        self._log("command", name=name, state=old, to=new)
        return True

    def _reset_alarms(self) -> None:
        self.contactor_open = [False] * self.cfg.zones
        self.contactor_reason = [None] * self.cfg.zones
        self.short_since = [None] * self.cfg.zones
        for i in range(self.cfg.zones):
            v = self.read_tc("spike", i)
            if v is not None and v > self.cfg.overtemp_C:
                self.contactor_open[i], self.contactor_reason[i] = True, "overtemp"
        gone = set(self.latched)
        if "pump_stop" in self.faults:
            gone.discard("PUMP_FAIL")
        if "exhaust_fail" in self.faults:
            gone.discard("EXHAUST_FAIL")
        if any(self.contactor_open):
            gone.discard("OVERTEMP")
        if self.heater_break:
            gone.discard("HEATER_BREAK")
        if "tc_break" in self.faults:
            gone.discard("TC_BREAK")
        if self.hooks is not None:
            gone -= {code for code, active in self.hooks.conditions().items() if active}
        self.latched -= gone

    def _reset_step_clock(self) -> None:
        self.step_time = self.stable_for = self.armed_for = 0.0
        self.leak_start = None
        self.ack_flag = False

    def _enter_abort(self) -> None:
        self.abort_index = 0
        self.step_index = None
        self.leak_passed = False
        self._reset_step_clock()

    # ------------------------------------------------------------------ 고장
    def inject(self, name: str, value=None) -> None:
        self.faults[name] = value
        if name == "mfc_drift":
            self.mfc_gain = 1.0 + float(value)
        if name == "gauge_drift":
            self.chamber.gauge_gain = 1.0 + float(value)

    def clear(self, name: str) -> None:
        self.faults.pop(name, None)
        if name == "mfc_stuck":
            self.mfc_sih4.stuck = self.mfc_n2.stuck = None
        if name == "throttle_stuck":
            self.throttle.stuck = None
        if name == "mfc_drift":
            self.mfc_gain = 1.0
        if name == "gauge_drift":
            self.chamber.gauge_gain = 1.0

    # ------------------------------------------------------------------ 한 틱
    def tick(self) -> None:
        cfg, dt = self.cfg, self.dt
        powered = self.powered
        if not powered and self.state != "INIT":
            self._log("state", state=self.state, to="INIT", cause="power_fail")
            self.state, self.step_index, self.abort_index = "INIT", None, None
            self.latched.add("POWER_FAIL")
            self.leak_passed = False
        if "mfc_stuck" in self.faults:
            gas, flow = self.faults["mfc_stuck"]
            (self.mfc_sih4 if gas == "SiH4" else self.mfc_n2).stuck = flow
        if "throttle_stuck" in self.faults:
            self.throttle.stuck = self.faults["throttle_stuck"]

        step = self.current_step()
        manual = self.manual if self.state == "IDLE" else None
        want_sih4 = self.recipe.sih4_sccm if step.sih4 and self.state != "ALARM_HOLD" else 0.0
        want_n2, vac, boat = float(step.n2), step.vac, step.boat
        p_sp = self.recipe.pressure_mTorr * MTORR
        if step.temp == "process":
            targets = [self.zone_target(i) for i in range(cfg.zones)]
        else:
            targets = [self.standby_C] * cfg.zones
        ramp = cfg.ramp_C_per_min
        if manual is not None:
            want_sih4, want_n2 = manual.get("sih4", 0.0), manual.get("n2", 0.0)
            vac, boat = manual.get("vac", "closed"), manual.get("boat")
            p_sp = manual.get("p_sp", p_sp)
            if "temp" in manual:
                targets = [manual["temp"]] * cfg.zones
            ramp = manual.get("ramp", ramp)
        if self.sih4_override:
            want_sih4 = self.recipe.sih4_sccm

        # 보트 (I8: 대기압 스위치 미만이면 문을 열지 않는다)
        target = None
        if powered and boat is not None:
            target = cfg.boat_travel if boat == "in" else 0.0
            if target < self.boat.pos and self.boat.door_closed and self.chamber.gauge < P_ATM_SWITCH:
                target = None
        if self.hooks is not None and self.hooks.boat_locked():
            target = None  # I22
        was_closed = self.boat.door_closed
        gauge_before = self.chamber.gauge
        self.boat.advance(dt, target)
        door_closed = self.boat.door_closed
        if not door_closed:
            self.leak_passed = False

        # 히터
        self.zone_ff = [0.0] * cfg.zones
        if powered and self.state != "INIT":
            step_max = ramp / 60.0 * dt
            for i in range(cfg.zones):
                diff = targets[i] - self.zone_ref[i]
                if self.revision == 1:
                    self.zone_ref[i] += min(max(diff, -step_max), step_max)
                elif abs(diff) <= cfg.reference_snap:
                    self.zone_ref[i] = targets[i]
                else:
                    move = min(max(diff * dt / cfg.reference_tau, -step_max), step_max)
                    self.zone_ref[i] += move
                    self.zone_ff[i] = self.tau_ff * move / dt
        if self.revision == 1:
            self.zone_model = list(self.zone_ref)
        else:
            lag = 1.0 - math.exp(-dt / cfg.profile_tau)
            for i in range(cfg.zones):
                self.zone_model[i] += (self.zone_ref[i] - self.zone_model[i]) * lag
        for i in range(cfg.zones):
            v = self.read_tc("spike", i)
            if v is not None and v > cfg.overtemp_C and not self.contactor_open[i]:
                self.contactor_open[i], self.contactor_reason[i] = True, "overtemp"  # I5
                self._log("interlock", name="I5", zone=i)
        heating = powered and self.state != "INIT"
        if heating and self.t + 1e-9 >= self._next_temp:
            self._next_temp = self.t + 1.0
            for i in range(cfg.zones):
                spike, prof = self.read_tc("spike", i), self.read_tc("profile", i)
                if spike is None or prof is None or self.contactor_open[i]:
                    self.power_cmd[i] = 0.0
                    continue
                inner = self.inner[i]
                sat = 1 if inner.out >= inner.hi else (-1 if inner.out <= inner.lo else 0)
                trim = self.outer[i].update(self.zone_model[i] - prof, 1.0, block=sat)
                self.power_cmd[i] = inner.update(self.zone_ref[i] + self.zone_ff[i] + trim - spike, 1.0)
        for i in range(cfg.zones):
            p = self.power_cmd[i] if heating else 0.0
            if self.read_tc("spike", i) is None or self.read_tc("profile", i) is None:
                p = 0.0  # I6
            if self.contactor_open[i] or not powered:
                p = 0.0
            self.power_ref[i] = p
            if self.faults.get("heater_stuck_on") == i:
                p = cfg.power_max
            if self.faults.get("heater_open") == i:
                p = 0.0
            if self.contactor_open[i] or not powered:
                p = 0.0
            self.power[i] = p
        if self.revision >= 2:
            self._watch_heaters()

        # 배기 경로 (I1, I4, I7)
        pump_ok = powered and "pump_stop" not in self.faults
        exhaust_ok = "exhaust_fail" not in self.faults
        i4 = powered and not (pump_ok and exhaust_ok)
        path = vac != "closed" and door_closed and powered and not i4
        if self.hooks is not None:
            path = path and self.hooks.vac_ok()  # I19
        soft = path and self.chamber.gauge > cfg.soft_above
        self.vac_open, self.soft_open = path, soft

        if vac == "control" and path and not soft:
            e = self.chamber.gauge - p_sp
            if not self._press_active:
                self.press.I = self.throttle.u - self.press.Kc * e  # 무충격 전환
                self._press_active = True
                self._next_press = self.t
            if self.t + 1e-9 >= self._next_press:
                self._next_press = self.t + 0.5
                self.throttle.command = self.press.update(e, 0.5)
        else:
            self._press_active = False
            self.throttle.command = 1.0
        self.throttle.advance(dt)

        # SiH4 허용 (I2)
        tc = [self.read_tc(w, i) for w in ("spike", "profile") for i in range(cfg.zones)]
        lo, hi = cfg.tc_window_C
        critical = bool(self.latched.intersection(CRITICAL))
        conditions = {
            "door_closed": door_closed,
            "leak_passed": self.leak_passed,
            "gauge": self.chamber.gauge,
            "pump_ok": pump_ok,
            "exhaust_ok": exhaust_ok,
            "tc": tc,
            "vac_open": path,
            "critical": critical,
            "powered": powered,
        }
        permit = (
            door_closed
            and self.leak_passed
            and self.chamber.gauge < cfg.sih4_pressure_limit
            and pump_ok
            and exhaust_ok
            and all(v is not None and lo <= v <= hi for v in tc)
            and path
            and not critical
            and powered
        )
        if self.hooks is not None:
            permit = permit and self.hooks.sih4_ok()  # 가스 캐비닛 공급
        self.sih4_valve = permit and want_sih4 > 0.0
        self.decision = {
            **conditions,
            "sih4_valve": self.sih4_valve,
            "vac_open_cmd": path,
            "soft_open": soft,
            "boat_opening": was_closed and not door_closed,
            "gauge_at_open": gauge_before,
        }

        # 기체
        if self.sih4_valve:
            self.mfc_sih4.set(want_sih4, self.t)
            q_sih4 = self.mfc_sih4.advance(self.t, dt)
        else:
            self.mfc_sih4.shut()
            q_sih4 = 0.0
        if not powered:
            self.mfc_n2.shut()
            q_n2 = 1000.0  # I7: 상시 열림 퍼지
        else:
            self.mfc_n2.set(1000.0 if i4 else want_n2, self.t)
            q_n2 = self.mfc_n2.advance(self.t, dt)
        self.flow_sih4, self.flow_n2 = q_sih4, q_n2
        leak = self.faults.get("leak", cfg.leak_normal_mTorr_min)
        q_true = q_sih4 if self.mfc_gain == 1.0 else q_sih4 * self.mfc_gain  # 표시는 flow_sih4, 실제로 들어간 양은 q_true
        S = 0.0
        if path:
            S = self.throttle.speed(cfg.soft_conductance) if soft else self.throttle.speed()
        if self.field is not None:
            if self.hooks is not None and not door_closed:
                self.field.set_load([w is not None for w in self.hooks.boat])
            self.field.advance(dt, self.power, self.boat.inserted, q_true, q_n2, S, leak, not door_closed)
        else:
            Q = (q_true + q_n2) * SCCM + leak * MTORR / 60.0 * cfg.volume
            self.chamber.advance(dt, Q, S, not door_closed)
            self.thermal.advance(dt, self.power, self.boat.inserted)
        self.t += dt

        if self.probe is not None:
            self.probe(self)  # 이 틱의 유량·압력·온도 (단계가 넘어가기 전)
        self._alarms(p_sp)
        self._advance_step(p_sp)

    # ------------------------------------------------------------------ 히터 감시 (3b)
    def _watch_heaters(self) -> None:
        cfg = self.cfg
        self.heater_break = False
        for i in range(cfg.zones):
            ref, got = self.power_ref[i], self.power[i]
            if ref >= cfg.break_command_W and got < cfg.break_ratio * ref:
                self.heater_break = True  # I10, 3 s 지속은 경보 처리에서 센다
            if got - ref <= cfg.short_excess_W:
                self.short_since[i] = None
                continue
            if self.short_since[i] is None:
                self.short_since[i] = self.t
            if self.t + self.dt - self.short_since[i] + 1e-9 >= cfg.alarm_hold_s:  # I11
                self.contactor_open[i], self.contactor_reason[i] = True, "short"
                self.power[i] = self.power_ref[i] = 0.0
                self.short_since[i] = None
                self._log("interlock", name="I11", zone=i)

    # ------------------------------------------------------------------ 경보
    def _conditions(self, p_sp: float) -> dict[str, bool]:
        cfg = self.cfg
        running = self.state in ("EXECUTING", "PAUSE")
        dep = running and RECIPE_STEPS[self.step_index].kind == "deposit"
        mfc_dev = False
        for mfc, live in ((self.mfc_sih4, self.sih4_valve), (self.mfc_n2, self.powered)):
            if live and mfc.setpoint > 0 and self.t - mfc.changed_at >= 10.0:
                mfc_dev |= abs(mfc.flow - mfc.setpoint) > 0.1 * mfc.setpoint
        temps = [self.read_tc("profile", i) for i in range(cfg.zones)]
        found = {
            "PUMP_FAIL": self.powered and "pump_stop" in self.faults,
            "EXHAUST_FAIL": self.powered and "exhaust_fail" in self.faults,
            "OVERTEMP": any(o and r != "short" for o, r in zip(self.contactor_open, self.contactor_reason)),
            "HEATER_SHORT": any(o and r == "short" for o, r in zip(self.contactor_open, self.contactor_reason)),
            "HEATER_BREAK": self.heater_break,
            "TC_BREAK": any(self.read_tc(w, i) is None for w in ("spike", "profile") for i in range(cfg.zones)),
            "MFC_DEV": mfc_dev,
            "PRESS_DEV": dep and self.armed_for >= 120.0 and abs(self.chamber.gauge - p_sp) > 0.05 * p_sp,
            "TEMP_DEV": dep and any(v is not None and abs(v - self.zone_target(i)) > 10.0 for i, v in enumerate(temps)),
        }
        if self.hooks is not None:
            found.update(self.hooks.conditions())
        return found

    def _alarms(self, p_sp: float) -> None:
        cfg = self.cfg
        for code, active in self._conditions(p_sp).items():
            if not active:
                self.since.pop(code, None)
                continue
            start = self.since.setdefault(code, self.t - self.dt)
            held = self.t - self.dt - start
            if held + 1e-9 < cfg.alarm_hold_s:
                continue
            if code not in self.latched:
                self.latched.add(code)
                self._log("alarm", code=code)
            if code in CRITICAL and held + 1e-9 >= cfg.alarm_abort_s and self.state in ("EXECUTING", "PAUSE", "ALARM_HOLD"):
                self._log("state", state=self.state, to="ABORTING", cause=code)
                self.state = "ABORTING"
                self._enter_abort()
            elif self.state in ("EXECUTING", "PAUSE"):
                self._hold_for(code)

    def _hold_for(self, code: str) -> None:
        if code not in self.latched:
            self.latched.add(code)
            self._log("alarm", code=code)
        self._log("state", state=self.state, to="ALARM_HOLD", cause=code)
        self.state = "ALARM_HOLD"

    # ------------------------------------------------------------------ 단계 진행
    def _advance_step(self, p_sp: float) -> None:
        if self.state == "SETUP":
            self.state = "READY"
            return
        if self.state not in ("EXECUTING", "ABORTING"):
            return
        step, dt = self.current_step(), self.dt
        self.step_time += dt
        self.armed_for += dt
        done = False
        k = step.kind
        if k == "boat_out":
            done = self.boat.pos <= 0.0
        elif k == "door":
            done = self.boat.door_closed
        elif k == "ack":
            done = self.ack_flag
        elif k == "time":
            done = self.step_time >= step.seconds
        elif k == "vacuum":
            if self.step_time >= step.seconds:
                if self.chamber.gauge < TORR:
                    done = True
                else:
                    self._hold_for("VAC_FAIL")
        elif k == "leak":
            if self.leak_start is None and self.step_time >= 5.0:
                self.leak_start = (self.t, self.chamber.gauge)  # 실제 시각(HOLD 중에도 압력은 오른다)
            if self.step_time >= step.seconds:
                t0, p0 = self.leak_start
                self.leak_rate = (self.chamber.gauge - p0) / (self.t - t0) * 60.0 / MTORR
                if self.leak_rate <= self.cfg.leak_limit_mTorr_min:
                    done = self.leak_passed = True
                else:
                    self.leak_passed = False  # I3
                    self._hold_for("LEAK_FAIL")
        elif k == "temperature":
            ok = all(
                abs(self.zone_ref[i] - self.zone_target(i)) < 1e-9
                and (v := self.read_tc("profile", i)) is not None
                and abs(v - self.zone_target(i)) <= 1.0
                for i in range(self.cfg.zones)
            )
            self.stable_for = self.stable_for + dt if ok else 0.0
            done = self.stable_for >= 60.0
            if not done and self.step_time >= step.seconds:
                self._hold_for("TEMP_TIMEOUT")
        elif k == "pressure":
            ok = abs(self.chamber.gauge - p_sp) <= 0.05 * p_sp
            self.stable_for = self.stable_for + dt if ok else 0.0
            done = self.step_time >= 120.0 and self.stable_for >= 10.0
            if not done and self.step_time >= step.seconds:
                self._hold_for("PRESS_TIMEOUT")
        elif k == "deposit":
            done = self.step_time >= self.recipe.dep_time_s
        elif k == "backfill":
            done = self.step_time >= step.seconds and self.chamber.gauge >= P_ATM_SWITCH
            if not done and self.state == "EXECUTING" and self.step_time >= 1800.0:
                self._hold_for("BACKFILL_TIMEOUT")
        if not done:
            return
        self._log("step_done", step=step.name, seconds=round(self.step_time, 3))
        self._reset_step_clock()
        if self.state == "ABORTING":
            self.abort_index += 1
            if self.abort_index == len(ABORT_STEPS):
                self.state, self.abort_index = "IDLE", None
                self._log("state", state="ABORTING", to="IDLE", cause="abort_done")
        else:
            self.step_index += 1
            if self.step_index == len(RECIPE_STEPS):
                self.state, self.step_index = "IDLE", None
                self._log("state", state="EXECUTING", to="IDLE", cause="recipe_done")

    # ------------------------------------------------------------------ 편의·출력
    def run(self, seconds: float) -> None:
        for _ in range(int(math.ceil(seconds / self.dt - 1e-9))):
            self.tick()

    def run_until(self, predicate, limit_s: float = 6 * 3600.0, auto_ack: bool = True) -> bool:
        end = self.t + limit_s
        while self.t < end:
            if predicate(self):
                return True
            if auto_ack and self.state in ("EXECUTING", "ABORTING") and self.current_step().kind == "ack" and not self.ack_flag:
                self.command("ack")
            self.tick()
        return predicate(self)

    def snapshot(self) -> dict:
        n = self.cfg.zones
        return {
            "notice": NOTICE,
            "t": self.t,
            "state": self.state,
            "step": self.current_step().name,
            "pressure_Pa": self.chamber.gauge,
            "throttle": self.throttle.u,
            "sih4_sccm": self.flow_sih4,
            "n2_sccm": self.flow_n2,
            "boat_mm": self.boat.pos,
            "spike_C": [self.read_tc("spike", i) for i in range(n)],
            "profile_C": [self.read_tc("profile", i) for i in range(n)],
            "power_W": list(self.power),
            "latched": sorted(self.latched),
        }

    def export_log(self) -> str:
        lines = [json.dumps({"notice": NOTICE}, ensure_ascii=False)]
        lines += [json.dumps(e, ensure_ascii=False, sort_keys=True) for e in self.events]
        return "\n".join(lines) + "\n"
