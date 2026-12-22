#!/usr/bin/env python3
"""5D-1 판정: docs/phase5d_preregistration.md 의 F5(클릭 선택), F7(표시 규칙), G6(분해), G8/G11(이름표),
G10(단면), G12(시점), G14(보기 토글), 그리고 이 기능들이 엔진을 건드리지 않음.

    python tools/phase5d1_judge.py --engine bridge [--out results/phase5]

기준은 사전 등록 그대로이고 값을 본 뒤 바꾸지 않는다. 실패하면 그대로 기록한다.
부품을 클릭할 수 없으면 목록에서 빼지 않고 실패로 센다(사전 등록 1절).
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

BANNER = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."

# 사전 등록 1절의 부품 → 4C 행 대응표(시험 도구가 따로 가진 사본)
EXPECT_ROWS = {
    "heater.z1": ["main.zone.L.temp", "main.zone.L.set"],
    "heater.z2": ["main.zone.CL.temp", "main.zone.CL.set"],
    "heater.z3": ["main.zone.C.temp", "main.zone.C.set"],
    "heater.z4": ["main.zone.CU.temp", "main.zone.CU.set"],
    "heater.z5": ["main.zone.U.temp", "main.zone.U.set"],
    "tube.outer": ["main.pressure", "gas.pressure"],
    "tube.inner": ["main.pressure", "gas.pressure"],
    "manifold": ["gas.pressure", "gas.throttle", "gas.vac"],
    "sealcap": ["main.boat.pos", "main.boat.door"],
    "boat": ["main.boat.pos", "main.boat.door", "transport.boat.count"],
    "wafers": ["main.boat.pos", "main.boat.door", "transport.boat.count"],
    "shutter": ["main.boat.pos", "main.boat.door"],
    "elevator": ["main.boat.pos"],
    "robot": ["transport.robot.state", "transport.robot.move", "transport.robot.moves", "transport.robot.time"],
    "handler": ["transport.robot.state"],
    "cabinet": ["cabinet.mass", "cabinet.pressure", "cabinet.ppm", "cabinet.door", "cabinet.cylinder"],
    "pump": ["gas.pump", "gas.scrubber", "gas.leak"],
    "frame": ["utility.cooling", "utility.exhaust", "utility.n2", "utility.cda"],
    "tower": ["header.state", "header.alarm", "header.warn"],
    "emo": ["utility.emo"],                                          # 5F 에서 더한 부품(시험 목록 갱신, 기준 불변)
    "console": ["header.state", "header.alarm", "header.warn"],
    # 5G-1 에서 더한 부품(시험 목록 갱신, 기준 불변): docs/phase5g_preregistration.md
    "injector": ["gas.sih4.flow", "gas.n2.flow"],
    "tc.sheath": ["main.zone.L.temp", "main.zone.CL.temp", "main.zone.C.temp", "main.zone.CU.temp", "main.zone.U.temp"],
    "tc.box": ["main.zone.L.temp", "main.zone.CL.temp", "main.zone.C.temp", "main.zone.CU.temp", "main.zone.U.temp"],
    "heater.power": ["main.zone.L.set", "main.zone.CL.set", "main.zone.C.set", "main.zone.CU.set", "main.zone.U.set"],
    "heater.cooling": ["utility.exhaust"],
    "pedestal.motor": ["main.boat.pos", "main.boat.door"],
    "cabinet.door": ["cabinet.door"],
    "cabinet.panel": ["cabinet.cylinder", "cabinet.av", "cabinet.pressure", "utility.n2", "utility.cda", "main.sih4.flow", "main.n2.flow"],
    "trap": ["gas.pump", "gas.scrubber", "utility.cooling"],
    "throttle": ["gas.throttle"],
    "vacgauge": ["gas.pressure"],
}
HEADER_DOM = {"header.state": "st-state", "header.alarm": "st-alarm", "header.warn": "st-warn"}
# 클릭을 시도하는 시점·상태 순서(값을 보기 전에 고정). 처음으로 맞힌 조합을 쓴다.
ATTEMPTS = [
    ("all", {}), ("front", {}), ("back", {}), ("top", {}),
    ("all", {"explode": 1}), ("front", {"explode": 1}), ("back", {"explode": 1}), ("top", {"explode": 1}),
    ("all", {"section": 1}), ("front", {"section": 1}), ("back", {"section": 1}), ("top", {"section": 1}),
    ("all", {"hide": "frame"}), ("front", {"hide": "frame"}), ("all", {"hide": "frame", "explode": 1}), ("front", {"hide": "frame", "section": 1}),
    ("all", {"hide": "frame", "explode": 1, "section": 1}), ("front", {"hide": "frame", "explode": 1, "section": 1}),
]
EXPLODE_TABLE_TOL_MM = 0.5
OCCLUDERS = {"frame", "tube.outer", "heater.z1", "heater.z2", "heater.z3", "heater.z4", "heater.z5", "heater.cap"}

FIND_JS = """(id) => {
  const S = __test.scene3d(), cv = S.renderer.domElement;
  const pts = S.partSamples(id, 9);
  const c = S.partScreen(id);
  if (c) pts.sort((a, b) => Math.hypot(a.x - c.x, a.y - c.y) - Math.hypot(b.x - c.x, b.y - c.y));
  for (const p of pts) {
    const el = document.elementFromPoint(p.x, p.y);
    if (el !== cv) continue;
    if (S.pickPx(p.x, p.y) === id) return { x: p.x, y: p.y, n: pts.length };
  }
  return null;
}"""

SET_JS = """([view, o]) => {
  const S = __test.scene3d();
  S.resetAll();
  if (o.explode) S.setExplode(o.explode);
  if (o.section) S.setSection(o.section);
  if (o.hide) S.setHidden(o.hide, true);
  S.goView(view, true);
  return true;
}"""

MATS_JS = """() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true); const out = []; S.rig.traverse((o) => { if (o.name && o.name.startsWith('look-')) return; out.push(o.matrixWorld.elements.join(',')); if (o.isInstancedMesh) { out.push('i' + o.count + ':' + Array.from(o.instanceMatrix.array.slice(0, 16 * Math.min(o.count, 4))).join(',')); } }); return out.join('|'); }"""

NAMED_JS = """() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true); const out = []; S.rig.traverse((o) => { if (o.name && o.name.startsWith('look-')) return; out.push([o.name || o.type, o.parent && (o.parent.name || o.parent.type), o.matrixWorld.elements.join(',')]); }); return out; }"""


def panel_snapshot(pg) -> dict:
    return pg.evaluate("""() => {
      const pn = document.getElementById('scene3d-panel');
      if (pn.hidden) return null;
      const rows = [...pn.querySelectorAll('[data-part-row]')].map((e) => {
        const id = e.dataset.partRow; const u = pn.querySelector(`[data-part-unit="${id}"]`);
        return { id, value: e.textContent, unit: u ? u.textContent : '' };
      });
      const dims = [...pn.querySelectorAll('[data-part-dim]')].map((e) => ({ key: e.dataset.partDim, tag: e.parentElement.querySelector('.tag') ? e.parentElement.querySelector('.tag').textContent : '' }));
      return { name: pn.querySelector('[data-part-name]').dataset.partName, title: pn.querySelector('h3').textContent, desc: pn.querySelector('.desc').textContent, rows, dims, banner: (pn.querySelector('.banner') || {}).textContent || '', text: pn.innerText };
    }""")


def dom_value(pg, rid: str) -> dict | None:
    """4C 화면의 같은 행(값, 단위 문자열)."""
    if rid in HEADER_DOM:
        return {"value": pg.evaluate(f"document.getElementById('{HEADER_DOM[rid]}').textContent"), "unit": ""}
    screen = rid.split(".")[0]
    pg.evaluate(f"__test.go('{screen}')")
    return pg.evaluate("""(rid) => {
      const e = document.querySelector(`#screen [data-id="${rid}"]`);
      if (!e) return null;
      const u = e.parentElement.querySelector('span.u');
      return { value: e.textContent, unit: u && e.tagName === 'SPAN' ? u.textContent : '' };
    }""", rid)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--out", default=str(ROOT / "results" / "phase5"))
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    res: dict = {"banner": BANNER, "stage": "5D-1", "items": {}}
    it = res["items"]
    rig = J.Rig(args.engine)
    t0 = time.time()
    try:
        pg = rig.page((1600, 900))
        pg.evaluate("__test.openScene3d()")
        pg.wait_for_function("window.__test.scene3d() !== null", timeout=180_000)
        pg.wait_for_timeout(800)
        pg.evaluate("__test.scene3d().stop()")
        # 실제 엔진 상태를 조금 만든다: 제품·더미 FOUP 두 개를 올려 FOUP 행이 비지 않게 한다.
        pg.evaluate("__test.act('foup.place', {kind:'product'})")
        pg.evaluate("__test.act('foup.place', {kind:'dummy'})")
        pg.evaluate("__test.advance(40)")
        pg.evaluate("__test.sceneSync()")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0); S.render();})()")
        pg.evaluate("__test.go('main')")
        eng0 = pg.evaluate("({ss: null, int: __test.internals({})})")
        ss0 = pg.evaluate("__test.call('engine','scene_state')")
        spec_parts = pg.evaluate("__test.scene3d().spec.parts.map(p => ({id:p.id, name:p.name, desc:p.desc}))")
        foups = [c["id"] for c in ss0["carriers"] if c["state"] != "AWAY"]
        ids = [p["id"] for p in spec_parts] + [f"foup.{c}" for c in foups]
        res["setup"] = {"parts": len(spec_parts), "foups": foups, "t": ss0["t"]}
        init_mats = pg.evaluate(MATS_JS)
        init_pos = pg.evaluate("__test.scene3d().partPositions()")
        init_named = pg.evaluate(NAMED_JS)   # 5F 진단용
        home = pg.evaluate("(()=>{const S=__test.scene3d(); return {p:S.camera.position.toArray(), t:S.controls.target.toArray()};})()")

        # ------------------------------------------------------------ F5 / F7(패널)
        f5, rows_checked, clicked = [], 0, []
        f7_dims, f7_banner, f7_text = [], [], []
        for pid in ids:
            found, used = None, None
            if pid == "wafers":  # 지금 엔진 상태에는 보트에 웨이퍼가 없어서, 5B 와 같이 고정 미리 보기 상태(보트에 웨이퍼 있음)로 클릭한다
                pg.evaluate("(()=>{const S=__test.scene3d(); S.apply(S.previewState()); S.settle();})()")
            for view, o in ATTEMPTS:
                pg.evaluate(SET_JS, [view, o])
                found = pg.evaluate(FIND_JS, pid)
                if found:
                    used = (view, o)
                    break
            if not found:
                f5.append(f"{pid}: 어떤 시점·상태에서도 클릭으로 맞힐 수 없음")
                continue
            pg.mouse.click(found["x"], found["y"])
            if pid == "wafers":
                pass
            try:
                pg.wait_for_function("(id) => { const p = document.getElementById('scene3d-panel'); const h = p.querySelector('[data-part-name]'); return !p.hidden && h && h.dataset.partName === id; }", arg=pid, timeout=8000)
            except Exception:  # noqa: BLE001
                sel = pg.evaluate("__test.scene3d().selected")
                f5.append(f"{pid}: 클릭했으나 선택은 {sel!r}, 패널이 안 뜸")
                continue
            sel = pg.evaluate("__test.scene3d().selected")
            if sel != pid:
                f5.append(f"{pid}: 선택된 식별자 {sel!r}")
                continue
            snap = panel_snapshot(pg)
            clicked.append({"id": pid, "view": used[0], "state": used[1], "at": [round(found["x"]), round(found["y"])]})
            # 행 목록이 사전 등록 대응표와 같은가
            got = [r["id"] for r in snap["rows"]]
            if pid in EXPECT_ROWS:
                exp = EXPECT_ROWS[pid]
            elif pid.startswith("foup."):
                exp = [f"transport.carrier.{pid[5:]}.count"]
            else:  # loadport / opener / stocker: 해당 FOUP 의 웨이퍼 장수 행, 없으면 이송기 상태 행
                kinds = {"loadport.1": ("PORT", 0), "loadport.2": ("PORT", 1), "opener": ("DOCKED", None), "opener.door": ("DOCKED", None), "stocker": ("STOCK", None)}[pid]
                sts = ("DOCKED", "OPEN") if kinds[0] == "DOCKED" else (kinds[0],)
                cs = sorted([c for c in ss0["carriers"] if c["state"] in sts], key=lambda c: c["order"])
                if kinds[1] is not None:
                    cs = cs[kinds[1]:kinds[1] + 1]
                exp = [f"transport.carrier.{c['id']}.count" for c in cs] or ["transport.robot.state"]
            if got != exp:
                f5.append(f"{pid}: 패널 행 {got} ≠ 사전 등록 대응표 {exp}")
            for r in snap["rows"]:
                rows_checked += 1
                d = dom_value(pg, r["id"])
                if d is None:
                    f5.append(f"{pid}/{r['id']}: 4C 화면에 이 행이 없음")
                elif d["value"] != r["value"] or d["unit"] != r["unit"]:
                    f5.append(f"{pid}/{r['id']}: 패널 {r['value']!r} {r['unit']!r} ≠ 4C {d['value']!r} {d['unit']!r}")
            # F7: 패널 치수 표시, 맨 위 문구
            for d in snap["dims"]:
                if not (d["tag"].startswith("[가정]") or d["tag"].startswith("[자료]")):
                    f7_dims.append(f"{pid}/{d['key']}: 표시 {d['tag']!r}")
            if BANNER not in snap["banner"]:
                f7_banner.append(f"{pid}: 패널 맨 아래 문구 없음")
            f7_text.append(snap["text"])
            if not snap["desc"].strip():
                f5.append(f"{pid}: 설명이 비어 있음")
            pg.evaluate("__test.go('main')")
            if pid == "wafers":
                pg.evaluate("__test.sceneSync()")
                pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0);})()")
        it["F5"] = {"pass": not f5 and len(clicked) >= 15, "clicked": len(clicked), "tried": len(ids), "rows_checked": rows_checked, "fail": f5, "detail": clicked}

        # ------------------------------------------------------------ F7 표시 규칙
        pg.evaluate("__test.scene3d().resetAll()")
        pg.evaluate("__test.scene3d().setLabels(true)")
        pg.evaluate("__test.scene3d().select('heater.z3')")
        pg.wait_for_function("document.querySelector('#scene3d-panel [data-part-name]') && document.querySelector('#scene3d-panel [data-part-name]').dataset.partName === 'heater.z3'", timeout=8000)
        pg.evaluate("(()=>{const S=__test.scene3d(); S.frame(0);})()")
        overlay_text = pg.evaluate("document.getElementById('scene3d').innerText")
        header_text = pg.evaluate("document.querySelector('header').innerText")
        bag: dict = {}
        for tag, txt in (("겹침", overlay_text), ("머리말", header_text)):
            for w in J.latin_words(txt):
                bag.setdefault(w, []).append(tag)
        for i, txt in enumerate(f7_text):
            for w in J.latin_words(txt):
                bag.setdefault(w, []).append(f"패널{i}")
        bad = {w: v[:2] for w, v in bag.items() if not J.allowed(w)}
        f7 = []
        if bad:
            f7.append(f"허용 목록 밖 라틴 단어: {bad}")
        f7 += f7_dims + f7_banner
        note = pg.evaluate("document.getElementById('scene3d-note').innerText")
        if BANNER not in note:
            f7.append("장면 아래 문구에 맨 위 문구가 없음")
        # 맨 위 문구: 머리말 밑 또는 장면 문구에 항상 있어야 한다
        it["F7"] = {"pass": not f7, "fail": f7, "words_checked": len(bag)}
        pg.evaluate("__test.scene3d().setLabels(false)")

        # ------------------------------------------------------------ G10 단면
        g10: list = []
        pg.evaluate("(()=>{const S=__test.scene3d(); S.apply(S.previewState()); S.settle();})()")  # 보트에 웨이퍼가 있는 고정 상태에서 가려짐을 본다
        pg.evaluate("__test.scene3d().resetAll()")
        pg.evaluate("__test.scene3d().goView('all', true)")
        m10 = pg.evaluate(MATS_JS)
        s0 = pg.evaluate("__test.scene3d().sectionInfo()")
        if s0["enabled"]:
            g10.append("0 % 인데 자르는 면이 켜져 있음")
        # 가려짐: 보트 중심 쪽으로 쏜 광선이 처음 맞히는 부품
        occl = """() => { const S = __test.scene3d(); const b = S.partBox('boat'); S.camera.updateMatrixWorld(); const c = new S.THREE.Vector3(); b.getCenter(c); c.project(S.camera); return S.pickNDC(c.x, c.y); }"""
        first0 = pg.evaluate(occl)
        pg.evaluate("__test.scene3d().setSection(0.5)")
        pg.evaluate("__test.scene3d().setSection(1)")
        s1 = pg.evaluate("__test.scene3d().sectionInfo()")
        first1 = pg.evaluate(occl)
        if not s1["enabled"] or s1["value"] != 1:
            g10.append("100 % 인데 자르는 면이 안 켜짐")
        if first1 in OCCLUDERS or first1 is None:
            g10.append(f"100 % 에서 보트 쪽 광선이 처음 맞히는 부품 {first1!r} (외장·반응관·히터면 안 됨)")
        # 강화(4번째 실행 뒤 추가): 앞에서 보면 외장 앞면이 열려 있어 0 % 에서도 가려지지 않으므로, 위에서 본 시점에서도 확인한다.
        pg.evaluate("(()=>{const S=__test.scene3d(); S.setSection(0); S.goView('top', true);})()")
        top0 = pg.evaluate(occl)
        pg.evaluate("__test.scene3d().setSection(1)")
        top1 = pg.evaluate(occl)
        if top0 not in OCCLUDERS:
            g10.append(f"위에서 본 0 % 에서 보트 쪽 광선이 처음 맞히는 부품 {top0!r}: 가려지지 않아 단면 효과를 보일 수 없음")
        if top1 in OCCLUDERS or top1 is None:
            g10.append(f"위에서 본 100 % 에서 보트 쪽 광선이 처음 맞히는 부품 {top1!r} (외장·반응관·히터면 안 됨)")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.goView('all', true);})()")
        # 단면을 여러 값으로 바꿔도 변환 행렬은 그대로, 0 으로 돌리면 면이 꺼짐
        mats_mid = pg.evaluate(MATS_JS)
        pg.evaluate("__test.scene3d().setSection(0)")
        s2 = pg.evaluate("__test.scene3d().sectionInfo()")
        mats_back = pg.evaluate(MATS_JS)
        if s2["enabled"]:
            g10.append("0 % 로 돌렸는데 자르는 면이 안 꺼짐")
        if mats_back != m10 or mats_mid != m10:
            g10.append("단면을 움직인 뒤 부품 변환 행렬이 처음과 다름")
        it["G10"] = {"pass": not g10, "fail": g10, "first_hit_0": first0, "first_hit_100": first1, "top_first_hit_0": top0, "top_first_hit_100": top1, "cut_parts": s1["cutParts"], "materials": s1["materials"]}

        pg.evaluate("__test.sceneSync()")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.settle(); S.frame(0);})()")
        # ------------------------------------------------------------ G6 분해
        g6: list = []
        tab = pg.evaluate("__test.scene3d().explodeTable")
        pg.evaluate("__test.scene3d().setExplode(1)")
        for pid_, v in tab.items():
            off = pg.evaluate("(id) => __test.scene3d().explodeOffset(id)", pid_)
            if off is None:
                g6.append(f"{pid_}: 부품이 없음")
                continue
            err = max(abs(off[i] - v[i]) for i in range(3))
            if err > EXPLODE_TABLE_TOL_MM:
                g6.append(f"{pid_}: 이동 {off} ≠ 표 {v}")
        pg.evaluate("__test.scene3d().setExplode(0.5)")
        off = pg.evaluate("(id) => __test.scene3d().explodeOffset(id)", "tube.outer")
        if abs(off[1] - tab["tube.outer"][1] * 0.5) > EXPLODE_TABLE_TOL_MM:
            g6.append(f"50 % 에서 tube.outer 이동 {off}")
        pg.evaluate("__test.scene3d().setExplode(0)")
        pos_back = pg.evaluate("__test.scene3d().partPositions()")
        if json.dumps(pos_back, sort_keys=True) != json.dumps(init_pos, sort_keys=True) or pg.evaluate(MATS_JS) != init_mats:
            diff = [k for k in init_pos if init_pos[k] != pos_back.get(k)][:4]   # 5F: 진단용 — 어느 부품이 달라졌는지 기록(판정 기준은 그대로)
            g6.append("0 으로 되돌렸는데 부품 위치가 처음과 비트까지 같지 않음" + (f" (달라진 부품 {diff})" if diff else " (변환 행렬만 다름: " + str([(a[0], a[1]) for a, b in zip(init_named, pg.evaluate(NAMED_JS)) if a[2] != b[2]][:6]) + ")"))
        it["G6"] = {"pass": not g6, "fail": g6, "parts": len(tab)}

        # ------------------------------------------------------------ G12 시점
        g12: list = []
        det = {}
        for name in ("all", "front", "back", "top"):
            pg.evaluate("__test.scene3d().goView('home', true)")
            trace = pg.evaluate("""(name) => { const S = __test.scene3d(); const start = S.camera.position.clone(); const tr = []; S.goView(name); let n = 0; while (S.viewMoving() && n < 200) { S.frame(1/30); tr.push(S.camera.position.toArray()); n++; } return { tr, end: S.camera.position.toArray(), tgt: S.controls.target.toArray(), want: S.views[name].pos.toArray(), wantT: S.views[name].tgt.toArray(), start: start.toArray() }; }""", name)
            d = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) ** 0.5  # noqa: E731
            if d(trace["end"], trace["want"]) * 1000 > 1.0 or d(trace["tgt"], trace["wantT"]) * 1000 > 1.0:
                g12.append(f"{name}: 끝 시점이 표와 다름")
            tot = d(trace["start"], trace["want"])
            prev, maxstep = trace["start"], 0.0
            for p in trace["tr"]:
                maxstep = max(maxstep, d(p, prev)); prev = p
            if name != "all":
                if len(trace["tr"]) < 5:
                    g12.append(f"{name}: 중간 프레임 {len(trace['tr'])}개(부드럽지 않음)")
                if tot > 0 and maxstep > 0.4 * tot:
                    g12.append(f"{name}: 한 프레임에 전체의 {maxstep / tot:.0%} 이동")
            # 장비 외장 전체가 화면 안에 들어오는가
            inside = pg.evaluate("""() => { const S = __test.scene3d(); S.rig.updateMatrixWorld(true); const b = S.partBox('frame'); let ok = true, mx = 0; for (const x of [b.min.x, b.max.x]) for (const y of [b.min.y, b.max.y]) for (const z of [b.min.z, b.max.z]) { const v = new S.THREE.Vector3(x, y, z).project(S.camera); mx = Math.max(mx, Math.abs(v.x), Math.abs(v.y)); if (v.z > 1) ok = false; } return { ok, mx }; }""")
            if not inside["ok"] or inside["mx"] > 1.0:
                g12.append(f"{name}: 외장이 화면 밖으로 나감(최대 {inside['mx']:.2f})")
            det[name] = {"frames": len(trace["tr"]), "max_step_frac": (maxstep / tot) if tot else None, "frame_extent": inside["mx"]}
        pg.evaluate("__test.scene3d().goView('top', true)")
        pg.evaluate("__test.scene3d().goView('home')")
        pg.evaluate("(()=>{const S=__test.scene3d(); let n=0; while(S.viewMoving()&&n<200){S.frame(1/30);n++;}})()")
        back = pg.evaluate("(()=>{const S=__test.scene3d(); return {p:S.camera.position.toArray(), t:S.controls.target.toArray()};})()")
        if max(abs(a - b) for a, b in zip(back["p"] + back["t"], home["p"] + home["t"])) > 1e-9:
            g12.append("처음 시점으로 되돌렸는데 처음 값과 1e-9 넘게 다름")
        # 버튼이 실제로 있고 눌린다
        for b in ("all", "front", "back", "top", "home"):
            if pg.evaluate(f"document.querySelector('#scene3d-tools [data-view=\"{b}\"]') === null"):
                g12.append(f"버튼 {b} 없음")
        pg.click('#scene3d-tools [data-view="back"]')
        moving = pg.evaluate("__test.scene3d().viewMoving()")
        if not moving:
            g12.append("후면 버튼을 눌렀는데 시점이 움직이지 않음")
        pg.evaluate("(()=>{const S=__test.scene3d(); let n=0; while(S.viewMoving()&&n<200){S.frame(1/30);n++;}})()")
        pg.click("#sc-home")
        pg.evaluate("(()=>{const S=__test.scene3d(); let n=0; while(S.viewMoving()&&n<200){S.frame(1/30);n++;}})()")
        it["G12"] = {"pass": not g12, "fail": g12, "detail": det}

        # ------------------------------------------------------------ G14 보기 토글 / G8·G11 이름표
        g14: list = []
        need = ["#sc-hide-frame", "#sc-labels", "#sc-reset", "#sc-home"]
        for sel in need:
            if pg.evaluate(f"document.querySelector('{sel}') === null"):
                g14.append(f"버튼 {sel} 없음")
        pg.click("#sc-hide-frame")
        v1 = pg.evaluate("(()=>{const S=__test.scene3d(); return {vis: S.parts.get('frame').visible, hid: [...S.hidden]};})()")
        if v1["vis"] or "frame" not in v1["hid"]:
            g14.append("외장 숨김 버튼이 외장을 숨기지 않음")
        pg.click("#sc-hide-frame")
        v2 = pg.evaluate("__test.scene3d().parts.get('frame').visible")
        if not v2:
            g14.append("외장 숨김을 다시 누르면 보여야 함")
        pg.click("#sc-labels")
        l1 = pg.evaluate("__test.scene3d().labelsOn")
        pg.click("#sc-labels")
        l2 = pg.evaluate("__test.scene3d().labelsOn")
        if not l1 or l2:
            g14.append("이름표 버튼이 켜고 끄지 못함")
        # 키 L
        g8: list = []
        pg.evaluate("__test.scene3d().resetAll()")
        pg.evaluate("document.activeElement && document.activeElement.blur()")
        pg.keyboard.press("l")
        kon = pg.evaluate("__test.scene3d().labelsOn")
        if not kon:
            g8.append("L 키가 이름표를 켜지 못함")
        pg.evaluate("(()=>{const S=__test.scene3d(); S.frame(0);})()")
        texts = pg.evaluate("__test.scene3d().labelTexts()")
        names = {p["name"] for p in spec_parts}
        shown = pg.evaluate("[...document.querySelectorAll('#scene3d-view .scene-label')].filter(e => e.style.display === 'block').map(e => e.textContent)")
        if len(shown) < 15:
            g8.append(f"보이는 이름표 {len(shown)}개 < 15")
        extra = [t for t in shown if t not in names]
        if extra:
            g8.append(f"부품 이름 목록에 없는 이름표 {extra}")
        lines = pg.evaluate("document.querySelectorAll('#scene3d-view .scene-leaders line[visibility=\"visible\"]').length")
        if lines < len(shown):
            g8.append(f"설명선 {lines}개 < 이름표 {len(shown)}개")
        pg.keyboard.press("l")
        if pg.evaluate("__test.scene3d().labelsOn"):
            g8.append("L 키를 다시 누르면 꺼져야 함")
        # 모두 처음으로
        pg.evaluate("(()=>{const S=__test.scene3d(); S.setSection(0.7); S.setExplode(0.6); S.setHidden('frame', true); S.setLabels(true); S.goView('top', true); S.select('boat');})()")
        pg.click("#sc-reset")
        vs = pg.evaluate("(()=>{const S=__test.scene3d(); return {st:S.viewState(), p:S.camera.position.toArray(), t:S.controls.target.toArray(), pos:S.partPositions()};})()")
        st = vs["st"]
        if st["section"] != 0 or st["explode"] != 0 or st["hidden"] or st["labels"] or st["selected"]:
            g14.append(f"모두 처음으로 뒤 상태가 처음과 다름 {st}")
        if max(abs(a - b) for a, b in zip(vs["p"] + vs["t"], home["p"] + home["t"])) > 1e-9:
            g14.append("모두 처음으로 뒤 시점이 처음과 다름")
        if json.dumps(vs["pos"], sort_keys=True) != json.dumps(init_pos, sort_keys=True):
            g14.append("모두 처음으로 뒤 부품 위치가 처음과 다름")
        it["G14"] = {"pass": not g14, "fail": g14}
        it["G8_G11"] = {"pass": not g8, "fail": g8, "labels_shown": len(shown)}

        # ------------------------------------------------------------ 엔진 무영향
        eng1 = pg.evaluate("({int: __test.internals({})})")
        ss1 = pg.evaluate("__test.call('engine','scene_state')")
        same = json.dumps(eng0["int"], sort_keys=True, default=str) == json.dumps(eng1["int"], sort_keys=True, default=str) and json.dumps(ss0, sort_keys=True) == json.dumps(ss1, sort_keys=True)
        it["NO_ENGINE_EFFECT"] = {"pass": same, "t0": ss0["t"], "t1": ss1["t"]}

        # ------------------------------------------------------------ 화면 오류
        errs = list(pg.errors) + [m for m in pg.console_log if m.startswith("error")]
        it["ERRORS"] = {"pass": not errs, "errors": errs[:10]}
    finally:
        rig.close()

    res["seconds"] = round(time.time() - t0, 1)
    ok = all(v["pass"] for v in it.values())
    res["pass"] = ok
    path = Path(args.out) / f"verdict_5d1_{args.engine}.json"
    path.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
    for k, v in it.items():
        print(f"[{k}] {'합격' if v['pass'] else '실패'}", ("" if v["pass"] else json.dumps(v.get("fail", v), ensure_ascii=False)[:600]))
    print(("전부 합격" if ok else "실패 있음"), "→", path)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
