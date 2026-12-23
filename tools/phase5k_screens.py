"""5K 화면·운영 판정 Q1–Q8 (tools/phase5k_judge.py 가 부른다). 기준은 docs/phase5k_preregistration.md 3절과 보정 7·8."""

from __future__ import annotations

import copy
import json
import math

import numpy as np
import phase4c_judge as J
from semifab import deposition as dp
from semifab import spc
from semifab.furnace.config import MTORR
from semifab.ui import api, testing
from semifab.ui.library import ALLOW, FIELDS, Library
from semifab.ui.session import Session
from semifab.ui.train import CAUSES, ORDER

SCREENS = ["Q5", "Q6", "Q4", "Q3", "Q8", "Q2", "Q1", "Q7"]
NEW = ("physics", "lab", "spc", "train", "library")
SIZES = {"폰": (390, 844), "노트북": (1366, 768), "데스크톱": (1920, 1200)}
NOTICE = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."


def res(f, **kw):
    return {"pass": not f, "fail": f[:30], **kw}


class NoTrace:
    def update(self, b):
        pass

    def hexdigest(self):
        return ""


def running(extra=600):
    s = Session("field")
    s.auto_ack, s.level = True, 3
    testing.ready(s)
    assert s.act("cmd.start")["ok"]
    while s.furnace.current_step().name != "S14_DEPOSIT":
        s.advance(20)
    s.advance(extra)
    s.trace = NoTrace()
    return s


# ====================================================================== Q5
def Q5():
    f = []
    c, sg = 100.0, 1.0
    cases = {  # (자료, 규칙별 기대 점 번호) — 손으로 만든 것
        "정상": ([100, 100.5, 99.5, 100.4, 99.6, 100.3, 99.7, 100.2, 99.8], {1: [], 2: [], 3: [], 4: []}),
        "규칙1": ([100, 99.9, 103.1, 99.8, 100.1], {1: [2], 2: [], 3: [], 4: []}),
        "규칙1 경계": ([100, 99.9, 103.0, 99.8, 100.1], {1: [], 2: [], 3: [], 4: []}),
        "규칙2": ([100, 102.5, 99.9, 102.2, 99.8], {1: [], 2: [3], 3: [], 4: []}),
        "규칙2 반대쪽": ([100, 102.5, 99.9, 97.6, 100.1], {1: [], 2: [], 3: [], 4: []}),
        "규칙3": ([99.9, 101.2, 101.3, 99.8, 101.5, 101.1, 99.9], {1: [], 2: [], 3: [5], 4: []}),
        "규칙4": ([99.9, 100.1, 100.2, 100.1, 100.3, 100.2, 100.1, 100.4, 100.2, 99.9], {1: [], 2: [], 3: [], 4: [8]}),
        "규칙4 일곱": ([99.9, 100.1, 100.2, 100.1, 100.3, 100.2, 100.1, 100.4, 99.9], {1: [], 2: [], 3: [], 4: []}),
    }
    for k, (x, want) in cases.items():
        got = spc.western_electric(x, c, sg)
        if got != want:
            f.append(f"{k}: {got} (기대 {want})")
    x = [10.0, 12.0, 11.0, 14.0]
    L = spc.imr_limits(x)
    mr = (2 + 1 + 3) / 3
    for key, want in (("center", 11.75), ("ucl", 11.75 + 2.66 * mr), ("lcl", 11.75 - 2.66 * mr), ("mr_ucl", 3.267 * mr)):
        if abs(L[key] - want) > 1e-12 * abs(want):
            f.append(f"I-MR {key}: {L[key]} (기대 {want})")
    worst = 0.0
    for lam in (0.1, 0.3, 0.6):
        r0, r1 = 1.0, 0.9  # 속도가 한 번에 10 % 떨어진 뒤 그대로: 추정 오차 = (r0 − r1)(1−λ)^n
        d = spc.ewma_time_control([r1] * 8, 100.0, r0, lam)  # 8로트: 그 뒤는 남은 오차가 반올림보다 작아 상대 비교가 성립하지 않음
        for n, est in enumerate(d["rate_est"], 1):
            want = (r0 - r1) * (1 - lam) ** n
            worst = max(worst, abs((est - r1) / want - 1))
    if worst > 1e-9:
        f.append(f"EWMA 추정 오차 상대 {worst:.1e} > 1e-9")
    return res(f, cases=len(cases), ewma_rel=worst)


