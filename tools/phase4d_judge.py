#!/usr/bin/env python3
"""4D 판정: docs/phase4d_preregistration.md 의 E1–E5, R1 (E6 은 사용자가 비보북에서 확인).

    python tools/phase4d_judge.py --engine bridge          # 로컬 브리지
    python tools/phase4d_judge.py --engine pyodide         # 브라우저 안 Pyodide (CDN 이 필요 → CI)
    python tools/phase4d_judge.py --only E4 --engine bridge

판정은 CI 의 Pyodide 결과를 따른다. 실패해도 기준을 바꾸지 않는다. 구현이나 이 스크립트의 버그는 고치고 기록한다.
"""

from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402

import phase4c_judge as J  # noqa: E402
from semifab.furnace.config import NOTICE  # noqa: E402
from semifab.ui import scenario as SC  # noqa: E402
from semifab.ui.depositview import NINE_POINTS  # noqa: E402

OUT = ROOT / "results" / "phase4d"
REF = OUT / "reference_ui_run.json"
result = J.result
SCREEN_OF = {"cab": "cabinet", "emo": "utility", "foup": "transport", "wafers": "transport", "robot": "transport",
             "alarm": "alarm", "auth": "auth"}


class BrowserDriver:
    """화면의 실제 버튼과 입력칸을 누르는 드라이버. 시간은 화면 쪽 진행 손잡이로만 흘린다."""

    def __init__(self, pg):
        self.pg = pg
        self.screen = None
        self.dialogs = []

    def _go(self, name):
        if self.screen != name:
            self.pg.evaluate(f"__test.go('{name}')")
            self.screen = name

    def _after(self, ok):
        lines = J.dialog_lines(self.pg)
        if lines is not None:
            self.dialogs.append(lines)
            J.close_dialog(self.pg)
            return False
        return ok

    def login(self, level):
        self._go("auth")
        return self._after(J.click(self.pg, "auth.login", level))

    def edit(self, field, value):
        self._go("recipe")
        loc = self.pg.locator(f'[data-id="recipe.{field}"]')
        SC.need(loc.count() == 1 and loc.is_enabled(), f"레시피 입력칸 {field} 없음 또는 잠김")
        loc.fill(f"{value:g}")
        loc.press("Tab")
        self.pg.evaluate("__test.refresh()")

    def press(self, control, arg=None):
        group, _, name = control.partition(".")
        if group == "cmd":
            return self._after(J.click_cmd(self.pg, name))
        self._go(SCREEN_OF[group])
        return self._after(J.click(self.pg, control, arg))

    def sim(self, name, arg=None):
        return J.act(self.pg, f"sim.{name}", arg)

    def step(self, n):
        self.pg.evaluate("([n]) => __test.advance(n)", [n])

    def until_ack(self, n):
        return self.pg.evaluate("([n]) => __test.advance(n, null, 'ack')", [n])["ticks"]

    def info(self):
        return self.pg.evaluate("__test.internals({lite: true})")


def step_done_list(full: dict) -> list:
    return [e["step"] for e in (json.loads(l) for l in full["log"].splitlines()[1:]) if e.get("kind") == "step_done"]


def start_live_reference() -> tuple[subprocess.Popen, Path]:
    path = Path("/tmp") / f"phase4d_live_{os.getpid()}.json"
    env = dict(os.environ, PYTHONPATH=str(ROOT / "src"))
    return subprocess.Popen([sys.executable, str(ROOT / "tools" / "phase4d_reference.py"), str(path)], env=env,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True), path


