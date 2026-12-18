"""4B 판정 (docs/phase4b_preregistration.md 3절).

원 판정(묶음 0.5 K · 0.5 Pa, A4 실패)은 results/phase4b/verdict.json 에 남겨 두고 덮어쓰지 않는다.
지금 코드(묶음 0.2 K · 0.2 Pa)의 결과는 "수정 후"로 verdict_after_fix.json 에 쓰며, 합격으로 세지 않는다.

실행: PYTHONPATH=src python3 tools/phase4b_judge.py [--with-regression]
"""

from __future__ import annotations

import copy
import importlib.util
import json
import math
import sys
import time
from functools import lru_cache
from pathlib import Path

import numpy as np

from semifab import deposition as dp
from semifab.furnace import NOTICE, Furnace, Recipe

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results" / "phase4b"


def result(failures: list, **detail) -> dict:
    return {"passed": not failures, "failures": failures[:20], "n_failures": len(failures), **detail}


def run(recipe: Recipe | None = None, record: bool = True, fault=None):
    """레시피를 끝까지 돌린다. 반환: (퍼니스, 기록기, 틱별 (단계, 조건) — SiH4 가 흐른 틱만)."""
    f = Furnace()
    rec = dp.Recorder()
    ticks: list = []
    if record:
        rec.attach(f)

        def probe(g):
            rec.observe(g)
            if g.flow_sih4 > 0.0:
                ticks.append((g.current_step().name,
                              dp.Condition(tuple(g.thermal.W), g.chamber.P, g.flow_sih4, g.flow_n2)))

        f.probe = probe
    assert f.command("select_recipe", recipe or Recipe())
    f.tick()
    assert f.command("start")
    if fault:
        f.inject(*fault)
    f.run_until(lambda x: x.state != "EXECUTING")
    return f, rec, ticks


@lru_cache(maxsize=None)
def base():
    return run()


@lru_cache(maxsize=None)
def calculator() -> dp.Calculator:
    return dp.Calculator()


@lru_cache(maxsize=None)
def base_result() -> tuple:
    calc = calculator()
    t0 = time.time()
    out = base()[1].result(calc)
    return out, calc.calls, time.time() - t0


def rel(a: np.ndarray, b: np.ndarray) -> float:
    return float(np.max(np.abs(a - b) / np.abs(b)))


def a1() -> dict:
    fails = []
    cond = dp.bucket(dp.Condition((885.0, 884.0, 883.0, 882.5, 882.0), 33.5, 120.0, 0.0))  # 묶음 눈금 위의 조건
    assert dp.bucket(cond) == cond
    rec = dp.Recorder()
    for _ in range(200):
        rec.add("S14_DEPOSIT", cond, 0.5)
    got = rec.result(dp.Calculator())
    direct = dp.solve(cond)
    e1 = rel(np.array(got["thickness_nm"]), direct.wafer_growth_m_s * 100.0 * 1e9)
    e2 = rel(np.array(got["profile_nm"]), direct.profile_m_s * 100.0 * 1e9)
    if max(e1, e2) > 1e-12:
        fails.append(f"두께 {e1:.2e}, 분포 {e2:.2e}")
    return result(fails, thickness_rel=e1, profile_rel=e2)


def a2() -> dict:
    fails = []
    base_result()
    g = dp.geometry()
    zw = np.arange(dp.SLOTS) * g.wafer_pitch_m
    worst_si = worst_h = worst_int = 0.0
    rows = [r for r in calculator().cache.values() if not isinstance(r, str)]
    for r in rows:
        worst_si, worst_h = max(worst_si, r.si_error), max(worst_h, r.h_error)
        w = r.wafer_growth_m_s
        slots = float(np.sum(0.5 * (w[1:] + w[:-1]) * np.diff(zw)) / zw[-1])
        cells = float(r.growth_cells_m_s.mean())
        worst_int = max(worst_int, abs(slots - cells) / cells)
    if not rows:
        fails.append("계산 없음")
    if worst_si > 1e-10 or worst_h > 1e-10:
        fails.append(f"원소 수지 Si {worst_si:.2e}, H {worst_h:.2e}")
    if worst_int > 0.01:
        fails.append(f"슬롯 합과 셀 적분 차 {worst_int:.4f}")
    return result(fails, calls_checked=len(rows), si_error=worst_si, h_error=worst_h, integral_rel=worst_int)


