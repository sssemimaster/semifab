"""장비 쪽 세션: Tool(장비) + Recorder(두께 기록) + 화면 모델. docs/phase4c_preregistration.md.

화면 값은 모두 여기서 정해진 서식으로 만든다. 자바스크립트는 이 값을 그리기만 한다.
"""

from __future__ import annotations

import hashlib
import json
import math
import time
from dataclasses import replace

from semifab.deposition import Recorder
from semifab.equipment import Carrier, Tool
from semifab.equipment.tool import CHARGE_STEP, DISCHARGE_STEP
from semifab.equipment.config import BOAT_SLOTS, MONITOR_SLOTS, slot_kind
from semifab.furnace.config import MTORR, NOTICE, Recipe
from semifab.furnace.machine import RECIPE_STEPS, TABLE, Furnace
from semifab.ui import fieldview
from semifab.ui import texts as T
from semifab.ui.library import Library
from semifab.ui.train import Training
from semifab.ui.blocks import controls, ctl, kv, row, table  # noqa: F401  (depositview 등이 여기서 가져다 쓴다)

RUNNING = ("EXECUTING", "PAUSE", "ALARM_HOLD")
HISTORY_EVERY = 20  # 틱 (10 s)
HISTORY_MAX = 3000
TREND_WINDOW = 360
RECIPE_FIELDS = {  # 필드 → (이름, 단위, 최소, 최대)
    "sih4_sccm": ("SiH4 유량", "sccm", 0.0, 200.0), "temperature_C": ("공정 온도", "°C", 400.0, 700.0),
    "pressure_mTorr": ("공정 압력", "mTorr", 50.0, 1000.0), "dep_time_s": ("증착 시간", "s", 1.0, 36000.0),
}
ZONE_OFFSET_RANGE = (-20.0, 20.0)
TREND_VARS = (("temp", "온도(5구역)"), ("pressure", "압력"), ("flow", "SiH4·N2 유량"), ("boat", "보트 위치"),
              ("power", "히터 전력(5구역)"))


def hms(seconds: float) -> str:
    s = int(seconds + 1e-9)
    return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"


def pressure_text(pa: float) -> tuple[str, str]:
    return f"{pa / MTORR:.1f}", "mTorr"