# ====================================================================== E1·E2·E3·E5 (한 번의 긴 런)
def day_run(rig, limit_deposit_s=2400) -> dict:
    out = {"E1": None, "E2": None, "E3": None, "E5": None, "report": {}, "pg": None}
    proc, live_path = start_live_reference()
    pg = rig.page(J.SIZES[0])
    drv = BrowserDriver(pg)
    f1: list = []
    t0 = time.time()
    try:
        meta = SC.run_day(drv)
    except SC.ScenarioError as exc:
        f1.append(f"시나리오가 끝까지 못 감: {exc}; 사유 창 {drv.dialogs[-2:]}")
        meta = {}
    scenario_s = time.time() - t0
    full = J.internals(pg)
    steps = step_done_list(full)
    wanted = [s.name for s in J.RECIPE_STEPS]
    # ---- E1
    if full["state"] != "IDLE":
        f1.append(f"끝 상태 {full['state']}")
    if full["alarm_log_len"] != 0:
        f1.append(f"경보 이력 {full['alarm_log_len']}건")
    missing = [n for n in wanted if n not in steps]
    if missing:
        f1.append(f"지나지 않은 단계 {missing}")
    if not all(c["state"] == "AWAY" for c in full["carriers"].values()):
        f1.append(f"반출되지 않은 FOUP {[k for k, c in full['carriers'].items() if c['state'] != 'AWAY']}")
    total = SC.wafer_total(full | {"boat_count": full["boat_count"]})
    if total != SC.WAFERS_TOTAL:
        f1.append(f"웨이퍼 장수 합 {total} ≠ {SC.WAFERS_TOTAL}")
    if (full["draft"]["temperature_C"], full["draft"]["dep_time_s"]) != (615.0, 1500.0):
        f1.append(f"입력한 레시피가 내부에 안 닿음 {full['draft']}")
    if pg.errors:
        f1.append(f"페이지 오류 {pg.errors[:2]}")
    # ---- 두께: 이제야 증착 기록을 두께 워커로 보낸다(손으로 진행했으므로)
    pg.evaluate("__test.pushDeposit()")
    t1 = time.time()
    done = pg.evaluate("t => __test.waitDeposit(t)", limit_deposit_s * 1000)
    deposit_s = time.time() - t1
    pg.evaluate("__test.go('result')")
    time.sleep(1.5)
    vals = J.dom_values(pg)
    if not done or vals.get("result.progress") != "완료":
        f1.append(f"두께 계산이 안 끝남: {vals.get('result.progress')!r}")
    if not any(vals.get(f"result.slot.{i}") for i in range(1, 121)):
        f1.append("결과 화면에 슬롯별 두께가 없음")
    conf = vals.get("result.confidence")
    if not J.CONF_RE.search(conf or ""):
        f1.append(f"결과 화면 확신도 표시 {conf!r}")
    out["E1"] = result(f1, scenario_real_s=round(scenario_s, 1), deposit_real_s=round(deposit_s, 1), steps_done=len(steps),
                       alarm_log_len=full["alarm_log_len"], wafer_total=total, meta=meta, confidence=conf, sim_t_end=full["t"])
    # ---- E2 (CPython 쪽은 같은 시나리오를 따로 돌린 프로세스) / E3 (저장 기준)
    live_out = proc.communicate()[0]
    live = json.loads(live_path.read_text(encoding="utf-8")) if live_path.exists() else None
    ref = json.loads(REF.read_text(encoding="utf-8"))

    def worst(want):
        w, bad = 0.0, []
        for i, r in enumerate(want, 1):
            got = vals.get(f"result.slot.{i}")
            if got is None:
                bad.append(i)
                continue
            w = max(w, abs(float(got) - r) / abs(r))
        return w, bad

    f2: list = []
    if live is None:
        f2.append(f"CPython 쪽 실행이 결과를 못 냄: {live_out[-300:]}")
    else:
        if full["trace"] != live["trace"]:
            f2.append(f"틱 열 지문이 다름 브라우저 {full['trace'][:12]} ≠ CPython {live['trace'][:12]}")
        if abs(full["t"] - live["sim_t_end"]) > 1e-9:
            f2.append(f"끝 시각 {full['t']} ≠ {live['sim_t_end']}")
        if steps != live["steps_done"]:
            f2.append("지난 단계 기록이 다름")
        w2, bad = worst(live["thickness_nm"])
        if bad:
            f2.append(f"슬롯 {bad[:5]} 화면에 값 없음")
        if w2 > 1e-6:
            f2.append(f"슬롯별 두께 상대 차 최대 {w2:.3e} > 1e-6")
    out["E2"] = result(f2, trace_browser=full["trace"][:16], trace_cpython=(live or {}).get("trace", "")[:16],
                       worst_rel_diff=worst(live["thickness_nm"])[0] if live else None, cpython_seconds=(live or {}).get("seconds"))
    f3: list = []
    w3, bad = worst(ref["thickness_nm"])
    if bad:
        f3.append(f"슬롯 {bad[:5]} 화면에 값 없음")
    if w3 > 1e-6:
        f3.append(f"저장값과 슬롯별 두께 상대 차 최대 {w3:.3e} > 1e-6")
    out["E3"] = result(f3, worst_rel_diff=w3, stored_trace=ref["trace"][:16], live_equals_stored=bool(live and live["trace"] == ref["trace"]
                       and max(abs(a - b) / abs(b) for a, b in zip(live["thickness_nm"], ref["thickness_nm"])) < 1e-12))
    out["report"] = {"scenario_real_s": round(scenario_s, 1), "deposit_real_s": round(deposit_s, 1), "py_init_s": pg.evaluate("__test.stats.pyInit"),
                     "deposit_worker_s": round(pg.evaluate("__test.stats.depSeconds"), 1), "max_advance_latency_ms": round(pg.evaluate("__test.stats.maxLatency"), 1)}
    out["pg"] = pg
    out["live"] = live
    return out


