#!/usr/bin/env python3
"""5G-1 판정: docs/phase5g_preregistration.md 3절의 S1–S8, NO_ENGINE_EFFECT, ERRORS.

    python tools/phase5g1_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
브리지 방식에서는 판정 프로그램의 엔진이 페이지가 읽는 엔진 그 자체이므로, 엔진 값은 속성에서 직접 읽어 규칙대로 계산한다.
"""

from __future__ import annotations

import argparse
import json
import math
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402
import phase5d1_judge as P1  # noqa: E402
import phase5f_judge as F  # noqa: E402
from semifab.ui import api, scenespec as sp, testing  # noqa: E402

BANNER = P1.BANNER
DESKTOP = (1600, 900)
NEW = ["injector", "tc.sheath", "tc.box", "heater.power", "heater.cooling", "pedestal.motor",
       "cabinet.door", "cabinet.panel", "trap", "throttle", "vacgauge", "opener.door"]
LINKED = ["heater.power", "cabinet.door", "cabinet.panel", "throttle", "vacgauge", "opener.door"]
guard = F.guard
jd = F.jd

# ---------------------------------------------------------------- S2 허용 쌍(사전 등록 3절 S2)
REACTOR = {"tube.outer", "tube.inner", "injector", "tc.sheath", "boat", "wafers", "sealcap", "pedestal.motor", "manifold",
           "heater.z1", "heater.z2", "heater.z3", "heater.z4", "heater.z5", "heater.cap", "tc.box", "heater.power", "heater.cooling", "shutter"}
CAB = {"cabinet", "cabinet.door", "cabinet.panel"}
OPEN = {"opener", "opener.door"}


def allowed_pair(a: str, b: str) -> bool:
    if a == b:
        return True
    for g in (REACTOR, CAB, OPEN):
        if a in g and b in g:
            return True
    for lp in ("loadport.1", "loadport.2"):
        if a == lp and b == lp:
            return True
    return False


# ---------------------------------------------------------------- S3 포트 표(사전 등록 2절, 시험 도구가 따로 가진 사본)
def port_table() -> dict:
    R, man_y = 260.0, 1800.0
    out = {
        "inject": (-R, man_y + 70, -120.0),
        "exhaust": (R, man_y + 62, -60.0),
        "tc.profile": (-R * math.sin(math.radians(45)), man_y + 80, -R * math.cos(math.radians(45))),
        "pressure": (R * math.sin(math.radians(60)), man_y + 100, -R * math.cos(math.radians(60))),
        "purge": (-R * math.sin(math.radians(30)), man_y + 40, R * math.cos(math.radians(30))),
    }
    for k in range(1, 6):
        out[f"tc.spike.{k}"] = (205 * math.sin(math.radians(200)), 1960 + 250 * (k - 1) + 125, 205 * math.cos(math.radians(200)))
    return out


def sync(pg):
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.sceneSync()")
    pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0); S.render();})()")


def eng():
    return api._engine()


