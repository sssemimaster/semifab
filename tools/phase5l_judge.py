#!/usr/bin/env python3
"""5L 조작 화면 판정 U1–U12. 기준은 docs/phase5l_preregistration.md 2절 그대로다.

    python tools/phase5l_judge.py --engine bridge [--only U3,U4] [--out results/phase5]

화면이 스스로 말하는 값이 아니라 파이썬이 준 자료(engine.view)와 그려진 요소를 견준다. 누르기는 진짜 마우스로 한다.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(ROOT / "tools"))

import phase4c_judge as J  # noqa: E402
from semifab.ui import api, testing  # noqa: E402

NOTICE = "2단계 조건부 완료: 독립 검증 없음. 엔진은 소진 자료에서의 일관성만 확인됨."
SIZES = [(360, 740), (390, 844), (768, 1024), (1366, 768), (1920, 1200)]
SCREENS = ["main", "physics", "transport", "temp", "gas", "cabinet", "utility", "recipe", "alarm", "trend", "result", "monitor", "auth", "analysis", "lab", "spc", "train", "library"]
MEANING = {"[미규명 가설]": "가설 =", "[문헌 외삽]": "외삽 =", "[검증된 물리식]": "물리식 ="}
RESULTS: dict = {}


def out(f, **kw):
    return {"pass": not f, "fail": f[:40], "n_fail": len(f), **kw}


def guard(fn):
    def run(*a):
        try:
            return fn(*a)
        except Exception as exc:  # noqa: BLE001
            import traceback

            return {"pass": False, "fail": [f"시험 도구 예외: {type(exc).__name__}: {str(exc)[:400]}"], "trace": traceback.format_exc()[-1800:]}

    return run


# ---------------------------------------------------------------- 상태 만들기
def engine():
    return api._engine()


def open_page(rig, size=(1366, 768), state="deposit", level=3, extra=""):
    pg = rig.page(size, query="scene=0&plant=field" + extra)
    s = engine()
    s.level, s.auto_ack = level, True
    if state in ("deposit", "alarm", "ready"):
        testing.ready(s)
    if state == "ready":
        s.advance(1)
    if state in ("deposit", "alarm"):
        assert s.act("cmd.start")["ok"]
        wait(s, lambda: s.furnace.current_step().name == "S14_DEPOSIT")
        s.advance(400)
        s.act("analysis.on")
    if state == "alarm":
        s.act("sim.inject", "pump_stop")
        s.advance(6)
    pg.evaluate("__test.refresh()")
    pg.evaluate("window.__acts=[]")
    return pg, s


def wait(s, ok, limit=40000):
    t = 0
    while not ok():
        s.advance(20)
        t += 20
        if t > limit:
            raise RuntimeError(f"{limit}초 안에 오지 않음: {s.furnace.state} {s.furnace.current_step().name} {s.active_codes()}")


def show(pg, scr):
    pg.evaluate("n=>__test.go(n)", scr)
    pg.wait_for_timeout(40)


def settle(pg, limit=240):
    """두께 계산이 끝날 때까지 기다린다. 끝나지 않으면 시험을 멈춘다(빈 화면으로 통과하지 않게)."""
    t0 = time.time()
    pg.evaluate("__test.pushDeposit()")
    while time.time() - t0 < limit:
        d = pg.evaluate("__test.depStatus()")
        if d.get("total", 0) > 0 and d["done"] >= d["total"] and not d.get("lab"):
            return
        pg.wait_for_timeout(300)
    raise RuntimeError(f"두께 계산이 {limit}초 안에 안 끝남: {d}")


def blocks(pg):
    return pg.evaluate("screenBlocks()")


def lab_done(pg):
    """공정 실험실·관리 화면을 결과가 있는 상태로."""
    settle(pg)
    for c in ("lab.tune", "spc.run"):
        pg.evaluate("c=>__test.act(c,null)", c)
        pg.wait_for_timeout(400)
        settle(pg)
    for scr in ("lab", "spc"):
        show(pg, scr)
        if not any(b["type"] == "chart" for b in blocks(pg)):
            raise RuntimeError(f"{scr} 화면에 차트가 없음: 결과가 안 나옴")


# ---------------------------------------------------------------- U1
def U1(rig):
    f, n, miss = [], 0, 0
    for st in ("idle", "deposit", "alarm"):
        pg, s = open_page(rig, state=st)
        if st == "deposit":
            lab_done(pg)
        for scr in SCREENS:
            show(pg, scr)
            bl = blocks(pg)
            dom = pg.evaluate("""() => { const o={ids:{}, text:document.getElementById('screen').textContent, inputs:{}};
              for (const e of document.querySelectorAll('#screen [data-id]')) { (o.ids[e.dataset.id] ||= []).push(e.tagName==='INPUT' ? e.value : e.textContent); }
              return o; }""")
            for b in bl:
                items = []
                if b["type"] == "kv":
                    items = [("id", r["id"], r["value"]) for r in b["rows"]] + [("text", None, r.get("unit") or "") for r in b["rows"]]
                elif b["type"] == "table":
                    for r in b["rows"]:
                        for c in r:
                            if isinstance(c, dict):
                                items.append(("text", None, c["control"]["label"]) if c.get("control") else ("id", c["id"], c["text"]))
                            elif c in MEANING:
                                items.append(("text", None, MEANING[c][:-2]))
                            else:
                                items.append(("text", None, str(c)))
                elif b["type"] == "form":
                    items = [("id", x["id"], x["value"]) for x in b["fields"]] + [("text", None, x["label"]) for x in b["fields"]] + [("text", None, e) for e in b["errors"]]
                elif b["type"] == "text":
                    items = [("text", None, x) for x in b["lines"]]
                elif b["type"] == "banner":
                    items = [("text", None, b["text"])]
                elif b["type"] == "chart":
                    items = [("text", None, b["title"])] + ([("text", None, x["name"]) for x in b["series"] if x["points"]] if len([x for x in b["series"] if x["points"]]) > 1 else [])
                elif b["type"] == "diagram":
                    items = [("text", None, x["label"]) for x in b["nodes"]]
                for kind, i, v in items:
                    n += 1
                    if (kind == "id" and str(v) not in dom["ids"].get(i, [])) or (kind == "text" and str(v) not in dom["text"]):
                        miss += 1
                        f.append(f"{st}/{scr}/{b.get('id')}: {i or ''} '{str(v)[:50]}' 없음")
        rig.close_page(pg)
    return out(f, checked=n, missing=miss)


# ---------------------------------------------------------------- U2 / U5
ASK = {"empty": {"cmd.abort", "emo.press", "pm.clean"}, "idle": {"cmd.abort", "emo.press"}, "deposit": {"cmd.abort", "emo.press", "cab.close_cylinder", "cab.close_av", "cab.open_door"}}


def controls_of(pg):
    o = []
    for b in blocks(pg):
        if b["type"] == "controls":
            o += b["items"]
        elif b["type"] == "table":
            o += [c["control"] for r in b["rows"] for c in r if isinstance(c, dict) and c.get("control")]
    return [(c["id"], c.get("arg")) for c in o if c["enabled"]]


def click_ctl(pg, scope, cid, arg):
    """그 조작의 단추를 화면 안으로 올리고 가운데를 진짜 마우스로 누른다. 가려져 있으면 실패."""
    pos = pg.evaluate("""([sc,id,arg]) => { const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
      const e=[...document.querySelectorAll(sc+' [data-control]')].find(e=>e.dataset.control===id && eq(JSON.parse(e.dataset.arg||'null'),arg??null) && !e.disabled && e.offsetWidth);
      if(!e) return null; e.scrollIntoView({block:'center',inline:'center'}); const r=e.getBoundingClientRect(), x=r.x+r.width/2, y=r.y+r.height/2, t=document.elementFromPoint(x,y);
      return {x,y,hit:!!t && e.contains(t)}; }""", [scope, cid, arg])
    if pos is None:
        return "없음"
    if not pos["hit"]:
        return "가려짐"
    pg.mouse.click(pos["x"], pos["y"])
    pg.wait_for_timeout(20)
    return None


def stub(pg):
    pg.evaluate("window.__acts=[]; act = async (c,a) => { window.__acts.push([c,a??null]); return {ok:true}; }; 1")


def dlg(pg):
    return pg.evaluate("document.getElementById('ask').open")


_U2U5: dict = {}


def u2u5(rig):
    if _U2U5:
        return _U2U5
    f2, f5, n2, asked = [], [], 0, set()
    for size in ((1366, 768), (390, 844)):
        for st in ("empty", "idle", "deposit"):   # empty: 막 켠 상태(보트가 비어야 관 세정이 켜진다)
            pg, s = open_page(rig, size, state={"idle": "ready", "empty": "idle"}.get(st, st))
            if st == "idle":   # 대기 상태(런을 돌지 않음)
                pg.evaluate("__test.refresh()")
            stub(pg)
            tag = f"{size[0]}/{st}"
            for scr in SCREENS:
                show(pg, scr)
                todo = [("#screen", *c) for c in controls_of(pg)]
                if scr == "main":
                    todo += [("#dock", c["id"], c.get("arg")) for c in pg.evaluate("ui.commands") if c["enabled"]]
                    todo += [("#hb", "sim.speed", v) for v in pg.evaluate("ui.header.sim.speeds")] + [("#hb", "sim.pause", None)]
                for scope, cid, arg in todo:
                    n2 += 1
                    pg.evaluate("window.__acts=[]")
                    e = click_ctl(pg, scope, cid, arg)
                    if e:
                        f2.append(f"{tag}/{scr}: {cid} {json.dumps(arg, ensure_ascii=False)} {e}")
                        continue
                    want_ask = cid in ASK[st]
                    if dlg(pg) != want_ask:
                        f5.append(f"{tag}/{scr}: {cid} 확인 묻기 {dlg(pg)} (기대 {want_ask})")
                    if dlg(pg):
                        asked.add((st, cid))
                        pg.keyboard.press("Escape")
                        pg.wait_for_timeout(20)
                        if pg.evaluate("__acts.length") or dlg(pg):
                            f5.append(f"{tag}: {cid} 취소했는데 조작이 감")
                        click_ctl(pg, scope, cid, arg)
                        pg.locator('#ask button[value="no"]').click()
                        if pg.evaluate("__acts.length"):
                            f5.append(f"{tag}: {cid} 아니오를 눌렀는데 조작이 감")
                        click_ctl(pg, scope, cid, arg)
                        pg.locator('#ask button[value="yes"]').click()
                        pg.wait_for_timeout(30)
                    got = pg.evaluate("__acts")
                    if got != [[cid, arg]]:
                        f2.append(f"{tag}/{scr}: {cid} {arg} → 실제 호출 {got}")
                # 입력 칸: 숫자 입력, 슬라이더, ± 단추
                if scr == "recipe":
                    for b in blocks(pg):
                        for x in b.get("fields", []) if b["type"] == "form" else []:
                            if not x["editable"]:
                                continue
                            sel = f'[id="{x["id"]}"]'
                            for how in ("칸", "+", "−", "슬라이더"):
                                n2 += 1
                                pg.evaluate("window.__acts=[]")
                                before = float(pg.input_value(sel))
                                if how == "칸":
                                    v = min(x["max"], before + 1)
                                    pg.fill(sel, str(v))
                                    pg.press(sel, "Tab")
                                elif how == "슬라이더":
                                    r = pg.locator(f'input[type=range][data-for="{x["id"]}"]')
                                    r.focus()
                                    r.press("ArrowRight")
                                else:
                                    pg.locator(f'button[data-for="{x["id"]}"]').nth(1 if how == "+" else 0).click()
                                pg.wait_for_timeout(20)
                                got = pg.evaluate("__acts")
                                if len(got) != 1 or got[0][0] != x["control"] or got[0][1].get("field") != x["arg"]["field"] or got[0][1].get("zone") != x["arg"].get("zone"):
                                    f2.append(f"{tag}/recipe {x['id']} {how}: {got}")
                                elif how in "+−" and (float(got[0][1]["value"]) - before) * (1 if how == "+" else -1) <= 0:
                                    f2.append(f"{tag}/recipe {x['id']} {how}: {before} → {got[0][1]['value']}")
            # 시뮬레이터 설정과 화면 이동
            if size[0] < 760:
                pg.locator('[data-tab="menu"]').click()
            pg.locator("#sim-toggle").click()
            pg.wait_for_timeout(60)
            h = pg.evaluate("ui.header.sim")
            for cid, arg in [("sim.autoack", None)] + [("sim.clear" if x["active"] else "sim.inject", x["name"]) for x in h["faults"]]:
                n2 += 1
                pg.evaluate("window.__acts=[]")
                e = click_ctl(pg, "#sim", cid, arg)
                if e or pg.evaluate("__acts") != [[cid, arg]]:
                    f2.append(f"{tag}/설정: {cid} {arg} {e or pg.evaluate('__acts')}")
            pg.locator("#sim-close").click()
            for x in pg.evaluate("ui.nav"):
                n2 += 1
                if size[0] < 760 and not pg.evaluate("document.body.classList.contains('menu-open')"):
                    pg.locator('[data-tab="menu"]').click()
                pg.locator(f'#nav [data-screen="{x["screen"]}"]').click()
                pg.wait_for_function("n=>screen===n", arg=x["screen"], timeout=20000)
                pg.wait_for_timeout(30)
            if pg.errors:
                f2.append(f"{tag} 페이지 오류 {pg.errors[:2]}")
            rig.close_page(pg)
    want = {(st, c) for st in ASK for c in ASK[st]}
    for x in sorted(want - asked):
        f5.append(f"묻는지 시험하지 못함 {x}")
    _U2U5.update({"U2": out(f2, checked=n2), "U5": out(f5, asked=sorted(f"{a}/{b}" for a, b in asked))})
    return _U2U5


def U2(rig):
    return u2u5(rig)["U2"]


def U5(rig):
    return u2u5(rig)["U5"]


# ---------------------------------------------------------------- U3 / U4 / U9
SCAN = r"""(minBtn) => {
  const o={over:[],small:[],tiny:[],low:[],minBtn:1e9,minFont:1e9,minCR:1e9,nText:0};
  const cv=document.createElement('canvas'); cv.width=cv.height=1; const cx=cv.getContext('2d',{willReadFrequently:true}); const memo=new Map();
  const rgba=(c)=>{ if(memo.has(c)) return memo.get(c); cx.clearRect(0,0,1,1); cx.fillStyle=c; cx.fillRect(0,0,1,1); const d=cx.getImageData(0,0,1,1).data, v=[d[0],d[1],d[2],d[3]/255]; memo.set(c,v); return v; };
  const over=(a,b)=>[0,1,2].map(i=>a[i]*a[3]+b[i]*(1-a[3])).concat(1);
  const lum=(c)=>{ const f=c.slice(0,3).map(v=>{v/=255; return v<=0.03928?v/12.92:((v+0.055)/1.055)**2.4;}); return 0.2126*f[0]+0.7152*f[1]+0.0722*f[2]; };
  const bgOf=(e)=>{ const st=[]; for(let n=e;n;n=n.parentElement){ const s=getComputedStyle(n), c=rgba(s.backgroundColor); if(c[3]>0){ st.push(c); if(c[3]>=0.999) break; } } let b=[255,255,255,1]; for(const c of st.reverse()) b=over(c,b); return b; };
  const vis=(e)=>{ for(let n=e;n;n=n.parentElement){ const s=getComputedStyle(n); if(s.display==='none'||s.visibility==='hidden'||n.hidden) return false; } const r=e.getBoundingClientRect(); return r.width>0&&r.height>0; };
  const W=innerWidth, name=(e)=>(e.id||e.dataset?.id||e.className?.baseVal||e.className||e.tagName)+':'+(e.textContent||'').trim().slice(0,24);
  if(document.documentElement.scrollWidth>W) o.over.push('문서 '+document.documentElement.scrollWidth);
  const sc=document.getElementById('screen'); if(sc.scrollWidth>sc.clientWidth) o.over.push('화면 '+sc.scrollWidth+'>'+sc.clientWidth);
  const dialog=document.querySelector('dialog[open]'), off=(e)=>{ const m=e.closest('#menu'); return m && m.getBoundingClientRect().right<=1; };
  for(const e of document.querySelectorAll('button,input,summary,select')){ if(!vis(e)||off(e)||e.type==='range'&&false) continue; if(e.closest('#scene3d')&&!document.body.classList.contains('scene-open')) continue; const r=e.getBoundingClientRect(), h=e.closest('.emo')?Math.min(r.width,r.height):r.height; o.minBtn=Math.min(o.minBtn,h); if(h<minBtn-0.01) o.small.push(name(e)+' '+h.toFixed(1)); if((r.left<-0.5||r.right>W+0.5)&&!e.closest('.tw,#cmdbar,#sim')) o.over.push('단추 '+name(e)); if(e.scrollWidth>e.clientWidth+1&&e.tagName==='BUTTON') o.over.push('단추 글자 '+name(e)); }
  const tw=document.createTreeWalker(document.body,NodeFilter.SHOW_TEXT);
  while(tw.nextNode()){ const t=tw.currentNode, e=t.parentElement; if(!t.nodeValue.trim()||!e||e.closest('script,style,template')||off(e)||!vis(e)) continue;
    if(e.closest('#scene3d')&&!document.body.classList.contains('scene-open')) continue; if(e.closest('#scene3d canvas,.sc-label,.sc-tag')) continue;
    const s=getComputedStyle(e), svg=e.closest('svg'); let k=1; if(svg&&e.getScreenCTM){ const m=e.getScreenCTM(); k=Math.hypot(m.a,m.b); }
    const px=parseFloat(s.fontSize)*k, dis=e.closest('button:disabled,input:disabled'); o.nText++; o.minFont=Math.min(o.minFont,px); if(px<10.995) o.tiny.push(name(e)+' '+px.toFixed(1));
    const rg=document.createRange(); rg.selectNodeContents(t); const r=rg.getBoundingClientRect(); if((r.right>W+1||r.left<-1)&&!e.closest('.tw,#cmdbar,#sim,#hs')) o.over.push('글자 '+name(e));
    if(e.closest('.val')&&!svg){ const q=e.closest('.val').getBoundingClientRect(); if(r.right>q.right+1||r.left<q.left-1) o.over.push('값 넘침 '+name(e)); }
    if(dis) continue; const bg=bgOf(e), fg=over(rgba(svg?s.fill:s.color),bg), a=lum(fg), b=lum(bg), cr=(Math.max(a,b)+0.05)/(Math.min(a,b)+0.05), big=px>=24||(px>=18.66&&parseInt(s.fontWeight)>=700); o.minCR=Math.min(o.minCR,cr); if(cr<(big?3:4.5)-0.005) o.low.push(name(e)+' '+cr.toFixed(2)); }
  return o; }"""

_SCAN: dict = {}


def scan_all(rig):
    if _SCAN:
        return _SCAN
    f3, f4, f9, npage, ntext = [], [], [], 0, 0
    lo = {"단추_폰": 1e9, "단추_그밖": 1e9, "글자": 1e9, "대비": 1e9}
    nconf = 0

    def check(pg, size, tag, contrast=True):
        nonlocal npage, ntext
        phone = size[0] <= 760
        o = pg.evaluate(SCAN, 44 if phone else 32)
        npage += 1
        ntext += o["nText"]
        k = "단추_폰" if phone else "단추_그밖"
        lo[k], lo["글자"], lo["대비"] = min(lo[k], o["minBtn"]), min(lo["글자"], o["minFont"]), min(lo["대비"], o["minCR"])
        f3.extend(f"{tag}: 넘침 {x}" for x in o["over"][:4])
        f3.extend(f"{tag}: 단추 {x}px" for x in o["small"][:4])
        f3.extend(f"{tag}: 글자 {x}px" for x in o["tiny"][:4])
        f4.extend(f"{tag}: {x}" for x in o["low"][:4])

    for st in ("idle", "deposit", "alarm"):
        for size in SIZES if st != "alarm" else (SIZES[1], SIZES[3]):
            pg, s = open_page(rig, size, state=st)
            if st == "deposit" and size in ((390, 844), (1366, 768)):
                lab_done(pg)
            for theme in ("light", "dark"):
                pg.evaluate("d=>HMI.setTheme(d)", theme == "dark")
                for scr in SCREENS:
                    show(pg, scr)
                    tag = f"{st}/{size[0]}/{theme}/{scr}"
                    check(pg, size, tag)
                    nt = pg.evaluate("""() => { const e=document.getElementById('notice'), r=e.getBoundingClientRect(), t=document.elementFromPoint(r.x+r.width/2,r.y+r.height/2); return [e.textContent, r.height>0&&r.top>=0, e.contains(t)]; }""")
                    if nt != [NOTICE, True, True]:
                        f9.append(f"{tag}: 문구 {nt}")
                    if theme == "dark":
                        continue
                    need, lg = set(), pg.evaluate("(document.querySelector('.lgconf')||{textContent:''}).textContent")
                    for b in blocks(pg):
                        if b["type"] == "kv":
                            for r in b["rows"]:
                                if r.get("conf"):
                                    nconf += 1
                                    need.add(r["conf"])
                                    ok = pg.evaluate("""([id,c]) => [...document.querySelectorAll(`#screen [data-id="${id}"]`)].some(e=>{const p=e.closest('.v,.val,.q'); const k=p&&p.querySelector('[data-conf]'); return k&&k.title.includes(c)&&k.offsetWidth>0;})""", [r["id"], r["conf"]])
                                    if not ok:
                                        f9.append(f"{tag}: {r['id']} 확신도 표시 없음")
                        elif b["type"] == "chart" and b.get("conf"):
                            nconf += 1
                            need.add(b["conf"])
                            if not pg.evaluate("""([id,c]) => { const s=document.querySelector(`#screen section[data-id="${id}"] h3 [data-conf]`); return !!s&&s.title.includes(c); }""", [b["id"], b["conf"]]):
                                f9.append(f"{tag}: 차트 {b['id']} 확신도 표시 없음")
                        elif b["type"] == "table":
                            need |= {c for r in b["rows"] for c in r if isinstance(c, str) and c in MEANING}
                    for c in need:
                        if c in MEANING and MEANING[c] not in lg:
                            f9.append(f"{tag}: {c} 뜻풀이 없음")
                # 겹쳐 뜨는 것들: 메뉴, 설정 판, 묻는 창
                show(pg, "main")
                if size[0] <= 760:
                    pg.locator('[data-tab="menu"]').click()
                    pg.wait_for_timeout(350)
                    check(pg, size, f"{st}/{size[0]}/{theme}/메뉴")
                    pg.keyboard.press("Escape")
                    pg.wait_for_timeout(350)
                pg.evaluate("document.getElementById('sim-toggle').click()")
                pg.wait_for_timeout(60)
                check(pg, size, f"{st}/{size[0]}/{theme}/설정")
                pg.locator("#sim-close").click()
                show(pg, "utility")
                pg.locator('[data-control="emo.press"]').click()
                pg.wait_for_timeout(60)
                check(pg, size, f"{st}/{size[0]}/{theme}/묻는 창")
                pg.keyboard.press("Escape")
            if pg.errors:
                f3.append(f"{st}/{size[0]} 페이지 오류 {pg.errors[:2]}")
            rig.close_page(pg)
    kw = {"pages": npage, "texts": ntext, "min": {k: round(v, 2) for k, v in lo.items()}}
    _SCAN.update({"U3": out(f3, **kw), "U4": out(f4, **kw), "U9": out(f9, conf_values=nconf, pages=npage)})
    return _SCAN


def U3(rig):
    return scan_all(rig)["U3"]


def U4(rig):
    return scan_all(rig)["U4"]


def U9(rig):
    return scan_all(rig)["U9"]


# ---------------------------------------------------------------- U6
def U6(rig):
    def go(plant, n):
        pg = rig.page((1366, 768), query=f"scene=0&plant={plant}")
        s = engine()
        s.level, s.auto_ack = 3, True
        testing.ready(s)
        s.act("cmd.start")
        pg.evaluate("__test.refresh()")
        pg.evaluate("__test.go('trend')")
        pg.evaluate("__test.setManual(false)")
        pg.evaluate("__test.setSpeed(600)")
        pg.evaluate("""() => { window.__clk=[]; document.addEventListener('click',(e)=>{const b=e.target.closest&&e.target.closest('button'); window.__clk.push(b?[b.dataset.control||b.dataset.screen||b.id, b.dataset.arg||null]:null);},true); }""")
        pg.wait_for_timeout(800)
        t0, r0 = pg.evaluate("[ui.header.sim_t, T.renders]")
        lost = []
        for i in range(n):
            tgt = pg.evaluate("""(i) => { const l=[...document.querySelectorAll('#screen [data-control]:not(:disabled), #nav [data-screen="trend"]')].filter(e=>e.offsetWidth && !/csv|\\.log|record/.test(e.dataset.control||'')); const e=l[i%l.length], r=e.getBoundingClientRect(); return [r.x+r.width/2, r.y+r.height/2, e.dataset.control||e.dataset.screen||e.id, e.dataset.arg||null]; }""", i)
            before = pg.evaluate("__clk.length")
            pg.mouse.move(tgt[0], tgt[1])
            pg.mouse.down()
            pg.wait_for_timeout(90)
            pg.mouse.up()
            pg.wait_for_timeout(70)
            new = pg.evaluate("n=>__clk.slice(n)", before)
            if new != [[tgt[2], tgt[3]]]:
                lost.append([i, tgt[2], new])
        t1, r1 = pg.evaluate("[ui.header.sim_t, T.renders]")
        err = list(pg.errors)
        pg.evaluate("__test.setManual(true)")
        rig.close_page(pg)
        return lost, t1 - t0, r1 - r0, err

    lost, adv, ren, err = go("field", 60)
    f = [f"놓친 클릭 {x}" for x in lost]
    if adv <= 0 or ren < 20:
        f.append(f"장비가 돌지 않음: {adv} s, 갱신 {ren}번")   # 멈춘 화면이면 시험이 뜻이 없다
    f += err
    old = go("lumped", 30)   # 참고: 옛 화면(판정에 쓰지 않음)
    return out(f, clicks=60, advanced_s=adv, renders=ren, reference_old_screen={"clicks": 30, "lost": len(old[0]), "renders": old[2]})


# ---------------------------------------------------------------- U7
def nice(d):
    m = d / 10 ** math.floor(math.log10(d) + 1e-9)
    return min(abs(m - k) for k in (1, 2, 2.5, 5, 10)) < 1e-6


def label(t):
    return float(t.replace(",", ""))


def U7(rig):
    f, charts, probes = [], 0, 0
    for size in ((1366, 768), (390, 844)):
        pg, s = open_page(rig, size)
        lab_done(pg)
        for scr in SCREENS:
            show(pg, scr)
            ids = pg.evaluate("[...document.querySelectorAll('#screen svg.hc')].map(e=>e.dataset.chart)")
            src = {b["id"]: b for b in blocks(pg) if b["type"] == "chart"}
            for cid in ids:
                charts += 1
                pg.evaluate("""(id) => document.querySelector(`svg[data-chart="${CSS.escape(id)}"]`).scrollIntoView({block:'center'})""", cid)
                pg.wait_for_timeout(80)   # 스크롤이 끝난 뒤에 잰다(스크롤하면 말풍선이 닫힌다)
                d = pg.evaluate("""(id) => { const e=document.querySelector(`svg[data-chart="${CSS.escape(id)}"]`); const r=e.getBoundingClientRect(), vb=e.viewBox.baseVal;
                  const tx=[...e.querySelectorAll('text')].map(t=>[+t.getAttribute('x'),+t.getAttribute('y'),t.getAttribute('text-anchor'),t.textContent]);
                  return {r:[r.x,r.y,r.width,r.height], w:vb.width, h:vb.height, tx, pl:[...e.querySelectorAll('polyline')].map(p=>p.getAttribute('points').split(' ').map(q=>q.split(',').map(Number)))}; }""", cid)
                b = src.get(cid) or pg.evaluate("(id)=>HMI.charts.get(id).b", cid)
                ser = [x for x in b["series"] if x["points"]]
                ys = [(t[1] - 4, label(t[3])) for t in d["tx"] if t[2] == "end"]
                xs = [(t[0], t[3]) for t in d["tx"] if t[2] == "middle"][:-1]
                log = b.get("ylog")
                tr = (lambda v: math.log10(max(v, 1e-9))) if log else (lambda v: v)
                if len(ys) < 2:
                    f.append(f"{scr}/{cid}: 세로 눈금 {len(ys)}개")
                    continue
                st = [tr(ys[i + 1][1]) - tr(ys[i][1]) for i in range(len(ys) - 1)]
                if any(abs(x - st[0]) > 1e-6 * abs(st[0]) for x in st) or not (nice(st[0]) if not log else abs(st[0] - round(st[0])) < 1e-9):
                    f.append(f"{scr}/{cid}: 세로 눈금 {[y[1] for y in ys]}")
                time_ax = b["xlabel"] == "시각(s)"
                xv = [int(t.split(":")[0]) * 60 + int(t.split(":")[1]) if time_ax else label(t) for _, t in xs]
                if len(xv) > 1:
                    sx = [xv[i + 1] - xv[i] for i in range(len(xv) - 1)]
                    if not time_ax and (any(abs(q - sx[0]) > 1e-6 * abs(sx[0]) for q in sx) or not nice(sx[0])):
                        f.append(f"{scr}/{cid}: 가로 눈금 {xv}")
                    raw = pg.evaluate("(id)=>HMI.charts.get(id).xt", cid)
                    if len(raw) > 1 and not nice(raw[1] - raw[0]):
                        f.append(f"{scr}/{cid}: 가로 눈금 간격 {raw[1] - raw[0]}")
                # 눈금이 자료와 맞는지: 눈금 두 개로 만든 자로 잰 꺾은선 = 파이썬 자료
                (pa, va), (pb, vb) = ys[0], ys[-1]
                bad = 0
                for sr, pl in zip(ser, d["pl"]):
                    for (x, y), (_px, py) in zip(sr["points"], pl):
                        want = pa + (tr(y) - tr(va)) / (tr(vb) - tr(va)) * (pb - pa)
                        bad += abs(want - py) > 0.6 + 0.0005 * abs(pb - pa)
                if bad:
                    f.append(f"{scr}/{cid}: 눈금과 어긋난 점 {bad}개")
                # 짚기
                sc = d["r"][2] / d["w"]
                lim = {"상한", "하한", "가운데"}
                main = next((i for i, x in enumerate(ser) if x["name"] not in lim), 0)
                pts = d["pl"][main]
                for k in range(5):
                    j = min(len(pts) - 1, round((k + 0.5) / 5 * (len(pts) - 1)))
                    gap = min([abs(pts[m][0] - pts[j][0]) for m in (j - 1, j + 1) if 0 <= m < len(pts)] or [9])
                    if gap * sc < 0.5:   # 1화소에 여러 점이면 어느 점을 짚었는지 못 가른다: 아래에서 이웃까지 허용
                        near = [m for m in range(len(pts)) if abs(pts[m][0] - pts[j][0]) * sc <= 1.0]
                    else:
                        near = [j]
                    pg.mouse.move(d["r"][0] + pts[j][0] * sc, d["r"][1] + d["r"][3] / 2)
                    pg.wait_for_timeout(15)
                    txt = pg.evaluate("document.getElementById('tip').hidden?null:[...document.querySelectorAll('#tip div')].map(e=>e.textContent)")
                    probes += 1
                    if not txt or len(txt) != len(ser):
                        f.append(f"{scr}/{cid}: 짚기 {txt}")
                        continue
                    for sr, t in zip(ser, txt):
                        m = re.match(re.escape(sr["name"]) + r" ([-−\d.,e+]+)", t)
                        x0 = [ser[main]["points"][q][0] for q in near]
                        cand = [min(sr["points"], key=lambda p, x=x: abs(p[0] - x))[1] for x in x0]
                        if not m or not any(abs(label(m[1]) - c) <= max(abs(c) * (0.06 if "e" in m[1] else 1e-5), 1e-6) for c in cand):
                            f.append(f"{scr}/{cid}: 짚은 값 '{t}' 자료 {cand[:3]}")
        rig.close_page(pg)
    if charts < 15:
        f.append(f"차트 {charts}개뿐")
    return out(f, charts=charts, probes=probes)


# ---------------------------------------------------------------- U8
def U8(rig):
    f, n = [], 0
    pg, s = open_page(rig)
    for scr in SCREENS:
        show(pg, scr)
        want = pg.evaluate("""() => { let i=0; const o={}; for(const e of document.querySelectorAll('button:not(:disabled),input:not(:disabled),summary')){ let v=e.offsetWidth>0&&getComputedStyle(e).visibility!=='hidden'&&!e.closest('#scene3d'); if(v){ e.__i=++i; o[i]=(e.dataset.control||e.id||e.textContent).slice(0,30); } } document.activeElement.blur(); document.getElementById('notice').tabIndex=-1; document.getElementById('notice').focus(); return o; }""")
        seen, weak = set(), set()
        for _ in range(len(want) + 12):
            pg.keyboard.press("Tab")
            i, ok = pg.evaluate("""() => { const e=document.activeElement, s=getComputedStyle(e); return [e.__i||0, s.outlineStyle!=='none'&&parseFloat(s.outlineWidth)>=2]; }""")
            if i:
                seen.add(str(i))
                if not ok:
                    weak.add(str(i))
        n += len(want)
        f += [f"{scr}: Tab 으로 못 감 {want[i]}" for i in want if i not in seen][:4] + [f"{scr}: 초점 안 보임 {want[i]}" for i in weak][:4]
    for scr, sel in (("main", '#cmdbar [data-control="cmd.abort"]'), ("utility", '[data-control="emo.press"]')):
        show(pg, scr)
        pg.locator(sel).focus()
        pg.keyboard.press("Enter")
        pg.wait_for_timeout(50)
        if not dlg(pg) or not pg.evaluate("document.getElementById('ask').contains(document.activeElement)"):
            f.append(f"{sel}: Enter 로 창이 안 열리거나 초점이 창 밖")
        if pg.evaluate("document.activeElement.value") == "yes":
            f.append(f"{sel}: 위험한 쪽에 먼저 초점")
        pg.keyboard.press("Escape")
        pg.wait_for_timeout(50)
        if dlg(pg) or not pg.evaluate("s=>document.activeElement===document.querySelector(s)", sel):
            f.append(f"{sel}: Esc 뒤 초점이 안 돌아옴")
    # 갱신이 일어나도 초점이 남는지
    show(pg, "trend")
    pg.locator("#screen .sg button").nth(1).focus()
    s.advance(40)
    pg.evaluate("__test.refresh()")
    if not pg.evaluate("document.activeElement===document.querySelectorAll('#screen .sg button')[1]"):
        f.append("화면 갱신 뒤 초점이 사라짐")
    rig.close_page(pg)
    return out(f, reachable=n)


# ---------------------------------------------------------------- U10
def digest(s):
    h, seen = hashlib.sha256(), set()

    def walk(o, d=0):
        if id(o) in seen or d > 7:
            return
        if isinstance(o, np.ndarray):
            h.update(o.tobytes())
        elif isinstance(o, (int, float, str, bool, type(None))):
            h.update(repr(o).encode())
        elif isinstance(o, dict):
            seen.add(id(o))
            for k in sorted(o, key=str):
                h.update(str(k).encode())
                walk(o[k], d + 1)
        elif isinstance(o, (list, tuple)) or type(o).__name__ == "deque":
            for x in o:
                walk(x, d + 1)
        elif type(o).__module__.startswith("semifab"):
            seen.add(id(o))
            walk(vars(o), d + 1)

    walk(s.furnace)
    walk(s.tool)
    return h.hexdigest()


def U10(rig):
    f = []
    pg, s = open_page(rig)
    a = digest(s)
    s.advance(1)
    if digest(s) == a:
        f.append("해시가 상태를 못 가림")   # 시험 도구 자체 점검
    a = digest(s)
    for _ in range(2):
        for scr in SCREENS:
            show(pg, scr)
    pg.evaluate("HMI.setTheme(true)")
    pg.evaluate("HMI.setTheme(false)")
    if digest(s) != a:
        f.append("화면을 드나든 뒤 엔진 상태가 달라짐")
    ms = {}
    for size in ((1366, 768), (390, 844)):
        pg.set_viewport_size({"width": size[0], "height": size[1]})
        for scr in ("main", "temp", "gas", "physics", "trend"):
            show(pg, scr)
            pg.evaluate("HMI.renderMs.length=0")
            for _ in range(30):
                s.advance(2)
                pg.evaluate("__test.refresh()")
            ms[f"{size[0]}/{scr}"] = round(float(np.median(pg.evaluate("HMI.renderMs"))), 2)
    worst = max(ms.values())
    if worst > 16:
        f.append(f"화면 갱신 중앙값 {worst} ms")
    f += [f"페이지 오류 {e}" for e in pg.errors]
    err = [c for c in pg.console_log if c.startswith("error")]
    f += [f"콘솔 오류 {e[:120]}" for e in err]
    rig.close_page(pg)
    return out(f, median_ms=ms)


# ---------------------------------------------------------------- U11
def U11(rig):
    f, seen = [], {}
    for size in ((1366, 768), (390, 844)):
        pg, s = open_page(rig, size)
        for mode in ("no-preference", "reduce"):
            pg.emulate_media(reduced_motion=mode)
            tot = 0
            for scr in SCREENS:
                show(pg, scr)
                tot += pg.evaluate("document.getAnimations().filter(a=>a.playState==='running').length")
            seen[f"{size[0]}/{mode}"] = tot
        if seen[f"{size[0]}/reduce"]:
            f.append(f"{size[0]}: 움직임 줄이기인데 {seen[f'{size[0]}/reduce']}개 움직임")
        if not seen[f"{size[0]}/no-preference"]:
            f.append(f"{size[0]}: 평소에도 움직임이 없어 시험이 뜻이 없음")
        rig.close_page(pg)
    return out(f, running=seen)


# ---------------------------------------------------------------- U12
def U12(rig):
    f, log = [], {}
    pg = rig.page((1366, 768), query="scene=0&plant=field")
    s = engine()
    s.level = 3

    def press(cid, tag=None, yes=False):
        pg.evaluate("__test.refresh()")
        pg.evaluate("HMI.said.length=0; document.getElementById('toasts').innerHTML=''")
        e = click_ctl(pg, "#dock", cid, None)
        if e:
            f.append(f"{tag or cid}: 단추 {e}")
            return
        if yes:
            pg.locator('#ask button[value="yes"]').click()
        pg.wait_for_timeout(250)
        got = pg.evaluate("""() => { const d=document.getElementById('ask'); const t=[...document.querySelectorAll('#toasts div')].filter(e=>e.offsetWidth).map(e=>e.textContent); return {toast:t, dialog:d.open?d.textContent.trim().slice(0,120):null}; }""")
        log[tag or cid] = got
        if not got["toast"] and not got["dialog"]:
            f.append(f"{tag or cid}: 아무 말이 없음")
        if got["dialog"]:
            pg.keyboard.press("Escape")
            pg.wait_for_timeout(30)
        return got

    s.act("emo.press")
    s.advance(4)   # 엔진이 한 번 돌아야 초기화 전 상태가 된다
    s.act("emo.release")
    press("cmd.initialize")
    press("cmd.select_recipe")
    s.advance(20)
    got = press("cmd.start", "cmd.start(거부)")   # 웨이퍼·가스 준비 전: 이유가 나와야 함
    if got and not got["dialog"]:
        f.append(f"시작 거부 이유가 안 나옴 {got}")
    pg = rig.page((1366, 768), query="scene=0&plant=field")
    s = engine()
    s.level, s.auto_ack = 3, False
    testing.ready(s)
    s.advance(4)
    press("cmd.start")
    s.advance(30)
    press("cmd.hold")
    press("cmd.resume")
    s.auto_ack = True
    wait(s, lambda: s.furnace.current_step().name == "S14_DEPOSIT")
    s.auto_ack = False
    wait(s, lambda: s.furnace.current_step().name == "S18_READY_WAIT")
    press("cmd.ack")
    pg = rig.page((1366, 768), query="scene=0&plant=field")
    s = engine()
    s.level, s.auto_ack = 3, True
    testing.ready(s)
    s.act("cmd.start")
    s.advance(400)
    press("cmd.abort", yes=True)
    wait(s, lambda: s.furnace.state == "IDLE")
    s.act("sim.inject", "pump_stop")
    s.advance(4)
    s.act("sim.clear", None)
    press("cmd.reset")
    miss = {"cmd.initialize", "cmd.select_recipe", "cmd.start", "cmd.hold", "cmd.resume", "cmd.ack", "cmd.abort", "cmd.reset"} - set(log)
    f += [f"{m}: 시험 못 함" for m in sorted(miss)]
    f += pg.errors
    return out(f, said=log)


ORDER = {"U1": U1, "U2": U2, "U3": U3, "U4": U4, "U5": U5, "U6": U6, "U7": U7, "U8": U8, "U9": U9, "U10": U10, "U11": U11, "U12": U12}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--engine", default="bridge")
    ap.add_argument("--only")
    ap.add_argument("--out", default="results/phase5")
    a = ap.parse_args()
    names = a.only.split(",") if a.only else list(ORDER)
    rig = J.Rig(a.engine)
    t0 = time.time()
    try:
        for n in names:
            t = time.time()
            RESULTS[n] = guard(ORDER[n])(rig)
            r = RESULTS[n]
            print(f"{n} {'통과' if r['pass'] else '실패'} ({time.time() - t:.0f}s) " + json.dumps({k: v for k, v in r.items() if k not in ('pass', 'trace')}, ensure_ascii=False)[:1500], flush=True)
    finally:
        rig.close()
    p = Path(a.out)
    p.mkdir(parents=True, exist_ok=True)
    v = {"note": NOTICE, "phase": "5L", "engine": a.engine, "seconds": round(time.time() - t0), "passed": sum(r["pass"] for r in RESULTS.values()), "total": len(RESULTS), "tests": RESULTS}
    (p / f"verdict_5l_{a.engine}.json").write_text(json.dumps(v, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"합계 {v['passed']}/{v['total']}")
    sys.exit(0 if v["passed"] == v["total"] else 1)


if __name__ == "__main__":
    main()
