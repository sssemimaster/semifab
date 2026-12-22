#!/usr/bin/env python3
"""5H 판정: docs/phase5h_preregistration.md 2절의 K1–K9, NO_ENGINE_EFFECT, ERRORS (해석은 5절 보정 포함).

    python tools/phase5h_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
브리지 방식: 판정 프로그램의 엔진이 페이지가 읽는 엔진 그 자체다.
품질 표·분해 오프셋·색 구간은 이 파일이 따로 가진 사본이며 화면 코드(scene3dlook.js)를 가져다 쓰지 않는다.
"""

from __future__ import annotations

import argparse
import json
import re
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
PHONE = (390, 844)
LAPTOP = (1366, 768)
DESKTOP = (1600, 900)
guard = F.guard
jd = F.jd

# ---------------------------------------------------------------- 판정 도구가 따로 가진 사본 (사전 등록 1절)
TIER_TABLE = {   # 단계: (그림자 크기 또는 0=끔, 환경광, 외곽선, AO, 화면 비율 상한)
    "high": (2048, True, True, True, 2.0),
    "normal": (1024, True, True, False, 1.5),
    "light": (0, True, False, False, 1.0),
}
GROUP_OFF = [0, 250, 600, 950, 1300]       # mm, +Y
GROUP_NAMES = ["하부 캐비닛·이송부", "로드포트·FOUP", "히터·반응관", "매니폴드·배기 배관", "상부 전원·표시"]
HEAT_STOPS = [(20, "#2b3a8f"), (150, "#1f78d1"), (300, "#27b5c4"), (450, "#4fbf6a"), (550, "#f2d03b"), (650, "#f08a2c"), (750, "#d7263d")]
HEAT_NOTE = "표시용 보간 — 구간 사이 값은 측정이 아니라 이은 것"
EXPLODE_NOTE = "위치만 띄운 보기 — 실제 조립 간격 아님"
MODES = ["solid", "xray", "explode", "heat"]
PARTS_5G2 = ['frame', 'tube.outer', 'tube.inner', 'heater.z1', 'heater.z2', 'heater.z3', 'heater.z4', 'heater.z5', 'manifold', 'sealcap', 'shutter', 'boat', 'wafers',
             'elevator', 'robot', 'handler', 'loadport.1', 'loadport.2', 'opener', 'stocker', 'cabinet', 'tower', 'emo', 'console', 'pump', 'injector', 'tc.sheath',
             'tc.box', 'heater.power', 'heater.cooling', 'pedestal.motor', 'cabinet.door', 'cabinet.panel', 'trap', 'throttle', 'vacgauge', 'opener.door']
# 그룹 배정 중 판정 도구가 독립적으로 아는 것(화면 코드 표의 일부를 따로 확인)
KNOWN_GROUP = {"frame": 0, "robot": 0, "cabinet": 0, "pump": 0, "loadport.1": 1, "opener": 1, "stocker": 1, "tube.outer": 2, "heater.z1": 2, "heater.z5": 2,
               "boat": 2, "manifold": 3, "trap": 3, "tower": 4, "console": 4, "emo": 4, "heater.power": 4, "tc.box": 4}
REPRESENTATIVE = ["frame", "tube.outer", "heater.z3", "boat", "wafers", "manifold", "robot", "loadport.1", "cabinet", "pump", "tower", "console"]
OLD_CONTROLS = ["sc-home", "sc-section", "sc-explode", "sc-hide-frame", "sc-labels", "sc-bloom", "sc-dof", "sc-preset", "sc-photo", "sc-rec", "sc-reset"]


def _rgb(h):
    return [int(h[i:i + 2], 16) for i in (1, 3, 5)]


def exp_rgb(T: float) -> list[float]:
    """사전 등록 색 구간표로 °C → sRGB(0–255 실수). 구간 사이는 선형, 바깥은 끝 색."""
    if T <= HEAT_STOPS[0][0]:
        return [float(v) for v in _rgb(HEAT_STOPS[0][1])]
    if T >= HEAT_STOPS[-1][0]:
        return [float(v) for v in _rgb(HEAT_STOPS[-1][1])]
    for (t0, h0), (t1, h1) in zip(HEAT_STOPS, HEAT_STOPS[1:]):
        if T <= t1:
            k = (T - t0) / (t1 - t0)
            return [a + (b - a) * k for a, b in zip(_rgb(h0), _rgb(h1))]
    raise AssertionError


def hex_rgb(h: str) -> list[int]:
    return _rgb(h if h.startswith("#") else "#" + h)


def eng():
    return api._engine()


def sync(pg):
    pg.evaluate("__test.refresh()")
    pg.evaluate("__test.sceneSync()")
    pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0); S.render();})()")


STEP_JS = "(n) => { const S = __test.scene3d(); for (let i = 0; i < n; i++) S.frame(1 / 60); S.render(); return S.look.state(); }"


