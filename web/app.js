"use strict";
// 반도체 장비 시뮬레이터 조작 화면. 화면 내용은 파이썬이 JSON 으로 만들고, 여기서는 그리기만 한다.
// 엔진: ?engine=bridge (같은 파이썬을 컴퓨터에서 직접 돌림, 시험용) 또는 기본값 Pyodide 웹 워커 2개.

const params = new URLSearchParams(location.search);
const MODE = params.get("engine") === "bridge" ? "bridge" : "pyodide";
// 5K: 기본은 정밀 엔진(웨이퍼마다 온도·막, 가스 흐름). ?plant=lumped 이면 앞 단계의 기본 장비 모형(앞 단계 판정이 씀)
const PLANT = params.get("plant") === "lumped" ? "lumped" : "field";
const $ = (id) => document.getElementById(id);
// 5F: 기본은 입체 장면으로 시작. ?scene=0 이면 표 화면으로 시작(4C·4D 판정이 씀), ?scenefail=1 은 장면 시작 실패를 시험하는 인자.
const START_SCENE = params.get("scene") !== "0";
if (!START_SCENE) { document.body.classList.remove("scene-open"); $("scene3d-btn").setAttribute("aria-pressed", "false"); }
else import("./scene3d.js").catch(() => {});   // 엔진이 준비되는 동안 장면 코드를 미리 받아 둠
const esc = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));

// ------------------------------------------------------------------ 통신
let rpcSeq = 0;
const pending = new Map();
const workers = {};
let lastOk = performance.now();
let rpcFailed = false;

let engineStopped = false;
function rpc(worker, method, args) {
  if (engineStopped && worker === "engine") return new Promise(() => {}); // 시험용: 장비 워커가 멈춘 것처럼
  if (MODE === "bridge") {
    return fetch("/rpc", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ worker, method, args: args || {} }) })
      .then((r) => r.json())
      .then((j) => { if (j.error) throw new Error(j.error); return j.result; });
  }
  const w = workers[worker];
  return new Promise((resolve, reject) => {
    const id = ++rpcSeq;
    pending.set(id, { resolve, reject });
    w.postMessage({ id, method, args: args || {} });
  });
}

function startWorkers() {
  if (MODE === "bridge") return Promise.resolve();
  const ready = [];
  for (const name of ["engine", "deposit"]) {
    const w = new Worker("pyworker.js", { type: "module" });
    workers[name] = w;
    ready.push(new Promise((resolve, reject) => {
      w.onmessage = (e) => {
        const m = e.data;
        if (m.ready) { stats.pyInit[name] = m.seconds; resolve(); return; }
        if (m.fatal) { reject(new Error(m.fatal)); return; }
        const p = pending.get(m.id);
        if (!p) return;
        pending.delete(m.id);
        m.error ? p.reject(new Error(m.error)) : p.resolve(m.result);
      };
      w.onerror = (e) => reject(new Error(e.message));
      w.postMessage({ init: name });
    }));
  }
  return Promise.all(ready);
}

// ------------------------------------------------------------------ 상태
const stats = { pyInit: {}, ticks: 0, tickWall: 0, lastLatency: 0, maxLatency: 0, depSeconds: 0 };
let screen = "main";
let ui = { header: null, commands: null, nav: null, view: null, dep: null };
let speed = 1;
let paused = false;
let manual = false; // 시험용: 자동 진행 끄기
let busy = false;
let acc = 0;
let lastTickAt = performance.now();
let sentVersion = -1, engineVersion = 0, depBusy = false, depProgress = { done: 0, total: 0, version: -1 };
let depSlot = null;
let monSlot = null;
const LAB = ["lab", "spc"];   // 5K: 두께 워커가 계산하는 새 화면
const isDep = (n) => n === "result" || n === "monitor" || LAB.includes(n);
let lastScreenHtml = "";
let simOpen = false;
let lastDownload = null;
let commLost = false;

const T = { maxBlock: 0, longTasks: [], renders: 0, alarmRecs: [] };
if ("PerformanceObserver" in window) {
  try { new PerformanceObserver((l) => { for (const e of l.getEntries()) T.longTasks.push(e.duration); }).observe({ entryTypes: ["longtask"] }); } catch (e) { /* 없음 */ }
}
let lastBeat = performance.now();
setInterval(() => { const now = performance.now(); T.maxBlock = Math.max(T.maxBlock, now - lastBeat - 20); lastBeat = now; }, 20);

const engineInflight = new Map();
let inflightId = 0;
const rpcLog = [];   // 시험용(읽기 전용): 페이지가 엔진에 보낸 호출
async function call(worker, method, args) {
  const id = ++inflightId;
  if (rpcLog.length < 20000) rpcLog.push({ worker, method, args: args === undefined ? null : JSON.parse(JSON.stringify(args)) });
  if (worker === "engine") engineInflight.set(id, performance.now());
  try {
    const r = await rpc(worker, method, args);
    if (worker === "engine") lastOk = performance.now();
    rpcFailed = false;
    return r;
  } catch (e) {
    if (worker === "engine") rpcFailed = true;
    throw e;
  } finally {
    engineInflight.delete(id);
  }
}

// ------------------------------------------------------------------ 그리기
function fmtAxis(v) {
  const a = Math.abs(v);
  if (a !== 0 && (a >= 1e5 || a < 1e-2)) return v.toExponential(1);
  return Number(v.toPrecision(4)).toString();
}