def a3() -> dict:
    fails = []
    cond = dp.Condition((883.0,) * 5, 33.5, 120.0, 0.0)
    rec, calc = dp.Recorder(), dp.Calculator()
    for _ in range(10):
        rec.add("S14_DEPOSIT", cond, 1.0)
    rec.result(calc)
    rec.result(calc)
    if calc.calls != 1:
        fails.append(f"같은 조건 호출 {calc.calls}")
    out, calls, _ = base_result()
    n = len(base()[1].keys())
    if calls != n:
        fails.append(f"호출 {calls} ≠ 묶음 {n}")
    _, again, _ = run()
    before = calculator().calls
    out2 = again.result(calculator())
    if calculator().calls != before:
        fails.append(f"재실행 새 호출 {calculator().calls - before}")
    if out2["thickness_nm"] != out["thickness_nm"]:
        fails.append("재실행 두께가 다름")
    return result(fails, buckets=n)


def a4() -> dict:
    fails = []
    s14 = [c for name, c in base()[2] if name == "S14_DEPOSIT"]
    worst = 0.0
    for i in np.linspace(0, len(s14) - 1, 20).round().astype(int):
        exact = dp.solve(s14[i]).wafer_growth_m_s
        snapped = dp.solve(dp.bucket(s14[i])).wafer_growth_m_s
        worst = max(worst, rel(snapped, exact))
    if worst > 0.01:
        fails.append(f"묶음 오차 {worst:.4f}")
    return result(fails, worst_rel=worst, samples=20)