def open_page(rig, size):
    pg = F.new_page(rig, size, "")
    F.wait_scene(pg)
    pg.wait_for_function("__test.T.sceneAt > 0", timeout=60_000)
    F.stop_scene(pg)
    # 보정 5: 느린 시험 환경에서 화면 속도 자동 낮춤(5D-2)이 판정 도중 단계를 바꾸지 않게 입력을 끈다
    pg.evaluate("(()=>{const S=__test.scene3d(); S.perfFeed = () => {}; S.look.ensureOutlines();})()")
    return pg


def to_solid(pg, tier="normal"):
    pg.evaluate("(t)=>{const S=__test.scene3d(); S.look.setLine(false); S.look.setMode('solid'); S.look.setTier(t); for (let i=0;i<70;i++) S.frame(1/60); S.render();}", tier)


# ====================================================================== K1
@guard
def k1(pg) -> dict:
    f, rows = [], []
    cases = [([17.9] * 60, "high"), ([18.0] * 60, "normal"), ([32.9] * 60, "normal"), ([33.0] * 60, "light"),
             ([10.0] * 40 + [100.0] * 20, "high"), ([20.0] * 31 + [5.0] * 29, "normal"), ([5.0] * 29 + [60.0] * 31, "light")]
    for ms, want in cases:
        got = pg.evaluate("(ms)=>{const L=__test.scene3d().look; L.resetAuto(); L.setTier('normal','auto'); L.resetAuto(); const r=L.autoPick(ms); return [r, L.state().tier, L.state().by];}", ms)
        rows.append({"ms": [ms[0], ms[-1]], "want": want, "got": got})
        if got[0] != want or got[1] != want:
            f.append(f"중앙값 입력 {ms[0]}…{ms[-1]} → {got[1]!r}(기대 {want})")
    # 처음 한 번만: 한 번 고른 뒤 다시 불러도 바뀌지 않음(올리지 않음)
    r = pg.evaluate("(()=>{const L=__test.scene3d().look; L.resetAuto(); L.setTier('normal','auto'); L.resetAuto(); const a=L.autoPick(Array(60).fill(40)); const b=L.autoPick(Array(60).fill(5)); return [a, b, L.state().tier];})()")
    if r != ["light", None, "light"]:
        f.append(f"자동 선택이 한 번만이 아님: {r}")
    # 사용자가 고른 뒤에는 덮어쓰지 않음
    r = pg.evaluate("(()=>{const L=__test.scene3d().look; L.resetAuto(); L.setTier('high'); const a=L.autoPick(Array(60).fill(40)); return [a, L.state().tier, L.state().by];})()")
    if r != [None, "high", "user"]:
        f.append(f"사용자가 고른 단계를 자동이 덮어씀: {r}")
    # 빈 입력
    r = pg.evaluate("(()=>{const L=__test.scene3d().look; L.resetAuto(); const a=L.autoPick([]); return [a, L.state().by];})()")
    if r != [None, None]:
        f.append(f"빈 입력에서 선택함: {r}")
    pg.evaluate("(()=>{const L=__test.scene3d().look; L.resetAuto(); L.setTier('normal','auto'); L.resetAuto();})()")
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== K2
@guard
def k2(pg) -> dict:
    f, seen = [], {}
    to_solid(pg)
    for t, (shadow, env, outline, ao, cap) in TIER_TABLE.items():
        st = pg.evaluate("(t)=>{const S=__test.scene3d(); S.look.setTier(t); S.look.ensureOutlines(); for (let i=0;i<5;i++) S.frame(1/60); S.render(); const lines=[]; S.rig.traverse(o=>{ if (o.name==='look-outline') lines.push(o.visible); }); return Object.assign({}, S.look.state(), {linesVisible: lines.filter(Boolean).length, linesTotal: lines.length, info: S.info()});}", t)
        seen[t] = {k: st[k] for k in ("tier", "preset", "shadowMap", "shadowOn", "env", "outline", "ao", "pixelRatioCap", "pixelRatio", "linesVisible", "linesTotal")}
        if st["tier"] != t:
            f.append(f"{t}: 단계 이름 {st['tier']}")
        if st["shadowMap"] != shadow or st["shadowOn"] != bool(shadow):
            f.append(f"{t}: 그림자 {st['shadowMap']}/{st['shadowOn']} (기대 {shadow})")
        if bool(st["env"]) != env:
            f.append(f"{t}: 환경광 {st['env']}")
        if bool(st["outline"]) != outline:
            f.append(f"{t}: 외곽선 {st['outline']}")
        if outline and not (st["linesTotal"] > 0 and st["linesVisible"] == st["linesTotal"]):
            f.append(f"{t}: 외곽선 객체 {st['linesVisible']}/{st['linesTotal']} 보임")
        if not outline and st["linesVisible"] != 0:
            f.append(f"{t}: 외곽선이 꺼져야 하는데 {st['linesVisible']} 개 보임")
        if bool(st["ao"]) != ao:
            f.append(f"{t}: AO {st['ao']}")
        if st["pixelRatioCap"] != cap or st["pixelRatio"] > cap + 1e-9:
            f.append(f"{t}: 화면 비율 상한 {st['pixelRatioCap']} / 지금 {st['pixelRatio']} (기대 상한 {cap})")
        if st["info"]["shadowsEnabled"] != True or st["info"]["keyCastsShadow"] != bool(shadow):  # noqa: E712
            f.append(f"{t}: 장면 그림자 {st['info']['shadowsEnabled']}/{st['info']['keyCastsShadow']}")
    # 단계 이름과 기존 화질 프리셋(5B G9)의 대응: 서로 다른 (그림자, 화면 비율) 조합
    if len({(v["shadowMap"], v["pixelRatioCap"]) for v in seen.values()}) != 3:
        f.append("세 단계의 (그림자, 상한) 조합이 서로 다르지 않음")
    pg.evaluate("__test.scene3d().look.setTier('normal')")
    return {"pass": not f, "fail": f, "seen": seen}