# ====================================================================== Q6
def Q6():
    f = []
    rec = {"sih4_sccm": 120.0, "temperature_C": 610.0, "pressure_mTorr": 250.0, "dep_time_s": 1800.0, "zone_offset_C": [0.0] * 5}
    # 역할 표 전수: 상태가 맞을 때 허용되는 역할만 통과
    want = {"load": (1, 2, 3), "save": (2, 3), "submit": (2, 3), "approve": (3,), "retire": (3,)}
    if {k: tuple(v) for k, v in ALLOW.items()} != want:
        f.append(f"역할 표가 다름 {ALLOW}")
    prep = {"save": [], "submit": ["save"], "approve": ["save", "submit"], "load": ["save", "submit", "approve"], "retire": ["save", "submit", "approve"]}
    n = 0
    for action, before in prep.items():
        for level in (1, 2, 3):
            lib = Library()
            for b in before:
                assert lib.do(b, 3, 0.0, 1, rec)[0]
            ok, _ = lib.do(action, level, 1.0, 1, rec)
            n += 1
            if ok != (level in want[action]):
                f.append(f"{action} 권한 {level}: {ok}")
        # 상태가 맞지 않으면 엔지니어도 거부
        for upto in range(len(before) + 1):
            if upto == len(before):
                continue
            lib = Library()
            for b in before[:upto]:
                lib.do(b, 3, 0.0, 1, rec)
            n += 1
            if lib.do(action, 3, 1.0, 1, rec)[0]:
                f.append(f"{action}: 앞 단계 {before[:upto]} 만 했는데 허용됨")
    # 승인본 불변
    lib = Library()
    for a in ("save", "submit", "approve"):
        lib.do(a, 3, 0.0, 1, rec)
    sha = Library.recipe_sha(lib.versions()[0]["recipe"])
    got = lib.versions()[0]["recipe"]
    for k in FIELDS:
        got[k] = [9.0] * 5 if k == "zone_offset_C" else 1.0
    rec["zone_offset_C"][0] = 7.0  # 저장할 때 넘긴 원본을 고쳐도
    lib.export()["versions"][0]["recipe"]["dep_time_s"] = 5.0
    if Library.recipe_sha(lib.versions()[0]["recipe"]) != sha:
        f.append("저장된 버전 내용이 바뀜")
    for a in ("submit", "approve"):
        if lib.do(a, 3, 2.0, 1)[0]:
            f.append(f"승인된 버전에 {a} 가 됨")
    if lib.do("save", 3, 2.0, None, {**lib.versions()[0]["recipe"]})[0]:
        f.append("같은 내용이 새 버전으로 저장됨")
    # 감사 기록: 어느 줄의 어느 칸을 바꿔도 검증 실패, 줄을 빼거나 순서를 바꿔도 실패
    lib.add_run({"t0": 0.0, "t1": 10.0, "recipe": lib.versions()[0]["recipe"], "version": 1, "end": "완료", "film_nm": 1.0, "span_pct": 1.0, "alarms": [], "wall_um": 0.1})
    if lib.verify() is not None:
        f.append("멀쩡한 기록이 깨진 것으로 나옴")
    d = lib.export()
    tampers = 0
    for i, e in enumerate(d["audit"]):
        for k in e:
            t = copy.deepcopy(d)
            t["audit"][i][k] = "x" if isinstance(e[k], str) else (e[k] or 0) + 1
            tampers += 1
            if Library().restore(t):
                f.append(f"감사 기록 {i + 1}번 줄 {k} 를 바꿔도 통과")
    for name, fn in (("줄 빼기", lambda a: a.pop(1)), ("순서 바꾸기", lambda a: a.insert(0, a.pop(1)))):
        t = copy.deepcopy(d)
        fn(t["audit"])
        tampers += 1
        if Library().restore(t):
            f.append(f"{name} 가 통과")
    t = copy.deepcopy(d)
    t["versions"][0]["recipe"]["temperature_C"] = 650.0
    if Library().restore(t):
        f.append("버전 내용을 바꾼 파일이 통과")
    if not Library().restore(d):
        f.append("멀쩡한 파일을 거부")
    return res(f, role_cases=n, tampers=tampers + 1)


