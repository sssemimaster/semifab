#!/usr/bin/env python3
"""5C 판정: docs/phase5c_preregistration.md 의 F1(상태 일치), F2(웨이퍼 보존), F3(3D 무영향), F4(움직이는 자세).

    python tools/phase5c_judge.py --engine bridge [--out results/phase5] [--no-thickness]

4D 하루 시나리오를 화면의 실제 버튼으로 돌리고, 10 s(20틱) 이하 부분 구간 끝에서 표본을 잡는다.
(가) 3D 장면을 열고 표본마다 장면을 읽은 실행, (나) 장면을 열지 않은 실행을 비교한다(F3).
기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402
import phase4d_judge as D4  # noqa: E402
from semifab.ui import scenario as SC  # noqa: E402
from semifab.ui.scenespec import heater_bucket  # noqa: E402

BANNER = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."
SUB = 20          # 부분 구간(틱). 0.5 s 틱 → 10 s
MIN_CLEAR = 5.0
KIND_OF = {"PORT": "port", "STOCK": "stock", "DOCKED": "opener", "OPEN": "opener", "AWAY": "away"}
READ_JS = "(()=>{const S=__test.scene3d(); return {r:S.readout(), mv:S.mv?{op:S.mv.op,progress:S.mv.progress}:null, mc:S.mv?S.moveClearances():null};})()"


def inf_to_none(d: dict) -> dict:
    return {k: (None if isinstance(v, float) and v == float("inf") else v) for k, v in d.items()}


class Sampler:
    def __init__(self, pg):
        self.pg = pg
        self.next600 = 600.0
        self.alarm_len = 0
        self.moves = 0
        self.was_moving = False
        self.n = 0
        self.f1_fail: list = []
        self.f2_fail: list = []
        self.max_total = 0
        self.poses: dict = {}
        self.pose_last_static: dict = {}
        self.sweeps: list = []
        self.counts = {"t600": 0, "alarm": 0, "move_start": 0, "move_end": 0}

    # ---- F1 / F2 비교
    def compare(self, why: str, t: float, read: dict) -> None:
        pg = self.pg
        full = pg.evaluate("__test.internals({})")
        ss = pg.evaluate("__test.call('engine','scene_state')")
        lamp = pg.evaluate("document.getElementById('lamp').dataset.lamp")
        self.n += 1
        tag = f"t={t:.1f}s({why})"
        f1, f2 = self.f1_fail, self.f2_fail
        if abs(read["boatMM"] - full["boat_pos"]) > 0.5:
            f1.append(f"{tag} 보트 높이 장면 {read['boatMM']:.2f} ≠ 엔진 {full['boat_pos']:.2f}")
        if read["shutterClosed"] != (full["boat_pos"] <= 0.0):
            f1.append(f"{tag} 셔터 닫힘 장면 {read['shutterClosed']} ≠ 엔진 {full['boat_pos'] <= 0.0}")
        if read["robotState"] != full["robot"]["state"]:
            f1.append(f"{tag} 이송기 상태 {read['robotState']} ≠ {full['robot']['state']}")
        if sorted(read["fork"]) != sorted(ss["fork"]):
            f1.append(f"{tag} 포크 위 웨이퍼 {read['fork']} ≠ {ss['fork']}")
        if read["boat"] != full["boat"]:
            f1.append(f"{tag} 보트 슬롯 웨이퍼 목록이 다름")
        py_count = sum(c["count"] for c in full["carriers"].values())
        if read["zones"]["boat"] != full["boat_count"] or read["zones"]["fork"] != len(ss["fork"]) or read["zones"]["foup"] + read["zones"]["away"] != py_count:
            f1.append(f"{tag} 위치별 웨이퍼 수 장면 {read['zones']} ≠ 엔진 보트 {full['boat_count']} 포크 {len(ss['fork'])} FOUP {py_count}")
        for cid, c in full["carriers"].items():
            rc = read["carriers"].get(cid)
            if rc is None:
                if c["state"] != "AWAY" or c["count"]:
                    f1.append(f"{tag} FOUP {cid} 가 장면에 없음")
                continue
            if rc["zone"] != KIND_OF[c["state"]]:
                f1.append(f"{tag} FOUP {cid} 위치 {rc['zone']} ≠ {KIND_OF[c['state']]}")
            if rc["doorOpen"] != (c["state"] == "OPEN"):
                f1.append(f"{tag} FOUP {cid} 문 열림 {rc['doorOpen']} ≠ {c['state'] == 'OPEN'}")
        want_h = [heater_bucket(T - 273.15) for T in full["thermal"]["T"]]
        if read["heater"] != want_h:
            f1.append(f"{tag} 히터 구역 색 단계 {read['heater']} ≠ {want_h}")
        if read["lamp"] != lamp:
            f1.append(f"{tag} 신호등 장면 {read['lamp']} ≠ 화면 {lamp}")
        # F2
        total = py_count + full["boat_count"] + len(ss["fork"])
        self.max_total = max(self.max_total, total)
        if read["errors"] or read["dup"]:
            f2.append(f"{tag} 장면 오류 {read['errors'][:3]} 겹침 {read['dup'][:3]}")
        if read["waferIds"] != total or read["instances"] != total:
            f2.append(f"{tag} 웨이퍼 수 장면 {read['waferIds']}/{read['instances']} ≠ 엔진 {total}")
        for cid, c in full["carriers"].items():
            rc = read["carriers"].get(cid)
            if rc is not None and rc["count"] != c["count"]:
                f2.append(f"{tag} FOUP {cid} 웨이퍼 {rc['count']} ≠ {c['count']}")

    # ---- F4 자세별 간격
    def pose_note(self, name: str, t: float, static: dict | None, mc: dict | None) -> None:
        p = self.poses.setdefault(name, {"n": 0, "min": {}})
        p["n"] += 1
        for src in (static, mc):
            if not src:
                continue
            for k, v in src.items():
                if k in ("bad", "n"):
                    if k == "bad" and v:
                        p.setdefault("bad", []).extend(v)
                    continue
                if v is None or v == float("inf"):
                    continue
                p["min"][k] = min(p["min"].get(k, float("inf")), v)

    def after(self) -> None:
        pg = self.pg
        lite = pg.evaluate("__test.internals({lite:true})")
        got = pg.evaluate(READ_JS)
        read, mv, mc = got["r"], got["mv"], got["mc"]
        t = lite["t"]
        travel = 1500.0
        # 표본 시점
        why = []
        if t >= self.next600:
            while t >= self.next600:
                self.next600 += 600.0
            why.append("600s"); self.counts["t600"] += 1
        if lite["alarm_log_len"] != self.alarm_len:
            self.alarm_len = lite["alarm_log_len"]; why.append("경보"); self.counts["alarm"] += 1
        if lite["robot_moves"] != self.moves:
            self.moves = lite["robot_moves"]; why.append("이동 시작"); self.counts["move_start"] += 1
        if self.was_moving and mv is None:
            why.append("이동 끝"); self.counts["move_end"] += 1
        self.was_moving = mv is not None
        if why:
            self.compare("+".join(why), t, read)
        # F4: 이동이 시작될 때마다 그 이동의 길 전체를 훑어 간격을 잰다(표본 시각 사이의 구간 포함)
        if mv is not None and "이동 시작" in why:
            sw = inf_to_none(pg.evaluate("__test.scene3d().sweepMove()"))
            if len(self.sweeps) < 4:
                self.sweeps.append({"t": t, "op": mv["op"], **{k: (None if v is None else round(v, 2)) for k, v in sw.items()}})
            for name in ("이송 중", "로딩 중" if mv["op"] == "charge" else "언로딩"):
                self.pose_note(name, t, None, sw)
        # F4 자세
        poses = []
        if mv is not None:
            poses.append("이송 중")
            poses.append("로딩 중" if mv["op"] == "charge" else "언로딩")
        if lite["robot_state"] == "IDLE" and mv is None and read["boatMM"] <= 0.0:
            poses.append("대기")
        nboat = sum(1 for x in read["boat"] if x)
        if 0.0 < read["boatMM"] < travel and nboat > 0:
            poses.append("보트 인")
        if lite["state"] == "EXECUTING" and read["boatMM"] >= travel and nboat > 0:
            poses.append("증착")
        for name in poses:
            static = None
            if name not in ("이송 중", "로딩 중", "언로딩") and t - self.pose_last_static.get(name, -1e9) >= 60.0:
                self.pose_last_static[name] = t
                static = self.pg.evaluate("__test.scene3d().clearances()")
            elif name in ("이송 중", "로딩 중", "언로딩"):
                static = None
            if name in ("이송 중", "로딩 중", "언로딩") or static is not None:
                self.pose_note(name, t, static, inf_to_none(mc) if (mc and name in ("이송 중", "로딩 중", "언로딩")) else None)


class SceneDriver(D4.BrowserDriver):
    def __init__(self, pg, sampler=None):
        super().__init__(pg)
        self.sm = sampler

    def step(self, n):
        left = n
        while left > 0:
            k = min(SUB, left)
            self.pg.evaluate("([n]) => __test.advance(n)", [k])
            left -= k
            if self.sm:
                self.sm.after()

    def until_ack(self, n):
        done = 0
        while done < n:
            k = min(SUB, n - done)
            got = self.pg.evaluate("([n]) => __test.advance(n, null, 'ack')", [k])["ticks"]
            done += got
            if self.sm:
                self.sm.after()
            if got < k:
                break
        return done


def run_once(rig, scene_on: bool, thickness: bool):
    pg = rig.page((1600, 900))
    sm = None
    if scene_on:
        pg.evaluate("__test.openScene3d()")
        pg.wait_for_function("window.__test.scene3d() !== null", timeout=180_000)
        # 장면은 계속 그려지고 갱신되지만, 화면 버튼을 누르는 시나리오가 가려지지 않게 작게 구석에 둔다
        pg.add_style_tag(content="#scene3d{position:fixed!important;right:0;bottom:0;width:320px;height:200px;z-index:5;pointer-events:none}")
        pg.evaluate("document.body.classList.remove('scene-open')")
        pg.evaluate("__test.scene3d().stop()")   # 소프트웨어 렌더링이 시험을 막지 않게 그리기 반복만 멈춘다. 장면 갱신(apply)은 그대로 일어난다
        pg.evaluate("__test.sceneSync()")
        sm = Sampler(pg)
    drv = SceneDriver(pg, sm)
    err = None
    t0 = time.time()
    try:
        SC.run_day(drv)
    except SC.ScenarioError as exc:
        err = str(exc)
    secs = time.time() - t0
    full = J.internals(pg)
    out = {"err": err, "t": full["t"], "trace": full["trace"], "state": full["state"], "seconds": round(secs, 1), "page_errors": pg.errors[:3]}
    if thickness and err is None:
        pg.evaluate("__test.pushDeposit()")
        done = pg.evaluate("t => __test.waitDeposit(t)", 1_800_000)
        pg.evaluate("__test.go('result')")
        time.sleep(1.5)
        vals = J.dom_values(pg)
        out["thickness"] = [vals.get(f"result.slot.{i}") for i in range(1, 121)]
        out["thickness_done"] = bool(done)
    if sm:
        out["sampler"] = sm
        out["readout_end"] = pg.evaluate("__test.scene()")
    return out, pg


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    ap.add_argument("--no-thickness", action="store_true")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    thick = not args.no_thickness
    rig = J.Rig(args.engine)
    res: dict = {"banner": BANNER, "stage": "5C", "items": {}}
    try:
        a, pga = run_once(rig, True, thick)
        rig.close_page(pga)
        b, pgb = run_once(rig, False, thick)
        rig.close_page(pgb)
    finally:
        rig.close()
    sm: Sampler = a["sampler"]
    it = res["items"]
    base_fail = []
    if a["err"]:
        base_fail.append(f"3D 켠 실행이 끝까지 못 감: {a['err']}")
    if b["err"]:
        base_fail.append(f"3D 끈 실행이 끝까지 못 감: {b['err']}")
    it["F1"] = {"pass": not sm.f1_fail and not base_fail and sm.n > 0, "samples": sm.n, "triggers": sm.counts, "mismatches": len(sm.f1_fail), "first": sm.f1_fail[:8], "base": base_fail}
    f2_extra = []
    if sm.max_total != SC.WAFERS_TOTAL:
        f2_extra.append(f"웨이퍼 수 최대 {sm.max_total} ≠ {SC.WAFERS_TOTAL}")
    end = a.get("readout_end") or {}
    if end.get("waferIds") != SC.WAFERS_TOTAL:
        f2_extra.append(f"끝 시점 웨이퍼 수 {end.get('waferIds')} ≠ {SC.WAFERS_TOTAL}")
    it["F2"] = {"pass": not sm.f2_fail and not f2_extra and not base_fail and sm.n > 0, "violations": len(sm.f2_fail), "first": sm.f2_fail[:8], "extra": f2_extra, "max_total": sm.max_total}
    f3 = []
    if a["trace"] != b["trace"]:
        f3.append(f"틱 해시 3D 켬 {a['trace'][:12]} ≠ 끔 {b['trace'][:12]}")
    if abs(a["t"] - b["t"]) > 1e-9:
        f3.append(f"끝 시각 {a['t']} ≠ {b['t']}")
    if thick:
        if not (a.get("thickness_done") and b.get("thickness_done")):
            f3.append("두께 계산이 한쪽 이상에서 끝나지 않음")
        elif a["thickness"] != b["thickness"]:
            bad = [i + 1 for i, (x, y) in enumerate(zip(a["thickness"], b["thickness"])) if x != y]
            f3.append(f"슬롯별 두께 문자열이 다른 슬롯 {bad[:6]} (총 {len(bad)})")
        elif not any(a["thickness"]):
            f3.append("두께 값이 비어 있음")
    it["F3"] = {"pass": not f3 and not base_fail, "fails": f3, "trace_on": a["trace"][:16], "trace_off": b["trace"][:16], "t_on": a["t"], "t_off": b["t"],
                "thickness_compared": thick, "seconds_on": a["seconds"], "seconds_off": b["seconds"]}
    need = ["대기", "로딩 중", "보트 인", "증착", "언로딩", "이송 중"]
    poses, f4 = {}, []
    for name in need:
        p = sm.poses.get(name)
        if not p or p["n"] == 0:
            f4.append(f"자세 '{name}' 표본 없음")
            poses[name] = {"n": 0}
            continue
        bad = [(k, round(v, 2)) for k, v in p["min"].items() if v < MIN_CLEAR]
        if bad:
            f4.append(f"자세 '{name}' 간격 부족 {bad}")
        if p.get("bad"):
            f4.append(f"자세 '{name}' 경계 상자 문제 {p['bad'][:3]}")
        poses[name] = {"n": p["n"], "min_mm": {k: round(v, 2) for k, v in p["min"].items()}, "pass": not bad and not p.get("bad")}
    it["F4"] = {"pass": not f4 and not base_fail, "fails": f4, "poses": poses, "min_mm": MIN_CLEAR,
                "first_sweeps": sm.sweeps, "note": "정지 자세(대기·증착·보트 인)는 clearances(), 움직이는 자세는 moveClearances() 로 장면에 놓인 물체 위치에서 잼. 오프너·로드포트 창, 기둥, 보트 기둥, 받침턱까지의 간격."}
    judged = ["F1", "F2", "F3", "F4"]
    res["failed"] = [k for k in judged if not it[k]["pass"]]
    res["all_passed"] = not res["failed"]
    res["time"] = time.strftime("%Y-%m-%d %H:%M:%S")
    (out / f"verdict_5c_{args.engine}.json").write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k in judged:
        print(f"{k} {'통과' if it[k]['pass'] else '실패'}")
    print("실패:", res["failed"] or "없음")
    print(BANNER)
    return 0 if res["all_passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