# ====================================================================== K3
BUDGET_JS = """() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true);
  let n = 0, tri = 0, lines = 0;
  S.rig.traverse((o) => { const m = o.isMesh || o.isInstancedMesh, l = o.isLine; if (!(m || l)) return; for (let p = o; p; p = p.parent) if (!p.visible) return;
    n++; if (l) { lines++; return; } const g = o.geometry; const idx = g.index ? g.index.count : g.attributes.position.count; tri += (idx / 3) * (o.isInstancedMesh ? o.count : 1); });
  return { objects: n, lines, triangles: Math.round(tri) }; }"""


@guard
def k3(pg) -> dict:
    f, rows = [], []
    sync(pg)
    combos = [(t, m, False) for t in TIER_TABLE for m in MODES] + [("normal", "explode", True)]
    for t, m, line in combos:
        pg.evaluate("(a)=>{const S=__test.scene3d(); S.look.setLine(false); S.look.setMode('solid'); S.look.setTier(a[0]); S.look.setMode(a[1]); if (a[2]) S.look.setLine(true);}", [t, m, line])
        pg.evaluate(STEP_JS, 70)
        b = pg.evaluate(BUDGET_JS)
        rows.append({"tier": t, "mode": m, "line": line, **b})
        if b["objects"] > 600:
            f.append(f"{t}/{m}{'/선화' if line else ''}: 보이는 객체 {b['objects']} > 600")
        if b["triangles"] > 400_000:
            f.append(f"{t}/{m}{'/선화' if line else ''}: 보이는 삼각형 {b['triangles']} > 400000")
    to_solid(pg)
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== K4
@guard
def k4(pg) -> dict:
    f, rows = [], []
    to_solid(pg)
    seq = ["xray", "explode", "heat", "solid", "explode", "xray", "solid", "heat", "explode", "solid"]
    for m in seq:
        r = pg.evaluate("(m)=>{const S=__test.scene3d(); S.look.setMode(m); const before=S.look.settled; let n=0; while(!S.look.settled && n<200){ S.frame(1/60); n++; } S.render(); return {before, frames: n, settled: S.look.settled, mode: S.look.state().mode};}", m)
        rows.append({"to": m, **r})
        if r["mode"] != m:
            f.append(f"{m}: 방식이 {r['mode']}")
        if not r["settled"] or r["frames"] > 60:
            f.append(f"{m}: 60프레임 안에 끝나지 않음({r['frames']} 프레임, settled={r['settled']})")
    # 선화 스타일 켜고 끄기도
    r = pg.evaluate("()=>{const S=__test.scene3d(); S.look.setMode('explode'); for(let i=0;i<70;i++) S.frame(1/60); S.look.setLine(true); let n=0; while(!S.look.settled && n<200){ S.frame(1/60); n++; } const a=[n, S.look.settled, S.look.state().line]; S.look.setLine(false); n=0; while(!S.look.settled && n<200){ S.frame(1/60); n++; } return [a, [n, S.look.settled, S.look.state().line]];}")
    rows.append({"line": r})
    for a in r:
        if a[0] > 60 or not a[1]:
            f.append(f"선화 전환이 60프레임 안에 끝나지 않음: {a}")
    if r[0][2] is not True or r[1][2] is not False:
        f.append(f"선화 켜고 끄기 상태 {r}")
    to_solid(pg)
    return {"pass": not f, "fail": f, "rows": rows}


# ====================================================================== K5
MATS_JS = """() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true); const o = {};
  for (const [id, g] of S.parts) o[id] = Array.from(g.matrixWorld.elements);
  return o; }"""