# ====================================================================== Q4
def all_views(s):
    from semifab.ui import scenespec

    keep = api._state["engine"]
    api._state["engine"] = s
    try:
        out = {n["screen"]: s.view(n["screen"]) for n in s.nav() if n["screen"] not in ("result", "monitor", "lab", "spc")}
        out["scene_state"] = scenespec.state(s)
        for p in scenespec.selectable_ids(s):
            out["part." + p] = scenespec.part_info(s, p)
        out["payload"] = s.deposit_payload()
        return out
    finally:
        api._state["engine"] = keep


def Q4():
    f, sig = [], []
    s0 = running(200)
    # 같은 씨앗 = 같은 고장, 7가지가 다 나옴
    from semifab.ui.train import Training

    def draw(seed):
        t = Training()
        t.start(seed)
        return t.cause, t.delay

    seen = {}
    for seed in range(200):
        a, b = draw(seed), draw(seed)
        if a != b:
            f.append(f"씨앗 {seed}: {a} != {b}")
        seen.setdefault(a[0], seed)
    if set(seen) != set(ORDER):
        f.append(f"200개 씨앗에서 안 나온 원인 {set(ORDER) - set(seen)}")
    labels = [v[0] for v in CAUSES.values()]
    keys = list(ORDER) + [v[1][0] for v in CAUSES.values()]
    # 늘 같은 이름(부품 id, 조작 패널의 고장 목록 등)은 정답을 알려 주지 않는다: 연습 전에도 있던 낱말은 뺀다
    before = json.dumps(all_views(s0), ensure_ascii=False)
    keys = [k for k in keys if f'"{k}"' not in before]
    if any(w in before for w in labels):
        f.append("연습 전 화면에 정답 이름이 있음")
    armed = set()
    answers = set()
    n_grade = 0
    for cause, seed in seen.items():
        s = copy.deepcopy(s0)
        # 증착 단계가 이미 시작됐으므로 1~4분 안에 들어간다
        assert s.act("train.start", seed)["ok"]
        for phase in ("armed", "live"):
            if phase == "live":
                for _ in range(200):
                    s.advance(10)
                    if s.training.state == "live":
                        break
                if s.training.state != "live":
                    f.append(f"{cause}: 들어가지 않음")
                    break
                s.advance(600)
            v = all_views(s)
            if v["scene_state"].get("field") is not None:
                f.append(f"{cause}/{phase}: 장면에 실제 값이 남음")
            for name, vv in v.items():
                h = vv.get("header") if isinstance(vv, dict) else None
                if h and any(x["active"] for x in h["sim"]["faults"]):
                    f.append(f"{cause}/{phase}/{name}: 고장 목록에 켜짐 표시")
            train = v.pop("train")
            ans = [b for b in train["screen"]["blocks"] if b.get("id") == "train.answers"]
            if ans:
                answers.add(json.dumps(ans, ensure_ascii=False))
                train["screen"]["blocks"].remove(ans[0])
            text = json.dumps([v, train], ensure_ascii=False)
            if phase == "armed":  # 들어가기 전에는 문제 번호 말고 모두 같아야 한다
                next(r for b in train["screen"]["blocks"] for r in b.get("rows", []) if isinstance(r, dict) and r["id"] == "train.seed")["value"] = "#"
                armed.add(json.dumps([v, train], ensure_ascii=False))
            for w in labels + keys:
                if f'"{w}"' in text or (w in labels and w in text):
                    f.append(f"{cause}/{phase}: 화면 자료에 '{w}'")
        if s.training.state != "live":
            continue
        b, now = s.training.base, s.training.read(s)
        sig.append({"cause": cause, "throttle": now["u"] - b["u"], "P_now": now["P"] - b["P"], "cyl": now["cyl"] - b["cyl"], "T_now": now["T"][2] - b["T"][2], "power_C": now["power"][2] - b["power"][2],
                    "power_CU": now["power"][1] - b["power"][1], "H2": now["rga"][1] - b["rga"][1], "N2": now["rga"][2] - b["rga"][2], "alarms": s.active_codes()})
        for guess in ORDER:
            q = copy.deepcopy(s)
            assert q.act("train.answer", guess)["ok"]
            n_grade += 1
            right = guess == cause
            txt = next(x["text"] for x in q.training.view(q)["blocks"] if x.get("id") == "train.result")
            if q.training.score != {"right": int(right), "wrong": int(not right)} or txt.startswith("맞") != right or CAUSES[cause][0] not in txt:
                f.append(f"채점 오류: 원인 {cause}, 답 {guess}")
            if any(k in q.furnace.faults for k in ("mfc_drift", "tc_drift", "gauge_drift", "throttle_stuck", "leak")):
                f.append(f"{cause}: 답한 뒤 원인이 남음")
    if len(armed) != 1:
        f.append(f"들어가기 전 화면이 원인에 따라 다름({len(armed)}가지)")
    if len(answers) != 1:
        f.append("보기 목록이 원인에 따라 다름")
    # 설명 글이 엔진과 맞는지(틀린 것을 가르치지 않기 위해): 방향만
    x = {r["cause"]: r for r in sig}
    flat = lambda r: abs(r["cyl"]) < 3 and abs(r["N2"]) < 0.5  # noqa: E731
    rules = {
        "mfc_low": lambda r: r["cyl"] < -20 and r["throttle"] < 0, "mfc_high": lambda r: r["cyl"] > 20 and r["throttle"] > 0,
        "tc_high": lambda r: r["power_C"] < 0 and r["power_CU"] > 0 and abs(r["T_now"]) < 5,
        "gauge_high": lambda r: flat(r) and r["throttle"] > 0 and abs(r["P_now"]) < 5, "gauge_low": lambda r: flat(r) and r["throttle"] < 0 and abs(r["P_now"]) < 5,
        "throttle": lambda r: abs(r["P_now"]) > 3, "leak": lambda r: r["N2"] > 0.5 and r["throttle"] > 0,
    }
    for c, ok in rules.items():
        if c in x and not ok(x[c]):
            f.append(f"설명과 엔진이 다름: {c} {x[c]}")
    return res(f, graded=n_grade, signatures=sig)