# ====================================================================== E5 모니터 9점
def e5(rig, pg) -> dict:
    fails, checked = [], []
    from semifab.equipment.config import MONITOR_SLOTS, slot_kind

    mon_slots = list(MONITOR_SLOTS)
    expect_kind = [n for n in range(1, 121) if slot_kind(n) == "monitor"]
    if sorted(expect_kind) != sorted(mon_slots):
        fails.append(f"보트 지도의 모니터 슬롯 {expect_kind} ≠ 화면 목록 {mon_slots}")
    pg.evaluate("__test.go('monitor')")
    time.sleep(0.8)
    worst = 0.0
    for n in mon_slots:
        if not J.click(pg, "monitor.slot", n):
            fails.append(f"{n}번: 모니터 슬롯 버튼이 없거나 비활성")
            continue
        time.sleep(0.6)
        mv = pg.evaluate("n => __test.call('deposit','view',{screen:'monitor', slot:n})", n)
        rv = pg.evaluate("n => __test.call('deposit','view',{screen:'result', slot:n})", n)
        radial = next(b for b in rv["blocks"] if b.get("id") == "result.radial")
        xs = np.array([p[0] for p in radial["series"][0]["points"]])
        ys = np.array([p[1] for p in radial["series"][0]["points"]])
        want = [float(np.interp(r, xs, ys)) for r, _ in NINE_POINTS]  # 시험 쪽에서 다시 계산
        table = next(b for b in mv["blocks"] if b.get("id") == "monitor.table")
        got = [row[3]["value"] for row in table["rows"]]
        checked.append(n)
        if len(got) != 9:
            fails.append(f"{n}번: 점 {len(got)}개")
            continue
        for g, w in zip(got, want):
            worst = max(worst, abs(g - w) / abs(w))
        if worst > 1e-9:
            fails.append(f"{n}번: 9점 값 상대 차 {worst:.2e} > 1e-9")
        if not (got[1] == got[2] == got[3] == got[4] and got[5] == got[6] == got[7] == got[8]):
            fails.append(f"{n}번: 같은 반지름의 점 값이 다름")
        mean = sum(want) / 9.0
        nonu = (max(want) - min(want)) / (2.0 * mean) * 100.0
        kv = {r["id"]: r for b in mv["blocks"] if b.get("type") == "kv" for r in b["rows"]}
        shown = J.dom_values(pg)
        for key, exp in (("monitor.mean", mean), ("monitor.min", min(want)), ("monitor.max", max(want)), ("monitor.nonu", nonu)):
            txt = shown.get(key)
            if txt is None or abs(float(txt) - exp) > 5.1e-5:  # 화면은 소수 넷째 자리
                fails.append(f"{n}번 {key}: 화면 {txt} ≠ 정의대로 {exp:.4f}")
        for i, (g, _) in enumerate(zip(got, want), 1):
            if shown.get(f"monitor.pt.{i}") != f"{g:.4f}":
                fails.append(f"{n}번 점 {i}: 화면 {shown.get(f'monitor.pt.{i}')} ≠ 내부 {g:.4f}")
                break
        # 표시 항목
        text = J.visible_text(pg)
        if "[가정]" not in text or "9점" not in text:
            fails.append(f"{n}번: '[가정] 9점 배치' 표시가 없음")
        if not J.CONF_RE.search(text):
            fails.append(f"{n}번: 확신도 표시가 없음")
        gaps = J.conf_gaps(pg, "monitor")
        if gaps:
            fails.append(f"{n}번: 확신도 없는 값 {gaps[:3]}")
        bad = {w: 1 for w in J.latin_words(text) if not J.allowed(w)}
        if bad:
            fails.append(f"{n}번: 허용 목록 밖 라틴 단어 {sorted(bad)}")
    notice = pg.locator("#notice")
    if not (notice.is_visible() and notice.inner_text().strip() == NOTICE):
        fails.append("모니터 화면에 조건부 완료 문구가 없음")
    shots = OUT / "screens" / "1920x1200"
    shots.mkdir(parents=True, exist_ok=True)
    pg.screenshot(path=str(shots / "monitor.jpg"), type="jpeg", quality=80)
    return result(fails, slots=checked, worst_rel_diff=worst)


