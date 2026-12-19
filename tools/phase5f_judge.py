#!/usr/bin/env python3
"""5F 판정: docs/phase5f_preregistration.md 의 H1–H7(기본 화면·메뉴), S1–S8(장면 직접 조작).

    python tools/phase5f_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록(보정 1 포함) 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
눌러 볼 수 없는 부품·조작은 목록에서 빼지 않고 실패로 센다.

장면 조작 시험(S2·S3)은 판정 프로그램 안의 참조 Session 에, 페이지가 엔진에 보낸 호출 목록
(reset·test·act·advance)을 처음부터 같은 순서로 되풀이하고, 머리말·화면 JSON·내부 값이 페이지의 엔진과 같은지 비교한다.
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
import phase5d1_judge as P1  # noqa: E402
from semifab.ui import api, scenespec as sp, testing  # noqa: E402
from semifab.ui.session import Session  # noqa: E402

BANNER = P1.BANNER
DESKTOP = (1600, 900)
PHONE = (420, 860)
SCREENS = J.SCREENS


def jd(x) -> str:
    return json.dumps(x, sort_keys=True, ensure_ascii=False, default=str)


def new_page(rig, size, query=""):
    pg = rig.page(size, query=query)
    return pg


def wait_scene(pg, timeout=120_000):
    pg.wait_for_function("window.__test.scene3d() !== null", timeout=timeout)


def stop_scene(pg):
    pg.evaluate("(()=>{const S=__test.scene3d(); S.stop(); S.settle(); S.frame(0); S.render();})()")


def guard(fn):
    def run(*a, **k):
        try:
            return fn(*a, **k)
        except Exception as exc:  # noqa: BLE001
            return {"pass": False, "fail": [f"시험 도구 예외: {type(exc).__name__}: {str(exc)[:400]}"]}
    return run


# ====================================================================== H
H1_JS = """() => {
  const sc = document.getElementById('scene3d'), r = sc.getBoundingClientRect();
  const T = __test.T;
  return { sceneVisible: r.width > 100 && r.height > 100 && getComputedStyle(sc).display !== 'none',
    bodyOpen: document.body.classList.contains('scene-open'),
    screenVisibility: getComputedStyle(document.getElementById('screen')).visibility,
    pressed: document.getElementById('scene3d-btn').getAttribute('aria-pressed'),
    notice: document.getElementById('notice').innerText,
    canvas: !!document.querySelector('#scene3d-view canvas'),
    readyAt: T.readyAt, sceneAt: T.sceneAt };
}"""


@guard
def h1(pg) -> dict:
    wait_scene(pg)
    pg.wait_for_function("__test.T.sceneAt > 0", timeout=60_000)
    o = pg.evaluate(H1_JS)
    f = []
    if not o["sceneVisible"] or not o["bodyOpen"]:
        f.append(f"기본 화면에 입체 장면이 안 보임 {o}")
    if o["screenVisibility"] != "hidden":
        f.append(f"표 화면이 가려지지 않음: {o['screenVisibility']}")
    if o["pressed"] != "true":
        f.append("메뉴의 입체 장면 항목이 눌린 상태가 아님")
    if BANNER not in o["notice"]:
        f.append("맨 위 문구가 안 보임")
    dt = (o["sceneAt"] - o["readyAt"]) / 1000.0
    if dt > 3.0:
        f.append(f"엔진 준비 뒤 장면 생성까지 {dt:.2f} s (기준 3 s)")
    return {"pass": not f, "fail": f, "ready_to_scene_s": round(dt, 2)}


H2_JS = """() => ({ screenVis: getComputedStyle(document.getElementById('screen')).visibility,
  sceneDisplay: getComputedStyle(document.getElementById('scene3d')).display,
  fail: document.getElementById('scene-fail').hidden ? '' : document.getElementById('scene-fail').innerText,
  h1: (document.querySelector('#screen h1') || {}).textContent || '', pressed: document.getElementById('scene3d-btn').getAttribute('aria-pressed') })"""


@guard
def h2(pg) -> dict:
    pg.wait_for_function("!document.getElementById('scene-fail').hidden", timeout=60_000)
    o = pg.evaluate(H2_JS)
    f = []
    if o["screenVis"] != "visible" or o["sceneDisplay"] != "none":
        f.append(f"표 화면이 열리지 않음 {o}")
    if o["h1"] != "메인":
        f.append(f"처음 표 화면이 메인이 아님: {o['h1']!r}")
    import re
    if not re.search(r"[가-힣]", o["fail"]):
        f.append("한국어 안내가 없음")
    if o["pressed"] != "false":
        f.append("실패했는데 장면 항목이 눌린 상태로 남음")
    nav = pg.evaluate("__test.call('engine','view',{screen:'main'})")["view"]["nav"]
    n_ok = 0
    for n in nav:
        pg.locator(f'#nav button[data-screen="{n["screen"]}"]').click()
        want = {"result": "결과", "monitor": "모니터 측정"}.get(n["screen"])
        if want is None:
            want = pg.evaluate("(s)=>__test.call('engine','view',{screen:s}).then(r=>r.view.screen.title)", n["screen"])
        try:
            pg.wait_for_function("(t)=>{const h=document.querySelector('#screen h1');return h&&h.textContent===t}", arg=want, timeout=20_000)
            n_ok += 1
        except Exception:  # noqa: BLE001
            f.append(f"메뉴 {n['label']} 을 눌러도 화면이 안 열림")
    return {"pass": not f, "fail": f, "menu_ok": n_ok, "menu_total": len(nav)}


H3_JS = """() => {
  const menu = document.getElementById('menu'), m = menu.getBoundingClientRect();
  const scene = document.getElementById('scene3d-btn');
  const cmds = [...document.querySelectorAll('#cmdbar button')], navs = [...document.querySelectorAll('#nav button')];
  const items = [scene, ...cmds, ...navs];
  const rs = items.map((b) => b.getBoundingClientRect());
  const lefts = rs.map((r) => r.left);
  let overlap = 0;
  for (let i = 0; i < rs.length; i++) for (let j = i + 1; j < rs.length; j++) if (Math.min(rs[i].bottom, rs[j].bottom) - Math.max(rs[i].top, rs[j].top) > 1) overlap++;
  return { left: m.left, width: m.width, bottom: m.bottom, innerH: innerHeight,
    leftSpread: Math.max(...lefts) - Math.min(...lefts), overlap,
    nScene: document.querySelectorAll('#scene3d-btn').length,
    nCmd: document.querySelectorAll('#menu [data-control^="cmd."]').length, nNav: document.querySelectorAll('#menu [data-screen]').length,
    inMenu: menu.contains(document.getElementById('cmdbar')) && menu.contains(document.getElementById('nav')),
    column: getComputedStyle(document.getElementById('cmdbar')).flexDirection === 'column' && getComputedStyle(document.getElementById('nav')).flexDirection === 'column' };
}"""


@guard
def h3(pg) -> dict:
    o = pg.evaluate(H3_JS)
    f = []
    if o["left"] > 2:
        f.append(f"메뉴가 왼쪽에 안 붙음 left={o['left']}")
    if o["width"] > 260:
        f.append(f"메뉴 폭 {o['width']} > 260")
    if o["leftSpread"] > 1:
        f.append(f"항목 가로 시작 위치가 다름 (퍼짐 {o['leftSpread']})")
    if o["overlap"]:
        f.append(f"같은 줄에 겹친 항목 쌍 {o['overlap']}")
    if (o["nScene"], o["nCmd"], o["nNav"]) != (1, 8, 13):
        f.append(f"항목 수 장면 {o['nScene']}, 명령 {o['nCmd']}, 화면 {o['nNav']} (기준 1, 8, 13)")
    if not o["inMenu"] or not o["column"]:
        f.append("명령·화면 이동 줄이 메뉴 안의 세로 줄이 아님")
    if o["bottom"] > o["innerH"] + 1:
        f.append(f"메뉴 아래 가장자리가 창 밖 {o['bottom']} > {o['innerH']}")
    return {"pass": not f, "fail": f, "geometry": o}


H4_JS = """() => ({
  cmds: [...document.querySelectorAll('#cmdbar button')].map((b) => ({ id: b.dataset.control, arg: JSON.parse(b.dataset.arg || 'null'), label: b.textContent, enabled: !b.disabled })),
  nav: [...document.querySelectorAll('#nav button')].map((b) => ({ screen: b.dataset.screen, label: b.textContent })),
  text: document.getElementById('menu').innerText })"""


@guard
def h4(pg) -> dict:
    o = pg.evaluate(H4_JS)
    st = pg.evaluate("__test.state()")
    nav = pg.evaluate("__test.call('engine','view',{screen:'main'})")["view"]["nav"]
    f = []
    want = [{"id": c["id"], "arg": c["arg"], "label": c["label"], "enabled": c["enabled"]} for c in st["commands"]]
    if jd(o["cmds"]) != jd(want):
        f.append(f"명령 항목이 엔진의 명령과 다름: 화면 {o['cmds']} / 엔진 {want}")
    if jd(o["nav"]) != jd([{"screen": n["screen"], "label": n["label"]} for n in nav]):
        f.append("화면 이동 항목이 엔진의 nav 와 다름")
    bad = [w for w in J.latin_words(o["text"]) if not J.allowed(w)]
    if bad:
        f.append(f"메뉴에 허용 목록 밖 영문: {bad}")
    return {"pass": not f, "fail": f, "n_cmd": len(o["cmds"]), "n_nav": len(o["nav"])}


@guard
def h5(pg) -> dict:
    nav = pg.evaluate("__test.call('engine','view',{screen:'main'})")["view"]["nav"]
    i0 = pg.evaluate("__test.internals({})")
    f = []
    for n in nav:
        pg.locator(f'#nav button[data-screen="{n["screen"]}"]').click()
        want = {"result": "결과", "monitor": "모니터 측정"}.get(n["screen"])
        if want is None:
            want = pg.evaluate("(s)=>__test.call('engine','view',{screen:s}).then(r=>r.view.screen.title)", n["screen"])
        try:
            pg.wait_for_function("(t)=>{const h=document.querySelector('#screen h1');return h&&h.textContent===t}", arg=want, timeout=20_000)
        except Exception:  # noqa: BLE001
            f.append(f"{n['label']}: 제목 {want!r} 이 안 뜸")
            continue
        v = pg.evaluate("({s:getComputedStyle(document.getElementById('screen')).visibility, sc:getComputedStyle(document.getElementById('scene3d')).display})")
        if v["s"] != "visible" or v["sc"] != "none":
            f.append(f"{n['label']}: 표 화면 {v['s']}, 장면 {v['sc']}")
    pg.locator("#scene3d-btn").click()
    wait_scene(pg)
    pg.wait_for_function("getComputedStyle(document.getElementById('scene3d')).display !== 'none'", timeout=10_000)
    v = pg.evaluate("({s:getComputedStyle(document.getElementById('screen')).visibility, sc:getComputedStyle(document.getElementById('scene3d')).display, p:document.getElementById('scene3d-btn').getAttribute('aria-pressed')})")
    if v["s"] != "hidden" or v["sc"] == "none" or v["p"] != "true":
        f.append(f"입체 장면으로 돌아오지 않음 {v}")
    i1 = pg.evaluate("__test.internals({})")
    if jd(i0) != jd(i1):
        f.append("화면 이동만으로 엔진 내부 값이 바뀜")
    return {"pass": not f, "fail": f, "screens": len(nav)}


@guard
def h6(pg) -> dict:
    pg.evaluate("__test.call('engine','test',{op:'goto',state:'READY'})")
    pg.evaluate("__test.refresh()")
    btn = pg.locator('#cmdbar button[data-control="cmd.start"]')
    f = []
    if btn.is_disabled():
        return {"pass": False, "fail": ["READY 에서 시작 버튼이 꺼져 있어 거부 시험을 할 수 없음"]}
    i0 = pg.evaluate("__test.internals({})")
    btn.click()
    pg.wait_for_function("!document.getElementById('dialog').hidden", timeout=10_000)
    menu_d = pg.evaluate("({t: document.getElementById('dlg-title').textContent, l: [...document.querySelectorAll('#dlg-body .li')].map(e=>e.textContent)})")
    pg.locator("#dlg-ok").click()
    direct = pg.evaluate("__test.act('cmd.start')")
    d = direct.get("dialog")
    if not d:
        f.append("직접 부른 결과에 대화 상자가 없음")
    elif d["title"] != menu_d["t"] or d["lines"] != menu_d["l"]:
        f.append(f"대화 상자가 다름: 메뉴 {menu_d} / 직접 {d}")
    pg.evaluate("document.getElementById('dialog').hidden = true")
    i1 = pg.evaluate("__test.internals({})")
    # 엔진의 사건 기록(log, log_len)은 거부도 한 줄로 남기는 설계이므로 비교에서 뺀다(첫 실행 실패 기록: results/phase5/history 참고).
    strip = lambda d_: {k: v for k, v in d_.items() if k not in ("log", "log_len")}
    if jd(strip(i0)) != jd(strip(i1)):
        f.append("거부가 엔진 상태를 바꿈")
    return {"pass": not f, "fail": f, "dialog": menu_d}


H7_JS = """() => {
  const m = document.getElementById('menu').getBoundingClientRect(), de = document.documentElement;
  return { right: m.right, left: m.left, width: m.width, toggle: document.getElementById('menu-toggle').getBoundingClientRect().width,
    toggleVisible: getComputedStyle(document.getElementById('menu-toggle')).display !== 'none',
    overflow: de.scrollWidth - de.clientWidth, innerW: innerWidth, open: document.body.classList.contains('menu-open'),
    minH: Math.min(...[...document.querySelectorAll('#menu button')].map((b) => b.getBoundingClientRect().height)) };
}"""


def menu_settle(pg, ms=450) -> None:
    """판정 도구 보강(5G-1 CI 기록): 느린 컴퓨터에서 메뉴 미끄러짐이 450 ms 안에 안 끝나 위치를 중간에 잰다.
    기본 대기 뒤 메뉴 위치가 두 번 연속 같아질 때까지(최대 4 s) 더 기다린다. 기준 값은 그대로."""
    pg.wait_for_timeout(ms)
    last = None
    for _ in range(26):
        cur = pg.evaluate("(()=>{const r=document.getElementById('menu').getBoundingClientRect(); return [r.left, r.right];})()")
        if cur == last:
            return
        last = cur
        pg.wait_for_timeout(150)


@guard
def h7(pg) -> dict:
    wait_scene(pg)
    f = []
    o = pg.evaluate(H7_JS)
    if o["open"] or o["right"] > 1 or not o["toggleVisible"]:
        f.append(f"처음에 메뉴가 닫혀 있고 열기 버튼이 보여야 함 {o}")
    if o["overflow"] > 0:
        f.append(f"장면 화면에서 가로로 넘침 {o['overflow']}")
    pg.locator("#menu-toggle").click()
    menu_settle(pg)
    o2 = pg.evaluate(H7_JS)
    if not o2["open"] or o2["left"] < -1 or o2["width"] > 0.85 * o2["innerW"] + 1 or o2["right"] < 100:
        f.append(f"메뉴가 안 열리거나 너무 넓음 {o2}")
    if o2["overflow"] > 0:
        f.append(f"메뉴가 열린 상태에서 가로로 넘침 {o2['overflow']}")
    if o2["minH"] < 39.5:
        f.append(f"메뉴 항목 높이 {o2['minH']:.1f} < 40")
    pg.locator('#nav button[data-screen="transport"]').click()
    menu_settle(pg)
    o3 = pg.evaluate(H7_JS)
    if o3["open"]:
        f.append("항목을 눌러도 메뉴가 안 닫힘")
    tt = pg.evaluate("__test.call('engine','view',{screen:'transport'})")["view"]["screen"]["title"]
    pg.wait_for_function("(t)=>{const h=document.querySelector('#screen h1');return h&&h.textContent===t}", arg=tt, timeout=10_000)
    if o3["overflow"] > 0:
        f.append(f"표 화면에서 가로로 넘침 {o3['overflow']}")
    pg.locator("#menu-toggle").click()
    menu_settle(pg)
    pg.locator("#scene3d-btn").click()
    menu_settle(pg)
    o4 = pg.evaluate(H7_JS)
    if o4["open"]:
        f.append("입체 장면 항목을 눌러도 메뉴가 안 닫힘")
    return {"pass": not f, "fail": f, "closed": o, "open": o2}


# ====================================================================== S: 파이썬 쪽 조작 표
EXPECT_OPS = {
    "cabinet": {"cab.open_door", "cab.close_door", "cab.open_cylinder", "cab.close_cylinder", "cab.open_av", "cab.close_av", "cab.reset"},
    "emo": {"emo.press", "emo.release"},
    "tower": {"alarm.ack"},
    "console": {f"cmd.{c}" for c in ("initialize", "select_recipe", "start", "hold", "resume", "abort", "ack", "reset")},
    "handler": {"robot.recover"}, "robot": {"robot.recover"},
    "boat": {"wafers.recover"}, "wafers": {"wafers.recover"},
}
ALL_CONTROLS = {("foup.place", jd({"kind": k})) for k in ("product", "dummy", "monitor")} | {"foup.take", "foup.eject"} | {"robot.recover", "wafers.recover"} \
    | EXPECT_OPS["cabinet"] | EXPECT_OPS["emo"] | EXPECT_OPS["tower"] | EXPECT_OPS["console"]


def ctl_ref(s: Session) -> dict:
    """session.view 의 공개 결과에서 제어 항목을 따로 모은 기준(표 화면의 버튼들)."""
    ref = {}
    def add(c):
        ref[(c["id"], jd(c.get("arg")))] = c
    for scr in ("transport", "cabinet", "utility", "alarm"):
        for b in s.view(scr)["screen"]["blocks"]:
            if b.get("type") == "controls":
                for c in b["items"]:
                    add(c)
            elif b.get("type") == "table":
                for row in b["rows"]:
                    for cell in row:
                        if isinstance(cell, dict) and "control" in cell:
                            add(cell["control"])
    for c in s.view("main")["commands"]:
        add(c)
    return ref


def state_sessions():
    """S1 을 돌릴 여러 엔진 상태."""
    out = []
    s = Session(); out.append(("처음", s))
    s = Session(); testing.load_standard(s); out.append(("FOUP 적재", s))
    s = Session(); testing.goto(s, "EXECUTING"); out.append(("가동 중", s))
    s = Session(); s.act("foup.place", {"kind": "product"}); s.advance(4); s.act("sim.inject", "robot_fault"); s.advance(2); s.act("sim.clear", "robot_fault"); out.append(("이송기 고장", s))
    s = Session(); s.act("emo.press"); s.advance(6); out.append(("EMO 누름", s))
    s = Session(); s.act("foup.place", {"kind": "product"}); s.act("foup.place", {"kind": "dummy"}); out.append(("로드포트 가득", s))
    s = Session(); testing.goto(s, "READY"); out.append(("READY", s))
    return out


@guard
def s1() -> dict:
    f = []
    seen: set = set()
    n_calls = 0
    for label, s in state_sessions():
        before = jd({"i": s.internals(False), "v": s.version})
        ref = ctl_ref(s)
        idx_ids = [i for i, *_ in sp.PARTS] + [f"foup.{c['id']}" for c in sp.state(s)["carriers"] if c["state"] != "AWAY"]
        for pid in idx_ids:
            o = sp.part_ops(s, pid)
            n_calls += 1
            for g in o["groups"]:
                for c in g["items"]:
                    key = (c["id"], jd(c.get("arg")))
                    if key not in ref:
                        f.append(f"{label}/{pid}: 4C 화면에 없는 조작 {key}")
                    elif jd(ref[key]) != jd(c):
                        f.append(f"{label}/{pid}: 4C 와 다른 항목 {c} / {ref[key]}")
                    seen.add(c["id"] if c["id"] in ("foup.take", "foup.eject") else key if c["id"] == "foup.place" else c["id"])
            if pid in EXPECT_OPS:
                got = {c["id"] for g in o["groups"] for c in g["items"]}
                if got != EXPECT_OPS[pid]:
                    f.append(f"{label}/{pid}: 조작 집합이 표와 다름 {sorted(got)} / {sorted(EXPECT_OPS[pid])}")
        ids = sp.ops_part_ids(s)
        if "cabinet" not in ids or "console" not in ids or "emo" not in ids or "tower" not in ids:
            f.append(f"{label}: ops_part_ids 에 고정 부품이 빠짐 {ids}")
        after = jd({"i": s.internals(False), "v": s.version})
        if before != after:
            f.append(f"{label}: part_ops 가 엔진을 바꿈")
    miss = [str(k) for k in ALL_CONTROLS if k not in seen]
    if miss:
        f.append(f"어느 부품에도 안 나온 제어 항목: {miss}")
    return {"pass": not f, "fail": f[:20], "n_part_ops_calls": n_calls, "controls_covered": len(seen)}


# ====================================================================== S: 장면 조작 (페이지 + 참조 Session 되풀이)
def replay(log):
    ref = Session()
    last = None
    for e in log:
        if e["worker"] != "engine":
            continue
        m, a = e["method"], e["args"] or {}
        if m == "reset":
            ref = Session()
        elif m == "act":
            last = ref.act(a["control"], a.get("arg"))
        elif m == "advance":
            ref.advance(a.get("n", 0), a.get("stop_at"), a.get("stop"))
        elif m == "test":
            op = a["op"]
            if op == "goto":
                lv = ref.level; ref = Session(); ref.level = lv; testing.goto(ref, a["state"])
            elif op == "set_level":
                ref.level = int(a["level"])
    return ref, last


def snap(s: Session) -> str:
    return jd({"h": s.header(), "t": s._v_transport(), "c": s._v_cabinet(), "u": s._v_utility(), "a": s._v_alarm(), "i": s.internals(False), "v": s.version})


def act(pg, c, a=None):
    return pg.evaluate("([c,a]) => __test.act(c,a)", [c, a])


def adv(pg, n):
    pg.evaluate("n => __test.advance(n)", n)


def goto(pg, st):
    pg.evaluate("s => __test.call('engine','test',{op:'goto',state:s})", st)
    pg.evaluate("__test.refresh()")


def reset_engine(pg):
    pg.evaluate("__test.clearRpcLog()")
    pg.evaluate("__test.call('engine','reset')")
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.call('engine','test',{op:'set_level',level:1})")


CARD_JS = """() => {
  const pn = document.getElementById('scene3d-panel');
  if (pn.hidden) return null;
  const h = pn.querySelector('[data-part-name]');
  const btns = [...pn.querySelectorAll('.ops button[data-control]')].map((b) => ({ control: b.dataset.control, arg: JSON.parse(b.dataset.arg || 'null'), label: b.textContent, disabled: b.disabled, h: b.getBoundingClientRect().height }));
  const nav = [...pn.querySelectorAll('.ops button[data-screen]')].map((b) => ({ screen: b.dataset.screen, label: b.textContent }));
  return { id: h ? h.dataset.partName : null, btns, nav, text: pn.innerText, banner: (pn.querySelector('.banner') || {}).textContent || '' };
}"""


def click_part(pg, pid) -> bool:
    for view, o in P1.ATTEMPTS:
        pg.evaluate(P1.SET_JS, [view, o])
        found = pg.evaluate(P1.FIND_JS, pid)
        if not found:
            continue
        pg.mouse.click(found["x"], found["y"])
        try:
            pg.wait_for_function("(id)=>{const p=document.getElementById('scene3d-panel');const h=p.querySelector('[data-part-name]');return !p.hidden&&h&&h.dataset.partName===id;}", arg=pid, timeout=5000)
            return True
        except Exception:  # noqa: BLE001
            continue
    return False


def open_card(pg, parts, ctl, arg):
    """부품 후보를 차례로 눌러 카드를 열고, 원하는 조작 버튼이 있는 첫 부품을 돌려준다."""
    why = []
    for pid in parts:
        if not click_part(pg, pid):
            why.append(f"{pid}: 눌러서 맞힐 수 없음")
            continue
        card = pg.evaluate(CARD_JS)
        if any(b["control"] == ctl and jd(b["arg"]) == jd(arg) for b in card["btns"]):
            return pid, card, None
        why.append(f"{pid}: 카드에 {ctl} {arg} 버튼이 없음")
    return None, None, "; ".join(why)


def btn_sel(ctl, arg):
    return f"#scene3d-panel .ops button[data-control=\"{ctl}\"][data-arg='{json.dumps(arg, ensure_ascii=False, separators=(',', ':'))}']"


def press(pg, ctl, arg, expect_act=True, refresh=True):
    """카드의 버튼을 누르고, 그동안 페이지가 엔진에 보낸 act 호출 목록을 돌려준다."""
    n0 = len(pg.evaluate("__test.rpcLog()"))
    loc = pg.locator(btn_sel(ctl, arg))
    loc.click(force=not expect_act)
    if expect_act:
        for _ in range(100):
            if any(e["method"] == "act" for e in pg.evaluate("__test.rpcLog()")[n0:]):
                break
            pg.wait_for_timeout(100)
    else:
        pg.wait_for_timeout(500)
    if refresh:   # 멈춘 장면은 다시 맞출 때마다 FOUP 을 목표에 바로 놓으므로, 내려앉는 모습을 보는 S4 는 새로 고침을 건너뜀
        pg.evaluate("__test.refresh()")
    return [e for e in pg.evaluate("__test.rpcLog()")[n0:] if e["method"] == "act"]


def dialog_state(pg):
    return pg.evaluate("({vis: !document.getElementById('dialog').hidden, t: document.getElementById('dlg-title').textContent, l: [...document.querySelectorAll('#dlg-body .li')].map(e=>e.textContent)})")


def close_dialog(pg):
    pg.evaluate("document.getElementById('dialog').hidden = true")


def noop(pg):
    pass


def place(kind):
    return lambda pg: act(pg, "foup.place", {"kind": kind})


def place_then_stock(pg):
    act(pg, "foup.place", {"kind": "product"})
    adv(pg, 120)


def robot_fault(pg):
    act(pg, "foup.place", {"kind": "product"})
    adv(pg, 4)
    act(pg, "sim.inject", "robot_fault")
    adv(pg, 2)
    act(pg, "sim.clear", "robot_fault")


def wafers_setup(pg):
    goto(pg, "EXECUTING")
    for _ in range(400):
        if pg.evaluate("__test.internals({})")["boat_count"] >= 120:
            break
        adv(pg, 100)
    pg.evaluate("__test.act('cmd.abort')")
    for _ in range(400):
        if pg.evaluate("__test.internals({})")["step"] == "AB4_READY":
            break
        adv(pg, 100)
    pg.evaluate("__test.act('cmd.ack')")
    for _ in range(400):
        if pg.evaluate("__test.internals({})")["state"] == "IDLE":
            break
        adv(pg, 100)


def with_(*fs):
    def run(pg):
        for f in fs:
            f(pg)
    return run


def a(c, v=None):
    return lambda pg: act(pg, c, v)


def g(state):
    return lambda pg: goto(pg, state)


def emo_alarm(pg):
    act(pg, "emo.press")
    adv(pg, 8)


# (이름, 준비, 눌러 볼 부품 후보, 제어, 인자)
S2_LIST = [
    ("foup.place 제품", noop, ["loadport.1", "loadport.2"], "foup.place", {"kind": "product"}),
    ("foup.place 더미", place("product"), ["loadport.2", "loadport.1"], "foup.place", {"kind": "dummy"}),
    ("foup.place 모니터", noop, ["loadport.2", "loadport.1"], "foup.place", {"kind": "monitor"}),
    ("foup.take", place("product"), ["foup.제품1"], "foup.take", "제품1"),
    ("foup.eject", place_then_stock, ["foup.제품1"], "foup.eject", "제품1"),
    ("robot.recover", robot_fault, ["handler", "robot"], "robot.recover", None),
    ("wafers.recover", wafers_setup, ["boat", "wafers"], "wafers.recover", None),
    ("cab.open_door", noop, ["cabinet"], "cab.open_door", None),
    ("cab.close_door", a("cab.open_door"), ["cabinet"], "cab.close_door", None),
    ("cab.open_cylinder", noop, ["cabinet"], "cab.open_cylinder", None),
    ("cab.close_cylinder", a("cab.open_cylinder"), ["cabinet"], "cab.close_cylinder", None),
    ("cab.open_av", noop, ["cabinet"], "cab.open_av", None),
    ("cab.close_av", a("cab.open_av"), ["cabinet"], "cab.close_av", None),
    ("cab.reset", noop, ["cabinet"], "cab.reset", None),
    ("emo.press", noop, ["emo"], "emo.press", None),
    ("emo.release", a("emo.press"), ["emo"], "emo.release", None),
    ("alarm.ack", emo_alarm, ["tower"], "alarm.ack", None),
    ("cmd.initialize", g("INIT"), ["console"], "cmd.initialize", None),
    ("cmd.select_recipe", g("IDLE"), ["console"], "cmd.select_recipe", None),
    ("cmd.start", g("READY_LOADED"), ["console"], "cmd.start", None),
    ("cmd.hold", g("EXECUTING"), ["console"], "cmd.hold", None),
    ("cmd.resume", g("PAUSE"), ["console"], "cmd.resume", None),
    ("cmd.abort", g("EXECUTING"), ["console"], "cmd.abort", None),
    ("cmd.ack", g("ABORTING"), ["console"], "cmd.ack", None),
    ("cmd.reset", g("IDLE"), ["console"], "cmd.reset", None),
]
# 보정 1 의 S3(a): 켜져 있는데 엔진이 거절하는 조작
S3A_LIST = [
    ("FOUP 없이 시작", g("READY"), ["console"], "cmd.start", None),
    ("EMO 잠김에서 공압 밸브 열기", emo_alarm, ["cabinet"], "cab.open_av", None),
    ("실행 중 확인", g("EXECUTING"), ["console"], "cmd.ack", None),
]
# 보정 1 의 S3(b): 꺼진 카드 버튼
S3B_LIST = [
    ("cab.close_door(처음)", noop, ["cabinet"], "cab.close_door", None),
    ("emo.release(처음)", noop, ["emo"], "emo.release", None),
    ("robot.recover(이상 아님)", noop, ["handler", "robot"], "robot.recover", None),
]


def run_one(pg, name, setup, parts, ctl, arg, mode="act") -> dict:
    """mode: act(눌러서 엔진 호출), reject(거부 대화 상자 필수), disabled(꺼진 버튼, 호출 0회)."""
    f: list = []
    reset_engine(pg)
    setup(pg)
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.sceneSync()")
    stop_scene(pg)
    pid, card, why = open_card(pg, parts, ctl, arg)
    if pid is None:
        return {"name": name, "pass": False, "fail": [f"카드를 열 수 없음: {why}"]}
    # S6: 카드의 버튼 = 파이썬 part_ops 의 항목
    ops = sp.part_ops(api._engine(), pid)
    want = [(c["id"], jd(c.get("arg")), c["label"], not c["enabled"]) for g_ in ops["groups"] for c in g_["items"]]
    got = [(b["control"], jd(b["arg"]), b["label"], b["disabled"]) for b in card["btns"]]
    if want != got:
        f.append(f"카드 버튼이 part_ops 와 다름: 카드 {got} / 기준 {want}")
    bad = [w for w in J.latin_words(card["text"]) if not J.allowed(w)]
    if bad:
        f.append(f"카드에 허용 목록 밖 영문 {bad}")
    if BANNER not in card["banner"]:
        f.append("카드에 맨 위 문구가 없음")
    tgt = next(b for b in card["btns"] if b["control"] == ctl and jd(b["arg"]) == jd(arg))
    if mode == "disabled":
        if not tgt["disabled"]:
            f.append("꺼져 있어야 하는 버튼이 켜져 있음")
        acts = press(pg, ctl, arg, expect_act=False)
        if acts:
            f.append(f"꺼진 버튼을 눌렀는데 엔진 호출 {len(acts)}회")
        return {"name": name, "part": pid, "pass": not f, "fail": f}
    if tgt["disabled"]:
        return {"name": name, "part": pid, "pass": False, "fail": f + ["준비한 상태에서 버튼이 꺼져 있어 누를 수 없음"]}
    acts = press(pg, ctl, arg)
    if len(acts) != 1 or acts[0]["args"]["control"] != ctl or jd(acts[0]["args"].get("arg")) != jd(arg):
        f.append(f"엔진 호출이 표와 다름: {[(e['args']['control'], e['args'].get('arg')) for e in acts]}")
    ref, last = replay(pg.evaluate("__test.rpcLog()"))
    live = api._engine()
    if snap(ref) != snap(live):
        f.append("참조 Session 에 같은 호출을 되풀이한 결과와 페이지의 엔진이 다름")
    ds = dialog_state(pg)
    rd = (last or {}).get("dialog")
    if rd:
        if not ds["vis"] or ds["t"] != rd["title"] or ds["l"] != rd["lines"]:
            f.append(f"거부 대화 상자가 다름: 화면 {ds} / 참조 {rd}")
    elif ds["vis"]:
        f.append(f"거부가 아닌데 대화 상자가 뜸 {ds}")
    if mode == "reject" and not rd:
        f.append("거부될 조작인데 참조에서 거부되지 않음")
    close_dialog(pg)
    return {"name": name, "part": pid, "pass": not f, "fail": f, "rejected": bool(rd)}


@guard
def s2_s3(pg) -> tuple:
    r2 = [run_one(pg, *x) for x in S2_LIST]
    r3a = [run_one(pg, *x, mode="reject") for x in S3A_LIST]
    r3b = [run_one(pg, *x, mode="disabled") for x in S3B_LIST]
    def pack(rs):
        return {"pass": all(r["pass"] for r in rs), "n": len(rs), "n_pass": sum(r["pass"] for r in rs),
                "fail": [f"{r['name']}: {'; '.join(r['fail'])}" for r in rs if not r["pass"]][:30], "detail": [{k: r[k] for k in ("name", "part") if k in r} | {"ok": r["pass"]} for r in rs]}
    return pack(r2), pack(r3a), pack(r3b)


@guard
def s4(pg) -> dict:
    f = []
    reset_engine(pg)
    pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
    stop_scene(pg)
    pid, card, why = open_card(pg, ["loadport.1", "loadport.2"], "foup.place", {"kind": "product"})
    if pid is None:
        return {"pass": False, "fail": [why]}
    press(pg, "foup.place", {"kind": "product"}, refresh=False)
    try:
        pg.wait_for_function("__test.scene3d().selected === 'foup.제품1'", timeout=8000)
    except Exception:  # noqa: BLE001 — 시간 안에 안 바뀌면 아래에서 실패로 기록
        pass
    sel = pg.evaluate("__test.scene3d().selected")
    if sel != "foup.제품1":
        f.append(f"올린 FOUP 이 자동 선택되지 않음: {sel!r}")
    pg.wait_for_function("(()=>{const p=document.getElementById('scene3d-panel');const h=p.querySelector('[data-part-name]');return !p.hidden&&h&&h.dataset.partName==='foup.제품1'})()", timeout=8000)
    c = pg.evaluate(CARD_JS)
    ctls = {(b["control"], jd(b["arg"])) for b in c["btns"]}
    if ("foup.take", jd("제품1")) not in ctls or ("foup.eject", jd("제품1")) not in ctls:
        f.append(f"자동 선택된 FOUP 카드에 내리기·반출 요청이 없음 {sorted(ctls)}")
    d = pg.evaluate("""() => { const S = __test.scene3d(); const rec = S.foupMeshes.get('제품1'); return { y0: rec.group.position.y, ty: rec.target.pos.y, vis: rec.group.visible }; }""")
    if not d["vis"] or d["y0"] - d["ty"] < 200:
        f.append(f"처음 높이가 목표보다 200 mm 이상 위가 아님: {d}")
    d2 = pg.evaluate("""() => { const S = __test.scene3d(); const rec = S.foupMeshes.get('제품1'); let mono = true, prev = rec.group.position.y;
      for (let i = 0; i < 30; i++) { S.frame(0.1); const y = rec.group.position.y; if (y > prev + 1e-9) mono = false; prev = y; }
      return { y: rec.group.position.y, ty: rec.target.pos.y, x: rec.group.position.x - rec.target.pos.x, z: rec.group.position.z - rec.target.pos.z, mono }; }""")
    if abs(d2["y"] - d2["ty"]) > 1.0 or abs(d2["x"]) > 1.0 or abs(d2["z"]) > 1.0:
        f.append(f"3 s 뒤 목표와 1 mm 이내가 아님 {d2}")
    if not d2["mono"]:
        f.append("내려앉는 높이가 단조 감소하지 않음")
    # 멈춘 장면에서 기존 방식(바로 놓임)이 그대로인지: settle 뒤 목표와 같음
    pg.evaluate("__test.scene3d().settle()")
    return {"pass": not f, "fail": f, "start_above_mm": round(d["y0"] - d["ty"], 1), "end_error_mm": round(abs(d2["y"] - d2["ty"]), 4)}


@guard
def s5(pg) -> dict:
    f = []
    reset_engine(pg)
    pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
    stop_scene(pg)
    spec_ids = pg.evaluate("__test.scene3d().spec.parts.map(p=>p.id)")
    parts = pg.evaluate("[...__test.scene3d().parts.keys()]")
    names = pg.evaluate("Object.fromEntries(__test.scene3d().spec.parts.map(p=>[p.id,p.name]))")
    for pid in ("emo", "console"):
        if pid not in spec_ids or pid not in parts:
            f.append(f"{pid}: 사양 또는 장면에 없음")
        elif not any("가" <= ch <= "힣" for ch in names.get(pid, "")):
            f.append(f"{pid}: 한국어 이름이 없음")
    # 겹침: 두 새 부품의 상자가 다른 부품(외장·바닥 제외)과 겹치지 않음
    ov = pg.evaluate("""() => { const S = __test.scene3d(); const out = [];
      for (const id of ['emo', 'console']) { const b = S.partBox(id); if (!b) { out.push(id + ': 상자 없음'); continue; }
        for (const [o] of S.parts) { if (o === id || o === 'floor' || o === 'frame' || o.includes('.carriage')) continue; const c = S.partBox(o); if (c && b.intersectsBox(c)) out.push(id + ' × ' + o); } }
      return out; }""")
    if ov:
        f.append(f"새 부품이 다른 부품과 겹침: {ov}")
    # 눌러서 선택 + 카드 값 = 4C 행
    sess = api._engine()
    idx = sp._row_index(sess)
    for pid, rid in (("emo", "utility.emo"), ("console", None)):
        if not click_part(pg, pid):
            f.append(f"{pid}: 눌러서 맞힐 수 없음")
            continue
        snapc = P1.panel_snapshot(pg)
        if pid == "emo":
            rows = {r["id"]: r for r in snapc["rows"]}
            if rid not in rows or rows[rid]["value"] != idx[rid]["value"]:
                f.append(f"emo: 카드 값 {rows.get(rid)} / 4C {idx[rid]['value']}")
        else:
            h = sess.header()
            want = {"header.state": h["state"], "header.alarm": str(h["alarm_count"]), "header.warn": str(h["warning_count"])}
            rows = {r["id"]: r["value"] for r in snapc["rows"]}
            if rows != want:
                f.append(f"console: 카드 값 {rows} / 머리말 {want}")
    # 로드포트를 가리지 않음(정면 시점, 로드포트 중심으로 쏜 광선)
    for lp in ("loadport.1", "loadport.2"):
        hit = pg.evaluate("""(id) => { const S = __test.scene3d(); S.resetAll(); S.goView('front', true); const c = S.partScreen(id); return c ? S.pickPx(c.x, c.y) : 'none'; }""", lp)
        if hit in ("emo", "console"):
            f.append(f"정면에서 {lp} 중심이 {hit} 에 가려짐")
    # 비상 정지 버튼이 눌리면 안으로 들어감
    z0 = pg.evaluate("__test.scene3d().emoButton.position.z")
    act(pg, "emo.press")
    pg.evaluate("__test.sceneSync()")
    z1 = pg.evaluate("__test.scene3d().emoButton.position.z")
    if not z1 < z0 - 5:
        f.append(f"EMO 를 눌러도 버튼이 안으로 안 들어감 {z0} → {z1}")
    return {"pass": not f, "fail": f}


@guard
def s7(pg) -> dict:
    f = []
    reset_engine(pg)
    pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
    stop_scene(pg)
    act(pg, "foup.place", {"kind": "product"})
    pg.evaluate("__test.sceneSync()")
    pg.evaluate("__test.clearRpcLog()")
    sel_ok = 0
    for pid in ("cabinet", "emo", "console", "tower", "loadport.2", "foup.제품1", "heater.z3"):
        pg.evaluate("(id) => { const S = __test.scene3d(); S.select(id); const p = S.partScreen(id); if (p && !p.behind) S.hoverAt(p.x, p.y); }", pid)
        pg.wait_for_timeout(120)
        sel_ok += 1
    pg.evaluate("__test.renderPanel()")
    acts = [e for e in pg.evaluate("__test.rpcLog()") if e["method"] == "act"]
    if acts:
        f.append(f"선택·포인터 올림만으로 act 호출 {len(acts)}회")
    # 카드 버튼을 눌러야만 act 가 나감
    pg.evaluate("__test.scene3d().select('cabinet')")
    pg.wait_for_function("(()=>{const h=document.querySelector('#scene3d-panel [data-part-name]');return h&&h.dataset.partName==='cabinet'})()", timeout=8000)
    a1 = press(pg, "cab.open_door", None)
    if len(a1) != 1:
        f.append(f"버튼을 눌렀을 때 act 호출 {len(a1)}회")
    return {"pass": not f, "fail": f, "parts_selected": sel_ok}


@guard
def s8(pg) -> dict:
    f = []
    reset_engine(pg)
    pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
    stop_scene(pg)
    act(pg, "foup.place", {"kind": "product"})
    pg.evaluate("__test.sceneSync()")
    pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0); S.render();})()")
    ops = set(pg.evaluate("[...__test.scene3d().opsIds]"))
    must = {"cabinet", "emo", "console", "tower", "loadport.2", "foup.제품1"}
    if not must <= ops:
        f.append(f"조작 가능 부품 목록에 빠짐: {sorted(must - ops)}")
    checked = []
    for pid in sorted(must):
        pt = None
        for view, o in P1.ATTEMPTS:
            pg.evaluate(P1.SET_JS, [view, o])
            pt = pg.evaluate(P1.FIND_JS, pid)
            if pt:
                break
        if not pt:
            f.append(f"{pid}: 포인터를 올릴 점을 못 찾음")
            continue
        pg.mouse.move(pt["x"] - 3, pt["y"] - 3)
        pg.mouse.move(pt["x"], pt["y"])
        try:
            pg.wait_for_function("(id)=>__test.scene3d().hoverId===id", arg=pid, timeout=3000)
        except Exception:  # noqa: BLE001
            f.append(f"{pid}: 포인터를 올려도 hoverId 가 {pg.evaluate('__test.scene3d().hoverId')!r}")
            continue
        cur = pg.evaluate("__test.scene3d().renderer.domElement.style.cursor")
        if cur != "pointer":
            f.append(f"{pid}: 커서 {cur!r}")
        checked.append(pid)
    # 조작 항목이 없는 부품과 빈 곳
    pg.evaluate(P1.SET_JS, ["all", {}])
    pt = pg.evaluate(P1.FIND_JS, "heater.z3")
    if pt:
        pg.mouse.move(pt["x"] - 2, pt["y"] - 2); pg.mouse.move(pt["x"], pt["y"])
        pg.wait_for_timeout(300)
        cur = pg.evaluate("__test.scene3d().renderer.domElement.style.cursor")
        if cur == "pointer":
            f.append(f"조작 항목 없는 부품(히터 3구역)에서 커서가 pointer")
    pg.mouse.move(DESKTOP[0] * 0.5, DESKTOP[1] * 0.97)
    pg.wait_for_timeout(300)
    return {"pass": not f, "fail": f, "hover_checked": checked}


# ====================================================================== 실행
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screens_5f"
    shots.mkdir(exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5F", "items": {}}
    it = res["items"]
    t0 = time.time()
    it["S1"] = s1()
    rig = J.Rig(args.engine)
    errs: list = []
    try:
        # ---- 기본 화면과 메뉴(데스크톱)
        pg = new_page(rig, DESKTOP, "")
        it["H1"] = h1(pg)
        try:
            pg.screenshot(path=str(shots / "desktop_default.png"))
        except Exception:  # noqa: BLE001
            pass
        it["H3"] = h3(pg)
        it["H4"] = h4(pg)
        it["H5"] = h5(pg)
        it["H6"] = h6(pg)
        errs += list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        rig.close_page(pg)
        # ---- 대비책
        pg = new_page(rig, DESKTOP, "scenefail=1")
        it["H2"] = h2(pg)
        errs += [e for e in pg.errors]
        rig.close_page(pg)
        # ---- 폰
        pg = new_page(rig, PHONE, "")
        it["H7"] = h7(pg)
        errs += list(pg.errors)
        wait_scene(pg)
        stop_scene(pg)
        # 폰 카드: 버튼 높이 ≥ 40, 창 안
        try:
            reset_engine(pg)
            pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
            pg.evaluate("__test.scene3d().select('cabinet')")
            pg.wait_for_function("(()=>{const h=document.querySelector('#scene3d-panel [data-part-name]');return h&&h.dataset.partName==='cabinet'})()", timeout=8000)
            card = pg.evaluate("""() => { const pn = document.getElementById('scene3d-panel'), r = pn.getBoundingClientRect();
              return { minH: Math.min(...[...pn.querySelectorAll('.ops button')].map((b) => b.getBoundingClientRect().height)), left: r.left, right: r.right, top: r.top, bottom: r.bottom, w: innerWidth, h: innerHeight,
                over: document.documentElement.scrollWidth - document.documentElement.clientWidth }; }""")
            ff = []
            if card["minH"] < 39.5:
                ff.append(f"폰 카드 버튼 높이 {card['minH']:.1f} < 40")
            if card["left"] < -1 or card["right"] > card["w"] + 1 or card["bottom"] > card["h"] + 1 or card["top"] < -1:
                ff.append(f"폰 카드가 창 밖 {card}")
            if card["over"] > 0:
                ff.append("폰에서 카드를 열면 가로로 넘침")
            it["H7"]["card_phone"] = card
            if ff:
                it["H7"]["pass"] = False
                it["H7"]["fail"] = it["H7"]["fail"] + ff
            pg.screenshot(path=str(shots / "phone_card.png"))
        except Exception as exc:  # noqa: BLE001
            it["H7"]["pass"] = False
            it["H7"]["fail"] = it["H7"]["fail"] + [f"폰 카드 시험 예외 {exc}"]
        rig.close_page(pg)
        # ---- 장면 조작
        pg = new_page(rig, DESKTOP, "")
        wait_scene(pg)
        stop_scene(pg)
        _r = s2_s3(pg)
        r2, r3a, r3b = _r if isinstance(_r, tuple) else (_r, _r, _r)   # 시험 도구 예외면 세 항목 모두 그 실패를 받음
        it["S2"], it["S3A"], it["S3B"] = r2, r3a, r3b
        it["S4"] = s4(pg)
        it["S5"] = s5(pg)
        it["S7"] = s7(pg)
        it["S8"] = s8(pg)
        try:
            reset_engine(pg)
            pg.evaluate("__test.refresh()"); pg.evaluate("__test.sceneSync()")
            pg.evaluate("__test.scene3d().select('cabinet')")
            pg.wait_for_timeout(500)
            pg.screenshot(path=str(shots / "desktop_cabinet_card.png"))
        except Exception:  # noqa: BLE001
            pass
        errs += list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        rig.close_page(pg)
    finally:
        rig.close()
    it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = out / f"verdict_5f_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:900]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    print(BANNER)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