def a5() -> dict:
    s14 = [c for name, c in base()[2] if name == "S14_DEPOSIT"]
    mid = s14[len(s14) // 2]
    worst = rel(dp.solve(mid).wafer_growth_m_s, dp.solve(mid, nz=96, nr=32).wafer_growth_m_s)
    return result([] if worst <= 0.01 else [f"격자 차 {worst:.4f}"], worst_rel=worst)


def a6() -> dict:
    fails = []
    plain, _, _ = run(record=False)
    calls = []

    def counting(c):
        calls.append(c)
        return dp.solve(c)

    calc = dp.Calculator(counting)
    with_rec, rec, _ = run()
    if plain.export_log() != with_rec.export_log():
        fails.append("퍼니스 기록이 다름")
    # 틱 중 엔진 호출 없음: 기록기는 계산기를 갖지 않고, 결과를 요청하기 전에는 호출이 0 이다
    if calls or calc.calls or any(isinstance(v, dp.Calculator) for v in vars(rec).values()):
        fails.append("틱 중 엔진 호출")
    return result(fails, log_bytes=len(plain.export_log().encode()))


def a7() -> dict:
    fails, detail = [], {}

    def nothing(label, rec):
        calc = dp.Calculator()
        out = rec.result(calc)
        if calc.calls or any(out["thickness_nm"]) or rec.seconds:
            fails.append(f"{label}: 호출 {calc.calls}, 누적 {sum(rec.seconds.values())}")

    f = Furnace()
    rec = dp.Recorder().attach(f)
    f.command("select_recipe", Recipe())
    f.tick()
    f.command("start")
    assert f.run_until(lambda x: x.current_step().name == "S11_TEMP_STABILIZE")
    f.command("abort")
    f.run_until(lambda x: x.state == "IDLE")
    nothing("S12 전 중단", rec)
    g, rec, _ = run(fault=("leak", 50.0))
    if "LEAK_FAIL" not in {e.get("code") for e in g.events}:
        fails.append(f"누설 실패가 안 남 {g.state}")
    nothing("누설 점검 실패", rec)

    # 일시 정지(HOLD)는 3단계 설계상 출력을 유지해 SiH4 가 계속 흐른다. SiH4 가 닫히는 정지는 ALARM_HOLD 다
    for label, action in (("일시 정지", "hold"), ("경보 정지", "alarm"), ("중단", "abort")):
        f = Furnace()
        rec = dp.Recorder().attach(f)
        f.command("select_recipe", Recipe())
        f.tick()
        f.command("start")
        flowing = 0

        def step():
            nonlocal flowing
            f.tick()
            flowing += f.flow_sih4 > 0.0

        while not (f.current_step().name == "S14_DEPOSIT" and f.step_time >= 300):
            if f.current_step().kind == "ack" and not f.ack_flag:
                f.command("ack")
            step()
        if action == "alarm":
            f.inject("pump_stop", True)
        else:
            assert f.command(action)
        before = flowing
        for _ in range(1200):
            step()
        detail[f"{label}_ticks_after"] = flowing - before
        if label == "일시 정지" and f.state != "PAUSE":
            fails.append(f"일시 정지 상태 아님 {f.state}")
        if action == "alarm" and f.state not in ("ALARM_HOLD", "ABORTING", "IDLE"):
            fails.append(f"경보 정지 상태 아님 {f.state}")
        if action != "hold" and flowing - before > 2:
            fails.append(f"{label}: 뒤에도 SiH4 가 흐름 {flowing - before} 틱")
        total = sum(rec.seconds.values())
        if abs(total - flowing * f.dt) > 1e-9:
            fails.append(f"{label}: 누적 {total} ≠ {flowing * f.dt}")
    return result(fails, **detail)


def a8() -> dict:
    calc = calculator()
    s14 = ("S14_DEPOSIT",)
    long = np.array(base()[1].result(calc, s14)["thickness_nm"])
    short = np.array(run(Recipe(dep_time_s=900.0))[1].result(calc, s14)["thickness_nm"])
    ratio = long / short
    bad = [] if np.all(np.abs(ratio - 2.0) <= 0.02) else [f"비 {ratio.min():.4f}–{ratio.max():.4f}"]
    return result(bad, ratio_min=float(ratio.min()), ratio_max=float(ratio.max()))


def a9() -> dict:
    fails = []
    calc = calculator()
    ref = np.array(base_result()[0]["thickness_nm"])
    hot = np.array(run(Recipe(temperature_C=620.0))[1].result(calc)["thickness_nm"])
    top = np.array(run(Recipe(zone_offset_C=(10.0, 0.0, 0.0, 0.0, 0.0)))[1].result(calc)["thickness_nm"])
    if not np.all(hot > ref):
        fails.append(f"+10 K 에서 안 늘어난 슬롯 {int(np.sum(hot <= ref))}")
    gain_bottom, gain_top = float(top[0] - ref[0]), float(top[-1] - ref[-1])
    if not gain_top > gain_bottom:
        fails.append(f"U +10 K: 슬롯 120 {gain_top:.3f} nm, 슬롯 1 {gain_bottom:.3f} nm")
    return result(fails, gain_slot1_nm=gain_bottom, gain_slot120_nm=gain_top)


def b1() -> dict:
    fails = []
    cond = dp.Condition((883.0,) * 5, 33.5, 120.0, 0.0)

    def broken(_):
        raise RuntimeError("주입한 실패")

    rec = dp.Recorder()
    rec.add("S14_DEPOSIT", cond, 1.0)
    out = rec.result(dp.Calculator(broken))
    if out["status"] != dp.INCOMPLETE or out["thickness_nm"] is not None or not out["failures"]:
        fails.append(f"실패 표시 {out['status']}")
    rec = dp.Recorder(boat_count=lambda: 119)
    f = Furnace()
    rec.attach(f)
    f.command("select_recipe", Recipe())
    f.tick()
    f.command("start")
    f.run_until(lambda x: x.state != "EXECUTING")
    calc = dp.Calculator()
    out = rec.result(calc)
    if out["status"] != dp.OUT_OF_SCOPE or out["thickness_nm"] is not None or calc.calls:
        fails.append(f"119장 {out['status']}, 호출 {calc.calls}")
    return result(fails)


def serialize(out: dict) -> str:
    return json.dumps(out, ensure_ascii=False, sort_keys=True)


@lru_cache(maxsize=None)
def second_result() -> dict:
    return run()[1].result(dp.Calculator())


def d1() -> dict:
    a, b = serialize(base_result()[0]), serialize(second_result())
    return result([] if a == b else ["결과가 다름"], bytes=len(a.encode()))


def d2() -> dict:
    fails = []
    for out in (base_result()[0], second_result(), dp.Recorder().result(dp.Calculator())):
        if out["notice"] != NOTICE or not out["confidence"].startswith("["):
            fails.append(f"표시 없음 {out['status']}")
    return result(fails, confidence=base_result()[0]["confidence"])


def report() -> dict:
    """판정 아님."""
    out, calls, seconds = base_result()
    rec = base()[1]
    total = np.array(out["thickness_nm"])
    s14 = np.array(rec.result(calculator(), ("S14_DEPOSIT",))["thickness_nm"])
    nonu = np.array(out["nonuniformity"])
    return {
        "thickness_nm_slot": {str(s): float(total[s - 1]) for s in (1, 12, 36, 60, 84, 108, 120)},
        "thickness_nm_min_max_mean": [float(total.min()), float(total.max()), float(total.mean())],
        "wafer_to_wafer_(max-min)/(max+min)": float((total.max() - total.min()) / (total.max() + total.min())),
        "within_wafer_nonuniformity_min_max": [float(nonu.min()), float(nonu.max())],
        "share_outside_S14": float(1.0 - s14.sum() / total.sum()),
        "seconds_recorded": out["seconds"],
        "engine_calls": calls,
        "compute_s_cpython": round(seconds, 1),
        "confidence": out["confidence"],
        "notes": out["notes"],
    }


TESTS = {"A1": a1, "A2": a2, "A3": a3, "A4": a4, "A5": a5, "A6": a6, "A7": a7, "A8": a8, "A9": a9, "B1": b1,
         "D1": d1, "D2": d2}


def r1() -> dict:
    """3·3b·4A 판정을 다시 돌려 저장된 판정과 비교 (4A 의 R1 이 3·3b 판정을 다시 돌린다)."""
    spec = importlib.util.spec_from_file_location("phase4a_judge", ROOT / "tools" / "phase4a_judge.py")
    j = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(j)
    got = {k: v["passed"] for k, v in j.run_all()["tests"].items()}
    saved = json.loads((ROOT / "results/phase4a/verdict.json").read_text(encoding="utf-8"))["tests"]
    want = {k: v["passed"] for k, v in saved.items()}
    bad = {k: v for k, v in got.items() if not v}
    return result([] if got == want and not bad else [f"다르거나 실패 {bad}"])


def run_all(with_regression: bool = True) -> dict:
    tests = {name: fn() for name, fn in TESTS.items()}
    if with_regression:
        tests["R1"] = r1()
    return {
        "notice": NOTICE,
        "preregistration": "docs/phase4b_preregistration.md",
        "passed": all(t["passed"] for t in tests.values()),
        "d3_note": "D3(Pyodide)은 CI 의 Pyodide 점검 결과로 판정한다.",
        "tests": tests,
    }


if __name__ == "__main__":
    verdict = run_all(with_regression="--with-regression" in sys.argv)
    verdict["kind"] = "수정 후 (사전 등록 판정 아님, 합격으로 세지 않음)"
    verdict["original"] = "results/phase4b/verdict.json (A4 실패)"
    verdict["change"] = "묶음 눈금 0.5 K · 0.5 Pa → 0.2 K · 0.2 Pa"
    OUT.mkdir(parents=True, exist_ok=True)
    out = base_result()[0]
    (OUT / "default_run.json").write_text(
        json.dumps({"notice": NOTICE, "confidence": out["confidence"], "thickness_nm": out["thickness_nm"],
                    "report": report()}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (OUT / "verdict_after_fix.json").write_text(json.dumps(verdict, ensure_ascii=False, indent=2) + "\n",
                                                encoding="utf-8")
    for name, t in verdict["tests"].items():
        print(name, "통과" if t["passed"] else "실패", "" if t["passed"] else t["failures"][:5])
    print("수정 후(D3 제외):", "모두 통과" if verdict["passed"] else "실패 있음")
    print(json.dumps(report(), ensure_ascii=False, indent=1))
    sys.exit(0 if verdict["passed"] else 1)