# ====================================================================== S1
@guard
def s1(pg) -> dict:
    f = []
    ids = [p[0] for p in sp.PARTS]
    if len(set(ids)) != len(ids):
        f.append("부품 id 가 겹침")
    hangul = lambda t: any("가" <= c <= "힣" for c in t)  # noqa: E731
    for pid in NEW:
        row = [p for p in sp.PARTS if p[0] == pid]
        if not row:
            f.append(f"{pid}: PARTS 에 없음")
            continue
        _, name, desc, grp = row[0]
        if not (hangul(name) and hangul(desc) and hangul(grp)):
            f.append(f"{pid}: 이름·설명·묶음이 한국어가 아님")
        dk = sp.PART_DIMS.get(pid)
        if not dk:
            f.append(f"{pid}: PART_DIMS 없음")
        else:
            d = sp.dims()
            for k in dk:
                if k not in d or d[k]["conf"] != "[가정]":
                    f.append(f"{pid}: 치수 {k} 가 [가정] 이 아님")
    sync(pg)
    boxes = pg.evaluate("__test.scene3d().elementBoxes()")
    have = {}
    for b in boxes:
        have[b["part"]] = have.get(b["part"], 0) + 1
    scene_parts = pg.evaluate("[...__test.scene3d().parts.keys()]")
    for pid in NEW:
        if pid not in scene_parts:
            f.append(f"{pid}: 장면 S.parts 에 없음")
        elif have.get(pid, 0) < 1:
            f.append(f"{pid}: 메시가 1개도 없음")
    # 4C 행이 모두 실제로 있는가(part_info 가 맞지 않는 행을 세는 방식)
    s = eng()
    for pid in NEW:
        try:
            info = sp.part_info(s, pid)
        except Exception as exc:  # noqa: BLE001
            f.append(f"{pid}: part_info 예외 {exc}")
            continue
        if not info.get("rows") and pid in LINKED + ["injector", "tc.sheath", "tc.box", "trap"]:
            f.append(f"{pid}: 카드 행이 없음")
        idx = sp._row_index(s)
        for r in info.get("rows", []):
            if r["id"] not in idx:
                f.append(f"{pid}: 4C 에 없는 행 {r['id']}")
    return {"pass": not f, "fail": f, "elements": {k: have.get(k, 0) for k in NEW}}


# ====================================================================== S2
OVERLAP_JS = "() => __test.scene3d().elementBoxes()"


def overlaps(boxes):
    bad: dict = {}
    n = len(boxes)
    items = [(b["part"], b["box"]) for b in boxes if b["part"] not in ("frame", "floor")]
    for i in range(n):
        if i >= len(items):
            break
        pa, a = items[i]
        for j in range(i + 1, len(items)):
            pb, b = items[j]
            if allowed_pair(pa, pb):
                continue
            o = [min(a[k + 3], b[k + 3]) - max(a[k], b[k]) for k in range(3)]
            if all(x > 2.0 for x in o):
                key = tuple(sorted((pa, pb)))
                bad[key] = max(bad.get(key, 0), round(min(o), 1))
    return bad


@guard
def s2(pg) -> dict:
    f = []
    out = {}
    # 자세 1: 캐비닛 문 0°
    for label, setup in (("문 0°·처음", lambda: F.reset_engine(pg)),
                         ("문 100°·READY", None)):
        if label.startswith("문 0"):
            api.call("engine", "reset")
            sync(pg)
        else:
            testing.goto(eng(), "READY")
            eng().act("cab.open_door")
            eng().advance(5)
            sync(pg)
            deg = pg.evaluate("__test.scene3d().readout5G().doorDeg")
            if abs(deg - 100) > 1:
                f.append(f"문을 열었는데 장면 문 각도 {deg:.1f}°")
        boxes = pg.evaluate(OVERLAP_JS)
        bad = overlaps(boxes)
        out[label] = {"elements": len(boxes), "violations": {"×".join(k): v for k, v in bad.items()}}
        for k, v in bad.items():
            f.append(f"{label}: {k[0]} × {k[1]} 겹침 {v} mm")
    api.call("engine", "reset")
    sync(pg)
    return {"pass": not f, "fail": f[:30], "detail": out}


# ====================================================================== S3
@guard
def s3(pg) -> dict:
    f = []
    sync(pg)
    tab = port_table()
    got = pg.evaluate("""() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true); const out = {}; const v = new S.THREE.Vector3();
      for (const [k, n] of Object.entries(S.ports)) { n.getWorldPosition(v); out[k] = [v.x * 1000, v.y * 1000, v.z * 1000]; } return out; }""")
    worst = 0.0
    for k, p in tab.items():
        if k not in got:
            f.append(f"{k}: 장면에 포트 마디가 없음")
            continue
        d = math.dist(p, got[k])
        worst = max(worst, d)
        if d > 1.0:
            f.append(f"{k}: 표 {tuple(round(x, 1) for x in p)} / 장면 {tuple(round(x, 1) for x in got[k])} 차이 {d:.2f} mm")
    # 마디가 실제 부품 위에 있는지: 매니폴드 포트 3개는 노즐 끝 근처에 메시가 있어야 함
    boxes = pg.evaluate("__test.scene3d().elementBoxes()")
    man = [b["box"] for b in boxes if b["part"] == "manifold"]
    for k in ("tc.profile", "pressure", "purge", "inject", "exhaust"):
        p = tab[k]
        if not any(all(b[i] - 3 <= p[i] <= b[i + 3] + 3 for i in range(3)) for b in man):
            f.append(f"{k}: 포트 마디 주변에 매니폴드 메시가 없음")
    return {"pass": not f, "fail": f, "worst_mm": round(worst, 4), "ports": len(tab)}


