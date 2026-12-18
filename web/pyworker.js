"use strict";
// 파이썬(Pyodide) 웹 워커. 두 개를 띄운다: 장비("engine"), 두께("deposit").
// 같은 파이썬 코드(src/semifab)를 manifest.json 목록대로 받아 Pyodide 파일 시스템에 쓴다.
const PYODIDE_VERSION = "314.0.8";
const FULL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
// Pyodide 314 는 모듈 워커만 지원한다("Classic web workers are not supported"). 그래서 이 파일은 모듈로 띄우고 .mjs 를 import 한다.
const SOURCES = [
  `${FULL}pyodide.mjs`,
  `https://cdn.jsdelivr.net/npm/pyodide@${PYODIDE_VERSION}/pyodide.mjs`,
  `https://unpkg.com/pyodide@${PYODIDE_VERSION}/pyodide.mjs`,
];
const loadErrors = [];
let loaded = null;
let loadPyodide = null;
async function loadScript() {
  for (const src of SOURCES) {
    try { loadPyodide = (await import(src)).loadPyodide; loaded = src; return; }
    catch (e) { loadErrors.push(`${src}: ${String(e && e.message || e).slice(0, 160)}`); }
  }
}

let py = null;
let which = null;

async function init(name) {
  const t0 = performance.now();
  which = name;
  if (!loaded) await loadScript();
  if (!loaded) {
    let extra = "";
    try { const r = await fetch(SOURCES[0]); extra = ` | fetch 상태 ${r.status} ${r.headers.get("content-type")}`; } catch (e) { extra = ` | fetch 실패 ${String(e).slice(0, 120)}`; }
    throw new Error("Pyodide 스크립트를 못 받음: " + loadErrors.join(" ; ") + extra);
  }
  py = await loadPyodide({ indexURL: FULL });
  await py.loadPackage(["numpy", "scipy", "pyyaml"]);
  const manifest = await (await fetch(new URL("manifest.json", self.location))).json();
  const dirs = new Set();
  for (const f of manifest.files) {
    const parts = f.split("/");
    for (let i = 1; i < parts.length; i++) dirs.add("/repo/" + parts.slice(0, i).join("/"));
  }
  try { py.FS.mkdir("/repo"); } catch (e) { /* 있음 */ }
  for (const d of [...dirs].sort((a, b) => a.length - b.length)) { try { py.FS.mkdir(d); } catch (e) { /* 있음 */ } }
  await Promise.all(manifest.files.map(async (f) => {
    const r = await fetch(new URL("../" + f, self.location));
    if (!r.ok) throw new Error(`${f}: ${r.status}`);
    py.FS.writeFile("/repo/" + f, new Uint8Array(await r.arrayBuffer()));
  }));
  py.runPython(`import sys\nsys.path.insert(0, "/repo/src")\nfrom semifab.ui import api`);
  postMessage({ ready: true, seconds: (performance.now() - t0) / 1000 });
}

onmessage = async (e) => {
  const m = e.data;
  if (m.init) {
    try { await init(m.init); } catch (err) { postMessage({ fatal: String(err && err.message || err) }); }
    return;
  }
  try {
    py.globals.set("_method", m.method);
    py.globals.set("_args", JSON.stringify(m.args || {}));
    const out = py.runPython(`api.call_json(${JSON.stringify(which)}, _method, _args)`);
    postMessage({ id: m.id, result: JSON.parse(out) });
  } catch (err) {
    postMessage({ id: m.id, error: String(err && err.message || err).split("\n").slice(-3).join(" ") });
  }
};