# ====================================================================== E4 고장 회복
def e4_case(pg, drv, name, how, where, fixed, v2=False, site_b=False, cab_always=False) -> tuple[dict, list]:
    row: dict = {}
    fails: list = []
    try:
        J.test_op(pg, "goto", state="EXECUTING")
        drv.screen = None
        done = 0
        n_moves, dep_s = (5, 1200.0) if site_b else (3, 600.0)
        if where == "moves3":
            row["site"] = f"이송기 이동 {n_moves}번째"
            while drv.info()["robot_moves"] < n_moves and done < 4000:
                drv.step(2)
                done += 2
        else:
            row["site"] = f"S14 시작 {int(dep_s)} s 뒤"
            while not (drv.info()["step"] == "S14_DEPOSIT" and drv.info()["step_time"] >= dep_s) and done < 40000:
                drv.step(200)
                done += 200
        J.inject(pg, how)
        r = SC.recover_fault_v2(drv, how, cab_always=cab_always) if v2 else SC.recover_fault(drv, how, fixed=fixed)
        info = r["end"]
        row["path"] = r["path"]
        row["sim_t_end"] = info.get("t")
        total = SC.wafer_total(info)
        if info["state"] != "IDLE":
            fails.append(f"{name}: 끝 상태 {info['state']}")
        if info["alarms"]:
            fails.append(f"{name}: 끝에 경보가 남음 {info['alarms']}")
        if total != SC.WAFERS_TOTAL:
            fails.append(f"{name}: 웨이퍼 장수 합 {total} ≠ {SC.WAFERS_TOTAL}")
        if pg.errors:
            fails.append(f"{name}: 페이지 오류 {pg.errors[:1]}")
            pg.errors.clear()
        row |= {"end_state": info["state"], "wafer_total": total, "alarms_left": info["alarms"]}
    except Exception as exc:  # noqa: BLE001 - 실패로 기록하고 다음 고장으로
        fails.append(f"{name}: {type(exc).__name__}: {exc}")
        row["error"] = f"{type(exc).__name__}: {exc}"
    return row, fails