# ====================================================================== S4
def clamp(x):
    return min(1.0, max(0.0, x))


def expected(s) -> dict:
    t, f_ = s.tool, s.furnace
    cab = t.cabinet
    exp = {
        "doorDeg": 100.0 if cab.door_open else 0.0,
        "lamp_cyl": bool(cab.cylinder_open), "lamp_av": bool(cab.av_open),
        "needles": {
            "sih4": -135 + 270 * clamp(cab.pressure_psig / 2000.0),
            "n2": -135 + 270 * clamp(cab.n2_psig / 100.0),
            "cda": -135 + 270 * clamp(cab.cda_psig / 150.0),
            "vac": -135 + 270 * clamp((math.log10(max(f_.chamber.P, 1e-9)) + 1) / 6.0),
        },
        "mfc": {"sih4": f_.mfc_sih4.flow / f_.mfc_sih4.full_scale, "n2": f_.mfc_n2.flow / f_.mfc_n2.full_scale},
        "throttleDeg": 90.0 * (1.0 - f_.throttle.u),
        "power": [w > 0 for w in f_.power],
    }
    return exp


@guard
def s4(pg) -> dict:
    f = []
    cases = []

    def check(label):
        sync(pg)
        s = eng()
        e = expected(s)
        r = pg.evaluate("__test.scene3d().readout5G()")
        why = []
        if abs(r["doorDeg"] - e["doorDeg"]) > 1.0:
            why.append(f"문 각도 {r['doorDeg']:.2f} / {e['doorDeg']}")
        if (r["lamps"]["cyl"] > 0.5) != e["lamp_cyl"] or (e["lamp_cyl"] is False and r["lamps"]["cyl"] != 0):
            why.append(f"용기 밸브 표시등 {r['lamps']['cyl']} / 열림 {e['lamp_cyl']}")
        if (r["lamps"]["av"] > 0.5) != e["lamp_av"] or (e["lamp_av"] is False and r["lamps"]["av"] != 0):
            why.append(f"공압 밸브 표시등 {r['lamps']['av']} / 열림 {e['lamp_av']}")
        for k, v in e["needles"].items():
            if abs(r["needles"][k] - v) > 0.5:
                why.append(f"바늘 {k} {r['needles'][k]:.2f}° / {v:.2f}°")
        for k, v in e["mfc"].items():
            want = max(0.0005, clamp(v))
            if abs(r["mfc"][k] - want) > 0.005:
                why.append(f"MFC {k} 막대 {r['mfc'][k]:.4f} / {want:.4f}")
        if abs(r["throttleDeg"] - e["throttleDeg"]) > 0.5:
            why.append(f"스로틀 나비판 {r['throttleDeg']:.2f}° / {e['throttleDeg']:.2f}°")
        lit = [x > 0.5 for x in r["power"]]
        if lit != e["power"]:
            why.append(f"히터 단자 표시등 {lit} / 전력>0 {e['power']}")
        # 오프너 문·로드포트 감지등: 캐리어 상태에서
        st = sp.state(s)
        info = pg.evaluate("""() => { const S = __test.scene3d(); const o = {};
          for (const [cid, c] of S.cellOf) o[cid] = { kind: c.kind, index: c.index }; return o; }""")
        want_open = sorted(info[c["id"]]["index"] for c in st["carriers"] if c["state"] == "OPEN" and c["id"] in info and info[c["id"]]["kind"] == "opener")
        got_open = [i for i, d in enumerate(r["openerDown"]) if d > 100]
        n_open = sum(1 for c in st["carriers"] if c["state"] == "OPEN")
        if sorted(got_open) != want_open or len(got_open) != n_open:
            why.append(f"오프너 문 내려간 곳 {got_open} / OPEN 캐리어 자리 {want_open} (OPEN {n_open})")
        for i, d in enumerate(r["openerDown"]):
            if d > 1 and abs(d - 220) > 1:
                why.append(f"오프너 문 {i} 이동량 {d:.1f} mm")
        want_led = sorted(info[c["id"]]["index"] for c in st["carriers"] if c["state"] == "PORT" and c["id"] in info and info[c["id"]]["kind"] == "port")
        got_led = [i for i, x in enumerate(r["portLeds"]) if x > 0.5]
        n_port = sum(1 for c in st["carriers"] if c["state"] == "PORT")
        if got_led != want_led or len(got_led) != n_port:
            why.append(f"로드포트 감지등 {got_led} / PORT 캐리어 자리 {want_led} (PORT {n_port})")
        cases.append({"case": label, "ok": not why, "door": e["doorDeg"], "vac": round(e["needles"]["vac"], 1)})
        if why:
            f.append(f"{label}: " + "; ".join(why))

    # 엔진 상태 7가지(5F S1 과 같은 목록) — 각각 만든 뒤 장면을 읽는다
    def fresh():
        api.call("engine", "reset")
        return eng()

    s = fresh(); check("처음")
    s = fresh(); testing.load_standard(s); check("FOUP 적재")
    s = fresh(); testing.goto(s, "EXECUTING"); check("가동 중")
    s.advance(20); check("가동 중+20틱")
    s = fresh(); s.act("foup.place", {"kind": "product"}); s.advance(4); s.act("sim.inject", "robot_fault"); s.advance(2); s.act("sim.clear", "robot_fault"); check("이송기 고장")
    s = fresh(); s.act("emo.press"); s.advance(6); check("EMO 누름")
    s = fresh(); s.act("foup.place", {"kind": "product"}); s.act("foup.place", {"kind": "dummy"}); check("로드포트 가득")
    s = fresh(); testing.goto(s, "READY"); check("READY")
    # 조작: 캐비닛 문 열기, 용기 밸브 열기, 공압 밸브 열기, 비상 정지
    s = fresh(); testing.goto(s, "READY")
    for ctl in ("cab.open_door", "cab.open_cylinder", "cab.open_av", "cab.close_av", "cab.close_cylinder", "cab.close_door"):
        s.act(ctl); s.advance(3); check(f"조작 {ctl}")
    s.act("emo.press"); s.advance(5); check("조작 emo.press")
    s.act("emo.release"); s.advance(5); check("조작 emo.release")
    # 오프너 문: 레시피 시작 뒤 이송 중 DOCKED → OPEN 이 되는 순간을 잡아 시험한다(진행: ready → cmd.start → 한 틱씩)
    s = fresh(); testing.ready(s); s.act("cmd.start")
    seen_states = set()
    for _ in range(3000):
        s.advance(1)
        cs = {c["id"]: c["state"] for c in sp.state(s)["carriers"]}
        if "DOCKED" in cs.values() and "DOCKED" not in seen_states:
            seen_states.add("DOCKED"); check("DOCKED 캐리어")
        if "OPEN" in cs.values():
            seen_states.add("OPEN"); check("OPEN 캐리어")
            break
    if "OPEN" not in seen_states:
        f.append("OPEN 상태 캐리어를 만들 수 없어 오프너 문을 시험하지 못함")
    api.call("engine", "reset")
    sync(pg)
    return {"pass": not f, "fail": f[:25], "cases": cases}


