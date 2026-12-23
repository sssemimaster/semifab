"use strict";
// 5L 조작 화면. 파이썬이 준 화면 자료(view)를 새 모양으로 그린다. 값의 글자는 파이썬이 정한 것을 그대로 쓰고, 여기서는 배치·그림·입력만 한다.
// 앞 단계 화면(?plant=lumped)에서는 켜지지 않는다(HMI.on = false). docs/phase5l_preregistration.md
const HMI = { on: new URLSearchParams(location.search).get("plant") !== "lumped" };
(() => {
  const E = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  const el = (id) => document.getElementById(id);
  const narrow = () => window.innerWidth <= 760;
  const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
  const hms = (s) => { s = Math.max(0, Math.floor(s + 1e-9)); const z = (n) => String(n).padStart(2, "0"); return `${z(Math.floor(s / 3600))}:${z(Math.floor(s / 60) % 60)}:${z(s % 60)}`; };
  const mmss = (s) => { s = Math.max(0, Math.round(s)); return s >= 3600 ? `${Math.floor(s / 3600)}시간 ${Math.floor(s / 60) % 60}분` : `${Math.floor(s / 60)}분 ${String(s % 60).padStart(2, "0")}초`; };

  // ------------------------------------------------------------ 그림 기호
  const P = {
    main: "M4 20V9l8-5 8 5v11M9 20v-6h6v6", physics: "M12 3v4M12 17v4M3 12h4M17 12h4M12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6", transport: "M3 7h11v9H3zM14 10h4l3 3v3h-7M7 19a1.6 1.6 0 1 0 0-3.2A1.6 1.6 0 0 0 7 19M17 19a1.6 1.6 0 1 0 0-3.2 1.6 1.6 0 0 0 0 3.2",
    temp: "M10 14V5a2 2 0 1 1 4 0v9a4 4 0 1 1-4 0", gas: "M3 9h11a3 3 0 1 0-3-3M3 14h15a3 3 0 1 1-3 3M3 11.5h7", cabinet: "M6 3h12v18H6zM10 7h4M10 11h4M15 16v1", utility: "M12 3v5M8 5v4a4 4 0 0 0 8 0V5M12 13v8",
    recipe: "M6 3h9l4 4v14H6zM9 11h7M9 15h7", alarm: "M12 4a6 6 0 0 1 6 6v4l2 3H4l2-3v-4a6 6 0 0 1 6-6M10 20h4", trend: "M4 4v16h16M7 15l4-5 3 3 5-7", result: "M4 18h16M6 18V9h3v9M11 18V5h3v13M16 18v-6h3v6", monitor: "M12 4a8 8 0 1 0 0 16 8 8 0 0 0 0-16M12 12h.01M12 8h.01M12 16h.01M8 12h.01M16 12h.01",
    auth: "M12 12a4 4 0 1 0 0-8 4 4 0 0 0 0 8M5 20a7 7 0 0 1 14 0", analysis: "M10 4a6 6 0 1 0 0 12 6 6 0 0 0 0-12M15 15l5 5", lab: "M9 3h6M10 3v6l-5 9a2 2 0 0 0 2 3h10a2 2 0 0 0 2-3l-5-9V3", spc: "M3 12h3l2-5 3 10 3-7 2 4h5M3 5h18M3 19h18",
    train: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18M9.5 9.5a2.5 2.5 0 1 1 3.5 2.3c-.7.3-1 .8-1 1.7M12 17h.01", library: "M4 5h6v15H4zM10 5h4v15h-4M15 6l4-1 3 14-4 1z", scene: "M12 3l8 4.5v9L12 21l-8-4.5v-9zM12 12l8-4.5M12 12v9M12 12L4 7.5", sim: "M4 7h10M18 7h2M4 17h2M10 17h10M16 5v4M8 15v4",
    play: "M7 4l13 8-13 8z", pause: "M8 5v14M16 5v14", stop: "M6 6h12v12H6z", check: "M4 12l5 5L20 6", reset: "M4 12a8 8 0 1 0 3-6M4 4v4h4", power: "M12 3v9M7 6a8 8 0 1 0 10 0", list: "M5 6h14M5 12h14M5 18h9", theme: "M12 3a9 9 0 1 0 0 18zM12 3a9 9 0 0 1 0 18", save: "M12 4v11M7 11l5 5 5-5M4 20h16", menu: "M4 6h16M4 12h16M4 18h16", up: "M12 20V6M6 11l6-6 6 6",
  };
  const ic = (n) => (P[n] ? `<svg class="ic" viewBox="0 0 24 24" aria-hidden="true"><path d="${P[n]}"/></svg>` : "");
  const CTL_ICON = { "cmd.initialize": "power", "cmd.select_recipe": "recipe", "cmd.start": "play", "cmd.hold": "pause", "cmd.resume": "play", "cmd.abort": "stop", "cmd.ack": "check", "cmd.reset": "reset", "alarm.ack": "check", "trend.csv": "save", "library.export": "save", "library.save": "recipe", "pm.clean": "reset", "lab.grid": "lab", "lab.tune": "temp", "lab.loads": "transport", "spc.run": "spc", "train.start": "play", "train.stop": "stop" };
  const PRIMARY = new Set(["cmd.start", "cmd.resume", "cmd.select_recipe", "lab.tune", "spc.run", "train.start", "library.save", "recipe.offsets"]);
  const DANGER = new Set(["cmd.abort", "emo.press", "pm.clean", "library.retire"]);
  const cls = (id, on) => (on ? "on" : DANGER.has(id) ? "dan" : PRIMARY.has(id) ? "pri" : "");
  const attrs = (c) => `data-control="${E(c.id)}" data-arg="${E(JSON.stringify(c.arg ?? null))}"${c.enabled ? "" : " disabled"}`;
  const btn = (c, label, extra = "") => `<button type="button" ${attrs(c)} class="btn ${cls(c.id, false)} ${extra}">${ic(CTL_ICON[c.id])}${E(label ?? c.label)}</button>`;

  // ------------------------------------------------------------ 있는 요소를 고쳐 쓰는 갱신: 누르는 중인 단추·입력 중인 칸·초점을 지킨다
  const keyOf = (n) => (n.nodeType === 1 ? n.getAttribute("data-k") || n.id || null : null);
  const alike = (a, b) => a && a.nodeType === b.nodeType && a.nodeName === b.nodeName && keyOf(a) === keyOf(b);
  function sync(a, b) {
    const keyed = new Map();
    for (const c of a.childNodes) { const k = keyOf(c); if (k) keyed.set(k, c); }
    let at = a.firstChild;
    for (const n of [...b.childNodes]) {
      const k = keyOf(n), hit = k && keyed.get(k);
      if (hit && hit !== at && hit.nodeName === n.nodeName) { a.insertBefore(hit, at); at = hit; }
      if (alike(at, n)) { patch(at, n); at = at.nextSibling; } else a.insertBefore(n, at);
    }
    while (at) { const nx = at.nextSibling; at.remove(); at = nx; }
  }
  function patch(a, b) {
    if (a.nodeType !== 1) { if (a.nodeValue !== b.nodeValue) a.nodeValue = b.nodeValue; return; }
    const busy = a === document.activeElement || a.dataset.drag === "1";
    for (const at of [...a.attributes]) if (!b.hasAttribute(at.name) && !(a.nodeName === "DETAILS" && at.name === "open")) a.removeAttribute(at.name);
    for (const at of b.attributes) if (a.getAttribute(at.name) !== at.value) a.setAttribute(at.name, at.value);
    if (a.nodeName === "INPUT") { if (!busy && a.value !== b.getAttribute("value")) a.value = b.getAttribute("value"); return; }
    sync(a, b);
  }
  const paint = (node, html) => { if (!node || node._h === html) return false; node._h = html; const t = document.createElement("template"); t.innerHTML = html; sync(node, t.content); return true; };
  HMI.paint = paint;
  HMI.renderMs = []; let chromeMs = 0;

  // ------------------------------------------------------------ 값·확신도
  const CONF = { "[미규명 가설]": ["가설", "h"], "[문헌 외삽]": ["외삽", ""], "[검증된 물리식]": ["물리식", ""] };
  let confSeen = new Set();
  const conf = (t) => { if (!t) return ""; confSeen.add(t); const [s, c] = CONF[t] || [t, ""]; return `<span class="conf ${c}" data-conf="1" title="확신도 ${E(t)}">${E(s)}</span>`; };
  const unitOf = (r) => (r.unit ? `<span class="u">${E(r.unit)}</span>` : "");
  let R = {}, used = new Set(), B = {};
  const index = (blocks) => {
    R = {}; B = {}; used = new Set(); confSeen = new Set();
    for (const b of blocks) { if (b.id) B[b.id] = b; if (b.type === "kv") for (const r of b.rows) R[r.id] = r; }
  };
  const val = (id, noUnit) => { const r = R[id]; if (!r) return ""; used.add(id); return `<span data-id="${E(id)}">${E(r.value)}</span>${noUnit ? "" : unitOf(r)}${conf(r.conf)}`; };
  const kvHtml = (rows) => `<div class="kv">${rows.map((r) => `<div class="l">${E(r.label)}</div><div class="v ${r.state || ""}"><span data-id="${E(r.id)}">${E(r.value)}</span>${unitOf(r)}${conf(r.conf)}</div>`).join("")}</div>`;

  // ------------------------------------------------------------ 차트: 화면 너비 그대로 그려 글자가 늘 같은 크기, 짚으면 값이 나온다
  HMI.charts = new Map();
  HMI.ticks = (a, b, n) => {   // 1·2·2.5·5 × 10ⁿ 간격
    if (!(b > a)) { b = a + 1; }
    const raw = (b - a) / Math.max(1, n), p = 10 ** Math.floor(Math.log10(raw)), m = raw / p;
    const st = (m <= 1 ? 1 : m <= 2 ? 2 : m <= 2.5 ? 2.5 : m <= 5 ? 5 : 10) * p, out = [];
    for (let i = Math.ceil(a / st - 1e-9); i * st <= b + st * 1e-9; i++) out.push(Number((i * st).toPrecision(12)));
    return out;
  };
  const num = (v) => { const a = Math.abs(v); return a !== 0 && (a >= 1e6 || a < 1e-3) ? v.toExponential(1) : Number(v.toPrecision(6)).toLocaleString("en-US", { maximumFractionDigits: 6 }); };
  const LIMIT = new Set(["상한", "하한", "가운데"]);
  const chart = (b, width, height) => {
    const all = b.series.filter((s) => s.points.length);
    if (!all.length) return `<div class="empty">아직 그릴 값이 없습니다. 장비를 진행하면 나타납니다.</div>`;
    const time = b.xlabel === "시각(s)", log = b.ylog;
    const W = Math.max(280, Math.round(width)), H = height || (narrow() ? 230 : 270);
    const f = (y) => (log ? Math.log10(Math.max(y, 1e-9)) : y);
    let x0 = Infinity, x1 = -Infinity, y0 = Infinity, y1 = -Infinity;
    for (const s of all) for (const p of s.points) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, f(p[1])); y1 = Math.max(y1, f(p[1])); }
    if (x1 === x0) x1 = x0 + 1;
    const small = Math.max(Math.abs(y1), Math.abs(y0), 1e-9) * 1e-4;
    if (y1 - y0 < small) { const c = (y0 + y1) / 2; y0 = c - small / 2 - 1e-9; y1 = c + small / 2 + 1e-9; }
    const pad = (y1 - y0) * 0.06; y0 -= pad; y1 += pad;
    const yt = log ? HMI.ticks(Math.floor(y0), Math.ceil(y1), 5).filter((v) => Number.isInteger(v) && v >= y0 && v <= y1) : HMI.ticks(y0, y1, 5);
    const ytx = yt.map((v) => num(log ? 10 ** v : v));
    const L = 14 + 7.2 * Math.max(3, ...ytx.map((t) => t.length)), Rr = 14, T = 12, Bm = 38;
    const X = (x) => L + ((x - x0) / (x1 - x0)) * (W - L - Rr), Y = (y) => H - Bm - ((f(y) - y0) / (y1 - y0)) * (H - Bm - T);
    const nx = Math.max(2, Math.floor((W - L) / 90));
    const xt = time ? HMI.ticks(x0 / 60, x1 / 60, nx).map((v) => v * 60) : HMI.ticks(x0, x1, nx);
    HMI.charts.set(b.id, { b, x0, x1, L, W, H, Rr, T, Bm, Y, X, time, all, yt, xt: time ? xt.map((v) => v / 60) : xt });
    let g = "";
    yt.forEach((v, i) => { const y = Y(log ? 10 ** v : v).toFixed(1); g += `<line class="g" x1="${L}" x2="${W - Rr}" y1="${y}" y2="${y}"/><text x="${L - 7}" y="${+y + 4}" text-anchor="end">${ytx[i]}</text>`; });
    xt.forEach((v) => { const x = X(v).toFixed(1); g += `<text x="${x}" y="${H - Bm + 17}" text-anchor="middle">${time ? hms(v).slice(0, 5) : num(v)}</text>`; });
    g += `<text x="${((L + W - Rr) / 2).toFixed(0)}" y="${H - 5}" text-anchor="middle">${E(time ? "장비 시각(시:분)" : b.xlabel)}</text>`;
    let k = 0;
    const col = all.map((s) => (LIMIT.has(s.name) ? "var(--ink2)" : `var(--s${(k++ % 5) + 1})`));
    all.forEach((s, i) => {
      const d = s.points.map((p) => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(" ");
      g += `<polyline class="ln" points="${d}" style="stroke:${col[i]}"${LIMIT.has(s.name) ? ' stroke-dasharray="6 5" stroke-width="1.4"' : ""}/>`;
      if (s.points.length <= 45 && !LIMIT.has(s.name) && s.points.length > 1 && all.some((q) => LIMIT.has(q.name))) g += s.points.map((p) => `<circle cx="${X(p[0]).toFixed(1)}" cy="${Y(p[1]).toFixed(1)}" r="3.4" style="fill:${col[i]}"/>`).join("");
    });
    const lg = all.length > 1 ? `<div class="lg">${all.map((s, i) => `<span><i class="${LIMIT.has(s.name) ? "dash" : ""}" style="--c:${col[i]}"></i>${E(s.name)}</span>`).join("")}</div>` : "";
    return `${lg}<svg class="hc" data-chart="${E(b.id)}" viewBox="0 0 ${W} ${H}" height="${H}" role="img" aria-label="${E(b.title)}">${g}</svg>`;
  };
  const spark = (pts, w = 74, h = 26) => { if (!pts || pts.length < 2) return ""; const a = Math.min(...pts), b = Math.max(...pts), s = b - a || 1; return `<svg viewBox="0 0 ${w} ${h}" preserveAspectRatio="none" aria-hidden="true"><polyline fill="none" stroke="var(--ink2)" stroke-width="1.5" vector-effect="non-scaling-stroke" points="${pts.map((v, i) => `${(i / (pts.length - 1) * w).toFixed(1)},${(h - 3 - (v - a) / s * (h - 6)).toFixed(1)}`).join(" ")}"/></svg>`; };

  // 짚은 자리의 값
  let tip, tipx;
  HMI.probe = (id, clientX) => {   // 짚은 x 에서 가장 가까운 점들(시험도 이것을 씀)
    const c = HMI.charts.get(id), node = document.querySelector(`svg[data-chart="${CSS.escape(id)}"]`);
    if (!c || !node) return null;
    const r = node.getBoundingClientRect(), sc = c.W / r.width, x = c.x0 + ((clientX - r.left) * sc - c.L) / (c.W - c.L - c.Rr) * (c.x1 - c.x0);
    const main = c.all.find((s) => !LIMIT.has(s.name)) || c.all[0];
    let q = main.points[0];
    for (const p of main.points) if (Math.abs(p[0] - x) < Math.abs(q[0] - x)) q = p;
    const rows = c.all.map((s) => { let n = s.points[0]; for (const p of s.points) if (Math.abs(p[0] - q[0]) < Math.abs(n[0] - q[0])) n = p; return { name: s.name, x: n[0], y: n[1] }; });
    return { x: q[0], rows, left: r.left + c.X(q[0]) / sc, top: r.top, height: r.height, unit: c.b.ylabel, time: c.time, xlabel: c.b.xlabel };
  };
  const hideTip = () => { if (tip) { tip.hidden = tipx.hidden = true; } };
  const showTip = (e) => {
    const s = e.target.closest && e.target.closest("svg.hc");
    if (!s) return hideTip();
    const d = HMI.probe(s.dataset.chart, e.clientX);
    if (!d) return hideTip();
    let k = 0;
    tip.innerHTML = `<b>${d.time ? hms(d.x) : `${E(d.xlabel.replace(/\(.*\)/, ""))} ${num(d.x)}`}</b>` + d.rows.map((r) => `<div><i style="--c:${LIMIT.has(r.name) ? "var(--ink2)" : `var(--s${(k++ % 5) + 1})`}"></i>${E(r.name)} ${num(Number(r.y.toPrecision(6)))} ${E(d.unit)}</div>`).join("");
    tip.hidden = tipx.hidden = false;
    tipx.style.left = `${d.left}px`; tipx.style.top = `${d.top}px`; tipx.style.height = `${d.height}px`;
    const w = tip.offsetWidth, h = tip.offsetHeight;
    tip.style.left = `${clamp(d.left + 14 + w > innerWidth - 8 ? d.left - w - 14 : d.left + 14, 6, innerWidth - w - 6)}px`; tip.style.top = `${clamp(e.clientY - h - 12, 6, innerHeight - h - 6)}px`;
  };

  // ------------------------------------------------------------ 블록 하나(정해진 그림이 없는 화면은 이것으로)
  let wide = 1000;
  const cell = (c, r) => { if (c !== null && typeof c === "object") return c.control ? `<td>${btn(c.control)}</td>` : `<td class="r" data-id="${E(c.id)}">${E(c.text)}</td>`; return `<td class="${r ? "r" : ""}">${CONF[c] ? conf(c) : E(c)}</td>`; };
  const isNum = (c) => (c !== null && typeof c === "object" ? !c.control : c === "—" || c === "" || /^[+−-]?[\d.,]+(e[+-]?\d+)?$/.test(String(c)));
  const EMPTY = { "alarm.active": "지금 걸린 경보가 없습니다.", "alarm.history": "이번에 켠 뒤로 경보가 없었습니다.", "library.table": "저장한 버전이 없습니다. 레시피 화면에서 값을 정하고 위의 저장을 누르세요.", "library.runs": "끝난 런이 없습니다. 런을 한 번 끝내면 여기에 남습니다.", "library.audit": "기록이 없습니다.", "transport.carriers": "장비에 FOUP 이 없습니다. 위에서 종류를 골라 올리세요." };
  const tableHtml = (b, mark) => {
    if (!b.rows.length) return `<div class="empty">${E(EMPTY[b.id] || "내용이 없습니다.")}</div><table hidden><thead><tr>${b.columns.map((c) => `<th>${E(c)}</th>`).join("")}</tr></thead></table>`;
    const num1 = b.columns.map((_, i) => b.rows.every((r) => isNum(r[i])) && b.rows.some((r) => r[i] !== "" && r[i] !== "—"));
    return `<div class="tw"><table><thead><tr>${b.columns.map((c, i) => `<th class="${num1[i] ? "r" : ""}">${E(c)}</th>`).join("")}</tr></thead><tbody>${b.rows.map((r) => `<tr class="${mark && mark(r) ? "now" : ""}">${r.map((c, i) => cell(c, num1[i])).join("")}</tr>`).join("")}</tbody></table></div>`;
  };
  const controlsHtml = (items) => {
    const seg = items.length > 1 && items.every((c) => c.id === items[0].id && c.enabled) && items.some((c) => c.on);
    if (seg) return `<div class="sg" role="group">${items.map((c) => `<button type="button" ${attrs(c)} class="${c.on ? "on" : ""}" aria-pressed="${c.on}">${E(c.label)}</button>`).join("")}</div>`;
    return `<div class="ctls">${items.map((c) => `<button type="button" ${attrs(c)} class="${cls(c.id, c.on)}">${ic(CTL_ICON[c.id])}${E(c.label)}</button>`).join("")}</div>`;
  };
  const sec = (k, size, title, body, extra = "") => `<section class="block ${size}" data-k="${E(k)}" data-id="${E(k)}">${title ? `<h3>${title}</h3>` : ""}${body}${extra}</section>`;
  const block = (b) => {
    const k = b.id || b.title || b.type;
    switch (b.type) {
      case "banner": return `<div class="banner ${E(b.state)}" data-k="${E(k)}" data-id="${E(b.id)}" role="${b.state === "alarm" ? "alert" : "status"}">${E(b.text)}</div>`;
      case "kv": return b.rows.length ? sec(k, "", E(b.title), kvHtml(b.rows)) : "";
      case "table": {
        const t = tableHtml(b);
        return sec(k, "wide", E(b.title), b.rows.length > 30 ? `<details class="big" data-k="${E(k)}.d"><summary>${b.rows.length}줄 보기</summary>${t}</details>` : t);
      }
      case "controls": return sec(k, b.items.length > 4 ? "w8" : "", E(b.title), controlsHtml(b.items));
      case "chart": { const half = !narrow() && window.innerWidth > 1180 && /^(physics\.chart|layer\.radial|result\.radial|hmi\.gas)/.test(b.id || ""); return sec(k, half ? "half" : "wide", E(b.title) + conf(b.conf), chart(b, (half ? wide / 2 - 6 : wide) - 30)); }
      case "text": return `<section class="block wide txt" data-k="${E(k)}" data-id="${E(b.id)}">${b.lines.map((l) => `<div>${E(l)}</div>`).join("")}</section>`;
      case "slotmap": return sec(k, "wide", E(b.title), slotmap(b));
      case "form": return form(b);
      default: return "";
    }
  };
  HMI.block = block;
  const slotmap = (b) => `<div class="slots" style="grid-template-columns:repeat(${b.cols},minmax(0,1fr))">${b.cells.map((c) => `<div class="slot ${c.filled ? c.kind : "empty"}${c.bad ? " bad" : ""}" title="${E(c.title)}">${c.n}</div>`).join("")}</div>${(b.legend || []).length ? `<div class="legend">${b.legend.map((l) => `<span><i class="slot ${l.kind}"></i>${E(l.label)}</span>`).join("")}</div>` : ""}`;

  // ------------------------------------------------------------ 설정 대비 막대
  // norm: 정상 범위(±), full: 막대 끝(±). 색은 정상 범위를 벗어났을 때만
  const dev = (name, id, v, set, setText, norm, full, sp) => {
    const r = R[id]; if (!r) return "";
    const has = set !== null && set !== undefined && v !== null, d = has ? v - set : 0, x = clamp(50 + d / full * 50, 1, 99), off = has && Math.abs(d) > norm;
    return `<div class="dv" data-k="dv.${E(id)}"><div class="nm">${E(name)}</div><div class="val">${val(id)}</div><div class="bar" title="${has ? `설정에서 ${d >= 0 ? "+" : ""}${num(Number(d.toPrecision(3)))} ${E(r.unit)}` : "지금은 설정이 없습니다"}">${has ? `<span class="rail"></span><span class="ok" style="left:${50 - norm / full * 50}%;width:${norm / full * 100}%"></span><span class="sp"></span><span class="pt ${off ? "off" : ""}" style="left:${x.toFixed(1)}%"></span>` : `<span class="rail"></span>`}</div><div class="set">${setText}</div></div>`;
  };

  // ------------------------------------------------------------ 반응로 단면도
  const STOPS = [[20, "2b3a8f"], [150, "1f78d1"], [300, "27b5c4"], [450, "4fbf6a"], [550, "f2d03b"], [650, "f08a2c"], [750, "d7263d"]].map(([t, h]) => [t, [0, 2, 4].map((i) => parseInt(h.slice(i, i + 2), 16))]);
  const heat = (T) => { let i = 0; while (i < 5 && T > STOPS[i + 1][0]) i++; const [a, p] = STOPS[i], [b, q] = STOPS[i + 1], k = clamp((T - a) / (b - a), 0, 1); return `rgb(${p.map((v, c) => Math.round(v + (q[c] - v) * k)).join(",")})`; };
  const mimic = (l, w) => {
    const W = clamp(Math.round(w), 320, 400), cx = W / 2, top = 26, H = 300, ty = top + H, r = Math.min(62, W * 0.145), hw = 15, gap = 9;
    const drop = (1 - l.boat) * 286, bh = H * 0.72, by = top + H * 0.17 + drop;   // 보트 윗선
    let s = `<svg class="mimic" viewBox="0 0 ${W} 640" role="img" aria-label="반응로 단면도">`;
    // 히터 5구역
    l.zones.forEach((z, i) => {
      const y = top + 14 + i * (H - 14) / 5, h = (H - 14) / 5 - 4, p = clamp(z.power / l.pmax, 0, 1);
      for (const sx of [-1, 1]) { const x = sx < 0 ? cx - r - gap - hw : cx + r + gap; s += `<rect class="body" x="${x}" y="${y}" width="${hw}" height="${h}"/><rect x="${x + 2}" y="${(y + h - 2 - (h - 4) * p).toFixed(1)}" width="${hw - 4}" height="${((h - 4) * p).toFixed(1)}" fill="${z.contactor ? "var(--bad-fill)" : "var(--ink2)"}"/>`; }
      const id = ["U", "CU", "C", "CL", "L"][i], rr = R[`main.zone.${id}.temp`];
      s += `<text x="4" y="${y + h / 2 - 5}">${E(z.name)}</text><text class="big" x="4" y="${y + h / 2 + 14}">${rr ? E(rr.value) : "—"}</text><text x="${W - 4}" y="${y + h / 2 + 5}" text-anchor="end">${z.contactor ? "접촉기 열림" : `${Math.round(z.power)} W`}</text>`;
    });
    // 반응관
    s += `<path class="body" d="M${cx - r} ${ty}V${top + r * 0.7}Q${cx - r} ${top} ${cx} ${top}Q${cx + r} ${top} ${cx + r} ${top + r * 0.7}V${ty}"/>`;
    // 보트와 웨이퍼
    const ww = r - 13;
    s += `<g><rect x="${cx - ww + 6}" y="${(by + bh).toFixed(1)}" width="${2 * ww - 12}" height="${(H * 0.11).toFixed(1)}" class="body"/>`;
    if (l.wafer_T) { for (let i = 0; i < 120; i++) { const T = l.wafer_T[i]; if (T === null) continue; s += `<rect x="${cx - ww}" y="${(by + bh - (i + 1) * bh / 120).toFixed(2)}" width="${2 * ww}" height="${(bh / 120 + 0.25).toFixed(2)}" fill="${heat(T)}"/>`; } }
    else if (l.wafers) s += `<rect x="${cx - ww}" y="${(by + bh * (1 - l.wafers / 120)).toFixed(1)}" width="${2 * ww}" height="${(bh * l.wafers / 120).toFixed(1)}" fill="var(--band)"/>`;
    s += `<path class="st" d="M${cx - ww - 3} ${by.toFixed(1)}V${(by + bh).toFixed(1)}M${cx + ww + 3} ${by.toFixed(1)}V${(by + bh).toFixed(1)}M${cx - ww - 3} ${by.toFixed(1)}H${cx + ww + 3}"/><rect x="${cx - r - 8}" y="${(ty + 30 + drop).toFixed(1)}" width="${2 * r + 16}" height="9" fill="var(--ink2)"/></g>`;
    // 매니폴드, 가스(왼쪽), 배기(오른쪽)
    const my = ty + 2, gin = l.sih4 > 0 || l.n2 > 0;
    s += `<path class="body" d="M${cx - r - 8} ${my}H${cx - r}V${my + 27}H${cx - r - 8}zM${cx + r} ${my}H${cx + r + 8}V${my + 27}H${cx + r}z"/>`;
    s += `<path class="pipe ${gin ? "on" : ""}" d="M8 ${my + 13}H${cx - r - 8}"/>${gin ? `<path class="flow" d="M8 ${my + 13}H${cx - r - 8}"/>` : ""}`;
    s += `<text x="4" y="${my + 40}">SiH4</text><text class="big" x="4" y="${my + 59}">${E((R["main.sih4.flow"] || {}).value)}</text><text x="4" y="${my + 80}">N2</text><text class="big" x="4" y="${my + 99}">${E((R["main.n2.flow"] || {}).value)}</text>`;
    const ex = W - 34, on = l.vac && l.pump, a = (1 - l.throttle) * 80;
    s += `<path class="pipe ${on ? "on" : ""}" d="M${cx + r + 8} ${my + 13}H${ex}V${my + 150}"/>${on ? `<path class="flow" d="M${cx + r + 8} ${my + 13}H${ex}V${my + 150}"/>` : ""}`;
    s += `<circle class="body" cx="${ex}" cy="${my + 58}" r="15"/><line x1="${ex}" x2="${ex}" y1="${my + 45}" y2="${my + 71}" class="st" style="stroke-width:4" transform="rotate(${l.vac ? a.toFixed(0) : 90} ${ex} ${my + 58})"/><text x="${ex - 22}" y="${my + 54}" text-anchor="end">스로틀</text><text class="big" x="${ex - 22}" y="${my + 72}" text-anchor="end">${l.vac ? Math.round(l.throttle * 100) + " %" : "닫힘"}</text>`;
    s += `<circle class="body ${l.pump ? "" : "bad"}" cx="${ex}" cy="${my + 128}" r="21"/><path class="st ${l.pump ? "" : "bad"}" d="M${ex - 10} ${my + 138}L${ex} ${my + 114}L${ex + 10} ${my + 138}z"/><text x="${ex - 28}" y="${my + 132}" text-anchor="end">펌프 ${l.pump ? "운전" : "정지"}</text>`;
    s += `<text x="${ex + 24}" y="${my + 178}" text-anchor="end">챔버 압력</text><text class="big" x="${ex + 24}" y="${my + 197}" text-anchor="end">${E((R["main.pressure"] || {}).value)} ${E((R["main.pressure"] || {}).unit)}</text>`;
    s += `<text x="4" y="${my + 178}">웨이퍼 ${l.wafers}장</text><text x="4" y="${my + 197}">노구 ${l.door ? "닫힘" : "열림"}</text></svg>`;
    return s + (l.wafer_T ? `<div class="ramp" style="background:linear-gradient(90deg,${STOPS.map(([t, c]) => `rgb(${c}) ${((t - 20) / 7.3).toFixed(1)}%`).join(",")})"></div><div class="rampt"><span>20 °C</span><span>웨이퍼 온도(정밀 엔진)${conf("[미규명 가설]")}</span><span>750 °C</span></div>` : `<p class="empty" style="padding:4px 0 0">${l.locked ? "고장 진단 연습 중이라 웨이퍼 온도를 숨겼습니다." : "보트에 웨이퍼가 없습니다."}</p>`);
  };

  // ------------------------------------------------------------ 배관도
  const SYM = {
    valve: '<path d="M8 14l15 9-15 9zM38 14l-15 9 15 9z" class="f"/>', cyl: '<path d="M15 16q0-7 8-7t8 7v22H15zM20 9V5h6v4"/>', mfc: '<rect x="8" y="12" width="30" height="22"/><path d="M14 28l6-8 5 5 7-9"/>', tube: '<path d="M12 41V16q0-11 11-11t11 11v25z"/><path d="M17 20h12M17 25h12M17 30h12M17 35h12"/>', th: '<circle cx="23" cy="23" r="14"/><path d="M23 11v24" stroke-width="4" transform="rotate(var(--a,0) 23 23)" style="transform-origin:23px 23px;transform:rotate(var(--a,0deg))"/>', pump: '<circle cx="23" cy="23" r="16"/><path d="M13 31L23 9l10 22z"/>', scr: '<path d="M10 8h26v30H10zM10 18h26M10 28h26M16 13h.1M23 13h.1M30 13h.1M16 23h.1M23 23h.1M30 23h.1"/>', efs: '<circle cx="23" cy="23" r="15"/><path d="M15 23h13M23 17l6 6-6 6"/>',
  };
  const NODE = { "n.cyl": "cyl", "n.av": "valve", "n.efs": "efs", "n.sv": "valve", "n.mfc": "mfc", "n.n2": "mfc", "n.ch": "tube", "n.th": "th", "n.pump": "pump", "n.scr": "scr" };
  const KO = { open: "열림", ok: "정상", closed: "닫힘", fail: "이상" };
  const pid = (b, l) => {
    const N = Object.fromEntries(b.nodes.map((n) => [n.id, n])), v = narrow() || wide < 860;
    const q = { "n.mfc": val("gas.sih4.flow"), "n.n2": val("gas.n2.flow"), "n.ch": val("gas.pressure"), "n.th": val("gas.throttle") };
    const nd = (id, extra = "") => { const n = N[id]; return `<div class="nd ${n.state} ${extra}" data-k="${id}"${id === "n.th" ? ` style="--a:${l.vac ? Math.round((1 - l.throttle) * 80) : 90}deg"` : ""}><svg viewBox="0 0 46 46" aria-hidden="true">${SYM[NODE[id]]}</svg><div class="lb">${E(n.label)}</div><div class="sq"><div class="s">${KO[n.state]}</div>${q[id] ? `<div class="q">${q[id]}</div>` : ""}</div></div>`; };
    const up = l.cyl, a1 = up && l.av, a2 = a1 && !l.efs, a3 = a2 && l.sv, si = l.sih4 > 0, n2 = l.n2 > 0, ev = l.vac && l.pump;
    const pp = (on, go, extra = "") => `<div class="pp ${on ? "on" : ""} ${go ? "go" : ""} ${extra}"></div>`;
    const main = ["n.cyl", "n.av", "n.efs", "n.sv", "n.mfc", "n.ch", "n.th", "n.pump", "n.scr"], st = [[up, si], [a1, si], [a2, si], [a3, si], [si, si], [ev, ev], [ev, ev], [ev && l.scrubber, ev]];
    let s = "";
    main.forEach((id, i) => { if (v && id === "n.ch") s += nd("n.n2") + pp(n2, n2); s += nd(id); if (i < 8) s += pp(...st[i]); });
    if (!v) s += nd("n.n2", "n2") + pp(n2, n2, "up");
    return `<div class="pid ${v ? "v" : ""}" role="img" aria-label="배관도">${s}</div>`;
  };

  // ------------------------------------------------------------ 막대 계기
  const meter = (id, v, max, lim, note, low) => { const r = R[id]; if (!r) return ""; return `<div class="mt ${r.state || ""}" data-k="mt.${E(id)}"><div class="nm">${E(r.label)}</div><div class="val">${val(id)}</div><div class="b"><i style="width:${clamp(v / max * 100, 0, 100).toFixed(1)}%"></i>${lim.map((x) => `<em style="left:${(x / max * 100).toFixed(1)}%"></em>`).join("")}</div><div class="nt">${note}</div></div>`; };
  const toggle = (c, name, state, isOn, hint) => (c ? `<button type="button" role="switch" aria-checked="${isOn}" class="tg" ${attrs(c)}><span><b>${E(name)}</b> ${E(state)}<small>${E(hint)}</small></span><span class="k"></span></button>` : "");

  // ------------------------------------------------------------ 레시피 입력
  const STEP = { sih4_sccm: 5, temperature_C: 1, pressure_mTorr: 10, dep_time_s: 60, zone_offset_C: 0.5 };
  const form = (b) => {
    const l = live();
    const rows = b.fields.map((x) => {
      const f = x.arg.field, st = STEP[f] || 1, ap = l ? (f === "zone_offset_C" ? l.applied.zone_offset_C[x.arg.zone] : l.applied[f]) : null, dif = ap !== null && Number(x.value) !== Number(ap);
      const a = `data-form="${E(x.control)}" data-arg="${E(JSON.stringify(x.arg))}"${x.editable ? "" : " disabled"}`;
      const hi = f === "dep_time_s" ? Math.min(x.max, 7200) : x.max;
      return `<div class="rw" data-k="rw.${E(x.id)}"><label for="${E(x.id)}">${E(x.label)}<span class="rg">${x.min}~${x.max} ${E(x.unit)}</span></label><input type="range" aria-label="${E(x.label)} 슬라이더" data-for="${E(x.id)}" min="${x.min}" max="${hi}" step="${st}" value="${clamp(Number(x.value), x.min, hi)}" ${a}><span class="stp"><button type="button" data-step="${-st}" data-for="${E(x.id)}" aria-label="${E(x.label)} ${st} 줄이기"${x.editable && Number(x.value) > x.min ? "" : " disabled"}>−</button><input id="${E(x.id)}" data-id="${E(x.id)}" inputmode="decimal" value="${E(x.value)}" ${a}><button type="button" data-step="${st}" data-for="${E(x.id)}" aria-label="${E(x.label)} ${st} 늘리기"${x.editable && Number(x.value) < x.max ? "" : " disabled"}>+</button><span class="u">${E(x.unit)}</span></span><span class="ap ${dif ? "dif" : ""}">장비 값 ${ap === null ? "—" : num(ap)}</span></div>`;
    }).join("");
    const sel = ui.commands.find((c) => c.id === "cmd.select_recipe"), can = sel && sel.enabled && !b.errors.length;
    const why = b.errors.length ? "" : sel && sel.enabled ? "누르면 이 값이 장비에 들어갑니다." : "런이 끝나고 대기 상태가 되면 적용할 수 있습니다.";
    const foot = b.errors.length ? `<div class="errs" role="alert">${b.errors.map((e) => `<div>${E(e)}</div>`).join("")}</div>` : `<span class="tx">범위 검사 통과. ${why}</span>`;
    return sec(b.id, "wide", E(b.title), `<div class="rf">${rows}</div><div class="rfoot"><button type="button" class="btn pri" data-control="cmd.select_recipe" data-arg="null"${can ? "" : " disabled"}>${ic("up")}레시피를 장비에 적용</button>${foot}</div>`);
  };

  // ------------------------------------------------------------ 화면별 그림
  const live = () => (ui.view && ui.view.live) || null;
  const recent = (l, id, title, unit, sets) => ({ type: "chart", id, title, xlabel: "시각(s)", ylabel: unit, ylog: false, series: sets.map(([name, k]) => ({ name, points: l.spark.t.map((x, i) => [x, l.spark[k][i]]).filter((p) => p[1] !== null) })) });
  const rest = (blocks, skip = []) => blocks.filter((b) => !skip.includes(b.id)).map((b) => (b.type === "kv" ? { ...b, rows: b.rows.filter((r) => !used.has(r.id)) } : b)).map(block).join("");
  const SET = (id) => { const r = R[id]; if (!r) return ""; used.add(id); return `설정 <span data-id="${E(id)}">${E(r.value)}</span>`; };
  const Z = ["U", "CU", "C", "CL", "L"];
  const S = {
    main(bl, l) {
      const banner = bl.filter((b) => b.type === "banner").map(block).join("");
      const col = !narrow() && window.innerWidth > 1180 ? wide * 5 / 12 : window.innerWidth > 1000 ? wide / 2 : wide;
      const mm = mimic(l, col - 34);
      const zones = l.zones.map((z, i) => dev(z.name, `main.zone.${Z[i]}.temp`, z.act, z.set, SET(`main.zone.${Z[i]}.set`), 1, 10)).join("");
      const gas = dev("압력", "main.pressure", l.p, l.p_set, SET("main.pressure.set"), (l.p_set || 0) * 0.05, (l.p_set || 1) * 0.2) + dev("SiH4", "main.sih4.flow", l.sih4, l.sih4_set || null, SET("main.sih4.set"), (l.sih4_set || 0) * 0.1, (l.sih4_set || 1) * 0.3) + dev("N2", "main.n2.flow", l.n2, l.n2_set || null, SET("main.n2.set"), (l.n2_set || 0) * 0.1, (l.n2_set || 1) * 0.3);
      const steps = B["main.steps"] ? sec("main.steps", "w7", E(B["main.steps"].title), tableHtml(B["main.steps"], (r) => r[0] === "▶")) : "";
      return banner + `<section class="block w5" data-k="mimic" style="grid-row:span 3"><h3>반응로</h3>${mm}</section>`
        + sec("main.dev", "w7", "구역 온도와 설정", zones) + sec("main.gas", "w7", "압력과 유량", gas) + steps + rest(bl.filter((b) => b.type !== "banner" && b.type !== "boat"), ["main.steps"]);
    },
    temp(bl, l) {
      const t = B["temp.table"];
      const card = t.rows.map((r, i) => { const z = l.zones[i], id = Z[i], c = (n) => `<span data-id="${E(r[n].id)}">${E(r[n].text)}</span>`, off = z.act !== null && Math.abs(z.act - z.set) > 1, x = z.act === null ? 50 : clamp(50 + (z.act - z.set) * 5, 1, 99);
        return `<section class="block wide" data-k="tz.${id}"><div class="dv tz"><div class="nm"><b style="color:var(--ink);font-weight:600">${E(r[0])}</b></div><div class="val">${c(2)}<span class="u">°C</span></div><div class="bar"><span class="rail"></span><span class="ok" style="left:45%;width:10%"></span><span class="sp"></span><span class="pt ${off ? "off" : ""}" style="left:${x.toFixed(1)}%"></span></div><div class="set">설정 ${c(3)} °C</div><div class="spk" title="최근 10분">${spark(l.spark.zones[i], 110)}</div></div>`
          + `<div class="mt ${z.contactor ? "alarm" : ""}" style="padding-bottom:0"><div class="nm">히터 출력, 히터 쪽 ${c(1)} °C, 접촉기 ${E(r[5])}</div><div class="val" style="font-size:15px">${c(4)}<span class="u">W</span></div><div class="b"><i style="width:${clamp(z.power / l.pmax * 100, 0, 100).toFixed(1)}%"></i></div></div></section>`; }).join("");
      const tr = { type: "chart", id: "hmi.temp.trend", title: "최근 10분, 웨이퍼 쪽 열전대 (°C)", xlabel: "시각(s)", ylabel: "°C", ylog: false, series: l.zones.map((z, i) => ({ name: z.name, points: l.spark.t.map((x, k) => [x, l.spark.zones[i][k]]).filter((p) => p[1] !== null) })) };
      return `<p class="block wide txt" data-k="tk">막대 가운데가 설정, 옅은 띠가 ±1 K, 끝이 ±10 K 입니다.</p>` + block(tr) + card + rest(bl, ["temp.table"]);
    },
    gas(bl, l) { const g = B["gas.diagram"]; return sec("gas.diagram", "wide", "배관도", pid(g, l)) + block(recent(l, "hmi.gas.p", "최근 10분, 챔버 압력 (mTorr)", "mTorr", [["압력", "p"]])) + block(recent(l, "hmi.gas.q", "최근 10분, 유량 (sccm)", "sccm", [["SiH4", "sih4"], ["N2", "n2"]])) + rest(bl, ["gas.diagram"]); },
    cabinet(bl, l) {
      const c = Object.fromEntries((B["cabinet.controls"] || { items: [] }).items.map((x) => [x.id, x]));
      const on = (a, b) => (c[a] && c[a].enabled ? c[a] : c[b]);
      const row = (id) => { used.add(id); return `<span data-id="${id}">${E(R[id].value)}</span>`; };
      const sw = `<div style="display:grid;gap:8px">${toggle(on("cab.open_door", "cab.close_door"), "캐비닛 문", "", l.cab_door, l.cab_door ? "누르면 닫습니다" : "누르면 엽니다").replace("</b> ", `</b> ${row("cabinet.door")}`)}${toggle(on("cab.open_cylinder", "cab.close_cylinder"), "용기 밸브", "", l.cyl, l.cyl ? "누르면 잠급니다" : "누르면 엽니다").replace("</b> ", `</b> ${row("cabinet.cylinder")}`)}${toggle(on("cab.open_av", "cab.close_av"), "공압 밸브", "", l.av, l.av ? "누르면 잠급니다" : "누르면 엽니다").replace("</b> ", `</b> ${row("cabinet.av")}`)}</div><div class="ctls" style="margin-top:12px">${c["cab.reset"] ? btn(c["cab.reset"]) : ""}</div>`;
      const mt = meter("cabinet.mass", l.mass, l.lims.mass, [], "가득 찼을 때 대비") + meter("cabinet.pressure", l.psig, l.lims.psig, [l.lims.psig_low], `${l.lims.psig_low} psig 아래면 교체 준비`) + meter("cabinet.ppm", l.ppm, l.lims.ppm_trip * 1.6, [l.lims.ppm_warn, l.lims.ppm_trip], `${l.lims.ppm_warn} ppm 주의, ${l.lims.ppm_trip} ppm 차단`);
      return sec("cab.sw", "half", "밸브와 문", sw) + sec("cab.mt", "half", "실린더", mt) + rest(bl, ["cabinet.controls"]);
    },
    utility(bl, l) {
      const u = l.lims, m = meter("utility.cooling", l.util.cooling, u.cooling[1] * 1.4, [u.cooling[0]], `하한 ${u.cooling[0]} L/min`) + meter("utility.exhaust", l.util.exhaust, u.exhaust[1] * 1.4, [u.exhaust[0]], `하한 ${u.exhaust[0]} m³/h`) + meter("utility.n2", l.util.n2, u.n2[1] * 1.4, [u.n2[0]], `하한 ${u.n2[0]} psig`) + meter("utility.cda", l.util.cda, u.cda[1] * 1.4, [u.cda[0]], `하한 ${u.cda[0]} psig`) + meter("utility.ppm", l.ppm, u.ppm_trip * 1.6, [u.ppm_warn, u.ppm_trip], `${u.ppm_warn} ppm 주의, ${u.ppm_trip} ppm 차단`);
      const e = B["utility.emo.controls"].items, press = e.find((x) => x.id === "emo.press"), rel = e.find((x) => x.id === "emo.release");
      used.add("utility.emo");
      return sec("ut.mt", "w8", "공급 상태", m) + sec("ut.emo", "", "비상 정지", `<div class="emo">${press.enabled ? `<button type="button" ${attrs(press)}>${E(press.label)}</button>` : btn(rel, rel.label, "danfill")}<div><b><span data-id="utility.emo">${E(R["utility.emo"].value)}</span></b><br><span style="color:var(--ink2)">누르면 히터와 가스가 즉시 끊기고 장비가 초기화 전 상태가 됩니다.</span></div></div>`) + rest(bl, ["utility.emo.controls"]);
    },
    alarm(bl) {
      const a = B["alarm.active"], ack = B["alarm.controls"].items[0];
      const cards = a.rows.map((r) => `<div class="al1 ${r[2] === "주의" ? "w" : ""}" data-k="al.${E(r[0])}"><div class="t"><b>${E(r[1])}</b><span>${E(r[2])}</span><span>${E(r[0])}</span><span>${E(r[5])} 발생</span><span>${E(r[6])}</span></div><p><span>원인</span> ${E(r[3])}</p><p><span>조치</span> ${E(r[4])}</p></div>`).join("");
      return sec("alarm.active", "wide", `${E(a.title)} ${a.rows.length}건`, a.rows.length ? `<div class="als">${cards}</div><div class="ctls" style="margin-top:12px">${btn(ack, null, "pri")}</div>` : `<div class="empty">지금 걸린 경보가 없습니다.</div>`) + rest(bl, ["alarm.active", "alarm.controls"]);
    },
    transport(bl) {
      const c = B["transport.carriers"], pl = B["transport.place"];
      const cards = c.rows.map((r) => `<div class="fp" data-k="fp.${E(r[0])}"><div class="t"><b>${E(r[0])}</b><span class="m">${E(r[2])}</span></div><div class="m">${E(r[1])} 웨이퍼 <span data-id="${E(r[3].id)}">${E(r[3].text)}</span>장${r[4] ? `, ${E(r[4])}` : ""}</div><div class="sl" aria-hidden="true">${Array.from({ length: 25 }, (_, i) => `<i class="${i < Number(r[3].text) ? "f" : ""}"></i>`).join("")}</div><div class="ac">${btn(r[5].control)}${btn(r[6].control)}</div></div>`).join("");
      return sec("transport.place", "wide", E(pl.title), controlsHtml(pl.items)) + sec("transport.carriers", "wide", E(c.title), c.rows.length ? `<div class="fps">${cards}</div>` : `<div class="empty">${E(EMPTY["transport.carriers"])}</div>`) + (B["transport.boat"] ? block(B["transport.boat"]) : "") + rest(bl, ["transport.place", "transport.carriers", "transport.boat"]);
    },
  };

  HMI.renderScreen = () => {
    const node = el("screen"), t0 = performance.now(), blocks = screenBlocks(), l = live();
    wide = Math.max(280, node.clientWidth - (narrow() ? 20 : 28) - 2);
    HMI.charts.clear(); index(blocks);
    const title = LAB.includes(screen) ? (ui.dep && ui.dep.title) || "" : screen === "result" ? "결과" : screen === "monitor" ? "모니터 측정" : ui.view ? ui.view.title : "";
    const fn = S[screen];
    let body;
    try { body = fn && l && blocks.length ? fn(blocks, l) : blocks.map(block).join(""); }
    catch (e) { console.error(e); body = blocks.map(block).join(""); }   // 그림이 실패해도 값은 보이게
    const lg = [...confSeen].filter((x) => CONF[x]).map((x) => ({ "[미규명 가설]": "가설 = 확인되지 않은 가정에 기댄 값", "[문헌 외삽]": "외삽 = 문헌 값을 넓혀 쓴 값", "[검증된 물리식]": "물리식 = 검증된 식" }[x]));
    paint(node, `<div class="hd" data-k="hd"><h1>${E(title)}</h1>${lg.length ? `<p class="lgconf">확신도: ${lg.join(", ")}</p>` : ""}</div>${body}`);
    T.renders++;
    HMI.renderMs.push(performance.now() - t0 + chromeMs); if (HMI.renderMs.length > 600) HMI.renderMs.shift();
  };

  // ------------------------------------------------------------ 늘 보이는 것: 제목 줄·띠·이동·명령
  const GROUPS = [["운전", ["main", "alarm", "transport", "trend"]], ["장치", ["temp", "gas", "cabinet", "utility"]], ["공정", ["recipe", "library", "result", "monitor"]], ["해석과 연습", ["physics", "lab", "spc", "train", "analysis"]], ["설정", ["auth"]]];
  let seenDep = "";
  HMI.chrome = () => {
    const h = ui.header, l = live(); if (!h) return;
    const t0 = performance.now();
    const sp = h.sim.speeds;
    const left = l && l.left !== null && l.left !== undefined ? `<span class="left">${mmss(l.left)} 남음</span>` : "";
    paint(el("hb"), `<div class="st" role="status"><span class="lampx ${h.lamp}"></span><b>${E(h.state)}</b><span class="step">${E(h.step)}</span>${left}</div>`
      + `<div class="speed"><button type="button" class="ghost" data-k="pz" data-control="${h.paused ? "sim.resume" : "sim.pause"}" data-arg="null" aria-label="${h.paused ? "시뮬레이터 진행" : "시뮬레이터 멈춤"}">${ic(h.paused ? "play" : "pause")}${narrow() ? "" : h.paused ? "진행" : "멈춤"}</button><span class="sg" role="group" aria-label="배속">${sp.map((s) => `<button type="button" data-control="sim.speed" data-arg="${s}" class="${s === h.speed ? "on" : ""}" aria-pressed="${s === h.speed}">${s}배</button>`).join("")}</span><span class="real" ${narrow() ? "hidden" : ""}>${h.paused ? "멈춤" : (realSpeed().replace(" · ", "") || "")}</span></div>`
      + `<button type="button" data-k="alm" data-screen="alarm" class="alm ghost ${h.alarm_count ? "has" : h.warning_count ? "warn" : ""}" aria-label="경보 ${h.alarm_count}건, 주의 ${h.warning_count}건">${ic("alarm")}${h.alarm_count || !h.warning_count ? `경보 ${h.alarm_count}` : `주의 ${h.warning_count}`}</button>`
      + `<span class="clock" title="장비 시각">${E(h.clock)}${narrow() ? (h.paused ? "" : `<small>${realSpeed().replace(" · ", "")}</small>`) : `<small>통신 ${E(h.online)}</small>`}</span><button type="button" data-k="who" class="ghost who" data-screen="auth">${ic("auth")}${E(h.user)}</button>`);
    // 레시피 띠
    if (l) {
      const n = l.phases.length;
      el("hs").style.gridTemplateColumns = l.phases.map((p) => `${Math.max(2, p.to - p.from)}fr`).join(" ");
      const cur = l.index, pr = l.limit ? clamp(l.elapsed / l.limit * 100, 0, 100) : 0, ci = l.phases.findIndex((p) => cur !== null && cur >= p.from && cur < p.to);
      el("hs").classList.toggle("stopped", h.state_code === "ALARM_HOLD" || h.state_code === "ABORTING"); el("hs").classList.toggle("r", ci > n / 2);
      paint(el("hs"), l.phases.map((p, k) => `<div class="ph ${k === ci ? "now" : ""}" title="${E(l.steps.slice(p.from, p.to).map((s) => `${s.code} ${s.name}`).join(", "))}"><div class="segs">${l.steps.slice(p.from, p.to).map((s, j) => { const i = p.from + j; return `<i class="${cur !== null && i < cur ? "done" : i === cur ? "now" : ""}"${i === cur ? ` style="--p:${pr.toFixed(1)}%"` : ""}></i>`; }).join("")}</div><div class="nm">${E(p.name)}</div></div>`).join(""));
      el("hs").setAttribute("aria-label", cur === null ? "레시피가 돌고 있지 않습니다" : `레시피 22단계 중 ${cur + 1}번째`);
    }
    // 이동 막대
    const lab = Object.fromEntries(ui.nav.map((n) => [n.screen, n.label]));
    paint(el("nav"), GROUPS.map(([g, ss]) => `<div class="g">${g}</div>` + ss.filter((s) => lab[s]).map((s) => `<button type="button" data-screen="${s}" class="${s === screen && !scene3dOpen ? "cur" : ""}"${s === screen && !scene3dOpen ? ' aria-current="page"' : ""}>${ic(s)}${E(lab[s])}${s === "alarm" && h.alarm_count ? `<span class="n">${h.alarm_count}</span>` : ""}</button>`).join("")).join(""));
    // 명령: 지금 쓸 수 있는 것만. 다음 할 일은 왼쪽에
    const g = l && l.guide, cmds = ui.commands.filter((c) => c.enabled && !(g && g.control === c.id));
    const KIND = { do: "다음", fix: "먼저", cause: "원인", wait: "진행", alarm: "경보", done: "끝" };
    paint(el("dock").querySelector(".guide"), g ? `<span class="kd">${KIND[g.kind] || ""}</span><span class="tx">${E(g.text.replace(/^경보: /, ""))}</span>${g.control ? `<button type="button" data-k="gd" class="pri" data-control="${E(g.control)}" data-arg="${E(JSON.stringify(g.arg ?? null))}">${ic(CTL_ICON[g.control])}${E(g.label || "실행")}</button>` : ""}` : "");
    el("dock").querySelector(".guide").className = `guide ${g ? g.kind : ""}`;
    paint(el("cmdbar"), cmds.map((c) => `<button type="button" data-k="${E(c.id)}" ${attrs(c)} class="${cls(c.id, false)}">${ic(CTL_ICON[c.id])}${E(c.id === "cmd.abort" && running() ? "런 중단" : c.label)}</button>`).join(""));
    const tb = [["main", "메인"], ["scene", "입체 장면"], ["physics", "물리엔진"], ["alarm", "경보"], ["menu", "메뉴"]];
    paint(el("tabs"), tb.map(([k, t]) => { const on = k === "scene" ? scene3dOpen : k === screen && !scene3dOpen; return `<button type="button" data-tab="${k}" class="${on ? "cur" : ""}"${on ? ' aria-current="page"' : ""}>${ic(k)}${t}${k === "alarm" && h.alarm_count ? `<span class="n">${h.alarm_count}</span>` : ""}</button>`; }).join(""));
    if (seenDep !== screen) { seenDep = screen; hideTip(); const c = el("nav").querySelector(".cur"); if (c && !narrow()) { const m = c.closest(".mn-scroll"), a = c.getBoundingClientRect(), z = m.getBoundingClientRect(); if (a.bottom > z.bottom || a.top < z.top) m.scrollTop += a.top - z.top - z.height / 2; } }
    chromeMs = performance.now() - t0;
  };

  // ------------------------------------------------------------ 시뮬레이터 설정(실제 장비에는 없는 조작)
  HMI.sim = () => {
    const h = ui.header, s = el("sim"); s.hidden = !simOpen; if (!simOpen || !h) return;
    paint(s, `<div class="hd2"><h2>시뮬레이터 설정</h2><button type="button" class="btn" id="sim-close">닫기</button></div><p>실제 장비에는 없는 조작입니다.</p><h3>양산 운영</h3><div class="ls"><button type="button" role="switch" aria-checked="${h.sim.auto_ack}" class="tg" data-control="sim.autoack" data-arg="null"><span><b>확인 자동 누름</b><small>작업자 확인을 기다리는 단계를 저절로 넘깁니다</small></span><span class="k"></span></button></div><h3>고장 넣기</h3><div class="ls">${h.sim.faults.map((f) => `<button type="button" data-k="flt.${E(f.name)}" role="switch" aria-checked="${f.active}" class="tg" data-control="${f.active ? "sim.clear" : "sim.inject"}" data-arg="${E(JSON.stringify(f.name))}"><span>${E(f.label)}</span><span class="k"></span></button>`).join("")}</div>`);
  };

  // ------------------------------------------------------------ 한 번 더 묻기
  const running = () => ui.header && ["EXECUTING", "PAUSE", "ALARM_HOLD"].includes(ui.header.state_code);
  HMI.needsAsk = (id) => {
    if (id === "cmd.abort") {
      const c = ui.header && ui.header.state_code;
      if (c === "SETUP" || c === "READY") return { t: "시작 준비를 취소할까요?", p: ["고른 레시피를 내려놓고 대기로 돌아갑니다. 웨이퍼와 가스는 그대로입니다."], y: "준비 취소", n: "그대로 두기" };
      if (!running()) return { t: "중단 정리를 돌릴까요?", p: ["지금은 도는 런이 없습니다. 그래도 배기·퍼지 정리가 장비 시간으로 약 45분 돕니다."], y: "정리 시작", n: "그만두기" };
      return { t: "런을 중단할까요?", p: ["SiH4 를 끊고 배기·퍼지한 뒤 대기로 돌아갑니다. 증착 중이면 장비 시간으로 약 50분 걸립니다.", "막은 지금 두께에서 멈추고 이 런은 다시 이어 갈 수 없습니다."], y: "런 중단", n: "계속 운전" };
    }
    if (id === "emo.press") return { t: "비상 정지를 누를까요?", p: ["히터·가스·이송이 즉시 멈추고 장비가 초기화 전 상태가 됩니다.", "풀고 나서 초기화와 차단 복귀를 다시 해야 합니다."], y: "비상 정지", n: "누르지 않음" };
    if (id === "pm.clean") return { t: "반응관을 세정할까요?", p: ["관 벽과 받침에 쌓인 막이 0 이 됩니다. 되돌릴 수 없습니다."], y: "관 세정", n: "그만두기" };
    if (running() && (id === "cab.close_cylinder" || id === "cab.close_av")) return { t: "운전 중에 SiH4 를 잠글까요?", p: ["증착 단계라면 공급이 끊겨 경보 정지로 넘어갑니다."], y: "잠그기", n: "그대로 두기" };
    if (running() && id === "cab.open_door") return { t: "운전 중에 캐비닛 문을 열까요?", p: ["문 열림 주의가 뜹니다. 실제 현장에서는 가스를 잠근 뒤에 엽니다."], y: "문 열기", n: "닫아 두기" };
    return null;
  };
  let ask = null;
  const openDlg = (html, onYes) => {
    const back = document.activeElement;
    ask.innerHTML = html; ask.onclose = () => { const y = ask.returnValue === "yes"; if (back && back.isConnected) back.focus(); if (y && onYes) onYes(); };
    ask.returnValue = ""; ask.showModal();
  };
  HMI.confirm = (id, go) => { const q = HMI.needsAsk(id); if (!q) return false; openDlg(`<form method="dialog"><h2>${E(q.t)}</h2>${q.p.map((x) => `<p>${E(x)}</p>`).join("")}<div class="bs"><button class="btn" value="no" autofocus>${E(q.n)}</button><button class="btn danfill" value="yes">${E(q.y)}</button></div></form>`, go); return true; };
  HMI.dialog = (d) => openDlg(`<form method="dialog"><h2>${E(d.title)}</h2>${d.lines.map((x) => `<p>${E(x)}</p>`).join("")}<div class="bs"><button class="btn pri" value="ok" autofocus>확인</button></div></form>`);
  const SAY = { "cmd.initialize": "초기화했습니다.", "cmd.select_recipe": "레시피를 장비에 적용했습니다.", "cmd.start": "런을 시작했습니다.", "cmd.hold": "일시 정지했습니다. 밸브와 온도는 그대로 유지됩니다.", "cmd.resume": "다시 진행합니다.", "cmd.abort": "대기로 돌아왔습니다.", "cmd.ack": "확인했습니다. 다음 단계로 넘어갑니다.", "cmd.reset": "경보를 리셋했습니다.", "alarm.ack": "경보를 확인했습니다.", "pm.clean": "관을 세정했습니다.", "library.save": "새 버전으로 저장했습니다.", "library.submit": "검토를 요청했습니다.", "library.approve": "승인했습니다.", "library.retire": "폐기했습니다.", "library.load": "편집 중인 레시피로 불러왔습니다.", "emo.press": "비상 정지했습니다.", "emo.release": "비상 정지를 풀었습니다. 초기화가 필요합니다.", "train.start": "문제를 준비했습니다." };
  HMI.said = [];
  HMI.done = (id, r) => { if (!r || !r.ok || !SAY[id]) return; HMI.say(id === "cmd.abort" && ui.header.state_code === "ABORTING" ? "중단했습니다. 배기와 퍼지를 시작합니다." : SAY[id]); };
  HMI.say = (t) => { HMI.said.push(t); const d = document.createElement("div"); d.textContent = t; el("toasts").appendChild(d); while (el("toasts").children.length > 3) el("toasts").firstChild.remove(); setTimeout(() => d.remove(), 3600); };

  // ------------------------------------------------------------ 준비
  if (!HMI.on) return;
  document.body.classList.add("hmi");
  const setTheme = (d) => { document.body.classList.toggle("dark", d); try { localStorage.setItem("semifab.theme", d ? "dark" : "light"); } catch (e) { /* 저장 못 해도 이 화면에는 적용 */ } const b = el("theme-btn"); if (b) { b.innerHTML = `${ic("theme")}${d ? "밝은 화면으로" : "어두운 화면으로"}`; } };
  HMI.setTheme = setTheme;
  const top = el("top"), app = el("app");
  top.insertAdjacentHTML("beforeend", `<div id="hb"></div><div id="hs" role="img"></div>`);
  app.insertAdjacentHTML("beforeend", `<div id="dock"><div class="guide" role="status"></div></div><nav id="tabs" aria-label="빠른 이동"></nav>`);
  el("dock").appendChild(el("cmdbar"));
  const fl = document.createElement("span"); fl.className = "flags"; for (const id of ["holdflow", "commlost", "buzzer"]) fl.appendChild(el(id)); el("dock").prepend(fl);
  document.body.append(el("sim"));
  document.body.insertAdjacentHTML("beforeend", `<div id="toasts" role="status" aria-live="polite"></div><div id="tip" hidden></div><div id="tipx" hidden></div><dialog class="ask" id="ask"></dialog>`);
  ask = el("ask"); tip = el("tip"); tipx = el("tipx");
  el("scene3d-btn").innerHTML = `${ic("scene")}입체 장면`;
  el("sim-toggle").innerHTML = `${ic("sim")}시뮬레이터 설정`;
  document.querySelector("#menu .mn-foot").insertAdjacentHTML("beforeend", `<button type="button" id="theme-btn"></button>`);
  let saved = null; try { saved = localStorage.getItem("semifab.theme"); } catch (e) { /* 없음 */ }
  setTheme(saved === "dark");
  el("theme-btn").addEventListener("click", () => { setTheme(!document.body.classList.contains("dark")); });
  document.addEventListener("pointermove", showTip); document.addEventListener("pointerdown", showTip); el("screen").addEventListener("scroll", hideTip, { passive: true });
  document.addEventListener("click", (e) => {
    if (e.target.closest("#sim-close")) { simOpen = false; el("sim-toggle").setAttribute("aria-pressed", "false"); HMI.sim(); el("sim-toggle").focus(); return; }
    const t = e.target.closest("[data-tab]");
    if (t) { const k = t.dataset.tab; if (k === "menu") setMenu(!document.body.classList.contains("menu-open")); else { setMenu(false); if (k === "scene") el("scene3d-btn").click(); else { closeScene3d(); go(k); } } return; }
    const s = e.target.closest("[data-step]");
    if (s) { const i = el(s.dataset.for), v = Number((Number(i.value) + Number(s.dataset.step)).toFixed(3)), r = document.querySelector(`input[type=range][data-for="${CSS.escape(s.dataset.for)}"]`); i.value = String(clamp(v, Number(r.min), s.dataset.for === "recipe.dep_time_s" ? 36000 : Number(r.max))); i.dispatchEvent(new Event("change", { bubbles: true })); }
  });
  document.addEventListener("input", (e) => { if (e.target.type === "range" && e.target.dataset.for && e.target.closest(".rf")) { e.target.dataset.drag = "1"; el(e.target.dataset.for).value = e.target.value; } });
  document.addEventListener("change", (e) => { if (e.target.dataset) delete e.target.dataset.drag; });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { if (simOpen) el("sim-close").click(); else if (document.body.classList.contains("menu-open")) setMenu(false); } if (e.key === "Enter" && e.target.matches && e.target.matches(".stp input")) e.target.blur(); });
  let rz = 0; window.addEventListener("resize", () => { clearTimeout(rz); rz = setTimeout(() => { if (ui.header) { HMI.chrome(); HMI.renderScreen(); } }, 120); });
})();