@guard
def k5(pg) -> dict:
    f, info = [], {}
    to_solid(pg)
    pg.evaluate("(()=>{const S=__test.scene3d(); S.look.setMode('solid'); S.resetAll(); for(let i=0;i<70;i++) S.frame(1/60); S.render();})()")
    m0 = pg.evaluate(MATS_JS)
    pgroup = pg.evaluate("__test.scene3d().look.partGroup")
    ids = sorted(m0)
    if sorted(pgroup) != ids:
        f.append(f"그룹 표와 장면 부품이 다름: 표에만 {sorted(set(pgroup) - set(ids))}, 장면에만 {sorted(set(ids) - set(pgroup))}")
    for k, g in KNOWN_GROUP.items():
        if pgroup.get(k) != g:
            f.append(f"{k}: 그룹 {pgroup.get(k)} (기대 {g})")
    pg.evaluate("__test.scene3d().look.setMode('explode')")
    pg.evaluate(STEP_JS, 70)
    m1 = pg.evaluate(MATS_JS)
    dy_by_group: dict[int, list[float]] = {}
    for pid in ids:
        a, b = m0[pid], m1[pid]
        g = pgroup[pid]
        want = GROUP_OFF[g] * 0.001
        dx, dy, dz = b[12] - a[12], b[13] - a[13], b[14] - a[14]
        if abs(dx) > 1e-6 or abs(dz) > 1e-6:
            f.append(f"{pid}: x·z 가 움직임 ({dx:.2e}, {dz:.2e})")
        if abs(dy - want) > 1e-6:
            f.append(f"{pid}: 위로 {dy * 1000:.4f} mm (기대 {GROUP_OFF[g]} mm)")
        rest = max(abs(b[i] - a[i]) for i in range(16) if i not in (12, 13, 14))
        if rest > 1e-9:
            f.append(f"{pid}: 회전·크기 성분이 바뀜({rest:.2e})")
        dy_by_group.setdefault(g, []).append(dy)
    means = [sum(v) / len(v) for _, v in sorted(dy_by_group.items())]
    info["mean_dy_by_group_mm"] = [round(x * 1000, 4) for x in means]
    if len(means) != 5 or any(not (means[i] < means[i + 1]) for i in range(4)):
        f.append(f"그룹 순서(위·아래) 보존 실패: {info['mean_dy_by_group_mm']}")
    # 웨이퍼가 담긴 곳을 따라 뜸(표의 차이)
    zd = pg.evaluate("(()=>{const L=__test.scene3d().look; return {boat: L.zoneDy('boat'), foup: L.zoneDy('foup'), fork: L.zoneDy('fork'), away: L.zoneDy('away'), none: L.zoneDy('zzz')};})()")
    exp = {"boat": 0, "foup": GROUP_OFF[1] - GROUP_OFF[2], "fork": GROUP_OFF[0] - GROUP_OFF[2], "away": GROUP_OFF[1] - GROUP_OFF[2], "none": 0}
    info["zoneDy"] = zd
    for k, v in exp.items():
        if abs(zd[k] - v) > 1e-9:
            f.append(f"웨이퍼 구역 {k}: {zd[k]} (기대 {v})")
    # 분해 글 · 그룹 이름표
    txt = pg.evaluate("(()=>{const n=document.querySelector('.look-note'); const l=[...document.querySelectorAll('.look-labels .lb')].map(e=>e.textContent); return {note: n && !n.hidden ? n.textContent : null, labels: l, layerHidden: document.querySelector('.look-labels').hidden};})()")
    info["texts"] = txt
    if txt["note"] != EXPLODE_NOTE:
        f.append(f"분해도 안내 글이 다름: {txt['note']!r}")
    if txt["labels"] != GROUP_NAMES or txt["layerHidden"]:
        f.append(f"그룹 이름표가 다름: {txt['labels']}")
    # 복원
    pg.evaluate("__test.scene3d().look.setMode('solid')")
    pg.evaluate(STEP_JS, 70)
    m2 = pg.evaluate(MATS_JS)
    worst = 0.0
    for pid in ids:
        d = max(abs(m2[pid][i] - m0[pid][i]) for i in range(16))
        worst = max(worst, d)
        if d > 1e-6:
            f.append(f"{pid}: 복원 오차 {d:.2e}")
    info["restore_worst"] = worst
    hid = pg.evaluate("(()=>{const n=document.querySelector('.look-note'); const l=document.querySelector('.look-labels'); return [n.hidden, l.hidden];})()")
    if hid != [True, True]:
        f.append(f"solid 로 돌아왔는데 분해 글·이름표가 남음 {hid}")
    # 가이드 선이 숨음
    gv = pg.evaluate("(()=>{let n=0; __test.scene3d().rig.traverse(o=>{ if (o.name==='look-guide' && o.visible) n++; }); return n;})()")
    if gv:
        f.append(f"solid 인데 가이드 선 {gv} 개가 보임")
    return {"pass": not f, "fail": f[:30], "info": info}


# ====================================================================== K6
COLOR_JS = """() => { const S = __test.scene3d(); const out = {};
  for (let z = 1; z <= 5; z++) { const id = 'heater.z' + z; const g = S.parts.get(id); const cs = new Set(); g.traverse(o => { if ((o.isMesh) && o.material && o.material.color) cs.add(o.material.color.getHexString()); });
    out[id] = { api: S.look.heatColor(id), mats: [...cs] }; }
  return out; }"""


def set_temps(pg, temps):
    pg.evaluate("(t)=>{const S=__test.scene3d(); S.lastState = Object.assign({}, S.lastState, {heater_C: t}); S.frame(1/60); S.render();}", temps)


def cmp_color(label, got_hex, T, f):
    want = exp_rgb(T)
    got = hex_rgb(got_hex)
    d = max(abs(a - b) for a, b in zip(got, want))
    if d > 1.0 + 1e-9:
        f.append(f"{label}: 색 {got_hex} 은 {T:.3f} °C 의 기대값 {[round(x, 1) for x in want]} 와 {d:.2f}/255 차이")
    return d