# ====================================================================== Q3, Q8
def lab_session():
    api.call("deposit", "reset")
    api.PLANT["name"] = "field"
    api._state["engine"] = Session("field")
    return api._deposit(), api.call("engine", "draft")


def drain(d):
    while d.progress()["lab"]:
        api.call("deposit", "work")


def Q3():
    f, counts = [], {}
    d, draft = lab_session()
    # 표준 레시피는 규격 안 조건이 하나도 없어 비율 비교가 0 = 0 이 된다. 자동 구역 보정을 넣은 레시피로도 센다(1회차 뒤에 더함)
    api.call("deposit", "act", {"control": "lab.tune", "draft": draft})
    drain(d)
    tuned = {**draft, "zone_offset_C": list(d.lab.tune["hist"][-1]["off"])}
    for name, dr in (("보정 없음", draft), ("구역 보정", tuned)):
        api.call("deposit", "act", {"control": "lab.grid", "draft": dr})
        drain(d)
        rows = d.lab.grid_rows()
        if len(rows) != 27:
            f.append(f"{name}: 격자 {len(rows)}개")
        mine = {}
        for r in rows:
            c = dp.Condition(tuple(r["T"] + o + 273.15 for o in dr["zone_offset_C"]), r["P"] * MTORR, r["Q"], 0.0)
            g = dp.solve(c).wafer_growth_m_s
            if not np.array_equal(d.calcs[False].cache[d.lab.grid_condition(r)].wafer_growth_m_s, g):
                f.append(f"{name} {r['T']}/{r['P']}/{r['Q']}: 개별 실행과 다름")
            p = [float(v) for v in g[10:110]]
            u, t = (max(p) - min(p)) / (max(p) + min(p)) * 100, 100.0 / (sum(p) / 100 * 6e10)
            for spec in (3.0, 5.0, 10.0):
                mine[spec] = mine.get(spec, 0) + (u <= spec and 10.0 <= t <= 90.0)
        for spec, n in mine.items():
            api.call("deposit", "act", {"control": "lab.spec", "arg": spec, "draft": dr})
            shown = next(x["value"] for b in d.view("lab")["blocks"] for x in b.get("rows", []) if isinstance(x, dict) and x.get("id") == "lab.window")
            if not shown.startswith(f"{n}/27"):
                f.append(f"{name}, 규격 {spec}: 화면 {shown}, 직접 세기 {n}/27")
            counts[f"{name}, {spec:g} %"] = n
    if not 0 < max(counts.values()) or len(set(counts.values())) < 2:
        f.append(f"규격 안 조건이 없어 비율 시험이 성립하지 않음 {counts}")
    return res(f, counts=counts)