function chartSvg(b) {
  const small = PLANT === "field" && window.innerWidth <= 760;   // 5K: 폰에서는 그림을 줄이지 않고 좁게 그려 글자가 읽히게
  const W = small ? 420 : 1000, H = small ? 250 : 290, L = small ? 52 : 70, R = 16, Tp = 30, B = 40, GAP = small ? 74 : 110, LEG = small ? 40 : 140;
  const colors = ["#4aa3ff", "#f2b632", "#38c172", "#ef7bd6", "#b58cff", "#ff8a5c"];
  const pts = b.series.flatMap((s) => s.points);
  if (!pts.length) return `<div class="v">데이터 없음</div>`;
  const log = b.ylog;
  const xs = pts.map((p) => p[0]), ys = pts.map((p) => (log ? Math.log10(Math.max(p[1], 1e-9)) : p[1]));
  let x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys);
  if (x1 === x0) x1 = x0 + 1;
  if (y1 === y0) { y1 = y0 + 1; y0 -= 1; }
  const pad = (y1 - y0) * 0.05; y0 -= pad; y1 += pad;
  const X = (x) => L + ((x - x0) / (x1 - x0)) * (W - L - R), Y = (y) => H - B - ((y - y0) / (y1 - y0)) * (H - B - Tp);
  let g = "";
  for (let i = 0; i <= 4; i++) {
    const yv = y0 + ((y1 - y0) * i) / 4, xv = x0 + ((x1 - x0) * i) / 4;
    g += `<line x1="${L}" x2="${W - R}" y1="${Y(yv)}" y2="${Y(yv)}" stroke="#2c3b4b"/><text x="${L - 4}" y="${Y(yv) + 4}" font-size="11" text-anchor="end">${fmtAxis(log ? 10 ** yv : yv)}</text>`;
    g += `<text x="${X(xv)}" y="${H - B + 14}" font-size="11" text-anchor="middle">${fmtAxis(xv)}</text>`;
  }
  g += `<text x="${(L + W - R) / 2}" y="${H - 6}" font-size="11" text-anchor="middle">${esc(b.xlabel)}</text>`;
  g += `<text x="${L}" y="12" font-size="11" style="fill:var(--dim)">${esc(b.ylabel)}</text>`;
  b.series.forEach((s, i) => {
    const d = s.points.map((p) => `${X(p[0]).toFixed(1)},${Y(log ? Math.log10(Math.max(p[1], 1e-9)) : p[1]).toFixed(1)}`).join(" ");
    g += `<polyline fill="none" stroke="${colors[i % 6]}" stroke-width="1.6" points="${d}"/>`;
    g += `<text x="${L + LEG + i * GAP}" y="12" font-size="11" style="fill:${colors[i % 6]}">${esc(s.name)}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-height:320px" role="img" aria-label="${esc(b.title)}">${g}</svg>`;
}

function schematicSvg(b) {
  const cw = 108, ch = 70, W = 9 * cw + 10, H = 2 * ch + 20;
  const col = { open: "#38c172", ok: "#38c172", closed: "#6c7a88", fail: "#ef4b4b" };
  const pos = {};
  let s = "";
  b.nodes.forEach((n) => { pos[n.id] = [n.x * cw + 6, n.y * ch + 10]; });
  b.edges.forEach(([a, c]) => {
    const [ax, ay] = pos[a], [bx, by] = pos[c];
    s += `<line x1="${ax + 90}" y1="${ay + 24}" x2="${bx}" y2="${by + 24}" stroke="#6c8296" stroke-width="2"/>`;
  });
  b.nodes.forEach((n) => {
    const [x, y] = pos[n.id];
    s += `<rect x="${x}" y="${y}" width="90" height="48" rx="6" fill="#0d141b" stroke="${col[n.state] || "#6c7a88"}" stroke-width="3"/>`;
    s += `<text x="${x + 45}" y="${y + 22}" font-size="11.5" text-anchor="middle">${esc(n.label)}</text>`;
    s += `<text x="${x + 45}" y="${y + 38}" font-size="11" text-anchor="middle" style="fill:${col[n.state] || "#6c7a88"}">${{ open: "열림", ok: "정상", closed: "닫힘", fail: "이상" }[n.state] || ""}</text>`;
  });
  return `<svg viewBox="0 0 ${W} ${H}" width="100%" style="max-height:${H + 20}px" role="img" aria-label="${esc(b.title)}">${s}</svg>`;
}

function ctlHtml(c) {
  return `<button type="button" data-control="${esc(c.id)}" data-arg="${esc(JSON.stringify(c.arg ?? null))}"${c.enabled ? "" : " disabled"}${c.on ? ' class="on"' : ""}>${esc(c.label)}</button>`;
}

function cellHtml(c) {
  if (c !== null && typeof c === "object") {
    if (c.control) return `<td>${ctlHtml(c.control)}</td>`;
    return `<td class="num" data-id="${esc(c.id)}">${esc(c.text)}</td>`;
  }
  return `<td>${esc(c)}</td>`;
}

function blockHtml(b) {
  if (HMI.on) return HMI.block(b);   // 5L: 새 조작 화면
  switch (b.type) {
    case "banner":
      return `<div class="banner ${esc(b.state)}" data-id="${esc(b.id)}">${esc(b.text)}</div>`;
    case "kv": {
      const rows = b.rows.map((r) => `<div class="l">${esc(r.label)}</div><div class="v ${r.state || ""}"><span data-id="${esc(r.id)}">${esc(r.value)}</span>${r.unit ? `<span class="u">${esc(r.unit)}</span>` : ""}${r.conf ? `<span class="conf" data-conf="1">${esc(r.conf)}</span>` : ""}</div>`).join("");
      return `<section class="block"><h3>${esc(b.title)}</h3><div class="kv">${rows}</div></section>`;
    }
    case "table": {
      const head = b.columns.map((c) => `<th>${esc(c)}</th>`).join("");
      const body = b.rows.map((r) => `<tr>${r.map(cellHtml).join("")}</tr>`).join("");
      return `<section class="block wide" data-id="${esc(b.id)}"><h3>${esc(b.title)}</h3><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></section>`;
    }
    case "controls":
      return `<section class="block"><h3>${esc(b.title)}</h3><div class="ctls">${b.items.map(ctlHtml).join("")}</div></section>`;
    case "form": {
      const f = b.fields.map((x) => `<label for="${esc(x.id)}">${esc(x.label)}</label><input id="${esc(x.id)}" data-id="${esc(x.id)}" data-form="${esc(x.control)}" data-arg="${esc(JSON.stringify(x.arg))}" value="${esc(x.value)}" inputmode="decimal"${x.editable ? "" : " disabled"}><span>${esc(x.unit)} <small>(${x.min}–${x.max})</small></span>`).join("");
      const errs = b.errors.length ? `<div class="errs">${b.errors.map((e) => `<div>${esc(e)}</div>`).join("")}</div>` : `<div class="v" style="margin-top:6px;color:var(--ok)">범위 검사 통과</div>`;
      return `<section class="block wide"><h3>${esc(b.title)}</h3><div class="form">${f}</div>${errs}</section>`;
    }
    case "slotmap": {
      const cells = b.cells.map((c) => `<div class="slot ${c.filled ? c.kind : "empty"}${c.bad ? " bad" : ""}" title="${esc(c.title)}">${c.n}</div>`).join("");
      const leg = (b.legend || []).map((l) => `<span><i class="slot ${l.kind}"></i>${esc(l.label)}</span>`).join("");
      return `<section class="block wide"><h3>${esc(b.title)}</h3><div class="slots" style="grid-template-columns:repeat(${b.cols},minmax(0,1fr))">${cells}</div>${leg ? `<div class="legend">${leg}</div>` : ""}</section>`;
    }
    case "schematic":
      return `<section class="block wide"><h3>${esc(b.title)}</h3>${schematicSvg(b)}</section>`;
    case "chart":
      return `<section class="block wide" data-id="${esc(b.id)}"><h3>${esc(b.title)}${b.conf ? `<span class="conf" data-conf="1">${esc(b.conf)}</span>` : ""}</h3>${chartSvg(b)}</section>`;
    case "text":
      return `<section class="block wide txt" data-id="${esc(b.id)}">${b.lines.map((l) => `<div>${esc(l)}</div>`).join("")}</section>`;
    case "boat": {
      const top = Math.round((b.pos / b.travel) * 64);
      return `<section class="block"><h3>보트와 노구</h3><div class="boat"><div class="tube"></div><div class="bt" style="top:${6 + 64 - top}px"></div><div class="door${b.door_closed ? "" : " open"}"></div></div><div class="legend">${esc(b.text)}</div></section>`;
    }
    default:
      return "";
  }
}

function screenBlocks() {
  let blocks = ui.view ? ui.view.blocks.slice() : [];
  if (isDep(screen)) blocks = ui.dep ? ui.dep.blocks : [{ type: "text", id: "result.wait", lines: ["두께 계산기를 준비하는 중입니다."] }];
  if (screen === "analysis" && ui.header && ui.header.analysis_on && ui.header.analysis_allowed) {
    blocks = blocks.concat(ui.dep && ui.dep.analysis ? ui.dep.analysis.blocks : []);
  }
  return blocks;
}

function renderScreen(force) {
  if (HMI.on) { if (!scene3dOpen) HMI.renderScreen(); return; }
  const el = $("screen");
  if (!force && el.contains(document.activeElement) && document.activeElement.tagName === "INPUT") return;
  const title = LAB.includes(screen) ? (ui.dep && ui.dep.title) || "" : screen === "result" ? "결과" : screen === "monitor" ? "모니터 측정" : ui.view ? ui.view.title : "";
  const html = `<h1>${esc(title)}</h1>` + screenBlocks().map(blockHtml).join("");
  if (html === lastScreenHtml) return;
  const st = el.scrollTop;
  el.innerHTML = html;
  el.scrollTop = st;
  lastScreenHtml = html;
  T.renders++;
}

function renderChrome() {
  const h = ui.header;
  if (!h) return;
  $("notice").textContent = h.notice;
  $("lamp").className = `lamp ${h.lamp}`;
  $("lamp").dataset.lamp = h.lamp;
  $("st-state").textContent = h.state;
  $("st-recipe").textContent = h.recipe;
  $("st-step").textContent = h.step;
  $("st-user").textContent = h.user;
  $("st-clock").textContent = h.clock;
  $("st-alarm").textContent = h.alarm_count;
  $("st-warn").textContent = h.warning_count;
  $("buzzer").hidden = !h.buzzer;
  const hf = $("holdflow");
  hf.hidden = !h.hold_flow;
  hf.textContent = h.hold_flow_text;
  $("commlost").hidden = !commLost;
  $("st-online").textContent = commLost ? "끊김" : h.online;
  if (HMI.on) { HMI.chrome(); HMI.sim(); return; }
  const cb = $("cmdbar");
  const cmds = ui.commands.map(ctlHtml).join("");
  if (cb.dataset.h !== cmds) { cb.innerHTML = cmds; cb.dataset.h = cmds; }
  const nav = ui.nav.map((n) => `<button type="button" data-screen="${esc(n.screen)}"${n.screen === screen && !scene3dOpen ? ' class="cur"' : ""}>${esc(n.label)}</button>`).join("");
  const nv = $("nav");
  if (nv.dataset.h !== nav) { nv.innerHTML = nav; nv.dataset.h = nav; }
  renderSim();
}

// 5K: 고른 배속을 컴퓨터가 못 따라가면 실제 배속을 알려 준다(최근 5초)
const paceLog = [];
function realSpeed() {
  if (PLANT !== "field" || !ui.header) return "";
  const now = performance.now();
  paceLog.push([now, ui.header.sim_t]);
  while (paceLog.length > 2 && now - paceLog[0][0] > 5000) paceLog.shift();
  const [t0, s0] = paceLog[0], w = (now - t0) / 1000;
  return w > 1 ? ` · 실제 ${Math.max(0, Math.round((ui.header.sim_t - s0) / w))}배` : "";
}

function renderSim() {
  if (HMI.on) { HMI.sim(); return; }
  const h = ui.header, el = $("sim");
  el.hidden = !simOpen;
  if (!simOpen || !h) return;
  const sp = h.sim.speeds.map((s) => `<button type="button" data-control="sim.speed" data-arg="${s}"${s === h.speed ? ' class="on"' : ""}>${s}배</button>`).join("");
  const pz = h.paused ? `<button type="button" data-control="sim.resume" data-arg="null">진행</button>` : `<button type="button" data-control="sim.pause" data-arg="null">일시 정지</button>`;
  const fl = h.sim.faults.map((f) => f.active
    ? `<button type="button" class="on" data-control="sim.clear" data-arg="${esc(JSON.stringify(f.name))}">${esc(f.label)} 해제</button>`
    : `<button type="button" data-control="sim.inject" data-arg="${esc(JSON.stringify(f.name))}">${esc(f.label)}</button>`).join("");
  const aa = `<button type="button" data-control="sim.autoack" data-arg="null"${h.sim.auto_ack ? ' class="on"' : ""}>확인 자동 누름 ${h.sim.auto_ack ? "끄기" : "켜기"}</button>`;
  const html = `<div class="grp"><span class="t">배속(틱은 항상 0.5 s)${realSpeed()}</span>${sp}${pz}</div><div class="grp"><span class="t">양산 운영</span>${aa}</div><div class="grp"><span class="t">고장 넣기·해제</span>${fl}</div>`;
  if (el.dataset.h !== html) { el.innerHTML = html; el.dataset.h = html; }
}

function renderAll(force) {
  renderChrome();
  renderScreen(force);
}

function showDialog(d) {
  if (HMI.on) { HMI.dialog(d); return; }
  $("dlg-title").textContent = d.title;
  $("dlg-body").innerHTML = d.lines.map((l) => `<div class="li">${esc(l)}</div>`).join("");
  $("dialog").hidden = false;
  $("dlg-ok").focus();
}
$("dlg-ok").addEventListener("click", () => { $("dialog").hidden = true; });

// 5K: 레시피 버전·감사 기록·런 이력은 이 브라우저에 저장한다(기록 줄 수가 늘 때마다)
const LIB_KEY = "semifab.library.v1";
let libLines = 0;
async function keepLibrary() {
  const n = ui.header && ui.header.library_lines;
  if (!n || n === libLines) return;
  libLines = n;
  try { localStorage.setItem(LIB_KEY, JSON.stringify(await call("engine", "library_export"))); } catch (e) { /* 저장 못 하는 환경이면 이 탭에서만 남음 */ }
}
async function restoreLibrary() {
  let d = null;
  try { d = JSON.parse(localStorage.getItem(LIB_KEY) || "null"); } catch (e) { /* 없음 */ }
  if (!d || ui.header.library_lines) return;
  const r = await call("engine", "library_restore", { data: d });
  if (!r.ok) showDialog({ title: "레시피 기록을 불러오지 못함", lines: ["저장된 감사 기록의 해시가 맞지 않습니다. 기록이 바뀌었을 수 있어 쓰지 않습니다."] });
  else { await refresh(); libLines = ui.header.library_lines; }
}

function applyResult(r) {
  if (r.view) {
    ui.header = r.view.header; ui.commands = r.view.commands; ui.nav = r.view.nav; ui.view = r.view.screen; ui.view.live = r.view.live;
    speed = ui.header.speed; paused = ui.header.paused;
  }
  if (r.version !== undefined) engineVersion = r.version;
}

// ------------------------------------------------------------------ 진행
async function refresh() {
  const r = await call("engine", "view", { screen: isDep(screen) ? "main" : screen });
  applyResult(r);
  renderAll();
  await sceneSync();
}

async function advance(n, stopAt, stop) {
  const t0 = performance.now();
  const r = await call("engine", "advance", { n, screen: isDep(screen) ? "main" : screen, stop_at: stopAt ?? null, stop: stop ?? null });
  const dt = performance.now() - t0;
  stats.lastLatency = dt; stats.maxLatency = Math.max(stats.maxLatency, dt);
  stats.ticks += r.adv.ticks; stats.tickWall += dt / 1000;
  if (r.adv.ticks >= 4) stats.perTick = stats.perTick ? 0.7 * stats.perTick + 0.3 * dt / r.adv.ticks : dt / r.adv.ticks;
  applyResult(r);
  renderAll();
  noteAlarms(t0);
  await sceneSync();
  if (PLANT === "field") await keepLibrary();
  return r.adv;
}

// 시험용: 경보가 처음 화면에 나타난 시각(그 틱을 돌린 호출을 시작한 때부터)
const seenCodes = new Set();
function noteAlarms(t0) {
  const rows = [...document.querySelectorAll('section[data-id="alarm.active"] tbody tr')].map((tr) => tr.firstElementChild.textContent);
  for (const code of rows) {
    if (seenCodes.has(code)) continue;
    seenCodes.add(code);
    T.alarmRecs.push({ code, start: t0, shown: performance.now(), lamp: $("lamp").dataset.lamp, simT: ui.header.sim_t });
  }
}

async function loop() {
  const now = performance.now();
  const dt = (now - lastTickAt) / 1000;
  lastTickAt = now;
  if (busy || manual) return;
  busy = true;
  try {
    if (paused) { acc = 0; await refresh(); }
    else {
      acc += 2 * speed * dt;
      let n = Math.floor(acc);
      acc -= n;
      let cap = Math.max(4, Math.ceil(2 * speed * 0.5));
      if (PLANT === "field" && stats.perTick > 0) cap = Math.min(cap, Math.max(4, Math.floor(350 / stats.perTick)));   // 한 번에 0.35초를 넘지 않게(느린 컴퓨터에서는 실제 배속이 낮아짐)
      if (n > cap) { n = cap; acc = 0; }
      if (n > 0) await advance(n); else await refresh();
    }
    pushDeposit();
  } catch (e) { console.error(e); } finally { busy = false; }
}

// ------------------------------------------------------------------ 두께 워커
async function pushDeposit() {
  if (depBusy || engineVersion === sentVersion) return;
  depBusy = true;
  try {
    const target = engineVersion;
    const payload = await call("engine", "payload", {});
    depProgress = await call("deposit", "update", payload);
    sentVersion = target;
  } catch (e) { console.error(e); } finally { depBusy = false; }
}

async function depLoop() {
  for (;;) {
    try {
      if (depProgress.done < depProgress.total || depProgress.lab > 0) {
        const t0 = performance.now();
        depProgress = await call("deposit", "work", {});
        stats.depSeconds += (performance.now() - t0) / 1000;
      } else {
        await new Promise((r) => setTimeout(r, 300));
      }
      if (isDep(screen) || (screen === "analysis" && ui.header && ui.header.analysis_on)) await refreshDeposit();
    } catch (e) { console.error(e); await new Promise((r) => setTimeout(r, 500)); }
  }
}

async function refreshDeposit() {
  const dep = { blocks: [], analysis: null };
  if (isDep(screen)) {
    const r = await call("deposit", "view", { screen, slot: screen === "monitor" ? monSlot : depSlot });
    dep.blocks = r.blocks; dep.title = r.title;
  }
  if (ui.header && ui.header.analysis_on && ui.header.analysis_allowed) {
    dep.analysis = await call("deposit", "view", { screen: "analysis" });
  }
  ui.dep = dep;
  renderScreen();
}

// ------------------------------------------------------------------ 조작
async function act(control, arg) {
  if (control === "monitor.slot") {
    monSlot = arg;
    await refreshDeposit();
    return { ok: true };
  }
  if (control === "result.slot") {
    depSlot = arg;
    await refreshDeposit();
    return { ok: true };
  }
  if (control.startsWith("lab.") || control.startsWith("spc.")) {   // 5K: 공정 실험실·공정 관리는 두께 워커에서
    depProgress = await call("deposit", "act", { control, arg, draft: await call("engine", "draft") });
    await refreshDeposit();
    return { ok: true };
  }
  const r = await call("engine", "act", { control, arg, screen: isDep(screen) ? "main" : screen });
  applyResult(r);
  if (r.download) doDownload(r.download);
  if (PLANT === "field") await keepLibrary();
  renderAll(true);
  if (r.dialog) showDialog(r.dialog);
  if (HMI.on) HMI.done(control, r);
  if (control === "recipe.offsets" && r.ok) showDialog({ title: "레시피에 넣음", lines: ["편집 중인 레시피의 구역 보정을 바꿨습니다. '레시피 선택' 명령을 눌러야 장비에 적용됩니다."] });
  if (control.startsWith("analysis.") || control.startsWith("auth.")) await refreshDeposit();
  if (scene3d && scene3dOpen) {
    await sceneSync();
    // 5F: 올린 FOUP 은 자동으로 선택되어 바로 내리기·반출 요청을 누를 수 있음
    if (control === "foup.place" && r.ok && r.id) scene3d.select("foup." + r.id);
  }
  return r;
}

function doDownload(d) {
  lastDownload = d;
  const url = URL.createObjectURL(new Blob([(d.type ? "" : "\ufeff") + d.text], { type: d.type || "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url; a.download = d.name;
  document.body.appendChild(a); a.click(); a.remove();
  setTimeout(() => URL.revokeObjectURL(url), 2000);
}

async function go(name) {
  screen = name;
  lastScreenHtml = "";
  if (isDep(name) || name === "analysis") await refreshDeposit();
  await refresh();
  if (isDep(name) || name === "analysis") await refreshDeposit();
  $("screen").scrollTop = 0;
}

document.addEventListener("click", (e) => {
  const b = e.target.closest("button");
  if (!b || b.disabled) return;
  if (b.id === "sim-toggle") { simOpen = !simOpen; b.setAttribute("aria-pressed", String(simOpen)); renderSim(); setMenu(false); return; }
  if (b.dataset.screen) { closeScene3d(); setMenu(false); go(b.dataset.screen); return; }
  if (b.dataset.control) {
    const arg = JSON.parse(b.dataset.arg || "null"), control = b.dataset.control;
    if (HMI.on && HMI.confirm(control, () => queued(() => act(control, arg)))) return;   // 5L: 되돌리기 어려운 조작은 한 번 더 묻는다
    queued(() => act(control, arg));
    if (b.closest("#menu")) setMenu(false);
  }
});
// 폰: 왼쪽에서 밀려 나오는 메뉴
function setMenu(open) {
  document.body.classList.toggle("menu-open", open);
  const t = $("menu-toggle"); t.setAttribute("aria-expanded", String(open));
  $("menu-backdrop").hidden = !open;
}
$("menu-toggle").addEventListener("click", () => setMenu(!document.body.classList.contains("menu-open")));
$("menu-backdrop").addEventListener("click", () => setMenu(false));

document.addEventListener("change", (e) => {
  const i = e.target;
  if (!i.dataset || !i.dataset.form) return;
  const arg = JSON.parse(i.dataset.arg);
  const v = parseFloat(i.value.replace(",", "."));
  if (Number.isNaN(v)) { showDialog({ title: "입력 오류", lines: ["숫자를 넣어 주세요."] }); return; }
  queued(() => act(i.dataset.form, { ...arg, value: v }));
});

// 조작은 진행 호출과 겹치지 않게 순서대로 처리
let chain = Promise.resolve();
function queued(fn) {
  chain = chain.then(async () => {
    while (busy) await new Promise((r) => setTimeout(r, 5));
    busy = true;
    try { return await fn(); } finally { busy = false; }
  }).catch((e) => console.error(e));
  return chain;
}

// ------------------------------------------------------------------ 통신 끊김 표시
setInterval(() => {
  const now = performance.now();
  const oldest = engineInflight.size ? Math.min(...engineInflight.values()) : null;
  const lost = rpcFailed || (oldest !== null && now - oldest > 1000) || (!manual && now - lastOk > 1000);
  if (lost !== commLost) { commLost = lost; $("commlost").hidden = !lost; if (ui.header) $("st-online").textContent = lost ? "끊김" : ui.header.online; }
}, 200);

// ------------------------------------------------------------------ 5단계: 3D 장비 장면(조작 화면 위에 겹침). 물리는 파이썬, 여기서는 그리기만.
let scene3d = null, scene3dOpen = false, scene3dLoading = null;
// 장면이 열려 있을 때만 엔진 상태를 읽어 장면에 준다. 읽기 호출이라 엔진 상태는 바뀌지 않는다.
async function sceneSync() {
  if (!scene3d || !scene3dOpen) return;
  try {
    const st = await call("engine", "scene_state");
    scene3d.apply(st);
    renderOps(st);
    scene3d.opsIds = new Set((await call("engine", "ops_parts")).ids);   // 5F: 지금 조작할 수 있는 부품(포인터 표시용)
  } catch (e) { console.error(e); return; }
  if (scene3d.selected) await renderPanel();
}
// ------------------------------------------------------------------ 5G-2: 다음에 할 일 · 시작 점검표 · 경보 상자 · 값 표시 (규칙은 파이썬 guide.py, 여기서는 보여 주기만)
const OPS = { st: null, badgesOn: false, built: false, alarmOpen: false, key: "" };
const GUIDE_KIND = { do: "다음", fix: "먼저", cause: "원인", wait: "대기", alarm: "경보", done: "끝" };
function opsSelect(part) {
  if (!scene3d || !part) return;
  // 부품 카드가 열리면 아래쪽을 덮으므로 점검표·경보 목록은 접는다
  $("check-panel").hidden = true; $("check-btn").setAttribute("aria-expanded", "false"); OPS.key = "";
  OPS.alarmOpen = false; $("alarm-box").dataset.html = "";
  scene3d.select(part);
  if (OPS.st) renderOps(OPS.st);
}
function renderOps(st) {
  if (!st || !st.guide) return;
  OPS.st = st;
  const g = st.guide, hud = $("scene3d-hud");
  $("ops-col").style.top = (hud.offsetTop + hud.offsetHeight + 8) + "px";
  $("guide-bar").dataset.kind = g.kind;
  $("guide-bar").dataset.part = g.part;
  $("guide-text").textContent = g.text;
  const gd = $("guide-do");
  gd.disabled = !g.control;
  gd.textContent = g.control ? "실행" : (g.kind === "wait" ? "대기" : "—");
  gd.dataset.control = g.control || "";
  // 시작 점검표
  const open = st.checklist.filter((c) => !c.ok);
  $("check-n").textContent = open.length ? `(${open.length})` : "";
  const cp = $("check-panel");
  if (!cp.hidden) {
    const html = `<ul>${st.checklist.map((c, i) => `<li class="${c.ok ? "ok" : "no"}" data-reason="${esc(c.reason)}" data-ok="${c.ok}"><button type="button" class="row" data-part="${esc(c.part)}"><span class="mk">${c.ok ? "✓" : "✗"}</span><span>${esc(c.ok ? c.reason : c.text)}</span></button>${!c.ok && c.control ? `<button type="button" class="go" data-i="${i}">하기</button>` : ""}</li>`).join("")}</ul>`;
    if (html !== OPS.key) { OPS.key = html; cp.innerHTML = html; }
  }
  // 경보 상자
  const ab = $("alarm-box");
  ab.hidden = !st.alarms.length;
  if (st.alarms.length) {
    const top = st.alarms[0];
    const list = OPS.alarmOpen ? st.alarms.map((a) => `<div class="al" data-code="${esc(a.code)}"><button type="button" data-part="${esc(a.part)}"><b>${esc(a.name)}</b> <span class="sv">${esc(a.severity)}</span><div class="tx">${esc(a.cause)}</div><div class="tx">${esc(a.action)}</div></button></div>`).join("") : "";
    const html = `<button type="button" class="al-head" aria-expanded="${OPS.alarmOpen}">경보 ${st.alarms.length}건 — ${esc(top.name)}</button>${list}`;
    if (html !== ab.dataset.html) { ab.dataset.html = html; ab.innerHTML = html; }
  }
  // 값 표시
  const layer = $("badge-layer");
  if (!OPS.built) {
    OPS.built = true;
    for (const b of st.badges) { const el = document.createElement("div"); el.className = "vbadge"; el.dataset.id = b.id; el.hidden = true; el.style.visibility = "hidden"; layer.appendChild(el); }
  }
  for (const b of st.badges) {
    const el = layer.querySelector(`.vbadge[data-id="${b.id}"]`);
    if (!el) continue;
    el.textContent = `${b.label} ${b.text}`;
    el.dataset.status = b.status || "";
    el.dataset.part = b.part;
    el.hidden = !OPS.badgesOn;
  }
  placeBadges(true);
}
// 값 표시는 처음 자리(부품 중심)에서 시작해, 다른 값 표시·조작 단추·패널과 겹치면 가까운 빈자리로 옮기고 그래도 없으면 숨긴다(5G-2 보정 5)
const BADGE_AVOID = ["#guide-bar", ".ops-btns", "#check-panel", "#alarm-box", "#scene3d-hud", "#sc-drawer-toggle", "#scene3d-tools", "#scene3d-note", "#scene3d-panel", "#menu-toggle"];
let badgeTick = 0;
const BADGE_CEN = { at: 0, map: new Map() };
// 부품 중심은 0.8초에 한 번(또는 상태가 바뀐 때)만 다시 구한다: 상자 계산이 무거워 매 프레임 하면 느린 컴퓨터가 버거워한다
function badgeCenter(part, force) {
  const now = performance.now();
  if (force || now - BADGE_CEN.at > 800) { BADGE_CEN.map.clear(); BADGE_CEN.at = now; }
  if (!BADGE_CEN.map.has(part)) BADGE_CEN.map.set(part, scene3d.partCenter(part));
  return BADGE_CEN.map.get(part);
}
function placeBadges(force) {
  if (!OPS.st || !OPS.badgesOn || !scene3d) return;
  if (!force && (badgeTick++ % 6) !== 0) return;
  const layer = $("badge-layer"), lr = layer.getBoundingClientRect();
  const avoid = [];
  for (const q of BADGE_AVOID) {
    const e = document.querySelector(q);
    if (!e || e.hidden) continue;
    const r = e.getBoundingClientRect();
    if (r.width > 1 && r.height > 1) avoid.push({ x: r.left - 3, y: r.top - 3, w: r.width + 6, h: r.height + 6 });
  }
  const hit = (a, b) => a.x < b.x + b.w && b.x < a.x + a.w && a.y < b.y + b.h && b.y < a.y + a.h;
  const rank = { bad: 0, warn: 1, ok: 2 };
  const order = [...OPS.st.badges].sort((p, q) => (rank[p.status] ?? 3) - (rank[q.status] ?? 3));
  const placed = [];
  for (const b of order) {
    const el = layer.querySelector(`.vbadge[data-id="${b.id}"]`);
    if (!el) continue;
    const c = badgeCenter(b.part, force), p = c ? scene3d.projectPoint(c) : null, w = el.offsetWidth || 90, h = el.offsetHeight || 22;
    let ok = false;
    if (p && !p.behind) {
      const cands = [];
      for (let iy = 0; iy <= 4; iy++) for (let ix = -2; ix <= 2; ix++) for (const sy of (iy ? [1, -1] : [1])) cands.push({ dx: ix * (w + 6), dy: sy * iy * (h + 4) });
      cands.sort((u, v) => Math.hypot(u.dx, u.dy) - Math.hypot(v.dx, v.dy));
      for (const c of cands) {
        const box = { x: p.x + c.dx - w / 2, y: p.y + c.dy - h / 2, w, h };
        if (box.x < lr.left || box.y < lr.top || box.x + w > lr.right || box.y + h > lr.bottom) continue;
        if (avoid.some((a) => hit(box, a)) || placed.some((a) => hit(box, a))) continue;
        placed.push(box);
        el.style.left = (box.x + w / 2 - lr.left) + "px"; el.style.top = (box.y + h / 2 - lr.top) + "px";
        ok = true;
        break;
      }
    }
    el.style.visibility = ok ? "visible" : "hidden";
    el.dataset.shown = ok ? "1" : "0";
  }
}
function bindOps() {
  $("guide-part").addEventListener("click", () => opsSelect($("guide-bar").dataset.part));
  $("guide-do").addEventListener("click", async () => {
    const g = OPS.st && OPS.st.guide;
    if (!g || !g.control) return;
    await act(g.control, g.arg);
  });
  $("check-btn").addEventListener("click", () => {
    const cp = $("check-panel"), on = cp.hidden;
    cp.hidden = !on; $("check-btn").setAttribute("aria-expanded", String(on)); OPS.key = "";
    if (OPS.st) renderOps(OPS.st);
  });
  $("check-panel").addEventListener("click", async (e) => {
    const go = e.target.closest("button.go");
    if (go && OPS.st) { const c = OPS.st.checklist[Number(go.dataset.i)]; if (c && c.control) await act(c.control, c.arg); return; }
    const row = e.target.closest("button.row");
    if (row) opsSelect(row.dataset.part);
  });
  $("alarm-box").addEventListener("click", (e) => {
    if (e.target.closest(".al-head")) { OPS.alarmOpen = !OPS.alarmOpen; if (OPS.st) { $("alarm-box").dataset.html = ""; renderOps(OPS.st); } return; }
    const b = e.target.closest(".al button");
    if (b) opsSelect(b.dataset.part);
  });
  $("badge-toggle").addEventListener("click", () => {
    OPS.badgesOn = !OPS.badgesOn;
    $("badge-toggle").setAttribute("aria-pressed", String(OPS.badgesOn));
    if (OPS.st) renderOps(OPS.st);
  });
  if (scene3d) scene3d.onAfterRender = placeBadges;
}
async function openScene3d() {
  scene3dOpen = true;
  $("scene-fail").hidden = true;
  $("scene3d").hidden = false; document.body.classList.add("scene-open"); $("scene3d-btn").setAttribute("aria-pressed", "true");
  if (ui.nav) renderChrome();
  if (!scene3d) {
    if (!scene3dLoading) {
      scene3dLoading = (async () => {
        try {
          $("scene3d-msg").textContent = "입체 장면을 준비하는 중입니다.";
          if (params.get("scenefail") === "1") throw new Error("시험용으로 장면 시작을 막음");
          const spec = await call("engine", "scene_spec");
          const mod = await import("./scene3d.js");
          scene3d = await mod.createScene($("scene3d-view"), spec, {});
          bindSceneTools();
          bindOps();
          T.sceneAt = performance.now();
          $("scene3d-note").textContent = spec.banner + " " + spec.note;
          $("scene3d-msg").textContent = "";
          await sceneSync();
        } catch (e) {
          console.error(e);
          $("scene3d-msg").textContent = "입체 장면을 시작하지 못했습니다. 그래픽 가속이 켜진 크롬에서 열어 주세요.";
          scene3dLoading = null;
          throw e;
        }
      })();
    }
    await scene3dLoading;
  }
  if (scene3dOpen && scene3d) scene3d.start();
}
function closeScene3d() {
  if (!scene3dOpen && !document.body.classList.contains("scene-open")) return;
  scene3dOpen = false;
  $("scene3d").hidden = true; document.body.classList.remove("scene-open"); $("scene3d-btn").setAttribute("aria-pressed", "false");
  if (scene3d) scene3d.stop();
  if (ui.nav) renderChrome();
  lastScreenHtml = ""; if (ui.view) renderScreen(true);
}
// 장면을 열되 못 열면 표 화면으로 물러나 안내를 보여 줌(화면이 막히지 않게)
async function startScene() {
  try { await openScene3d(); }
  catch (e) {
    closeScene3d();
    const f = $("scene-fail");
    f.textContent = "입체 장면을 시작하지 못해 표 화면으로 열었습니다. 왼쪽 메뉴에서 화면을 고르세요. 그래픽 가속이 켜진 크롬에서 열면 입체 장면이 보입니다.";
    f.hidden = false;
  }
}
// 5D-1: 보기 도구와 부품 정보 패널. 값은 파이썬 part_info 가 4C 화면 행에서 그대로 가져온다.
let panelHtml = "";
// 5F: 부품 카드의 조작 구역. 버튼은 표 화면과 같은 ctlHtml 이라 같은 길(data-control)로 엔진에 간다.
function opsHtml(ops) {
  if (!ops || (!ops.groups.length && !ops.nav.length)) return "";
  const gs = ops.groups.map((g) => `<div class="opg"><div class="opt">${esc(g.title)}</div><div class="opb">${g.items.map(ctlHtml).join("")}</div></div>`).join("");
  const nv = ops.nav.map((n) => `<button type="button" data-screen="${esc(n.screen)}">${esc(n.label)}</button>`).join("");
  return `<h4>조작</h4><div class="ops" data-ops="${esc(ops.id)}">${gs}${nv ? `<div class="opg"><div class="opb">${nv}</div></div>` : ""}</div>`;
}
async function renderPanel() {
  const pn = $("scene3d-panel"), id = scene3d && scene3d.selected;
  if (!id) { pn.hidden = true; panelHtml = ""; $("scene3d").classList.remove("has-card"); return; }
  let info, ops;
  try { info = await call("engine", "part_info", { part: id }); ops = await call("engine", "part_ops", { part: id }); } catch (e) { console.error(e); return; }
  const rows = info.rows.map((r) => `<div class="l">${esc(r.label)}</div><div class="v"><span data-part-row="${esc(r.id)}">${r.missing ? "—" : esc(r.value)}</span>${r.unit ? `<span class="u" data-part-unit="${esc(r.id)}">${esc(r.unit)}</span>` : ""}</div>`).join("");
  const dims = info.dims.map((d) => `<div class="l">${esc(d.label)}</div><div class="v"><span data-part-dim="${esc(d.key)}">${esc(String(d.value))}</span><span class="u">${esc(d.unit)}</span><span class="tag" ${d.source ? `title="${esc(d.source)}"` : ""}>${esc(d.conf)}${d.source ? " 출처 표기" : ""}</span></div>`).join("");
  const html = `<button type="button" class="close" id="scene3d-panel-close" aria-label="닫기">✕</button><h3 data-part-name="${esc(info.id)}">${esc(info.name)}</h3><div class="desc">${esc(info.desc)}</div>`
    + `<h4>지금 값 (조작 화면과 같은 값)</h4><div class="kv">${rows}</div>`
    + opsHtml(ops)
    + (dims ? `<h4>치수</h4><div class="kv">${dims}</div>` : "")
    + `<div class="banner">${esc(info.banner)}</div>`;
  if (html !== panelHtml) { panelHtml = html; pn.innerHTML = html; }
  pn.hidden = false;
  $("scene3d").classList.add("has-card");
}
function bindSceneTools() {
  const s = scene3d;
  s.onSelect = () => { panelHtml = ""; renderPanel(); };
  s.onLabels = (on) => $("sc-labels").setAttribute("aria-pressed", String(on));
  if (PLANT === "field") {   // 5K: 반응관 가까이 보기(앞을 가리는 외장은 숨김)
    const b = document.createElement("button"); b.type = "button"; b.dataset.view = "tube"; b.textContent = "반응관"; $("sc-views").appendChild(b);
    $("sc-views").classList.add("five");
  }
  const segs = [...document.querySelectorAll("#scene3d-tools [data-view]")];
  const markView = (name) => { for (const b of segs) b.classList.toggle("cur", b.dataset.view === name && name !== "home"); };
  for (const b of segs) b.addEventListener("click", () => {
    if (b.dataset.view === "tube") s.look.setNear(true); else { if (s.look.near) s.look.setNear(false); s.goView(b.dataset.view); }
    markView(b.dataset.view);
  });
  s.controls.addEventListener("start", () => markView(null));   // 손으로 돌리면 현재 시점 표시를 지움
  // 서랍: 좁은 화면에서는 처음에 닫아 장면을 가리지 않음. 슬라이더 위에서 휠을 굴리면 값이 바뀜(서랍 스크롤은 그 밖의 곳에서)
  const drawer = $("scene3d-tools"), tg = $("sc-drawer-toggle");
  const setDrawer = (open) => { drawer.classList.toggle("closed", !open); tg.setAttribute("aria-expanded", String(open)); };
  setDrawer(window.innerWidth > 760);
  tg.addEventListener("click", () => setDrawer(drawer.classList.contains("closed")));
  const paint = (el) => el.style.setProperty("--p", el.value + "%");
  for (const id of ["sc-section", "sc-explode"]) {
    const el = $(id); paint(el);
    el.addEventListener("input", () => paint(el));
    el.addEventListener("wheel", (e) => { e.preventDefault(); el.value = String(Math.max(0, Math.min(100, Number(el.value) + (e.deltaY < 0 ? 3 : -3)))); paint(el); el.dispatchEvent(new Event("input", { bubbles: true })); }, { passive: false });
  }
  $("sc-hide-frame").addEventListener("click", () => { const on = $("sc-hide-frame").getAttribute("aria-pressed") !== "true"; $("sc-hide-frame").setAttribute("aria-pressed", String(on)); s.setHidden("frame", on); });
  $("sc-labels").addEventListener("click", () => { s.setLabels($("sc-labels").getAttribute("aria-pressed") !== "true"); $("sc-labels").setAttribute("aria-pressed", String(s.labelsOn)); });
  $("sc-reset").addEventListener("click", () => {
    s.resetAll(); markView(null); $("sc-section").value = 0; $("sc-explode").value = 0; paint($("sc-section")); paint($("sc-explode")); $("sc-section-v").textContent = "0 %"; $("sc-explode-v").textContent = "0 %";
    $("sc-hide-frame").setAttribute("aria-pressed", "false"); $("sc-labels").setAttribute("aria-pressed", "false");
  });
  $("sc-section").addEventListener("input", () => { const v = Number($("sc-section").value); s.setSection(v / 100); $("sc-section-v").textContent = v + " %"; });
  $("sc-explode").addEventListener("input", () => { const v = Number($("sc-explode").value); s.setExplode(v / 100); $("sc-explode-v").textContent = v + " %"; });
  $("scene3d-panel").addEventListener("click", (e) => { if (e.target.id === "scene3d-panel-close") s.select(null); });
  // 5D-2: 발광·초점·사진·화질·속도 기록
  const LBL = { high: "높음", standard: "보통", low: "가벼움" };
  s.onFx = (fx) => { $("sc-bloom").setAttribute("aria-pressed", String(fx.bloom)); $("sc-dof").setAttribute("aria-pressed", String(fx.dof)); $("sc-preset").value = s.preset; };
  s.onDof = (on) => $("sc-dof").setAttribute("aria-pressed", String(on));
  s.onPerf = (fps, preset) => { $("sc-perf").textContent = `화면 속도 ${fps.toFixed(0)} 프레임/초 · 화질 ${LBL[preset]}`; $("sc-preset").value = preset; };
  s.onPhotoUi = (hidden) => $("scene3d").classList.toggle("photo", hidden);
  s.onFx(s.fx);
  $("sc-bloom").addEventListener("click", () => { s.setBloom(!s.fx.bloom); s.onFx(s.fx); });
  $("sc-dof").addEventListener("click", () => { s.setDof(!s.fx.dof); });
  $("sc-preset").addEventListener("change", () => { s.setPreset($("sc-preset").value); });
  // 5H: 보기 방식(기본·투명·분해도·온도)과 선화 스타일
  if (PLANT === "field") for (const [k, t] of [["gas", "가스"], ["film", "막"]]) {   // 5K: 정밀 엔진에서만
    const b = document.createElement("button"); b.type = "button"; b.dataset.look = k; b.textContent = t; $("look-modes").appendChild(b);
  }
  const LOOK_HINT = {
    gas: "관 안 SiH4 분압입니다. 아래에서 들어와 위로 가며 소모되어 줄어듭니다.", film: "웨이퍼에 지금까지 쌓인 막 두께입니다. 아래쪽이 먼저 두꺼워집니다.", solid: "실제 색에 가까운 밝은 모습입니다.", xray: "겉을 투명하게 해서 안쪽 부품이 보입니다. 위의 단면 슬라이더와 같이 쓸 수 있습니다.", explode: "부품 묶음을 위로 띄워 구조를 보여 줍니다. 간격은 보기 좋게 띄운 것입니다.", heat: "히터 5구간 온도를 색으로 칠합니다. 값은 엔진이 알려 준 온도입니다." };
  const lookBtns = [...document.querySelectorAll("#look-modes [data-look]")];
  const paintLook = () => {
    const st = s.look.state();
    for (const b of lookBtns) { b.classList.toggle("cur", b.dataset.look === st.mode); b.setAttribute("aria-pressed", String(b.dataset.look === st.mode)); }
    $("sc-line").hidden = st.mode !== "explode"; $("sc-line").setAttribute("aria-pressed", String(st.line));
    $("look-hint").textContent = LOOK_HINT[st.mode];
  };
  s.onLook = paintLook;
  for (const b of lookBtns) b.addEventListener("click", () => s.look.setMode(b.dataset.look));
  $("sc-line").addEventListener("click", () => s.look.setLine(!s.look.line));
  paintLook();
  $("sc-photo").addEventListener("click", async () => {
    const r = await s.photo(2);
    if (!r.blob) return;
    const d = new Date(), z = (n) => String(n).padStart(2, "0");
    const a = document.createElement("a");
    a.href = URL.createObjectURL(r.blob); a.download = `입체장면_${d.getFullYear()}${z(d.getMonth() + 1)}${z(d.getDate())}_${z(d.getHours())}${z(d.getMinutes())}${z(d.getSeconds())}.png`;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 2000);
  });
  $("sc-rec").addEventListener("click", () => {
    if (!s.recActive()) { s.recStart(); $("sc-rec").setAttribute("aria-pressed", "true"); $("sc-rec").textContent = "속도 기록 끝내기"; return; }
    const r = s.recStop();
    $("sc-rec").setAttribute("aria-pressed", "false"); $("sc-rec").textContent = "속도 기록 시작";
    if (r) $("sc-perf").textContent = `기록 평균 ${r.avgFps.toFixed(1)} 프레임/초 · ${r.seconds.toFixed(0)}초 · 화질 ${LBL[r.preset]}`;
  });
}
$("scene3d-btn").addEventListener("click", () => { setMenu(false); if (!scene3dOpen) startScene(); });

// ------------------------------------------------------------------ 시험 손잡이
window.__test = {
  ready: false,
  mode: MODE,
  stats, T,
  setManual(v) { manual = !!v; },
  stopEngine() { engineStopped = true; if (workers.engine) workers.engine.terminate(); },
  call: (w, m, a) => call(w, m, a),
  act: (c, a) => queued(() => act(c, a)),
  go,
  refresh: () => queued(refresh),
  advance: (n, stopAt, stop) => queued(() => advance(n, stopAt, stop)),
  runTo: (t) => queued(async () => { const h = ui.header; let cur = h ? h.sim_t : 0; while (cur + 1e-9 < t) { const a = await advance(Math.min(2000, Math.ceil((t - cur) / 0.5)), t); cur = a.t; } return cur; }),
  state: () => ({ header: ui.header, commands: ui.commands, view: ui.view, dep: ui.dep, screen, speed, paused }),
  depStatus: () => depProgress,
  depSlot: (n) => { depSlot = n; return refreshDeposit(); },
  internals: (a) => call("engine", "internals", a || {}),
  setSpeed: (s) => queued(() => act("sim.speed", s)),
  lastDownload: () => lastDownload,
  clearAlarmRecs: () => { T.alarmRecs.length = 0; seenCodes.clear(); },
  resetBlock: () => { T.maxBlock = 0; T.longTasks.length = 0; },
  commLost: () => commLost,
  pushDeposit: () => pushDeposit(),
  openScene3d, closeScene3d, startScene, scene3d: () => scene3d,
  rpcLog: () => rpcLog.slice(), clearRpcLog: () => { rpcLog.length = 0; },
  scene: () => (scene3d ? scene3d.readout() : null),
  renderPanel: () => queued(renderPanel),
  sceneSync: () => queued(sceneSync),
  waitDeposit: async (timeoutMs) => { const t0 = performance.now(); while (performance.now() - t0 < timeoutMs) { if (depProgress.total > 0 && depProgress.done >= depProgress.total && depProgress.version === engineVersion) return true; await new Promise((r) => setTimeout(r, 200)); } return false; },
};

(async function main() {
  try {
    if (!HMI.on) $("screen").innerHTML = `<h1>준비 중</h1><div class="block wide txt"><div>파이썬 엔진을 준비하는 중입니다. 처음에는 1분 안팎 걸릴 수 있습니다.</div></div>`;
    await startWorkers();
    if (PLANT === "field") await call("engine", "configure", { plant: "field" });
    await refresh();
    if (PLANT === "field") await restoreLibrary();
    window.__test.ready = true; T.readyAt = performance.now();
    lastOk = performance.now();
    setInterval(loop, 100);
    depLoop();
    if (START_SCENE) await startScene();   // 5F: 기본 화면은 입체 장면
  } catch (e) {
    console.error(e);
    document.body.classList.remove("scene-open");
    $("screen").innerHTML = `<h1>시작하지 못했습니다</h1><div class="block wide txt"><div>${esc(e.message)}</div></div>`;
  }
})();