@guard
def k6(pg) -> dict:
    f, info = [], {"worst": 0.0}
    to_solid(pg)
    pg.evaluate("__test.scene3d().look.setMode('heat')")
    pg.evaluate(STEP_JS, 70)
    base = pg.evaluate("__test.scene3d().lastState.heater_C")
    # 1) 경계값(합성 값) : 각 구간 5개씩
    bvals = []
    for t, _ in HEAT_STOPS:
        bvals += [t - 0.001, float(t), t + 0.001]
    bvals += [-50.0, 900.0]
    while len(bvals) % 5:
        bvals.append(bvals[-1])
    n = 0
    for i in range(0, len(bvals), 5):
        T = bvals[i:i + 5]
        set_temps(pg, T)
        got = pg.evaluate(COLOR_JS)
        for z in range(5):
            id_ = f"heater.z{z + 1}"
            info["worst"] = max(info["worst"], cmp_color(f"{id_}(api)", "#" + got[id_]["api"].lstrip("#"), T[z], f))
            if len(got[id_]["mats"]) != 1:
                f.append(f"{id_}: 재질 색이 {got[id_]['mats']}")
            else:
                info["worst"] = max(info["worst"], cmp_color(f"{id_}(재질)", got[id_]["mats"][0], T[z], f))
            n += 1
    info["checked"] = n
    # 2) 글: 범례
    leg = pg.evaluate("(()=>{const e=document.querySelector('.look-legend'); return {hidden: e.hidden, text: e.innerText};})()")
    if leg["hidden"] or HEAT_NOTE not in leg["text"]:
        f.append(f"범례가 안 보이거나 문구가 다름: hidden={leg['hidden']}, {leg['text'][:200]!r}")
    # 3) 엔진 값을 읽는지: 엔진 온도를 바꾸면 다음 프레임에 색이 바뀜
    api.call("engine", "reset")
    s = eng()
    testing.ready(s)
    pg.evaluate("(()=>{const S=__test.scene3d(); S.lastState = null;})()")
    sync(pg)
    t0 = sp.state(s)["heater_C"]
    c0 = pg.evaluate(COLOR_JS)
    for z in range(5):
        cmp_color(f"엔진값 heater.z{z + 1}", "#" + c0[f"heater.z{z + 1}"]["api"].lstrip("#"), t0[z], f)
    T = s.furnace.thermal.T
    for z in range(5):
        T[z] = T[z] + (60.0 + 90.0 * z)    # 각 구간을 다른 만큼 올림(켈빈 차이도 °C 차이와 같음)
    sync(pg)
    pg.evaluate("(()=>{const S=__test.scene3d(); S.frame(1/60); S.render();})()")
    t1 = sp.state(s)["heater_C"]
    c1 = pg.evaluate(COLOR_JS)
    changed = 0
    for z in range(5):
        a, b = c0[f"heater.z{z + 1}"]["api"], c1[f"heater.z{z + 1}"]["api"]
        cmp_color(f"엔진값(변경 뒤) heater.z{z + 1}", "#" + b.lstrip("#"), t1[z], f)
        changed += a != b
    info["engine_before"] = [round(x, 2) for x in t0]
    info["engine_after"] = [round(x, 2) for x in t1]
    if changed < 4:
        f.append(f"엔진 온도를 바꿨는데 색이 바뀐 구간이 {changed}/5")
    # 4) 장면 안의 선형 이음 함수가 구간 중심에서 구간 값과 같음
    ys = pg.evaluate("__test.scene3d().look.zoneY()")
    tv = pg.evaluate("(ys)=>ys.map(y=>__test.scene3d().look.tempAt(y))", ys)
    for z in range(5):
        if abs(tv[z] - t1[z]) > 1e-6:
            f.append(f"구간 {z + 1} 중심에서 이음 온도 {tv[z]} ≠ {t1[z]}")
    if not all(ys[i] < ys[i + 1] for i in range(4)):
        f.append(f"구간 높이가 아래에서 위로 늘지 않음 {ys}")
    # 5) heat 가 아닐 때는 범례가 숨음
    pg.evaluate("__test.scene3d().look.setMode('solid')")
    pg.evaluate(STEP_JS, 70)
    hid = pg.evaluate("document.querySelector('.look-legend').hidden")
    if not hid:
        f.append("solid 인데 범례가 보임")
    api.call("engine", "reset")
    return {"pass": not f, "fail": f[:30], "info": info, "base_state": [round(x, 2) for x in base]}