def e4(rig) -> dict:
    fails, cases, fixed_cases = [], {}, {}
    pg = rig.page()
    drv = BrowserDriver(pg)
    for name, how, where in J.FAULTS:
        row, f = e4_case(pg, drv, name, how, where, fixed=False)
        cases[name] = row
        fails += f
        if f:  # 사전 등록 순서로 못 끝난 고장만 "수정 후" 변형을 따로 돌린다(판정에 세지 않음)
            row2, f2 = e4_case(pg, drv, name, how, where, fixed=True)
            fixed_cases[name] = row2 | {"끝까지 갔나": not f2, "남은 실패": f2}
    rig.close_page(pg)
    return result(fails, cases=cases, after_fix_not_counted={
        "설명": "사전 등록 순서로 못 끝난 고장만, 공급 차단 복귀·도중에 다시 정지하면 중단·끝에 남은 래치 경보 리셋·시간 제한 두 배를 더해 다시 돌린 결과(합격으로 세지 않음)",
        "cases": fixed_cases})


def e4b(rig) -> dict:
    """docs/phase4d_e4b_preregistration.md: 개정 순서, 지점 A(E4 와 같음)·B(새 지점). 합격 = 두 지점 모두 19/19."""
    fails, sites, fixed_cases = [], {}, {}
    pg = rig.page()
    drv = BrowserDriver(pg)
    for site, site_b in (("A", False), ("B", True)):
        cases, sfails = {}, []
        for name, how, where in J.FAULTS:
            row, f = e4_case(pg, drv, name, how, where, fixed=False, v2=True, site_b=site_b)
            cases[name] = row
            sfails += f
            if f:  # 사전 등록 순서로 못 끝난 고장만 "수정 후"(캐비닛 무조건 리셋)로 따로 돌린다 — 합격에 세지 않음
                row2, f2 = e4_case(pg, drv, name, how, where, fixed=False, v2=True, site_b=site_b, cab_always=True)
                fixed_cases[f"{site}:{name}"] = row2 | {"끝까지 갔나": not f2, "남은 실패": f2}
        sites[site] = {"통과": len(J.FAULTS) - len({x.split(":")[0] for x in sfails}), "전체": len(J.FAULTS), "cases": cases}
        fails += [f"지점 {site} {x}" for x in sfails]
    rig.close_page(pg)
    return result(fails, sites=sites, after_fix_not_counted={"설명": "못 끝난 고장만 3단계를 조건 없는 cab.reset 으로 바꿔 다시 돌린 결과(합격으로 세지 않음)", "cases": fixed_cases}, 설명="개정 순서(사전 등록 문서 2절). 지점 A 는 E4 와 같은 지점이라 독립 증거가 아니고, 지점 B 만 새 증거")