# ====================================================================== S5
VIEWS = [
    ("① 반응관 가까이", ["injector", "tc.sheath", "heater.cooling"], None),
    ("② 매니폴드", ["manifold", "pedestal.motor"], None),
    ("③ 캐비닛 열림", ["cabinet.panel", "cabinet.door"], "open"),
    ("④ 배기", ["trap", "throttle", "vacgauge"], None),
    ("⑤ 로드포트", ["loadport.1", "opener.door"], None),
    ("⑥ 이송", ["robot", "handler"], None),
]
VIEW_JS = """([ids]) => {
  const S = __test.scene3d(), T = S.THREE;
  S.resetAll(); S.setHidden('frame', true); S.setSection(0); S.setBloom(false);
  const box = new T.Box3(); for (const id of ids) { const b = S.partBox(id); if (b) box.union(b); }
  const c = box.getCenter(new T.Vector3()), d = box.getSize(new T.Vector3()).length() * 2.2;
  const a = 30 * Math.PI / 180, e = 20 * Math.PI / 180;
  S.camera.position.set(c.x + d * Math.sin(a) * Math.cos(e), c.y + d * Math.sin(e), c.z + d * Math.cos(a) * Math.cos(e));
  S.controls.target.copy(c); S.camera.lookAt(c); S.camera.updateMatrixWorld(); S.controls.update(); S.frame(0); S.render();
  const cnt = {};
  for (let j = 0; j < 34; j++) for (let i = 0; i < 60; i++) {
    const id = S.pickNDC(((i + 0.5) / 60) * 2 - 1, 1 - ((j + 0.5) / 34) * 2);
    if (id) cnt[id] = (cnt[id] || 0) + 1;
  }
  return cnt;
}"""