def Q8():
    f = []
    d, draft = lab_session()
    api.call("deposit", "act", {"control": "lab.tune", "draft": draft})
    drain(d)
    t = d.lab.tune
    h = t["hist"][-1]
    dev = max(abs(x) for x in h["dev"])
    if t["status"] == "done":
        if dev > 0.01:
            f.append(f"수렴했다고 했지만 차 {dev:.3%}")
    elif t["status"] != "limit":
        f.append(f"상태 {t['status']}")
    if max(abs(o) for o in h["off"]) > 20.0:
        f.append("한계 ±20 K 를 넘음")
    g = dp.solve(dp.Condition(tuple(610.0 + o + 273.15 for o in h["off"]), 250.0 * MTORR, 120.0, 0.0)).wafer_growth_m_s[10:110]
    u = float((g.max() - g.min()) / (g.max() + g.min()) * 100.0)
    if u != h["u"]:
        f.append(f"균일도 {h['u']} != 개별 실행 {u}")
    return res(f, status=t["status"], offsets=h["off"], before_pct=t["hist"][0]["u"], after_pct=h["u"], iterations=len(t["hist"]))


# ====================================================================== 브라우저
STOPS = [(20, "2b3a8f"), (150, "1f78d1"), (300, "27b5c4"), (450, "4fbf6a"), (550, "f2d03b"), (650, "f08a2c"), (750, "d7263d")]


def heat_rgb(T):
    c = [(t, [int(h[i:i + 2], 16) for i in (0, 2, 4)]) for t, h in STOPS]
    if T <= c[0][0]:
        return c[0][1]
    for (t0, a), (t1, b) in zip(c, c[1:]):
        if T <= t1:
            return [x + (y - x) * (T - t0) / (t1 - t0) for x, y in zip(a, b)]
    return c[-1][1]


def nice(v):
    if not v > 0:
        return 1.0
    e = 10.0 ** math.floor(math.log10(v))
    m = v / e
    return (1 if m <= 1 else 2 if m <= 2 else 5 if m <= 5 else 10) * e


def diff(hexs, rgb):
    return max(abs(int(hexs[1 + 2 * i:3 + 2 * i], 16) - rgb[i]) for i in range(3))