class Session:
    def __init__(self, plant: str = "lumped") -> None:
        self.plant = plant  # 5K: "field" 이면 정밀 엔진
        self.tool = Tool(Furnace(plant=plant))
        self.recorder = Recorder().attach(self.tool)
        self.level = 1  # 1 작업자, 2 편집자, 3 엔지니어
        self.speed = 1
        self.paused = False
        self.analysis_on = False
        self.wafer_layer = False  # 5J-1: 웨이퍼 온도 반영 스위치(기본 꺼짐). 엔진 물리에는 영향 없음, 두께 계산만 바뀐다
        self.trace = hashlib.sha256()  # 4D 동등성 시험: 틱마다 (상태, 단계, 경보, 시각)
        self.auto_ack = False  # 시뮬레이터 조작: 확인 단계에서 운영 시스템이 자동으로 확인 명령을 보냄(양산 방식)
        self.draft = {"sih4_sccm": 120.0, "temperature_C": 610.0, "pressure_mTorr": 250.0, "dep_time_s": 1800.0,
                      "zone_offset_C": [0.0] * 5}
        self.counters = {"product": 0, "dummy": 0, "monitor": 0}
        self.history: list[tuple] = []
        self.event_cursor = 0
        self.alarm_log: list[dict] = []
        self.alarm_since: dict[str, float] = {}
        self.alarm_selected: int | None = None
        self.acked: set[str] = set()
        self.buzzer = False
        self.trend_var = "temp"
        self.trend_frozen: int | None = None
        self.sim_faults: dict[str, object] = {}
        self.version = 0  # 두께 기록이 바뀐 횟수
        # ---- 5K (정밀 엔진에서만 씀)
        self.tick_rate = 0.0  # 초당 틱(계산 속도)
        self.film_mol = 0.0  # 막이 된 규소 몰수(수지 계기)
        self.phys_slot = 61
        self.training = Training()
        self.library = Library()
        self._run: dict | None = None
        if plant == "field":
            th = self.furnace.thermal
            self.field_base = {"stored": th.stored(), "energy_in": th.energy_in, "energy_loss": th.energy_loss}

    # ================================================================== 진행
    @property
    def furnace(self):
        return self.tool.furnace

    def ack_pending(self) -> bool:
        """작업자의 확인을 기다리는 단계인가(적재·반출 단계는 장비가 알아서 넘어가므로 제외)."""
        f = self.furnace
        if f.state not in ("EXECUTING", "ABORTING") or f.ack_flag:
            return False
        step = f.current_step()
        return step.kind == "ack" and step.name not in (CHARGE_STEP, DISCHARGE_STEP)

    def advance(self, n: int, stop_at: float | None = None, stop: str | None = None) -> dict:
        """n 틱 진행. stop_at 시각 이상이 되면 그 틱에서 멈춘다. stop="ack" 이면 확인을 기다리게 된 틱에서 멈춘다(4D)."""
        done = 0
        f = self.furnace
        stopped = False
        field = f.field
        t0 = time.perf_counter()
        for _ in range(int(n)):
            before = sum(self.recorder.seconds.values())
            if self.auto_ack and self.ack_pending():
                f.command("ack")
            self.tool.tick()
            if sum(self.recorder.seconds.values()) != before or self.recorder.out_of_scope:
                self.version += 1
            self._after_tick()
            if field is not None:
                self._field_tick(field)
            done += 1
            if stop_at is not None and f.t + 1e-9 >= stop_at:
                stopped = True
                break
            if stop == "ack" and self.ack_pending():
                stopped = True
                break
        if field is not None and done >= 4:
            v = done / max(time.perf_counter() - t0, 1e-9)
            self.tick_rate = v if not self.tick_rate else 0.8 * self.tick_rate + 0.2 * v
        return {"ticks": done, "t": f.t, "stopped": stopped}

    # ------------------------------------------------------------------ 5K
    def _field_tick(self, field) -> None:
        g = field.gas
        if g.film_dt > 0.0 and g.growing:
            self.film_mol += g.film_moles * g.film_dt
        if self.training.state in ("armed", "live"):
            self.training.tick(self)
        f = self.furnace
        r = self._run
        if r is None:
            return
        r["alarms"] |= set(self.active_codes())
        if f.state == "ABORTING":
            r["aborted"] = True
        if f.current_step().name == "S15_EVACUATE3" and r["film_nm"] is None:
            import numpy as np

            film = (field.wafer_film() @ field.thermal.w_ring)[10:110] * 1e9
            r["film_nm"], r["span_pct"] = float(film.mean()), float(np.ptp(film) / (film.max() + film.min()) * 100.0)
        if f.state in ("IDLE", "INIT"):
            self._run = None
            field.runs_since_clean += 1
            ver = self.library.match(r["recipe"])
            end = "정전" if f.state == "INIT" else "중단" if r["aborted"] else "완료"
            self.library.add_run({"t0": r["t0"], "t1": f.t, "recipe": r["recipe"], "version": ver, "end": end, "film_nm": r["film_nm"],
                                  "span_pct": r["span_pct"], "alarms": sorted(r["alarms"]), "wall_um": field.wall_film_max() * 1e6})

    def _after_tick(self) -> None:
        f, k = self.furnace, self.tool.cabinet
        n = round(f.t / f.dt)
        if n % HISTORY_EVERY == 0:
            c = f.cfg.zones
            self.history.append((f.t, f.chamber.gauge / MTORR, *[f.read_tc("profile", i) for i in range(c)],
                                 f.flow_sih4, f.flow_n2, f.boat.pos, *f.power))
            if len(self.history) > HISTORY_MAX:
                del self.history[0]
        active = self.active_codes()
        self.trace.update(f"{f.state}|{f.step_index}|{','.join(active)}|{f.t:.3f}\n".encode())
        for code in active:
            if code not in self.alarm_since:
                self.alarm_since[code] = f.t
                self.alarm_log.append({"t": f.t, "code": code, "state": f.state, "step": f.current_step().name,
                                       "snap": self._snap(), "cleared": None})
                if code not in T.WARNING_CODES:
                    self.buzzer = True
        for code in list(self.alarm_since):
            if code not in active:
                for e in reversed(self.alarm_log):
                    if e["code"] == code and e["cleared"] is None:
                        e["cleared"] = f.t
                        break
                del self.alarm_since[code]
                self.acked.discard(code)

    def _snap(self) -> dict:
        f = self.furnace
        v, u = pressure_text(f.chamber.gauge)
        return {"pressure": f"{v} {u}", "temps": [f"{f.read_tc('profile', i):.1f}" if f.read_tc("profile", i) is not None else "—"
                                                  for i in range(5)],
                "sih4": f"{f.flow_sih4:.1f}", "n2": f"{f.flow_n2:.0f}", "boat": f"{f.boat.pos:.0f}"}

    def active_codes(self) -> list[str]:
        f, k, tool = self.furnace, self.tool.cabinet, self.tool
        codes = set(f.latched) | set(tool.warned) | set(k.locks)
        if k.efs_tripped:
            codes.add("EXCESS_FLOW")
        if k.emo:
            codes.add("EMO")
        if "power_fail" in f.faults:
            codes.add("POWER_FAIL")
        return sorted(codes, key=lambda c: (c in T.WARNING_CODES, c))

    # ================================================================== 조작
    def level_needed(self, control: str) -> int:
        group = control.split(".")[0]
        if control == "recipe.edit":
            return 2
        if control == "analysis.toggle":
            return 3
        if group in ("cmd", "foup", "robot", "wafers", "cab", "emo"):
            return 1
        return 0

    def act(self, control: str, arg=None) -> dict:
        if self.level < self.level_needed(control):
            return {"ok": False, "dialog": self._dialog("권한 없음", ["이 조작에는 더 높은 권한이 필요합니다."])}
        group, _, name = control.partition(".")
        handler = getattr(self, f"_act_{group}", None)
        if handler is None:
            return {"ok": False, "dialog": self._dialog("알 수 없는 조작", [control])}
        out = handler(name, arg)
        return out if isinstance(out, dict) else {"ok": bool(out)}

    @staticmethod
    def _dialog(title: str, lines: list[str]) -> dict:
        return {"title": title, "lines": lines}

    def _recipe(self) -> tuple[Recipe | None, list[str]]:
        d = self.draft
        errors = []
        for key, (label, unit, lo, hi) in RECIPE_FIELDS.items():
            if not lo <= d[key] <= hi:
                errors.append(f"{label} {d[key]:g} {unit}: {lo:g}–{hi:g} {unit} 이어야 합니다")
        for i, o in enumerate(d["zone_offset_C"]):
            if not ZONE_OFFSET_RANGE[0] <= o <= ZONE_OFFSET_RANGE[1]:
                errors.append(f"구역 보정 {T.ZONE_KO[i]} {o:g} K: ±20 K 이내여야 합니다")
            elif not 400.0 <= d["temperature_C"] + o <= 700.0:
                errors.append(f"구역 목표 {T.ZONE_KO[i]} {d['temperature_C'] + o:g} °C: 400–700 °C 이어야 합니다")
        if errors:
            return None, errors
        return Recipe(d["sih4_sccm"], d["temperature_C"], d["pressure_mTorr"], d["dep_time_s"], tuple(d["zone_offset_C"])), []

    def _act_cmd(self, name, arg):
        f, tool = self.furnace, self.tool
        if name not in T.CMDS:
            return {"ok": False}
        if (f.state, name) not in TABLE:
            return {"ok": False, "dialog": self._dialog("명령 거부", ["지금 상태에서는 쓸 수 없는 명령입니다."])}
        recipe = None
        if name == "select_recipe":
            recipe, errors = self._recipe()
            if errors:
                return {"ok": False, "dialog": self._dialog("레시피 범위 검사 실패", errors)}
        ok = tool.command(name, recipe)
        if ok:
            if name in ("start", "resume", "abort"):
                self.acked.clear()
            if name == "start":
                self.recorder.seconds.clear()
                self.recorder.out_of_scope = False
                self.version += 1
                if f.field is not None:
                    r = f.recipe
                    self._run = {"t0": f.t, "alarms": set(), "aborted": False, "film_nm": None, "span_pct": None,
                                 "recipe": {"sih4_sccm": r.sih4_sccm, "temperature_C": r.temperature_C, "pressure_mTorr": r.pressure_mTorr,
                                            "dep_time_s": r.dep_time_s, "zone_offset_C": list(r.zone_offset_C)}}
            return {"ok": True}
        if name == "start":
            reasons = tool.start_refusals()
        elif name == "resume":
            reasons = tool.resume_refusals()
        elif name == "select_recipe" and tool.recovering:
            reasons = ["웨이퍼 회수 중"]
        elif name == "ack":
            reasons = ["지금 단계는 확인을 기다리지 않습니다. 저절로 넘어갑니다"]
        else:
            reasons = []
        return {"ok": False, "dialog": self._dialog(f"{T.CMD_KO[name]} 거부", reasons or ["장비가 명령을 받지 않았습니다. 경보와 설비를 확인하세요."])}

    def _act_foup(self, name, arg):
        tool = self.tool
        if name == "place":
            kind = arg["kind"] if isinstance(arg, dict) else arg
            count = int(arg.get("count", 25)) if isinstance(arg, dict) else 25
            if kind not in T.KIND_KO:
                return False
            self.counters[kind] += 1
            cid = f"{T.KIND_KO[kind]}{self.counters[kind]}"
            if not tool.place(Carrier.full(cid, kind, count=count, slots=tool.cfg.carrier_slots)):
                self.counters[kind] -= 1
                return {"ok": False, "dialog": self._dialog("올릴 수 없음", ["로드포트가 모두 찼습니다."])}
            return {"ok": True, "id": cid}
        if name == "take":
            return tool.take(arg)
        if name == "eject":
            ok = tool.request_eject(arg)
            return {"ok": ok} if ok else {"ok": False, "dialog": self._dialog("반출 요청 거부", ["대기 상태에서, 보트에 웨이퍼가 없는 FOUP 만 반출할 수 있습니다."])}
        return False

    def _act_robot(self, name, arg):
        ok = name == "recover" and self.tool.recover_robot()
        return {"ok": ok} if ok else {"ok": False, "dialog": self._dialog("이송기 복구 불가", ["이상의 원인이 남아 있거나 이상 상태가 아닙니다."])}

    def _act_wafers(self, name, arg):
        ok = name == "recover" and self.tool.recover_wafers()
        return {"ok": ok} if ok else {"ok": False, "dialog": self._dialog("웨이퍼 회수 불가", ["대기 상태에서 보트에 웨이퍼가 남아 있고 이송기가 정상일 때만 할 수 있습니다."])}

    def _act_cab(self, name, arg):
        ok = self.tool.cab(name)
        if ok:
            return {"ok": True}
        k = self.tool.cabinet
        lines = [f"차단 잠김: {c}" for c in sorted(k.locks)] + (["과류 차단 작동 중"] if k.efs_tripped else [])
        return {"ok": False, "dialog": self._dialog("공압 밸브를 열 수 없음", lines or ["알 수 없는 조작입니다."])}

    def _act_emo(self, name, arg):
        k = self.tool.cabinet
        if name == "press" and not k.emo:
            self.tool.inject("emo")
            return True
        if name == "release" and k.emo:
            self.tool.clear("emo")
            return True
        return False

    def _act_phys(self, name, arg):
        if name == "slot" and self.furnace.field is not None and 1 <= int(arg) <= BOAT_SLOTS:
            self.phys_slot = int(arg)
            return True
        return False

    def _act_pm(self, name, arg):
        f = self.furnace
        if name != "clean" or f.field is None:
            return False
        if f.state != "IDLE" or self.tool.boat_count:
            return {"ok": False, "dialog": self._dialog("관 세정 불가", ["대기 상태에서 보트가 비어 있을 때만 할 수 있습니다."])}
        f.field.clean_tube()
        return True

    def _act_train(self, name, arg):
        t = self.training
        if self.furnace.field is None:
            return False
        if name == "start":
            if t.state not in ("off", "done"):
                return False
            t.start(int(arg) if arg is not None else (t.seed * 1103515245 + 12345) % 100000)
            return True
        if name == "stop":
            t.stop(self)
            return True
        if name == "answer":
            return t.guess(self, arg)
        return False

    def _act_library(self, name, arg):
        lib = self.library
        if self.furnace.field is None:
            return False
        if name == "export":
            return {"ok": True, "download": {"name": "레시피 기록.json", "text": json.dumps(lib.export(), ensure_ascii=False, indent=1), "type": "application/json"}}
        recipe = None
        if name == "save":
            r, errors = self._recipe()
            if errors:
                return {"ok": False, "dialog": self._dialog("저장할 수 없음", errors)}
            recipe = json.loads(json.dumps(self.draft))
        ok, text = lib.do(name, self.level, self.furnace.t, arg, recipe)
        if ok and name == "load":
            self.draft = next(v["recipe"] for v in lib.versions() if v["no"] == int(arg))
        return {"ok": ok} if ok else {"ok": False, "dialog": self._dialog("할 수 없음", [text])}

    def _act_recipe(self, name, arg):
        if name == "offsets" and self.furnace.field is not None:
            if self.level < 2:
                return {"ok": False, "dialog": self._dialog("권한 없음", ["이 조작에는 더 높은 권한이 필요합니다."])}
            self.draft["zone_offset_C"] = [round(float(x), 3) for x in arg]
            return True
        if name != "edit":
            return False
        field, value = arg["field"], float(arg["value"])
        if field == "zone_offset_C":
            self.draft["zone_offset_C"][int(arg["zone"])] = value
        elif field in RECIPE_FIELDS:
            self.draft[field] = value
        else:
            return False
        return True

    def _act_alarm(self, name, arg):
        if name == "ack":
            self.acked = set(self.active_codes())
            self.buzzer = False
            return True
        if name == "buzzer":
            self.buzzer = False
            return True
        if name == "select":
            self.alarm_selected = int(arg)
            return True
        return False

    def _act_trend(self, name, arg):
        if name == "var" and arg in dict(TREND_VARS):
            self.trend_var = arg
            return True
        if name == "run":
            self.trend_frozen = None
            return True
        if name == "stop":
            self.trend_frozen = len(self.history)
            return True
        if name == "csv":
            head = ["시각(s)", "압력(mTorr)", *[f"온도 {z}(°C)" for z in T.ZONE_KO], "SiH4(sccm)", "N2(sccm)", "보트(mm)",
                    *[f"전력 {z}(W)" for z in T.ZONE_KO]]
            lines = [",".join(head)] + [",".join("" if v is None else f"{v:.3f}" for v in h) for h in self.history]
            return {"ok": True, "download": {"name": "추이.csv", "text": "\n".join(lines) + "\n"}}
        return False

    def _act_auth(self, name, arg):
        if name == "login" and arg in (1, 2, 3):
            self.level = int(arg)
            if self.level < 3:
                self.analysis_on = False
            return True
        return False

    def _act_layer(self, name, arg):
        if name == "toggle":
            self.wafer_layer = not self.wafer_layer
            self.version += 1  # 두께 워커가 새 기록을 받아 다시 계산하게 한다
            return True
        return False

    def _act_analysis(self, name, arg):
        if name == "toggle":
            self.analysis_on = not self.analysis_on
            return True
        return False

    def _act_sim(self, name, arg):
        if name == "speed" and arg in (1, 10, 60, 600):
            self.speed = int(arg)
            return True
        if name == "autoack":
            self.auto_ack = not self.auto_ack
            return True
        if name == "pause":
            self.paused = True
            return True
        if name == "resume":
            self.paused = False
            return True
        if name == "inject":
            value = T.FAULT_ARGS.get(arg)
            self.tool.inject(arg, value)
            self.sim_faults[arg] = True
            return True
        if name == "clear":
            self.tool.clear(arg)
            self.sim_faults.pop(arg, None)
            return True
        if name == "defect":
            return self.tool.set_defect(arg["id"], int(arg["slot"]), arg["what"])
        return False

    # ================================================================== 화면
    def header(self) -> dict:
        f, k = self.furnace, self.tool.cabinet
        codes = self.active_codes()
        severe = [c for c in codes if c not in T.WARNING_CODES]
        if severe:
            lamp = "red"
        elif codes or f.state in ("PAUSE", "INIT"):
            lamp = "yellow"
        elif f.state in ("EXECUTING", "ABORTING"):
            lamp = "green"
        else:
            lamp = "blue"
        hold_flow = f.state == "PAUSE" and f.flow_sih4 > 0.0
        extra = {"library_lines": len(self.library.audit)} if f.field is not None else {}
        return {
            **extra, "notice": NOTICE, "lamp": lamp, "state": T.STATE_KO[f.state], "state_code": f.state,
            "recipe": "폴리실리콘 증착", "step": T.step_label(f.current_step().name), "online": "온라인",
            "user": T.LEVELS[self.level - 1], "level": self.level, "clock": hms(f.t), "sim_t": f.t,
            "speed": self.speed, "paused": self.paused, "alarm_count": len(severe), "warning_count": len(codes) - len(severe),
            "buzzer": self.buzzer, "hold_flow": hold_flow,
            "hold_flow_text": "일시 정지 중에도 증착 계속" if hold_flow else "",
            "analysis_on": self.analysis_on, "analysis_allowed": self.level >= 3,
            "sim": {"speeds": [1, 10, 60, 600], "auto_ack": self.auto_ack, "faults": [{"name": n, "label": v[0], "active": n in self.sim_faults} for n, v in T.FAULTS_KO.items()]},
        }

    def commands(self) -> list[dict]:
        f = self.furnace
        return [ctl(f"cmd.{c}", T.CMD_KO[c], (f.state, c) in TABLE) for c in T.CMDS]

    def nav(self) -> list[dict]:
        items = [*T.NAV, ("analysis", "분석 창")]
        if self.furnace.field is not None:
            items[1:1] = [("physics", "물리엔진")]
            items += [("lab", "공정 실험실"), ("spc", "공정 관리"), ("train", "고장 진단"), ("library", "레시피 버전")]
        return [{"screen": s, "label": label} for s, label in items]

    def view(self, screen: str) -> dict:
        builder = getattr(self, f"_v_{screen}", None)
        if builder is None:
            raise KeyError(screen)
        extra = {"live": fieldview.live(self)} if self.furnace.field is not None else {}  # 5L
        return {"header": self.header(), "commands": self.commands(), "nav": self.nav(), "screen": builder(), **extra}

    # ----- 공통 계산 -------------------------------------------------------
    def _setpoints(self) -> dict:
        f = self.furnace
        step, r = f.current_step(), f.recipe
        running = f.state in RUNNING or f.state == "ABORTING"
        process = running and step.temp == "process"
        zones = [f.zone_target(i) if process else f.standby_C for i in range(5)]
        sih4 = r.sih4_sccm if step.sih4 and f.state != "ALARM_HOLD" and running else 0.0
        n2 = float(step.n2) if running else 0.0
        press = r.pressure_mTorr if running and step.vac == "control" else None
        return {"zones": zones, "sih4": sih4, "n2": n2, "pressure": press}

    def _step_limit(self) -> float | None:
        f = self.furnace
        step = f.current_step()
        if f.state not in RUNNING and f.state != "ABORTING":
            return None
        if step.kind == "deposit":
            return f.recipe.dep_time_s
        return step.seconds if step.seconds else None

    def _tc(self, which, i):
        v = self.furnace.read_tc(which, i)
        return "—" if v is None else f"{v:.1f}"

    # ----- 메인 -----------------------------------------------------------
    def _v_main(self) -> dict:
        f = self.furnace
        sp = self._setpoints()
        running = f.state in RUNNING
        limit = self._step_limit()
        idx = f.step_index
        blocks = []
        blocks.append(kv("레시피 진행", [
            row("main.recipe", "레시피", "폴리실리콘 증착"),
            row("main.step", "현재 단계", T.step_label(f.current_step().name)),
            row("main.step.index", "단계 번호", f"{idx + 1}/{len(RECIPE_STEPS)}" if running and idx is not None else "—"),
            row("main.step.elapsed", "단계 경과", f"{f.step_time:.0f}" if running else "—", "s"),
            row("main.step.limit", "단계 제한", f"{limit:.0f}" if limit is not None else "—", "s"),
            row("main.clock", "장비 시각", hms(f.t)),
        ]))
        if running:
            lo = max(0, idx - 3)
            rows = []
            for i in range(lo, min(len(RECIPE_STEPS), idx + 2)):
                s = RECIPE_STEPS[i]
                mark = "▶" if i == idx else ("" if i < idx else "·")
                rows.append([mark, f"S{i + 1:02d}", T.STEP_KO[s.name], f"{(f.recipe.dep_time_s if s.kind == 'deposit' else s.seconds):.0f}" if (s.kind == "deposit" or s.seconds) else "—"])
            blocks.append(table("main.steps", "단계 목록 (지난 3, 현재, 다음)", ["", "번호", "이름", "제한(s)"], rows))
        zone_rows = []
        for i, z in enumerate(("U", "CU", "C", "CL", "L")):
            zone_rows += [row(f"main.zone.{z}.temp", f"{T.ZONE_KO[i]} 실측", self._tc("profile", i), "°C"),
                          row(f"main.zone.{z}.set", f"{T.ZONE_KO[i]} 설정", f"{sp['zones'][i]:.1f}", "°C")]
        blocks.append(kv("구역 온도 (웨이퍼 쪽 열전대 / 설정)", zone_rows))
        pv, pu = pressure_text(f.chamber.gauge)
        blocks.append(kv("유량·압력", [
            row("main.sih4.flow", "SiH4 실측", f"{f.flow_sih4:.1f}", "sccm"),
            row("main.sih4.set", "SiH4 설정", f"{sp['sih4']:.1f}", "sccm"),
            row("main.n2.flow", "N2 실측", f"{f.flow_n2:.0f}", "sccm"),
            row("main.n2.set", "N2 설정", f"{sp['n2']:.0f}", "sccm"),
            row("main.pressure", "압력 실측", pv, pu),
            row("main.pressure.set", "압력 설정", "—" if sp["pressure"] is None else f"{sp['pressure']:.1f}", "" if sp["pressure"] is None else "mTorr"),
        ]))
        blocks.append({"type": "boat", "pos": f.boat.pos, "travel": f.cfg.boat_travel, "door_closed": f.boat.door_closed,
                       "text": f"보트 위치 {f.boat.pos:.0f} mm, 노구 {'닫힘' if f.boat.door_closed else '열림'}"})
        blocks.append(kv("보트", [row("main.boat.pos", "보트 위치", f"{f.boat.pos:.0f}", "mm"),
                                 row("main.boat.door", "노구", "닫힘" if f.boat.door_closed else "열림")]))
        if self.header()["hold_flow"]:
            blocks.insert(0, {"type": "banner", "state": "warn", "id": "main.hold_flow", "text": "일시 정지 중에도 증착 계속: SiH4 가 흐르고 있습니다."})
        return {"id": "main", "title": "메인", "blocks": blocks}

    # ----- 반송 -----------------------------------------------------------
    def _carrier_of(self, wid: str) -> str:
        return wid.rsplit("-", 1)[0]

    def _v_transport(self) -> dict:
        tool, f = self.tool, self.furnace
        cfg = tool.cfg
        robot = tool.robot
        blocks = []
        free = tool.ports_used() < cfg.load_ports
        blocks.append(controls("transport.place", "FOUP 올리기 (로드포트 2개)",
                               [ctl("foup.place", f"{label} FOUP 올리기", free, {"kind": kind}) for kind, label in T.KIND_KO.items()]))
        rows = []
        for c in sorted(tool.carriers.values(), key=lambda c: (c.state == "AWAY", c.order, c.id)):
            if c.state == "AWAY":
                continue
            job = tool.foup_job is not None and tool.foup_job["id"] == c.id
            note = "부적합(이상 슬롯)" if c.rejected else ("사용 끝" if c.finished else "")
            can_take = c.state == "PORT" and not job
            in_boat = any(m["carrier"] == c.id for m in tool.history) or (robot.move is not None and robot.move["carrier"] == c.id)
            can_eject = f.state == "IDLE" and c.state in ("STOCK", "DOCKED", "OPEN") and not in_boat
            rows.append([c.id, T.KIND_KO[c.kind], T.CARRIER_STATE_KO[c.state],
                         {"id": f"transport.carrier.{c.id}.count", "text": f"{c.count()}"}, note,
                         {"control": ctl("foup.take", "내리기", can_take, c.id)},
                         {"control": ctl("foup.eject", "반출 요청", can_eject, c.id)}])
        blocks.append(table("transport.carriers", "FOUP (선반 16칸, 오프너 2개)", ["ID", "종류", "위치", "웨이퍼(장)", "비고", "", ""], rows))
        m = robot.move
        move_text = "—" if m is None else f"{T.KIND_KO.get(tool.carriers[m['carrier']].kind, '')} {m['carrier']} → 보트 ({'장착' if m.get('op') == 'charge' else '회수'}, {len(tool.fork or [])}장)"
        blocks.append(kv("이송기", [
            row("transport.robot.state", "상태", T.ROBOT_STATE_KO[robot.state], state="alarm" if robot.state == "FAULT" else None),
            row("transport.robot.move", "진행 중 이동", move_text),
            row("transport.robot.moves", "시작한 이동", f"{robot.moves_started}", "회"),
            row("transport.robot.time", "누적 이동 시간", f"{robot.moving_time:.0f}", "s"),
            row("transport.boat.count", "보트 웨이퍼", f"{tool.boat_count}", "장"),
        ]))
        can_robot = robot.state == "FAULT" and not tool.robot_fault_active and f.powered
        can_wafers = (f.state == "IDLE" and f.powered and bool(tool.history) and robot.state != "FAULT"
                      and not (f.boat.door_closed and f.chamber.gauge < 101000.0))
        blocks.append(controls("transport.recover", "복구", [ctl("robot.recover", "이송기 복구", can_robot),
                                                              ctl("wafers.recover", "웨이퍼 회수", can_wafers)]))
        cells = []
        for n in range(1, BOAT_SLOTS + 1):
            wid = tool.boat[n - 1]
            planned = slot_kind(n)
            if wid:
                cid = self._carrier_of(wid)
                kind = tool.carriers[cid].kind if cid in tool.carriers else planned
                cells.append({"n": n, "kind": kind, "filled": True, "title": f"{n}번 {T.KIND_KO[kind]} {wid}"})
            else:
                cells.append({"n": n, "kind": planned, "filled": False, "title": f"{n}번 빈 칸(표준 {T.KIND_KO[planned]})"})
        blocks.append({"type": "slotmap", "id": "transport.boat", "title": "보트 슬롯 지도 (1번이 맨 아래)", "cols": 24, "cells": cells,
                       "legend": [{"kind": k, "label": v} for k, v in T.KIND_KO.items()]})
        defect_items = []
        for c in sorted(tool.carriers.values(), key=lambda c: c.order):
            if c.state in ("PORT", "STOCK", "DOCKED") and c.kind == "product":
                defect_items += [ctl("sim.defect", f"{c.id} 13번 겹침", True, {"id": c.id, "slot": 13, "what": "double"}),
                                 ctl("sim.defect", f"{c.id} 13번 기울어짐", True, {"id": c.id, "slot": 13, "what": "cross"})]
        if defect_items:
            blocks.append(controls("transport.defects", "시험용: 슬롯 이상 주입 (실제 장비에는 없음)", defect_items))
        for c in sorted(tool.carriers.values(), key=lambda c: c.order):
            if c.state in ("DOCKED", "OPEN") or (c.state == "PORT" and c.rejected):
                smap = c.slot_map()
                cells = [{"n": i, "kind": c.kind, "filled": smap[i - 1] == "ok",
                          "bad": smap[i - 1] in ("double", "cross"),
                          "title": f"{i}번 " + {"ok": "웨이퍼", "empty": "빈 칸", "double": "겹침", "cross": "기울어짐"}[smap[i - 1]]}
                         for i in range(1, len(smap) + 1)]
                blocks.append({"type": "slotmap", "id": f"transport.foup.{c.id}", "title": f"슬롯 맵 {c.id}", "cols": 25, "cells": cells, "legend": []})
        return {"id": "transport", "title": "반송", "blocks": blocks}

    # ----- 온도 -----------------------------------------------------------
    def _v_temp(self) -> dict:
        f = self.furnace
        sp = self._setpoints()
        rows = []
        for i, z in enumerate(("U", "CU", "C", "CL", "L")):
            rows.append([T.ZONE_KO[i],
                         {"id": f"temp.{z}.spike", "text": self._tc("spike", i)},
                         {"id": f"temp.{z}.profile", "text": self._tc("profile", i)},
                         {"id": f"temp.{z}.set", "text": f"{sp['zones'][i]:.1f}"},
                         {"id": f"temp.{z}.power", "text": f"{f.power[i]:.0f}"},
                         "열림" if f.contactor_open[i] else "닫힘"])
        return {"id": "temp", "title": "온도", "blocks": [
            table("temp.table", "5구역 (위 → 아래)", ["구역", "히터 쪽 열전대(°C)", "웨이퍼 쪽 열전대(°C)", "설정(°C)", "전력(W)", "접촉기"], rows),
            {"type": "text", "id": "temp.note", "lines": ["히터 쪽 열전대는 히터 요소 가까이, 웨이퍼 쪽 열전대는 반응관 안쪽에 있습니다. 웨이퍼 실제 온도는 분석 창에서만 볼 수 있습니다."]},
        ]}

    # ----- 가스·진공 -------------------------------------------------------
    def _v_gas(self) -> dict:
        f, k = self.furnace, self.tool.cabinet
        pv, pu = pressure_text(f.chamber.gauge)
        lk = f.leak_rate
        nodes = [
            {"id": "n.cyl", "label": "SiH4 용기", "x": 0, "y": 0, "state": "open" if k.cylinder_open else "closed"},
            {"id": "n.av", "label": "공압 밸브", "x": 1, "y": 0, "state": "open" if k.av_open else "closed"},
            {"id": "n.efs", "label": "과류 차단", "x": 2, "y": 0, "state": "closed" if k.efs_tripped else "open"},
            {"id": "n.sv", "label": "SiH4 차단 밸브", "x": 3, "y": 0, "state": "open" if f.sih4_valve else "closed"},
            {"id": "n.mfc", "label": "SiH4 MFC", "x": 4, "y": 0, "state": "open" if f.flow_sih4 > 0 else "closed"},
            {"id": "n.n2", "label": "N2 MFC", "x": 4, "y": 1, "state": "open" if f.flow_n2 > 0 else "closed"},
            {"id": "n.ch", "label": "반응관(챔버)", "x": 5, "y": 0, "state": "ok"},
            {"id": "n.th", "label": "스로틀 밸브", "x": 6, "y": 0, "state": "open" if f.vac_open else "closed"},
            {"id": "n.pump", "label": "진공 펌프", "x": 7, "y": 0, "state": "fail" if "pump_stop" in f.faults else "ok"},
            {"id": "n.scr", "label": "배기 처리", "x": 8, "y": 0, "state": "fail" if "exhaust_fail" in f.faults else "ok"},
        ]
        edges = [["n.cyl", "n.av"], ["n.av", "n.efs"], ["n.efs", "n.sv"], ["n.sv", "n.mfc"], ["n.mfc", "n.ch"], ["n.n2", "n.ch"],
                 ["n.ch", "n.th"], ["n.th", "n.pump"], ["n.pump", "n.scr"]]
        return {"id": "gas", "title": "가스·진공", "blocks": [
            {"type": "schematic", "id": "gas.diagram", "title": "배관도 (초록 = 열림·정상, 회색 = 닫힘, 빨강 = 이상)", "nodes": nodes, "edges": edges},
            kv("값", [
                row("gas.pressure", "챔버 압력", pv, pu),
                row("gas.throttle", "스로틀 열림", f"{f.throttle.u * 100:.0f}", "%"),
                row("gas.sih4.flow", "SiH4 유량", f"{f.flow_sih4:.1f}", "sccm"),
                row("gas.n2.flow", "N2 유량", f"{f.flow_n2:.0f}", "sccm"),
                row("gas.leak", "마지막 누설률", "—" if lk is None else f"{lk:.1f}", "" if lk is None else "mTorr/min"),
                row("gas.vac", "진공 밸브", "열림" if f.vac_open else "닫힘"),
                row("gas.soft", "소프트 배기", "열림" if f.soft_open else "닫힘"),
                row("gas.sih4.valve", "SiH4 차단 밸브", "열림" if f.sih4_valve else "닫힘"),
                row("gas.pump", "펌프", "정지" if "pump_stop" in f.faults else "운전", state="alarm" if "pump_stop" in f.faults else None),
                row("gas.scrubber", "배기 처리", "이상" if "exhaust_fail" in f.faults else "정상", state="alarm" if "exhaust_fail" in f.faults else None),
            ]),
        ]}

    # ----- 가스 캐비닛 -----------------------------------------------------
    def _v_cabinet(self) -> dict:
        k, c = self.tool.cabinet, self.tool.cfg
        locks = sorted(k.locks) + (["EXCESS_FLOW"] if k.efs_tripped else [])
        items = [
            ctl("cab.open_door", "문 열기", not k.door_open), ctl("cab.close_door", "문 닫기", k.door_open),
            ctl("cab.open_cylinder", "용기 밸브 열기", not k.cylinder_open), ctl("cab.close_cylinder", "용기 밸브 닫기", k.cylinder_open),
            ctl("cab.open_av", "공압 밸브 열기", not k.av_open), ctl("cab.close_av", "공압 밸브 닫기", k.av_open),
            ctl("cab.reset", "차단 복귀", True),
        ]
        return {"id": "cabinet", "title": "가스 캐비닛", "blocks": [
            kv("SiH4 실린더", [
                row("cabinet.mass", "남은 질량", f"{k.mass_kg:.3f}", "kg"),
                row("cabinet.pressure", "압력", f"{k.pressure_psig:.0f}", "psig", "warn" if k.pressure_psig < c.cylinder_change_psig else None),
                row("cabinet.ppm", "SiH4 검지", f"{k.ppm:.1f}", "ppm", "alarm" if k.ppm >= c.gas_trip_ppm else ("warn" if k.ppm >= c.gas_warn_ppm else None)),
                row("cabinet.door", "문", "열림" if k.door_open else "닫힘", state="warn" if k.door_open else None),
                row("cabinet.cylinder", "용기 밸브", "열림" if k.cylinder_open else "닫힘"),
                row("cabinet.av", "공압 밸브", "열림" if k.av_open else "닫힘"),
                row("cabinet.efs", "과류 차단", "작동" if k.efs_tripped else "정상", state="alarm" if k.efs_tripped else None),
                row("cabinet.locks", "차단 잠김", ", ".join(locks) if locks else "없음", state="alarm" if locks else None),
                row("cabinet.exhaust", "캐비닛 배기", "상실" if k.exhaust_lost_since is not None else "정상", state="alarm" if k.exhaust_lost_since is not None else None),
            ]),
            controls("cabinet.controls", "조작", items),
            {"type": "text", "id": "cabinet.note", "lines": ["가동 전: 문을 닫고 용기 밸브와 공압 밸브를 여세요. 차단된 뒤에는 원인을 없애고 '차단 복귀'를 누른 다음 공압 밸브를 다시 여세요."]},
        ]}

    # ----- 설비 -----------------------------------------------------------
    def _v_utility(self) -> dict:
        k, c = self.tool.cabinet, self.tool.cfg
        return {"id": "utility", "title": "설비", "blocks": [
            kv("설비 값 (하한 미만이면 빨강)", [
                row("utility.cooling", "냉각수", f"{k.cooling:.1f}", "L/min", "alarm" if k.cooling < c.cooling_low else None),
                row("utility.exhaust", "장비 배기", f"{k.tool_exhaust:.0f}", "m³/h", "alarm" if k.tool_exhaust < c.tool_exhaust_low else None),
                row("utility.n2", "N2 공급압", f"{k.n2_psig:.1f}", "psig", "alarm" if k.n2_psig < c.n2_low_psig else None),
                row("utility.cda", "압축공기", f"{k.cda_psig:.1f}", "psig", "alarm" if k.cda_psig < c.cda_low_psig else None),
                row("utility.ppm", "가스 검지기", f"{k.ppm:.1f}", "ppm"),
                row("utility.emo", "EMO", "눌림" if k.emo else "풀림", state="alarm" if k.emo else None),
            ]),
            controls("utility.emo.controls", "비상 정지", [ctl("emo.press", "EMO 누르기", not k.emo), ctl("emo.release", "EMO 풀기", k.emo)]),
        ]}

    # ----- 레시피 ---------------------------------------------------------
    def _v_recipe(self) -> dict:
        f = self.furnace
        editable = self.level >= 2
        d = self.draft
        _, errors = self._recipe()
        fields = []
        for key, (label, unit, lo, hi) in RECIPE_FIELDS.items():
            fields.append({"id": f"recipe.{key}", "label": label, "value": f"{d[key]:g}", "unit": unit, "min": lo, "max": hi,
                           "editable": editable, "control": "recipe.edit", "arg": {"field": key}})
        for i, z in enumerate(("U", "CU", "C", "CL", "L")):
            fields.append({"id": f"recipe.zone.{z}", "label": f"구역 보정 {T.ZONE_KO[i]}", "value": f"{d['zone_offset_C'][i]:g}", "unit": "K",
                           "min": ZONE_OFFSET_RANGE[0], "max": ZONE_OFFSET_RANGE[1], "editable": editable, "control": "recipe.edit",
                           "arg": {"field": "zone_offset_C", "zone": i}})
        r = f.recipe
        steps = []
        for i, s in enumerate(RECIPE_STEPS, 1):
            steps.append([f"S{i:02d}", T.STEP_KO[s.name], "열림" if s.sih4 else "닫힘", f"{s.n2:.0f}", {"closed": "닫힘", "open": "열림", "control": "압력 제어"}[s.vac],
                          {"in": "넣음", "out": "내림", None: "—"}[s.boat], "공정" if s.temp == "process" else "대기",
                          f"{(r.dep_time_s if s.kind == 'deposit' else s.seconds):.0f}" if (s.kind == "deposit" or s.seconds) else "—"])
        blocks = [
            {"type": "form", "id": "recipe.form", "title": "레시피 편집 (편집자 이상)" if not editable else "레시피 편집", "fields": fields, "errors": errors},
            kv("장비에 적용된 레시피", [
                row("recipe.applied.sih4", "SiH4 유량", f"{r.sih4_sccm:g}", "sccm"),
                row("recipe.applied.temp", "공정 온도", f"{r.temperature_C:g}", "°C"),
                row("recipe.applied.pressure", "공정 압력", f"{r.pressure_mTorr:g}", "mTorr"),
                row("recipe.applied.time", "증착 시간", f"{r.dep_time_s:g}", "s"),
            ]),
            {"type": "text", "id": "recipe.note", "lines": ["편집한 값은 '레시피 선택' 명령을 눌러야 장비에 적용됩니다. 범위를 벗어나면 적용되지 않습니다."]},
            table("recipe.steps", "단계 표", ["번호", "이름", "SiH4", "N2(sccm)", "진공", "보트", "온도", "제한(s)"], steps),
        ]
        return {"id": "recipe", "title": "레시피", "blocks": blocks}

    # ----- 경보 -----------------------------------------------------------
    def _v_alarm(self) -> dict:
        f = self.furnace
        active = []
        for code in self.active_codes():
            name, cause, action, sev = T.alarm_info(code)
            active.append([code, name, sev, cause, action, hms(self.alarm_since.get(code, f.t)),
                           "확인함" if code in self.acked else "미확인"])
        hist = []
        for i, e in enumerate(reversed(self.alarm_log[-50:])):
            real = len(self.alarm_log) - 1 - i
            hist.append([hms(e["t"]), e["code"], T.alarm_info(e["code"])[0], T.STATE_KO[e["state"]], T.step_label(e["step"]),
                         "—" if e["cleared"] is None else hms(e["cleared"]), {"control": ctl("alarm.select", "보기", True, real)}])
        blocks = [
            controls("alarm.controls", "경보 확인", [ctl("alarm.ack", "경보 확인(부저 끔)", bool(active))]),
            table("alarm.active", "현재 경보", ["코드", "이름", "구분", "원인", "조치", "발생 시각", "확인"], active),
            table("alarm.history", "경보 이력 (최근 50건)", ["시각", "코드", "이름", "당시 상태", "당시 단계", "해제 시각", ""], hist),
        ]
        sel = self.alarm_selected
        if sel is not None and 0 <= sel < len(self.alarm_log):
            e = self.alarm_log[sel]
            s = e["snap"]
            blocks.append(kv(f"경보 당시 화면: {e['code']} {T.alarm_info(e['code'])[0]} ({hms(e['t'])})", [
                row("alarm.snap.state", "장비 상태", T.STATE_KO[e["state"]]), row("alarm.snap.step", "단계", T.step_label(e["step"])),
                row("alarm.snap.pressure", "압력", s["pressure"]),
                *[row(f"alarm.snap.temp.{z}", f"{T.ZONE_KO[i]} 온도(°C)", s["temps"][i]) for i, z in enumerate(("U", "CU", "C", "CL", "L"))],
                row("alarm.snap.sih4", "SiH4 유량(sccm)", s["sih4"]), row("alarm.snap.n2", "N2 유량(sccm)", s["n2"]),
            ]))
        return {"id": "alarm", "title": "경보", "blocks": blocks}

    # ----- 추이·기록 -------------------------------------------------------
    def _v_trend(self) -> dict:
        n = self.trend_frozen if self.trend_frozen is not None else len(self.history)
        data = self.history[max(0, n - TREND_WINDOW):n]
        names = {"temp": [(2 + i, f"온도 {z}") for i, z in enumerate(T.ZONE_KO)], "pressure": [(1, "압력")],
                 "flow": [(7, "SiH4"), (8, "N2")], "boat": [(9, "보트")], "power": [(10 + i, f"전력 {z}") for i, z in enumerate(T.ZONE_KO)]}[self.trend_var]
        unit = {"temp": "°C", "pressure": "mTorr", "flow": "sccm", "boat": "mm", "power": "W"}[self.trend_var]
        series = [{"name": name, "points": [[round(h[0], 1), h[col]] for h in data if h[col] is not None]} for col, name in names]
        return {"id": "trend", "title": "추이·기록", "blocks": [
            controls("trend.vars", "변수", [ctl("trend.var", label, True, key, on=key == self.trend_var) for key, label in TREND_VARS]),
            controls("trend.run", "기록", [ctl("trend.run", "시작", self.trend_frozen is not None), ctl("trend.stop", "정지", self.trend_frozen is None),
                                          ctl("trend.csv", "CSV 저장", bool(self.history))]),
            {"type": "chart", "id": "trend.chart", "title": f"{dict(TREND_VARS)[self.trend_var]} ({unit}, 10 s 간격, 최근 {TREND_WINDOW}점)",
             "xlabel": "시각(s)", "ylabel": unit, "ylog": self.trend_var == "pressure", "series": series},
            kv("기록", [row("trend.points", "저장된 점", f"{len(self.history)}", "개"), row("trend.state", "상태", "정지(화면 고정)" if self.trend_frozen is not None else "기록 중")]),
        ]}

    def _v_result(self) -> dict:  # 두께 화면은 두께 워커가 만든다
        return {"id": "result", "title": "결과", "blocks": []}

    def _v_monitor(self) -> dict:  # 모니터 웨이퍼 9점 측정 화면도 두께 워커가 만든다(4D)
        return {"id": "monitor", "title": "모니터 측정", "blocks": []}

    # ----- 권한 -----------------------------------------------------------
    def _v_auth(self) -> dict:
        rows = [["명령 8개, FOUP·이송기·웨이퍼 회수, 가스 캐비닛, EMO", "허용", "허용", "허용"],
                ["레시피 편집", "—", "허용", "허용"],
                ["분석 창", "—", "—", "허용"],
                ["추이 보기, 경보 확인", "허용", "허용", "허용"]]
        return {"id": "auth", "title": "권한", "blocks": [
            kv("현재 사용자", [row("auth.user", "권한", T.LEVELS[self.level - 1])]),
            controls("auth.login", "연습용 계정 선택 (비밀번호 없음)", [ctl("auth.login", name, True, i + 1, on=self.level == i + 1) for i, name in enumerate(T.LEVELS)]),
            table("auth.table", "권한별 허용", ["조작", *T.LEVELS], rows),
        ]}

    # ----- 5K 화면 ----------------------------------------------------------
    def _v_physics(self) -> dict:
        if self.furnace.field is None:
            return {"id": "physics", "title": "물리엔진", "blocks": [{"type": "text", "id": "physics.off", "lines": ["기본 장비 모형으로 열려 있습니다. 주소에서 plant=lumped 를 빼면 정밀 엔진으로 시작합니다."]}]}
        if self.training.locked:
            return {"id": "physics", "title": "물리엔진", "blocks": [{"type": "banner", "state": "warn", "id": "physics.locked", "text": "고장 진단 연습 중에는 볼 수 없습니다. 실제 장비에 없는 정보입니다."}]}
        return fieldview.physics(self, self.phys_slot)

    def _v_train(self) -> dict:
        return self.training.view(self)

    def _v_library(self) -> dict:
        return self.library.view(self.level)

    # ----- 분석 창 (실제 장비에는 없음) --------------------------------------
    def _v_analysis(self) -> dict:
        toggle = lambda on: controls("analysis.controls", "분석 창", [ctl("analysis.toggle", "분석 창 끄기" if on else "분석 창 켜기", self.level >= 3)])
        if self.level < 3:
            return {"id": "analysis", "title": "분석 창 (실제 장비에는 없음)", "blocks": [
                {"type": "banner", "state": "warn", "id": "analysis.banner", "text": "실제 장비에는 없는 정보입니다. 엔지니어 권한이 필요합니다."},
                toggle(False)]}
        if not self.analysis_on:
            return {"id": "analysis", "title": "분석 창 (실제 장비에는 없음)", "blocks": [
                {"type": "banner", "state": "warn", "id": "analysis.banner", "text": "실제 장비에는 없는 정보입니다. 지금은 꺼져 있습니다."}, toggle(False)]}
        if self.training.locked:
            return {"id": "analysis", "title": "분석 창 (실제 장비에는 없음)", "blocks": [
                {"type": "banner", "state": "warn", "id": "analysis.banner", "text": "고장 진단 연습 중에는 볼 수 없습니다."}, toggle(True)]}
        th = self.furnace.thermal
        K = 273.15
        rows = [[T.ZONE_KO[i], {"id": f"analysis.{z}.element", "text": f"{th.E[i] - K:.1f}"}, {"id": f"analysis.{z}.tube", "text": f"{th.T[i] - K:.1f}"},
                 {"id": f"analysis.{z}.wafer", "text": f"{th.W[i] - K:.1f}"}, "[미규명 가설]"] for i, z in enumerate(("U", "CU", "C", "CL", "L"))]
        return {"id": "analysis", "title": "분석 창 (실제 장비에는 없음)", "blocks": [
            {"type": "banner", "state": "warn", "id": "analysis.banner", "text": "실제 장비에는 없는 정보입니다. 모델 값이며 측정값이 아닙니다."},
            toggle(True),
            table("analysis.temps", "구역별 실제 온도 (히터 요소·관·웨이퍼)", ["구역", "히터 요소(°C)", "반응관(°C)", "웨이퍼(°C)", "확신도"], rows),
            {"type": "text", "id": "analysis.conf", "lines": ["위 표의 값은 3단계 하드웨어 모델 값입니다. 확신도 [미규명 가설]: 열 모델 상수 대부분이 설계 가정입니다."]},
        ]}

    # ================================================================== 두께 워커로 보낼 기록
    def deposit_payload(self) -> dict:
        rec = self.recorder
        return {"version": self.version, "out_of_scope": rec.out_of_scope, "layer": self.wafer_layer,
                "seconds": [[step, list(c.zone_T_K), c.pressure_Pa, c.sih4_sccm, c.n2_sccm, sec] for (step, c), sec in rec.seconds.items()]}

    def internals(self, lite: bool = False) -> dict:
        """시험용: 화면 숫자와 비교할 내부 값. lite 는 4D 시나리오가 자주 부르는 가벼운 부분."""
        f, tool = self.furnace, self.tool
        if lite:
            return {"state": f.state, "t": f.t, "step": f.current_step().name, "step_index": f.step_index, "alarms": self.active_codes(),
                    "carriers": {c.id: {"state": c.state, "count": c.count()} for c in tool.carriers.values()}, "boat_count": tool.boat_count,
                    "foup_job": tool.foup_job is not None, "ack_pending": self.ack_pending(), "alarm_log_len": len(self.alarm_log),
                    "trace": self.trace.hexdigest(), "recovering": tool.recovering, "robot_state": tool.robot.state, "emo": tool.cabinet.emo,
                    "robot_moves": tool.robot.moves_started, "level": self.level, "step_time": f.step_time}
        return {"state": f.state, "t": f.t, "step": f.current_step().name, "step_index": f.step_index, "step_time": f.step_time,
                "pressure_Pa": f.chamber.gauge, "flow_sih4": f.flow_sih4, "flow_n2": f.flow_n2, "boat_pos": f.boat.pos,
                "throttle": f.throttle.u, "spike": [f.read_tc("spike", i) for i in range(5)], "profile": [f.read_tc("profile", i) for i in range(5)],
                "power": list(f.power), "setpoints": self._setpoints(), "recipe": vars(f.recipe) | {"zone_offset_C": list(f.recipe.zone_offset_C)},
                "thermal": {"E": list(f.thermal.E), "T": list(f.thermal.T), "W": list(f.thermal.W)},
                "cabinet": {"mass": tool.cabinet.mass_kg, "psig": tool.cabinet.pressure_psig, "ppm": tool.cabinet.ppm,
                            "cooling": tool.cabinet.cooling, "exhaust": tool.cabinet.tool_exhaust, "n2": tool.cabinet.n2_psig,
                            "cda": tool.cabinet.cda_psig},
                "robot": {"state": tool.robot.state, "moves": tool.robot.moves_started, "time": tool.robot.moving_time},
                "boat_count": tool.boat_count, "alarms": self.active_codes(), "log_len": len(f.events), "log": f.export_log(),
                "carriers": {c.id: {"state": c.state, "count": c.count()} for c in tool.carriers.values()},
                "level": self.level, "leak_rate": f.leak_rate, "faults": sorted(f.faults), "energy": [f.thermal.energy_in, f.thermal.energy_loss],
                "history_len": len(self.history), "speed": self.speed, "auto_ack": self.auto_ack, "start_refusals": list(tool.start_refusals()),
                "foup_ids": sorted(tool.carriers), "analysis_on": self.analysis_on, "boat": list(tool.boat), "draft": json.loads(json.dumps(self.draft)),
                "cab": {"door": tool.cabinet.door_open, "cyl": tool.cabinet.cylinder_open, "av": tool.cabinet.av_open, "efs": tool.cabinet.efs_tripped, "locks": sorted(tool.cabinet.locks)},
                "emo": tool.cabinet.emo, "recovering": tool.recovering, "robot_fault_active": tool.robot_fault_active,
                "trace": self.trace.hexdigest(), "foup_job": tool.foup_job is not None, "ack_pending": self.ack_pending(), "alarm_log_len": len(self.alarm_log)}