@guard
def s5(pg, shots: Path) -> dict:
    f = []
    detail = {}
    for name, ids, mode in VIEWS:
        api.call("engine", "reset")
        if mode == "open":
            eng().act("cab.open_door"); eng().advance(5)
        sync(pg)
        cnt = pg.evaluate(VIEW_JS, [ids])
        detail[name] = {i: cnt.get(i, 0) for i in ids}
        for i in ids:
            if cnt.get(i, 0) < 2:
                f.append(f"{name}: {i} 첫 맞음 격자점 {cnt.get(i, 0)} (<2) — 화면에 보인 부품 {sorted(cnt.items(), key=lambda kv: -kv[1])[:6]}")
        try:
            pg.locator("#scene3d-view canvas").screenshot(path=str(shots / f"s5_{name[0]}.png"))
        except Exception:  # noqa: BLE001
            pass
    pg.evaluate("__test.scene3d().resetAll()")
    api.call("engine", "reset")
    sync(pg)
    return {"pass": not f, "fail": f, "grid_hits": detail}


# ====================================================================== S6
BUDGET_JS = """() => { const S = __test.scene3d(); S.resetAll(); S.goView('all', true); S.frame(0); S.render();
  let n = 0, tri = 0;
  S.rig.traverse((o) => { if (!(o.isMesh || o.isInstancedMesh)) return; for (let p = o; p; p = p.parent) if (!p.visible) return;
    n++; const g = o.geometry; const idx = g.index ? g.index.count : g.attributes.position.count; tri += (idx / 3) * (o.isInstancedMesh ? o.count : 1); });
  return { objects: n, triangles: Math.round(tri) }; }"""


@guard
def s6(pg, h1_s: float) -> dict:
    f = []
    sync(pg)
    b = pg.evaluate(BUDGET_JS)
    if b["objects"] > 400:
        f.append(f"보이는 메시 객체 {b['objects']} > 400")
    if b["triangles"] > 400_000:
        f.append(f"보이는 삼각형 {b['triangles']} > 400000")
    if h1_s > 3.0:
        f.append(f"엔진 준비 → 장면 {h1_s:.2f} s > 3 s")
    return {"pass": not f, "fail": f, "objects": b["objects"], "triangles": b["triangles"], "ready_to_scene_s": round(h1_s, 2),
            "baseline": {"objects": 254, "triangles": 211502}}