def Q2(rig):
    f, worst = [], {}
    pg = rig.page(SIZES["노트북"], query="plant=field")
    s = api._engine()
    if s.plant != "field":
        return res(["앱의 기본이 정밀 엔진이 아님"])
    s.auto_ack = True
    testing.ready(s)
    s.act("cmd.start")
    for step, extra in (("S04_EVAC1", 40), ("S14_DEPOSIT", 800)):
        while s.furnace.current_step().name != step:
            s.advance(20)
        s.advance(extra)
        p = s.furnace.field
        T = p.thermal.wafer_mean() - 273.15
        film = p.wafer_film() @ p.thermal.w_ring * 1e9
        pa = p.gas.y_ax[0] * p.gas.P
        for mode in ("heat", "film", "gas"):
            pg.evaluate("m => __test.scene3d().look.setMode(m)", mode)
            pg.evaluate("__test.refresh()")
            pg.wait_for_timeout(900)
            if mode == "gas":
                m = nice(float(pa.max()))
                got = pg.evaluate("__test.scene3d().look.gasColors()")
                w = max(diff(h, heat_rgb(20 + 730 * min(1, max(0, v / m)))) for h, v in zip(got, pa))
            else:
                use = pg.evaluate("__test.scene3d().look.waferUniform()")
                m = nice(float(film.max()))
                want = T if mode == "heat" else 20 + 730 * np.clip(film / m, 0, 1)
                if use["use"] != 1:
                    f.append(f"{step}/{mode}: 엔진 값을 쓰지 않음")
                got = [pg.evaluate("i => __test.scene3d().look.waferColorAt(i)", i + 1) for i in range(120)]
                w = max(diff(h, heat_rgb(v)) for h, v in zip(got, want))
            worst[f"{step}/{mode}"] = w
            if w > 1.0:
                f.append(f"{step}/{mode}: 색 차 {w:.2f}/255 > 1")
    err = list(pg.errors)
    rig.close_page(pg)
    if err:
        f.append(f"페이지 오류 {err[:3]}")
    return res(f, worst=worst)


CHECK = """() => {
  const scr = document.querySelector('#screen'), out = {noconf: [], tables: [], charts: [], small: [], over: document.documentElement.scrollWidth - innerWidth, scrOver: scr.scrollWidth - scr.clientWidth, buttons: 0};
  for (const v of scr.querySelectorAll('.kv .v')) if (!v.querySelector('[data-conf]')) out.noconf.push(v.textContent.slice(0, 40));
  for (const s of scr.querySelectorAll('section[data-id]')) {
    const t = s.querySelector('table');
    if (t && ![...t.querySelectorAll('thead th')].some((h) => h.textContent === '확신도')) out.tables.push(s.dataset.id);
    if (s.querySelector('svg:not(.ic)') && !s.querySelector('h3 [data-conf]')) out.charts.push(s.dataset.id);
  }
  for (const b of scr.querySelectorAll('button')) { out.buttons++; const r = b.getBoundingClientRect(); if (r.height < 40) out.small.push(b.textContent + ' ' + r.height.toFixed(0)); }
  out.notice = document.querySelector('#notice').textContent; out.title = scr.querySelector('h1').textContent;
  return out;
}"""


def fill_lab():
    d = api._deposit()
    draft = api.call("engine", "draft")
    for c in ("lab.tune", "lab.loads", "lab.grid", "spc.run"):
        api.call("deposit", "act", {"control": c, "draft": draft})
    drain(d)