# ====================================================================== K7
@guard
def k7(pg) -> dict:
    f, info = [], {}
    to_solid(pg)
    pg.evaluate("__test.scene3d().resetAll()")
    ids = pg.evaluate("__test.scene3d().spec.parts.map(p => p.id)")
    if sorted(ids) != sorted(PARTS_5G2):
        f.append(f"PARTS id 가 5G-2 와 다름: 늘어남 {sorted(set(ids) - set(PARTS_5G2))}, 빠짐 {sorted(set(PARTS_5G2) - set(ids))}")
    # 모든 부품이 정확히 한 그룹(묶음)에 속함
    rows = pg.evaluate("""() => { const S = __test.scene3d(); const out = []; const byObj = new Map([...S.parts].map(([id, g]) => [g, id]));
      for (const [id, g] of S.parts) { let n = 0, name = null, nested = false; for (let p = g.parent; p; p = p.parent) { if (/^look\\.G\\d$/.test(p.name)) { n++; name = p.name; } if (byObj.has(p)) nested = true; } out.push([id, n, name, S.look.partGroup[id], nested]); }
      return out; }""")
    miss = [r[0] for r in rows if r[1] != 1]
    if miss:
        f.append(f"묶음에 정확히 하나씩 속하지 않는 부품: {miss}")
    # 다른 부품 안에 들어 있는 부품(중첩)은 바깥 부품의 묶음 안에서 상대 오프셋으로 뜨므로(K5 가 실제 이동량을 본다) 묶음 이름 일치는 비중첩 부품만 본다
    bad = [r[0] for r in rows if r[2] is None or r[3] is None or (not r[4] and r[2] != f"look.G{r[3]}")]
    if bad:
        f.append(f"그룹 표와 장면 묶음이 다른 부품: {bad}")
    info["nested"] = [r[0] for r in rows if r[4]]
    if not set(PARTS_5G2) <= {r[0] for r in rows}:
        f.append("5G-2 부품이 장면에 없음")
    info["parts_in_scene"] = len(rows)
    # 기본 방식 + 서랍 구성
    st = pg.evaluate("__test.scene3d().look.state()")
    if st["mode"] != "solid":
        f.append(f"기본 보기 방식이 {st['mode']}")
    cur = pg.evaluate("[...document.querySelectorAll('#look-modes button.cur')].map(b=>b.dataset.look)")
    if cur != ["solid"]:
        f.append(f"서랍의 현재 단추 {cur}")
    miss = pg.evaluate("(ids)=>ids.filter(i=>!document.getElementById(i))", OLD_CONTROLS)
    views = pg.evaluate("[...document.querySelectorAll('#scene3d-tools [data-view]')].map(b=>b.dataset.view)")
    if miss or sorted(views) != sorted(["all", "front", "back", "top", "home"]):
        f.append(f"기존 서랍 요소가 빠짐: {miss}, 시점 단추 {views}")
    secs = pg.evaluate("[...document.querySelectorAll('#scene3d-tools section.sec h4')].map(h=>h.textContent)")
    info["sections"] = secs
    if secs != ["보기 방식", "시점", "속을 들여다보기", "보기", "효과", "사진과 속도"]:
        f.append(f"서랍 묶음 순서가 다름: {secs}")
    # 4가지 방식에서 대표 부품 12개를 골랐을 때 선택되고 카드가 열림
    done = {}
    for m in MODES:
        pg.evaluate("(m)=>{const S=__test.scene3d(); S.look.setMode(m); for(let i=0;i<70;i++) S.frame(1/60); S.render();}", m)
        ok = 0
        for pid in REPRESENTATIVE:
            pg.evaluate("(id)=>__test.scene3d().select(id)", pid)
            try:
                pg.wait_for_function("(id) => { const p = document.getElementById('scene3d-panel'); return !p.hidden && __test.scene3d().selected === id && p.innerText.length > 5; }", arg=pid, timeout=20_000)
                ok += 1
            except Exception:  # noqa: BLE001
                f.append(f"{m}: {pid} 를 골랐는데 카드가 안 열림")
            pg.evaluate("__test.scene3d().select(null)")
            try:
                pg.wait_for_function("document.getElementById('scene3d-panel').hidden", timeout=20_000)
            except Exception:  # noqa: BLE001
                f.append(f"{m}: {pid} 선택을 풀었는데 카드가 안 닫힘")
        done[m] = ok
    info["selected_ok"] = done
    to_solid(pg)
    return {"pass": not f, "fail": f[:30], "info": info}


# ====================================================================== K8
@guard
def k8(pg) -> dict:
    f = []
    s = eng()
    api.call("engine", "reset")
    s = eng()
    testing.ready(s)
    sync(pg)
    snap = lambda: jd({"i": s.internals(False), "v": s.version, "h": s.header()})  # noqa: E731
    before = snap()
    pg.evaluate("""() => { const S = __test.scene3d(); const L = S.look;
      for (const t of ['high', 'light', 'normal']) { L.setTier(t); for (const m of ['xray', 'explode', 'heat', 'solid']) { L.setMode(m); for (let i = 0; i < 70; i++) S.frame(1 / 60); S.render(); } }
      L.setMode('explode'); L.setLine(true); for (let i = 0; i < 70; i++) S.frame(1 / 60); S.render(); L.setLine(false); L.setMode('solid'); for (let i = 0; i < 70; i++) S.frame(1 / 60); S.render(); S.resetAll();
      const b = document.getElementById('look-modes'); b.querySelectorAll('button').forEach(x => x.click()); b.querySelector('[data-look=solid]').click(); }""")
    pg.wait_for_timeout(400)
    after = snap()
    if before != after:
        f.append("보기 방식·단계를 바꿨더니 엔진 값이 달라짐")
    api.call("engine", "reset")
    to_solid(pg)
    return {"pass": not f, "fail": f}