# ====================================================================== S7
@guard
def s7() -> dict:
    import yaml
    f = []
    src = yaml.safe_load((ROOT / "data" / "sources.yaml").read_text(encoding="utf-8"))
    keys = set(src.get("sources", {}).keys())
    for pid in NEW:
        ks = sp.BASIS.get(pid) or []
        if not ks:
            f.append(f"{pid}: BASIS 가 비어 있음")
        for k in ks:
            if k not in keys:
                f.append(f"{pid}: 출처 키 {k} 가 data/sources.yaml 에 없음")
    return {"pass": not f, "fail": f}


# ====================================================================== S8
@guard
def s8(pg) -> dict:
    f = []
    api.call("engine", "reset")
    sync(pg)
    bag: dict = {}
    clicked = []
    for pid in NEW:
        ok = F.click_part(pg, pid)
        if not ok:
            f.append(f"{pid}: 눌러서 맞힐 수 없음")
            continue
        snap = P1.panel_snapshot(pg)
        clicked.append(pid)
        name = [p[1] for p in sp.PARTS if p[0] == pid][0]
        if name not in snap["title"] and name not in snap["text"]:
            f.append(f"{pid}: 카드에 이름 {name!r} 이 없음")
        if not snap["desc"].strip():
            f.append(f"{pid}: 설명이 비어 있음")
        if not snap["dims"]:
            f.append(f"{pid}: 치수가 없음")
        for d in snap["dims"]:
            if not d["tag"].startswith("[가정]"):
                f.append(f"{pid}/{d['key']}: 신뢰도 표시 {d['tag']!r}")
        if BANNER not in snap["banner"]:
            f.append(f"{pid}: 카드 맨 아래 문구 없음")
        for w in J.latin_words(snap["text"]):
            if not J.allowed(w):
                bag.setdefault(w, []).append(pid)
    if bag:
        f.append(f"허용 목록 밖 라틴 단어: { {k: v[:2] for k, v in bag.items()} }")
    return {"pass": not f, "fail": f, "clicked": clicked}


# ====================================================================== NO_ENGINE_EFFECT
@guard
def no_engine_effect(pg) -> dict:
    f = []
    api.call("engine", "reset")
    sync(pg)
    s = eng()
    before = jd({"i": s.internals(False), "v": s.version, "h": s.header()})
    pg.evaluate("""() => { const S = __test.scene3d();
      for (const id of %s) { S.select(id); }
      S.goView('front', true); S.goView('back', true); S.goView('top', true); S.setSection(0.7); S.setExplode(0.6);
      S.setHidden('frame', true); S.setLabels(true); S.setLabels(false); S.setBloom(true); S.resetAll(); }""" % json.dumps(NEW))
    pg.wait_for_timeout(300)
    after = jd({"i": s.internals(False), "v": s.version, "h": s.header()})
    if before != after:
        f.append("새 부품을 고르고 시점·단면·분해를 바꿨더니 엔진 값이 달라짐")
    return {"pass": not f, "fail": f}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    shots = out / "screens_5g1"
    shots.mkdir(exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5G-1", "items": {}}
    it = res["items"]
    t0 = time.time()
    it["S7"] = s7()
    rig = J.Rig(args.engine)
    errs: list = []
    try:
        pg = F.new_page(rig, DESKTOP, "")
        F.wait_scene(pg)
        pg.wait_for_function("__test.T.sceneAt > 0", timeout=60_000)
        o = pg.evaluate("({r: __test.T.readyAt, s: __test.T.sceneAt})")
        h1_s = (o["s"] - o["r"]) / 1000.0
        F.stop_scene(pg)
        it["S1"] = s1(pg)
        it["S3"] = s3(pg)
        it["S6"] = s6(pg, h1_s)
        it["S2"] = s2(pg)
        it["S4"] = s4(pg)
        it["S5"] = s5(pg, shots)
        it["S8"] = s8(pg)
        it["NO_ENGINE_EFFECT"] = no_engine_effect(pg)
        errs += list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        rig.close_page(pg)
    finally:
        rig.close()
    it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = out / f"verdict_5g1_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:1200]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    print(BANNER)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