def Q1(rig):
    f, rows = [], []
    for name, size in SIZES.items():
        pg = rig.page(size, query="scene=0&plant=field")
        s = api._engine()
        s.level = 3
        for a, no in (("save", None), ("submit", 1), ("approve", 1)):
            s.act("library." + a, no)
        s.auto_ack = True
        testing.ready(s)
        s.act("cmd.start")
        while s.furnace.current_step().name != "S14_DEPOSIT":
            s.advance(20)
        s.advance(200)
        fill_lab()
        pg.evaluate("__test.refresh()")
        for scr in (*NEW, "train+"):
            if scr == "train+":  # 원인이 들어간 상태
                s.act("train.start", 3)
                while s.training.state != "live":
                    s.advance(10)
                s.advance(100)
            pg.evaluate("n => __test.go(n)", scr.rstrip("+"))
            pg.wait_for_timeout(400)
            c = pg.evaluate(CHECK)
            rows.append({"size": name, "screen": scr, **{k: c[k] for k in ("over", "scrOver", "buttons", "title")}})
            for k, label in (("noconf", "확신도 없는 값"), ("tables", "확신도 열 없는 표"), ("charts", "확신도 없는 차트"), ("small", "40 px 보다 낮은 단추")):
                if c[k]:
                    f.append(f"{name}/{scr}: {label} {c[k][:4]}")
            if c["over"] > 0 or c["scrOver"] > 0:
                f.append(f"{name}/{scr}: 가로 넘침 {c['over']}/{c['scrOver']} px")
            if c["notice"] != NOTICE:
                f.append(f"{name}/{scr}: 문구 없음")
            if scr != "train+":
                pg.screenshot(path=f"results/phase5/k_{name}_{scr}.jpg", type="jpeg", quality=70)
        if pg.errors:
            f.append(f"{name}: 페이지 오류 {pg.errors[:3]}")
        rig.close_page(pg)
    return res(f, rows=rows)


def snapshot(s):
    f = s.furnace
    th = f.thermal
    return repr((f.t, f.state, f.step_index, f.chamber.P, f.chamber.gauge, f.throttle.u, f.boat.pos, th.D.tolist(), th.Tw.tolist(), th.Te.tolist(),
                 f.field.gas.n_gap.tolist(), f.field.gas.n_ax.tolist(), f.field.film_top.tolist(), f.field.gas.wall_film.tolist(), f.power, f.flow_sih4,
                 sorted(f.latched), s.trace.hexdigest(), s.draft))


def Q7(rig):
    f = []
    pg = rig.page(SIZES["노트북"], query="scene=0&plant=field")
    s = api._engine()
    s.auto_ack = True
    testing.ready(s)
    s.act("cmd.start")
    while s.furnace.current_step().name != "S14_DEPOSIT":
        s.advance(20)
    s.advance(100)
    a = snapshot(s)
    for scr in NEW + ("main", "result", "physics"):
        pg.evaluate("n => __test.go(n)", scr)
        pg.wait_for_timeout(200)
    for c, arg in (("phys.slot", 13), ("lab.spec", 3.0), ("lab.loads", None), ("spc.lam", 0.6), ("library.export", None)):
        pg.evaluate("([c, a]) => __test.act(c, a)", [c, arg])
    pg.evaluate("__test.openScene3d()")
    pg.wait_for_timeout(1500)
    for m in ("heat", "gas", "film", "solid"):
        pg.evaluate("m => __test.scene3d().look.setMode(m)", m)
        pg.wait_for_timeout(300)
    if snapshot(s) != a:
        f.append("화면을 드나든 뒤 장비 상태가 달라짐")
    if pg.errors:
        f.append(f"페이지 오류 {pg.errors[:3]}")
    bad = [c for c in pg.console_log if c.startswith("error") and "favicon" not in c]
    if bad:
        f.append(f"콘솔 오류 {bad[:3]}")
    rig.close_page(pg)
    return res(f)


def screens(engine: str, want: list) -> dict:
    out = {}
    rig = None
    for name in SCREENS:
        if name not in want:
            continue
        try:
            if name in ("Q1", "Q2", "Q7"):
                rig = rig or J.Rig(engine)
                out[name] = globals()[name](rig)
            else:
                out[name] = globals()[name]()
        except Exception as exc:  # noqa: BLE001
            import traceback

            out[name] = {"pass": False, "fail": [f"시험 도구 예외: {type(exc).__name__}: {str(exc)[:400]}"], "trace": traceback.format_exc()[-1800:]}
        print(f"[진행] {name} {'합격' if out[name]['pass'] else '실패'} {out[name]['fail'][:6]}", flush=True)
    if rig:
        rig.close()
    return out
