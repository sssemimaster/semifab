"""3단계 수정판(3b) 판정: docs/phase3b_preregistration.md 3절.

실행: PYTHONPATH=src python3 tools/phase3b_judge.py  → results/phase3b/verdict.json
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

from semifab.furnace import NOTICE, Recipe

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("phase3_judge_rev2", ROOT / "tools/phase3_judge.py")
base = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(base)
base.REVISION = 2  # 따로 불러온 사본이라 원래 판정(revision 1)에는 영향이 없다
result, Furnace, STEP_NAMES, ZONES = base.result, base.Furnace, base.STEP_NAMES, range(5)


def heater_alarms(f) -> list:
    return [e for e in f.events if e["kind"] == "alarm" and e["code"].startswith("HEATER")]


def places():
    """(이름, 상태를 만드는 함수): 22 단계와 IDLE."""
    for i, name in enumerate(STEP_NAMES):
        yield name, lambda i=i: base.at_step(i)
    yield "IDLE", Furnace


def g1() -> dict:
    fails, times, skipped, checked = [], [], 0, 0
    for z in ZONES:
        f = base.deposit_plus_300()
        f.inject("heater_open", z)
        t = base.first_time(f, lambda x: x.state == "ALARM_HOLD", 10)
        times.append(t)
        if t is None or not 3.0 <= t <= 4.5 or "HEATER_BREAK" not in f.latched:
            fails.append(f"DEPOSIT 구역 {z}: {t} {sorted(f.latched)}")
        if f.command("resume"):
            fails.append(f"DEPOSIT 구역 {z}: resume 허용")
    for name, make in places():
        for z in ZONES:
            f = make()
            f.inject("heater_open", z)
            f.tick()
            if f.power_ref[z] < 100.0:
                skipped += 1
                continue
            checked += 1
            if base.first_time(f, lambda x: any(e["code"] == "HEATER_BREAK" for e in heater_alarms(x)), 10) is None:
                fails.append(f"{name} 구역 {z}: 경보 없음")
    return result(fails, hold_at_s=times, checked=checked, skipped_command_below_100W=skipped)


def g2() -> dict:
    fails, rows, checked = [], [], 0
    for z in ZONES:
        f = base.deposit_plus_300()
        f.inject("heater_stuck_on", z)
        t0, opened, hold, abort, peak = f.t, None, None, None, 0.0
        while f.t - t0 < 60.0:
            f.tick()
            peak = max(peak, f.read_tc("spike", z))
            if opened is None and f.contactor_open[z]:
                opened = f.t - t0
            if hold is None and f.state == "ALARM_HOLD":
                hold = f.t - t0
            if abort is None and f.state == "ABORTING":
                abort = f.t - t0
        rows.append({"zone": z, "open_s": opened, "hold_s": hold, "abort_s": abort, "spike_peak_C": peak})
        if opened is None or not 3.0 <= opened <= 4.5:
            fails.append(f"DEPOSIT 구역 {z}: 접촉기 {opened}")
        if hold is None or hold > 8.0 or abort is None or abort > 35.0:
            fails.append(f"DEPOSIT 구역 {z}: hold {hold} abort {abort}")
        if peak > 630.0:
            fails.append(f"DEPOSIT 구역 {z}: spike {peak}")
    for name, make in places():
        for z in ZONES:
            f = make()
            f.inject("heater_stuck_on", z)
            checked += 1
            if base.first_time(f, lambda x: x.contactor_open[z] and x.contactor_reason[z] == "short", 10) is None:
                fails.append(f"{name} 구역 {z}: 접촉기 안 열림")
    return result(fails, deposit=rows, checked=checked)


def _move(a: float, b: float, seconds: float, ramp: float | None = None):
    f = Furnace(standby_C=a)
    f.manual = {"temp": b} if ramp is None else {"temp": b, "ramp": ramp}
    f.run(seconds)
    return f


def g3() -> dict:
    fails, names = [], []

    def check(name, f):
        names.append(name)
        if heater_alarms(f) or "short" in f.contactor_reason:
            fails.append(f"{name}: {heater_alarms(f)[:3]} {f.contactor_reason}")

    f = base.started()
    f.run_until(lambda x: x.state != "EXECUTING")
    check("기본 레시피", f)
    for a, b in ((450, 550), (550, 610), (610, 700)):
        check(f"{a}→{b}", _move(a, b, (b - a) * 6 + 3600))
    check("610→560", _move(610, 560, 3600))
    check("400→610 계단", _move(400, 610, 3600, ramp=1e9))
    f = base.deposit_plus_300()
    f.inject("power_fail")
    f.run(60)
    f.clear("power_fail")
    f.command("initialize")
    f.command("abort")
    f.run_until(lambda x: x.state == "IDLE")
    check("정전·복전", f)
    for which in ("spike", "profile"):
        f = base.deposit_plus_300()
        f.inject("tc_break", (2, which))
        f.run(600)
        check(f"열전대 단선 {which}", f)
    return result(fails, scenarios=names)


def t1() -> dict:
    fails, rows = [], []
    for a, b in ((450, 550), (550, 610), (610, 700)):
        nominal = (b - a) * 6.0
        total = nominal + 3600.0
        f = Furnace(standby_C=a)
        f.manual = {"temp": b}
        peak, last_outside, tail, peak_wafer = 0.0, 0.0, 0.0, 0.0
        while f.t < total - 1e-9:
            f.tick()
            prof = [f.read_tc("profile", z) for z in ZONES]
            err = max(abs(v - b) for v in prof)
            peak = max(peak, max(prof))
            peak_wafer = max(peak_wafer, max(f.thermal.W) - 273.15)
            if err > 1.0:
                last_outside = f.t
            if f.t >= total - 600.0:
                tail = max(tail, err)
        row = {"from": a, "to": b, "peak_C": peak, "overshoot_K": peak - b, "within_1K_from_s": last_outside,
               "limit_s": nominal + 1500.0, "tail_error_K": tail, "wafer_peak_C": peak_wafer}
        rows.append(row)
        if peak > b + 5.0:
            fails.append(f"{a}→{b}: 최고 {peak}")
        if last_outside >= nominal + 1500.0:
            fails.append(f"{a}→{b}: ±1 K {last_outside}")
        if tail > 0.1:
            fails.append(f"{a}→{b}: 끝 {tail}")
    return result(fails, moves=rows)


def t2() -> dict:
    f = base.started(Recipe(temperature_C=650.0))
    f.run_until(lambda x: x.state != "EXECUTING")
    alarms = [e for e in f.events if e["kind"] == "alarm"]
    fails = [] if f.state == "IDLE" and not alarms else [f"{f.state} {alarms[:3]}"]
    steps = {e["step"]: e["seconds"] for e in f.events if e["kind"] == "step_done"}
    return result(fails, duration_s=f.t, temp_stabilize_s=steps.get("S11_TEMP_STABILIZE"))


def regression() -> dict:
    """3단계 시험을 revision 2 로 다시. F2·F3 는 G1·G2 로 대체."""
    tests = base.run_all()["tests"]
    cases = {k: v for k, v in tests["B2"]["cases"].items() if not k.startswith(("F2_", "F3_"))}
    tests["B2"] = {"passed": all(c["passed"] for c in cases.values()), "cases": cases}
    return tests


def run_all() -> dict:
    tests = {"G1": g1(), "G2": g2(), "G3": g3(), "T1": t1(), "T2": t2()}
    tests.update({f"R_{k}": v for k, v in regression().items()})
    return {
        "notice": NOTICE,
        "preregistration": "docs/phase3b_preregistration.md",
        "passed": all(t["passed"] for t in tests.values()),
        "d3_note": "D3(Pyodide)은 CI 의 Pyodide 점검 결과로 판정한다.",
        "tests": tests,
    }


if __name__ == "__main__":
    verdict = run_all()
    out = ROOT / "results" / "phase3b" / "verdict.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for name, t in verdict["tests"].items():
        print(name, "통과" if t["passed"] else "실패")
    print("3b:", "통과" if verdict["passed"] else "실패")
    sys.exit(0 if verdict["passed"] else 1)