# ====================================================================== K9
LAYOUT_JS = """() => {
  const sel = ['#guide-bar', '#guide-do', '#guide-part', '#check-btn', '#badge-toggle', '#check-panel', '#alarm-box', '#scene3d-hud', '#sc-drawer-toggle',
               '#scene3d-note', '#scene3d-panel', '#menu-toggle', '.look-legend', '.look-note', '#scene3d-tools'];
  const out = [];
  const vis = (e) => { const r = e.getBoundingClientRect(), cs = getComputedStyle(e); return r.width > 1 && r.height > 1 && cs.display !== 'none' && cs.visibility !== 'hidden' && !e.hidden; };
  for (const q of sel) { const e = document.querySelector(q); if (e && vis(e)) { const r = e.getBoundingClientRect(); out.push({ id: q, x: r.left, y: r.top, w: r.width, h: r.height }); } }
  document.querySelectorAll('#look-modes button, #sc-line').forEach((e, i) => { if (vis(e)) { const r = e.getBoundingClientRect(); out.push({ id: (e.id ? '#' + e.id : '#look-modes button[' + e.dataset.look + ']'), x: r.left, y: r.top, w: r.width, h: r.height }); } });
  document.querySelectorAll('.vbadge').forEach((e) => { if (vis(e) && e.style.visibility !== 'hidden') { const r = e.getBoundingClientRect(); out.push({ id: '.vbadge#' + e.dataset.id, x: r.left, y: r.top, w: r.width, h: r.height }); } });
  const de = document.documentElement;
  return { boxes: out, overflow: de.scrollWidth - de.clientWidth, innerW: innerWidth, innerH: innerHeight };
}"""
# 부모와 자식 관계는 겹침으로 세지 않는다(5G-2 N7 과 같은 계산)
NESTED = {("#guide-bar", "#guide-do"), ("#guide-bar", "#guide-part"), ("#scene3d-note", "#scene3d-panel"), ("#scene3d-note", "#scene3d-tools"),   # 아래 줄 안내는 화면 폭 전체 띠(글은 왼쪽 짧게) — 5G 이전부터 있던 설계, 5G-2 도 서랍과 비교하지 않음
         
          ("#scene3d-tools", "#look-modes button[solid]"), ("#scene3d-tools", "#look-modes button[xray]"), ("#scene3d-tools", "#look-modes button[explode]"),
          ("#scene3d-tools", "#look-modes button[heat]"), ("#scene3d-tools", "#sc-line")}


def overlaps(boxes):
    out = []
    for i, a in enumerate(boxes):
        for b in boxes[i + 1:]:
            if (a["id"], b["id"]) in NESTED or (b["id"], a["id"]) in NESTED:
                continue
            w = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            h = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if w > 0 and h > 0 and w * h > 4.0:
                out.append((a["id"], b["id"], round(w * h, 1)))
    return out


NEW_TEXT_JS = "() => ['#look-sec', '.look-legend', '.look-note', '.look-labels'].map((q) => { const e = document.querySelector(q); return e ? [...e.querySelectorAll('*')].filter((x) => !x.children.length).map((x) => x.textContent).join(' ') : ''; }).join(' ')"


