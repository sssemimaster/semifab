"""장비 한 대: 3단계 Furnace 에 FOUP·이송기·가스 캐비닛·설비를 붙인다. docs/phase4a_preregistration.md."""

from __future__ import annotations

from semifab.equipment.cabinet import Cabinet
from semifab.equipment.carriers import Carrier
from semifab.equipment.config import BOAT_SLOTS, MONITOR_SLOTS, EquipmentConfig, slot_kind
from semifab.equipment.robot import Robot
from semifab.furnace.config import NOTICE, Recipe
from semifab.furnace.machine import TABLE, Furnace

RUNNING = ("EXECUTING", "PAUSE", "ALARM_HOLD")
ACTIVE = ("CHARGING", "DISCHARGING")
CHARGE_STEP, DISCHARGE_STEP = "S02_LOAD_WAIT", "S21_UNLOAD_WAIT"


class Tool:
    def __init__(self, furnace: Furnace | None = None) -> None:
        self.cfg = EquipmentConfig()
        self.furnace = furnace or Furnace()
        self.cabinet = Cabinet(self.cfg)
        self.robot = Robot()
        self.carriers: dict[str, Carrier] = {}
        self.boat: list[str | None] = [None] * BOAT_SLOTS  # [0] 이 1번(맨 아래)
        self.boat_count = 0
        self.fork: list[str] = []
        self.history: list[dict] = []  # 장착한 이동. 회수는 거꾸로
        self.used: set[str] = set()  # 웨이퍼를 내준 FOUP
        self.foup_job: dict | None = None
        self.wanted: str | None = None  # 이송기가 열어 달라는 FOUP
        self.load_seq = 0
        self.recovering = False
        self.robot_fault_at: int | None = None
        self.robot_fault_active = False
        self.warned: set[str] = set()
        self.furnace.hooks = self
        if self.furnace.field is not None:  # 5K: 빈 보트로 시작
            self.furnace.empty_boat()

    def _log(self, what: str, **kw) -> None:
        self.furnace._log("equip", what=what, **kw)

    # ================================================================== Furnace 연결점
    def allow(self, name: str) -> bool:
        if name == "ack":
            return self.furnace.current_step().name not in (CHARGE_STEP, DISCHARGE_STEP)
        if name == "start":
            return not self.start_refusals()
        if name == "resume":
            return not self.resume_refusals()
        if name == "select_recipe":
            return not self.recovering
        return True

    def boat_locked(self) -> bool:
        return self.robot.move is not None  # I22

    def vac_ok(self) -> bool:
        return self.cabinet.cda_psig >= self.cfg.cda_low_psig  # I19

    def sih4_ok(self) -> bool:
        return self.cabinet.supply_ok

    def conditions(self) -> dict[str, bool]:
        f, c, cab = self.furnace, self.cfg, self.cabinet
        return {
            "GAS_LEAK": cab.ppm >= c.gas_trip_ppm,
            "CAB_EXHAUST": cab.exhaust_tripped and cab.exhaust_lost_since is not None,
            "EXCESS_FLOW": cab.efs_tripped,
            "N2_LOW": cab.n2_psig < c.n2_low_psig,
            "CDA_LOW": cab.cda_psig < c.cda_low_psig,
            "UTILITY_LOW": cab.utility_low(),
            "SUPPLY_LOST": f.state in ("EXECUTING", "PAUSE") and f.current_step().sih4 and not cab.supply_ok,
        }

    # ================================================================== 시작·재개 거부
    def wafers_on_tool(self, kind: str) -> int:
        return sum(
            c.count() for c in self.carriers.values()
            if c.kind == kind and c.state != "AWAY" and not c.rejected and not c.finished
        )

    def _common_refusals(self) -> list[str]:
        c, cab, out = self.cfg, self.cabinet, []
        if not cab.cylinder_open:
            out.append("용기 밸브 닫힘")
        if not cab.av_open:
            out.append("공압 밸브 닫힘")
        if cab.efs_tripped:
            out.append("과류 차단 작동")
        out += [f"차단 잠김 {x}" for x in sorted(cab.locks)]
        if cab.pressure_psig <= c.delivery_psig:
            out.append("실린더 압력 부족")
        if cab.cooling < c.cooling_low:
            out.append("냉각수 부족")
        if cab.tool_exhaust < c.tool_exhaust_low:
            out.append("장비 배기 부족")
        if cab.n2_psig < c.n2_low_psig:
            out.append("N2 공급압 부족")
        if cab.cda_psig < c.cda_low_psig:
            out.append("압축공기 부족")
        if cab.emo:
            out.append("EMO")
        return out

    def start_refusals(self) -> list[str]:
        cab, out = self.cabinet, self._common_refusals()
        f = self.furnace
        if cab.door_open:
            out.append("캐비닛 문 열림")
        if cab.ppm >= self.cfg.gas_warn_ppm:
            out.append("SiH4 검지")
        if "pump_stop" in f.faults:
            out.append("펌프 정지")
        if "exhaust_fail" in f.faults:
            out.append("배기 처리 이상")
        if self.boat_count:
            out.append("보트에 웨이퍼 있음")
        if self.robot.state != "IDLE" or not self.robot.home or self.recovering:
            out.append("이송기가 원점 대기가 아님")
        product = self.wafers_on_tool("product")
        if product < 1:
            out.append("제품 웨이퍼 없음")
        if self.wafers_on_tool("monitor") < len(MONITOR_SLOTS):
            out.append("모니터 웨이퍼 부족")
        need_dummy = BOAT_SLOTS - len(MONITOR_SLOTS) - min(product, self.cfg.product_wafers)
        if self.wafers_on_tool("dummy") < need_dummy:
            out.append("더미 웨이퍼 부족")
        return out

    def resume_refusals(self) -> list[str]:
        cab, out = self.cabinet, self._common_refusals()
        if cab.ppm >= self.cfg.gas_trip_ppm:
            out.append("SiH4 검지")
        if cab.exhaust_lost_since is not None:
            out.append("캐비닛 배기 상실")
        if self.robot_fault_active:
            out.append("이송기 이상")
        if self.furnace.current_step().name == CHARGE_STEP and self.boat_count + len(self.fork) < BOAT_SLOTS:
            slot = self._lowest_empty()
            if slot is not None and self._source_for(slot)[1] is None:
                out.append("웨이퍼 부족")
        return out

    def command(self, name: str, recipe: Recipe | None = None) -> bool:
        if (self.furnace.state, name) in TABLE and name in ("start", "resume"):
            reasons = self.start_refusals() if name == "start" else self.resume_refusals()
            if reasons:
                self._log("refused", name=name, reasons=reasons)
                return False
        return self.furnace.command(name, recipe)

    # ================================================================== 작업자 조작
    def ports_used(self) -> int:
        ejecting = self.foup_job is not None and self.foup_job["event"] == "eject"
        return sum(c.state == "PORT" for c in self.carriers.values()) + ejecting

    def place(self, carrier: Carrier) -> bool:
        old = self.carriers.get(carrier.id)
        if (old is not None and old is not carrier) or self.ports_used() >= self.cfg.load_ports:
            return False
        if len(carrier.slots) != self.cfg.carrier_slots or not carrier.fire("place"):
            return False
        carrier.finished = carrier.eject_requested = False
        self.carriers[carrier.id] = carrier
        self._log("foup", id=carrier.id, event="place", foup_kind=carrier.kind, wafers=carrier.count())
        return True

    def take(self, cid: str) -> bool:
        c = self.carriers.get(cid)
        if c is None or (self.foup_job and self.foup_job["id"] == cid) or not c.fire("take"):
            return False
        self._log("foup", id=cid, event="take")
        return True

    def request_eject(self, cid: str) -> bool:
        c = self.carriers.get(cid)
        in_boat = any(m["carrier"] == cid for m in self.history) or (
            self.robot.move is not None and self.robot.move["carrier"] == cid
        )
        if c is None or self.furnace.state != "IDLE" or c.state not in ("STOCK", "DOCKED", "OPEN") or in_boat:
            return False
        c.eject_requested = True
        return True

    def set_defect(self, cid: str, slot: int, what: str) -> bool:
        c = self.carriers.get(cid)
        if c is None or c.state == "OPEN" or what not in ("double", "cross") or c.slots[slot - 1] is None:
            return False
        c.defects[slot] = what
        return True

    def cab(self, action: str) -> bool:
        k = self.cabinet
        if action == "open_door":
            k.door_open = True
        elif action == "close_door":
            k.door_open = False
        elif action == "open_cylinder":
            k.cylinder_open = True
        elif action == "close_cylinder":
            k.cylinder_open = False
        elif action == "open_av":
            if not k.open_av():
                return False
        elif action == "close_av":
            k.av_open = False
        elif action == "reset":
            k.reset()
        else:
            return False
        self._log("cabinet", action=action)
        return True

    def recover_wafers(self) -> bool:
        """IDLE 에서 보트에 남은 웨이퍼를 원래 FOUP 으로."""
        f = self.furnace
        if (f.state != "IDLE" or not f.powered or not self.history or self.robot.state == "FAULT"
                or (f.boat.door_closed and f.chamber.gauge < 101000.0)):
            return False
        self.recovering = True
        f.manual = {"boat": "out"}
        self._log("recover_wafers")
        return True

    def recover_robot(self) -> bool:
        if self.robot.state != "FAULT" or self.robot_fault_active or not self.furnace.powered:
            return False
        self.robot.fire("recover")
        self._log("robot", event="recover")
        return True

    # ================================================================== 고장
    def inject(self, name: str, value=None) -> None:
        k = self.cabinet
        if name == "cab_exhaust":
            if k.exhaust_lost_since is None:
                k.exhaust_lost_since = self.furnace.t
        elif name == "gas_ppm":
            k.ppm = value
        elif name == "line_break":
            k.line_break = value
        elif name == "cooling":
            k.cooling = value
        elif name == "tool_exhaust":
            k.tool_exhaust = value
        elif name == "n2_psig":
            k.n2_psig = value
        elif name == "cda_psig":
            k.cda_psig = value
        elif name == "emo":
            k.emo = True
            self.furnace.inject("emo", True)
        elif name == "robot_fault":
            if value is None:
                self._robot_fault()
            else:
                self.robot_fault_at = value  # 그 번호의 이동이 시작될 때
        else:
            self.furnace.inject(name, value)

    def clear(self, name: str) -> None:
        k = self.cabinet
        if name == "cab_exhaust":
            k.exhaust_lost_since = None
        elif name == "gas_ppm":
            k.ppm = 0.0
        elif name == "line_break":
            k.line_break = 0.0
        elif name == "cooling":
            k.cooling = self.cfg.cooling_normal
        elif name == "tool_exhaust":
            k.tool_exhaust = self.cfg.tool_exhaust_normal
        elif name == "n2_psig":
            k.n2_psig = self.cfg.n2_normal_psig
        elif name == "cda_psig":
            k.cda_psig = self.cfg.cda_normal_psig
        elif name == "emo":
            k.emo = False
            self.furnace.clear("emo")
        elif name == "robot_fault":
            self.robot_fault_at, self.robot_fault_active = None, False
        else:
            self.furnace.clear(name)

    def _robot_fault(self) -> None:
        if not self.robot.fire("fault"):
            return
        self.robot_fault_active = True
        self._log("robot", event="fault")
        if self.furnace.state in ("EXECUTING", "PAUSE"):
            self.furnace._hold_for("TRANSFER_ERR")

    # ================================================================== 한 틱
    def tick(self) -> None:
        f = self.furnace
        self.cabinet.update(f.t, f.flow_sih4)
        self._warnings()
        self._couple()
        if f.powered:
            self._foup_tick(f.dt)
            self._robot_tick(f.dt)
            self._auto_ack()
        f.tick()
        self.cabinet.consume(f.flow_sih4 * f.mfc_gain, f.dt)  # 실린더는 실제로 나간 만큼 줄어든다(표시 오차가 없으면 같은 값)

    def _warnings(self) -> None:
        k, c = self.cabinet, self.cfg
        for code, on in (
            ("DOOR_OPEN", k.door_open and self.furnace.state in RUNNING),  # I12
            ("CYLINDER_LOW", k.pressure_psig < c.cylinder_change_psig),  # I16
            ("GAS_WARN", k.ppm >= c.gas_warn_ppm),
        ):
            if not on:
                self.warned.discard(code)
            elif code not in self.warned:
                self.warned.add(code)
                self._log("warning", code=code)

    def _stop_recovery(self) -> None:
        if self.recovering:
            self.recovering = False
            self.furnace.manual = None

    def _couple(self) -> None:
        """퍼니스 상태를 보고 이송기를 움직이거나 멈춘다."""
        f, r = self.furnace, self.robot
        if not f.powered:
            if (r.move is not None or r.state in ACTIVE) and r.state != "FAULT":
                r.fire("fault")
                self._log("robot", event="fault")
            self._stop_recovery()
            return
        state, step = f.state, f.current_step().name
        if state != "IDLE":
            self._stop_recovery()
        job = None
        if state in RUNNING and step == CHARGE_STEP:
            job = "CHARGING"
        elif state in RUNNING and step == DISCHARGE_STEP:
            job = "DISCHARGING"
        elif self.recovering:
            job = "DISCHARGING"
            if not self.history and r.home:
                f.manual = {"boat": "in"}
                if f.boat.door_closed:
                    self._stop_recovery()
                    job = None
        if state in ("PAUSE", "ALARM_HOLD"):
            if r.state in ACTIVE:
                r.fire("stop")
        elif job is None:
            if r.state in ACTIVE or r.state == "PAUSED":
                r.fire("cancel")
        else:
            if r.state == "FAULT" and not self.robot_fault_active and state == "EXECUTING":
                r.fire("recover")
            if r.state == "PAUSED" and not r.fire("resume" if r.prior == job else "cancel"):
                r.fire("cancel")
            down = f.boat.pos <= 0.0
            if r.state == "IDLE" and r.home and down:
                if job == "CHARGING" and self.boat_count == 0:
                    r.fire("charge", down, True)
                elif job == "DISCHARGING" and self.history:
                    r.fire("discharge", down, False)

    def _auto_ack(self) -> None:
        f = self.furnace
        if f.state != "EXECUTING" or not self.robot.home:
            return
        step = f.current_step().name
        if (step == CHARGE_STEP and self.boat_count == BOAT_SLOTS) or (step == DISCHARGE_STEP and not self.history):
            f.ack_flag = True

    # ------------------------------------------------------------------ FOUP 제어기
    def _start_job(self, c: Carrier, event: str) -> None:
        cfg = self.cfg
        seconds = {"open": cfg.foup_open_s, "close": cfg.foup_close_s}.get(event, cfg.foup_move_s)
        self.foup_job = {"id": c.id, "event": event, "left": seconds}

    def _foup_tick(self, dt: float) -> None:
        job = self.foup_job
        if job is not None:
            job["left"] -= dt
            if job["left"] > 1e-9:
                return
            c = self.carriers[job["id"]]
            c.fire(job["event"])
            self.foup_job = None
            self._log("foup", id=c.id, event=job["event"])
            if job["event"] == "load":
                self.load_seq += 1
                c.order = self.load_seq
            if job["event"] == "open" and any(s in ("double", "cross") for s in c.slot_map()):
                c.rejected = c.finished = True
                self._log("foup", id=c.id, event="rejected", slot_map=c.slot_map())
        self._next_job()

    def _next_job(self) -> None:
        cfg, cs = self.cfg, self.carriers
        stocked = sum(c.state == "STOCK" for c in cs.values())
        at_opener = [c for c in cs.values() if c.state in ("DOCKED", "OPEN")]
        want = cs.get(self.wanted) if self.wanted else None
        if want is not None and (want.state == "OPEN" or want.rejected or want.finished):
            want = self.wanted = None
        if want is not None:
            if want.state == "DOCKED":
                return self._start_job(want, "open")
            if want.state == "STOCK":
                if len(at_opener) < cfg.openers:
                    return self._start_job(want, "dock")
                other = min(at_opener, key=lambda c: c.order)
                return self._start_job(other, "close" if other.state == "OPEN" else "undock")
        if stocked < cfg.stocker:
            for c in cs.values():
                if c.state == "PORT" and not (c.rejected or c.finished or c.eject_requested):
                    return self._start_job(c, "load")
        for c in sorted(cs.values(), key=lambda c: c.order):
            if not (c.rejected or c.finished or c.eject_requested):
                continue
            if c.state == "OPEN":
                return self._start_job(c, "close")
            if c.state == "DOCKED":
                return self._start_job(c, "undock")
            if c.state == "STOCK" and self.ports_used() < cfg.load_ports:
                return self._start_job(c, "eject")
        return None

    # ------------------------------------------------------------------ 이송
    def _lowest_empty(self) -> int | None:
        return next((i for i, w in enumerate(self.boat, 1) if w is None), None)

    def _pick(self, kind: str) -> Carrier | None:
        ready = [
            c for c in self.carriers.values()
            if c.kind == kind and c.state in ("STOCK", "DOCKED", "OPEN") and not (c.rejected or c.finished) and c.count()
        ]
        return min(ready, key=lambda c: c.order) if ready else None

    def _pending(self, kind: str) -> bool:
        return any(
            c.kind == kind and c.state == "PORT" and not (c.rejected or c.finished or c.eject_requested) and c.count()
            for c in self.carriers.values()
        )

    def _source_for(self, slot: int):
        """(채울 종류, 꺼낼 FOUP | "wait" | None)."""
        kind = slot_kind(slot)
        if kind == "product" and self._pick("product") is None:
            if self._pending("product"):
                return kind, "wait"
            kind = "dummy"  # 제품이 모자라면 더미로 채운다
        src = self._pick(kind)
        if src is None and self._pending(kind):
            return kind, "wait"
        return kind, src

    def _robot_tick(self, dt: float) -> None:
        r, f = self.robot, self.furnace
        if r.state == "FAULT":
            return
        if r.move is not None:
            r.move["elapsed"] += dt
            r.moving_time += dt
            if r.move["elapsed"] + 1e-9 >= self.cfg.move_s:
                self._land()
        if r.move is None and r.state in ACTIVE and f.boat.pos <= 0.0:  # I21
            if r.state == "CHARGING":
                self._start_charge_move()
            else:
                self._start_discharge_move()

    def _start_charge_move(self) -> None:
        r, slot = self.robot, self._lowest_empty()
        if slot is None:
            r.fire("done")
            return
        kind, src = self._source_for(slot)
        if src == "wait":
            return
        if src is None:
            r.fire("stop")
            self._log("warning", code="WAFER_SHORT", needed=kind)
            self.furnace._hold_for("WAFER_SHORT")
            return
        if src.state != "OPEN":
            self.wanted = src.id
            return
        n = self.cfg.forks
        block = range(slot, slot + n)
        if not (src.count() >= n and all(
                s <= BOAT_SLOTS and self.boat[s - 1] is None and self._source_for(s)[0] == kind for s in block)):
            n = 1
        picked = [i for i, w in enumerate(src.slots, 1) if w is not None][:n]
        wafers = [src.slots[i - 1] for i in picked]
        for i in picked:
            src.slots[i - 1] = None
        self.used.add(src.id)
        self._begin_move("charge", src.id, picked, list(range(slot, slot + n)), wafers)

    def _start_discharge_move(self) -> None:
        r = self.robot
        if not self.history:
            r.fire("done")
            return
        last = self.history[-1]
        c = self.carriers[last["carrier"]]
        if c.state != "OPEN":
            self.wanted = c.id
            return
        self.history.pop()
        wafers = [self.boat[s - 1] for s in last["dst"]]
        for s in last["dst"]:
            self.boat[s - 1] = None
        self.boat_count -= len(wafers)
        self._begin_move("discharge", c.id, last["dst"], last["src"], wafers)

    def _begin_move(self, op: str, cid: str, src: list, dst: list, wafers: list) -> None:
        r = self.robot
        self.fork = wafers
        r.move = {"op": op, "carrier": cid, "src": src, "dst": dst, "elapsed": 0.0}
        r.moves_started += 1
        self._log("move", op=op, foup=cid, src=src, dst=dst, wafers=wafers)
        if self.robot_fault_at == r.moves_started:
            self.robot_fault_at = None
            self._robot_fault()

    def _land(self) -> None:
        r = self.robot
        m, r.move = r.move, None
        if m["op"] == "charge":
            for s, w in zip(m["dst"], self.fork):
                self.boat[s - 1] = w
            self.boat_count += len(self.fork)
            self.history.append({"carrier": m["carrier"], "src": m["src"], "dst": m["dst"]})
            self.fork = []
            if self.boat_count == BOAT_SLOTS:
                r.fire("done")
        else:
            c = self.carriers[m["carrier"]]
            for s, w in zip(m["dst"], self.fork):
                c.slots[s - 1] = w
            self.fork = []
            if not self.history:
                r.fire("done")
                for cid in sorted(self.used):
                    self.carriers[cid].finished = True
                self.used.clear()

    # ================================================================== 편의·출력
    def run(self, seconds: float) -> None:
        for _ in range(int(round(seconds / self.furnace.dt))):
            self.tick()

    def run_until(self, predicate, limit_s: float = 8 * 3600.0, auto_ack: bool = True) -> bool:
        f = self.furnace
        end = f.t + limit_s
        while f.t < end:
            if predicate(self):
                return True
            if auto_ack and f.state in ("EXECUTING", "ABORTING") and not f.ack_flag:
                step = f.current_step()
                if step.kind == "ack" and step.name not in (CHARGE_STEP, DISCHARGE_STEP):
                    f.command("ack")
            self.tick()
        return predicate(self)

    def snapshot(self) -> dict:
        r, k = self.robot, self.cabinet
        return {
            **self.furnace.snapshot(),
            "robot": {"state": r.state, "move": dict(r.move) if r.move else None, "moving_s": r.moving_time},
            "boat_slots": list(self.boat),
            "carriers": {
                c.id: {"kind": c.kind, "state": c.state, "rejected": c.rejected, "slot_map": c.slot_map()}
                for c in self.carriers.values()
            },
            "cabinet": {
                "cylinder_kg": k.mass_kg, "cylinder_psig": k.pressure_psig, "cylinder_open": k.cylinder_open,
                "av_open": k.av_open, "efs_tripped": k.efs_tripped, "locks": sorted(k.locks),
                "door_open": k.door_open, "ppm": k.ppm,
            },
            "utilities": {
                "cooling_L_min": k.cooling, "tool_exhaust_m3_h": k.tool_exhaust,
                "n2_psig": k.n2_psig, "cda_psig": k.cda_psig, "emo": k.emo,
            },
        }

    def export_log(self) -> str:
        return self.furnace.export_log()


__all__ = ["NOTICE", "Tool"]