# ====================================================================== R1 회귀 (4C 판정 전체 + 기존 시험)
def r1(engine) -> dict:
    d = OUT / "r1_4c"
    d.mkdir(parents=True, exist_ok=True)
    env = dict(os.environ, SEMIFAB_JUDGE_OUT=str(d), PYTHONPATH=str(ROOT / "src"))
    out_json = d / f"verdict_{engine}.json"
    proc = subprocess.run([sys.executable, str(ROOT / "tools" / "phase4c_judge.py"), "--engine", engine, "--out", str(out_json)],
                          env=env, capture_output=True, text=True)
    if not out_json.exists():
        return result([f"4C 판정이 결과 파일을 못 냄: {proc.stdout[-300:]} {proc.stderr[-300:]}"])
    v = json.loads(out_json.read_text(encoding="utf-8"))
    fails = [f"{k} 실패: {t['failures'][:1]}" for k, t in v["tests"].items() if not t["passed"] and k != "A10"]
    a10 = v["tests"].get("A10")
    note = {"A10_passed": bool(a10 and a10["passed"]), "A10_worst_rel_diff": a10 and a10.get("worst_rel_diff"),
            "설명": "A10 은 4C 기준 그대로 다시 쟀다. 실패면 '실패 유지', 합격이 나와도 4C 기록은 바꾸지 않는다"}
    return result(fails, tests={k: t["passed"] for k, t in v["tests"].items()}, a10=note, seconds_4c=v.get("seconds"))


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", choices=("bridge", "pyodide"), default="bridge")
    ap.add_argument("--only", default="")
    ap.add_argument("--out", default="")
    ap.add_argument("--known-fail", default="", help="이미 기록된 실패(쉼표로 구분). 이것만 실패하면 종료 코드 0. 판정 파일의 all_passed 는 그대로 false")
    args = ap.parse_args()
    only = {x.strip().upper() for x in args.only.split(",") if x.strip()}
    want = lambda k: not only or k in only  # noqa: E731
    OUT.mkdir(parents=True, exist_ok=True)
    rig = J.Rig(args.engine)
    verdict: dict = {"engine": args.engine, "notice": NOTICE, "tests": {}, "report": {}}
    t_all = time.time()

    def rec(name, r):
        verdict["tests"][name] = r
        print(f"[{name}] {'합격' if r['passed'] else '실패'} {r['failures'][:3]}", flush=True)

    try:
        if any(want(k) for k in ("E1", "E2", "E3", "E5")):
            print("[하루 시나리오] 화면 클릭만으로 ...", flush=True)
            try:
                dr = day_run(rig)
                verdict["report"]["day_run"] = dr["report"]
                for k in ("E1", "E2", "E3"):
                    if want(k):
                        rec(k, dr[k])
                if want("E5"):
                    try:
                        rec("E5", e5(rig, dr["pg"]))
                    except Exception as exc:  # noqa: BLE001
                        rec("E5", result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"]))
                rig.close_page(dr["pg"])
            except Exception as exc:  # noqa: BLE001
                for k in ("E1", "E2", "E3", "E5"):
                    if want(k) and k not in verdict["tests"]:
                        rec(k, result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"]))
        if want("E4"):
            print("[E4] 고장 회복 19가지 ...", flush=True)
            try:
                rec("E4", e4(rig))
            except Exception as exc:  # noqa: BLE001
                rec("E4", result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"]))
        if want("E4B"):
            print("[E4b] 개정 순서 19가지 × 지점 A·B ...", flush=True)
            try:
                rec("E4B", e4b(rig))
            except Exception as exc:  # noqa: BLE001
                rec("E4B", result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"]))
        if want("R1"):
            print("[R1] 4C 판정 전체 재실행 ...", flush=True)
            try:
                rec("R1", r1(args.engine))
            except Exception as exc:  # noqa: BLE001
                rec("R1", result([f"판정 스크립트 오류: {type(exc).__name__}: {exc}"]))
    finally:
        rig.close()
    verdict["seconds"] = round(time.time() - t_all, 1)
    verdict["all_passed"] = all(v["passed"] for v in verdict["tests"].values())
    path = Path(args.out) if args.out else OUT / f"verdict_{args.engine}.json"
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{'전부 합격' if verdict['all_passed'] else '실패 있음'} → {path}")
    known = {x.strip().upper() for x in args.known_fail.split(",") if x.strip()}
    failed = {k.upper() for k, v in verdict["tests"].items() if not v["passed"]}
    verdict["only_known_failures"] = bool(failed) and failed <= known
    path.write_text(json.dumps(verdict, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    if failed and failed <= known:
        print(f"기록된 실패만 있음({', '.join(sorted(failed))}) — 종료 코드 0. 이 실패는 문서에 그대로 남아 있다.")
        return 0
    return 0 if verdict["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