@guard
def k9(rig, size, texts) -> dict:
    f, info = [], {}
    pg = open_page(rig, size)
    phone = size[0] < 700
    drawer = lambda: pg.evaluate("!document.getElementById('scene3d-tools').classList.contains('closed')")  # noqa: E731
    # A) 서랍을 연 상태: 단추 크기, 겹침, 가로 넘침
    if not drawer():
        pg.click("#sc-drawer-toggle", timeout=120_000)
        pg.wait_for_function("!document.getElementById('scene3d-tools').classList.contains('closed')", timeout=20_000)
    for m in MODES:
        pg.click(f"#look-modes [data-look={m}]", timeout=120_000)
        pg.evaluate(STEP_JS, 70)
        pg.wait_for_function("(m) => __test.scene3d().look.state().mode === m && __test.scene3d().look.settled", arg=m, timeout=20_000)
        lay = pg.evaluate(LAYOUT_JS)
        info[f"drawer_open_{m}"] = len(lay["boxes"])
        for b in lay["boxes"]:
            if b["id"].startswith("#look-modes button") or b["id"] == "#sc-line":
                if b["h"] < 39.5:
                    f.append(f"{m}: {b['id']} 높이 {b['h']:.1f} < 40")
        need = {f"#look-modes button[{x}]" for x in MODES}
        if not need <= {b["id"] for b in lay["boxes"]}:
            f.append(f"{m}: 서랍을 열었는데 방식 단추가 다 안 보임")
        if m == "explode" and "#sc-line" not in {b["id"] for b in lay["boxes"]}:
            f.append("분해도: 선화 단추가 안 보임")
        if m != "explode" and "#sc-line" in {b["id"] for b in lay["boxes"]}:
            f.append(f"{m}: 선화 단추가 보임")
        own = [b for b in lay["boxes"] if b["id"].startswith("#look-modes button") or b["id"] == "#sc-line"]
        for o in overlaps(own):
            f.append(f"{m}: 서랍 단추끼리 겹침 {o}")
        if lay["overflow"] > 0:
            f.append(f"{m}: 가로 넘침 {lay['overflow']}")
        texts.append(pg.evaluate(NEW_TEXT_JS))
    # 선화 스타일 켠 모습의 글
    pg.click("#look-modes [data-look=explode]", timeout=120_000)
    pg.click("#sc-line", timeout=120_000)
    pg.evaluate(STEP_JS, 70)
    texts.append(pg.evaluate(NEW_TEXT_JS))
    pg.click("#sc-line", timeout=120_000)
    # B) 서랍을 닫은 상태(폰은 원래 닫힘): 범례·분해 글이 다른 요소와 안 겹침
    if drawer():
        pg.click("#sc-drawer-toggle", timeout=120_000)
        pg.wait_for_function("document.getElementById('scene3d-tools').classList.contains('closed')", timeout=20_000)
    for m in ("explode", "heat"):
        pg.click(f"#look-modes [data-look={m}]", timeout=120_000) if drawer() else pg.evaluate("(m)=>__test.scene3d().look.setMode(m)", m)
        pg.evaluate(STEP_JS, 70)
        sync(pg)
        lay = pg.evaluate(LAYOUT_JS)
        ids = {b["id"] for b in lay["boxes"]}
        want = ".look-note" if m == "explode" else ".look-legend"
        if want not in ids:
            f.append(f"{m}: {want} 가 안 보임")
        for o in overlaps(lay["boxes"]):
            f.append(f"{m}(서랍 닫힘) 겹침 {o}")
        if lay["overflow"] > 0:
            f.append(f"{m}(서랍 닫힘) 가로 넘침 {lay['overflow']}")
        info[f"closed_{m}"] = len(lay["boxes"])
    # C) 부품 카드가 열린 상태에서도 범례·안내와 겹치지 않음
    pg.evaluate("(()=>{const S=__test.scene3d(); S.look.setMode('heat'); for(let i=0;i<70;i++) S.frame(1/60); S.select('tube.outer');})()")
    try:
        pg.wait_for_function("!document.getElementById('scene3d-panel').hidden", timeout=20_000)
    except Exception:  # noqa: BLE001
        f.append("heat: 부품 카드가 안 열림")
    sync(pg)
    lay = pg.evaluate(LAYOUT_JS)
    for o in overlaps(lay["boxes"]):
        f.append(f"heat+카드 겹침 {o}")
    info["heat_card"] = len(lay["boxes"])
    pg.evaluate("(()=>{const S=__test.scene3d(); S.select(null); S.look.setMode('solid');})()")
    errs = list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
    rig.close_page(pg)
    return {"pass": not f, "fail": f[:20], "info": info, "errors": errs}


@guard
def k9_text(texts) -> dict:
    bag = {}
    for t in texts:
        for w in J.latin_words(t):
            if not J.allowed(w):
                bag[w] = bag.get(w, 0) + 1
    return {"pass": not bag, "fail": [f"허용 목록 밖 영어: {bag}"] if bag else []}


# ====================================================================== 본체
def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5H", "items": {}}
    it = res["items"]
    t0 = time.time()
    rig = J.Rig(args.engine)
    errs: list = []
    texts: list = []
    try:
        pg = open_page(rig, DESKTOP)
        it["K1"] = k1(pg)
        print("[진행]", "K1", "합격" if it["K1"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K2"] = k2(pg)
        print("[진행]", "K2", "합격" if it["K2"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K3"] = k3(pg)
        print("[진행]", "K3", "합격" if it["K3"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K4"] = k4(pg)
        print("[진행]", "K4", "합격" if it["K4"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K5"] = k5(pg)
        print("[진행]", "K5", "합격" if it["K5"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K6"] = k6(pg)
        print("[진행]", "K6", "합격" if it["K6"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["K7"] = k7(pg)
        print("[진행]", "K7", "합격" if it["K7"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        it["NO_ENGINE_EFFECT"] = k8(pg)
        print("[진행]", "NO_ENGINE_EFFECT", "합격" if it["NO_ENGINE_EFFECT"]["pass"] else "실패", round(time.time() - t0), "초", flush=True)
        texts.append(pg.evaluate(NEW_TEXT_JS))
        errs += list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        rig.close_page(pg)
        res9 = {}
        for nm, size in (("phone", PHONE), ("laptop", LAPTOP)):
            res9[nm] = k9(rig, size, texts)
            errs += res9[nm].get("errors", []) if isinstance(res9[nm], dict) else []
        t9 = k9_text(texts)
        it["K9"] = {"pass": all(v["pass"] for v in res9.values()) and t9["pass"],
                    "fail": [f"{k}: {x}" for k, v in res9.items() for x in v["fail"]] + t9["fail"], "sizes": res9}
    finally:
        rig.close()
    it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = out / f"verdict_5h_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:1800]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    print(BANNER)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
