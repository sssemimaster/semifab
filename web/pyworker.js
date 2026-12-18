"use strict";
// 파이썬(Pyodide) 웹 워커. 두 개를 띄운다: 장비("engine"), 두께("deposit").
// 같은 파이썬 코드(src/semifab)를 manifest.json 목록대로 받아 Pyodide 파일 시스템에 쓴다.
const PYODIDE_VERSION = "314.0.8";
const FULL = `https://cdn.jsdelivr.net/pyodide/v${PYODIDE_VERSION}/full/`;
// 첫 주소가 안 되면 npm 배포본의 같은 파일을 쓰고, 패키지(numpy 등)는 항상 FULL 에서 받는다.
const SOURCES = [
  `${FULL}pyodide.js`,
  `https://cdn.jsdelivr.net/npm/pyodide@${PYODIDE_VERSION}/pyodide.js`,
  `https://unpkg.com/pyodide@${PYODIDE_VERSION}/pyodide.js`,
];
const loadErrors = [];
let loaded = null;
for (const src of SOURCES) {
  try { importScripts(src); loaded = src; break; } catch (e) { loadErrors.push(`${src}: ${String(e && e.message || e).slice(0, 160)}`); }
}

// importScripts 가 실패해도 fetch 는 되는 환경이 있어, 받은 글자를 직접 실행하는 길을 마지막에 둔다.
async function loadByFetch() {
  for (const src of SOURCES) {
    try {
      const r = await fetch(src);
      if (!r.ok) throw new Error("상태 " + r.status);
      (0, eval)(await r.text());
      if (typeof loadPyodide === "function") { loaded = src + " (fetch)"; return; }
      throw new Error("loadPyodide 없음");
    } catch (e) { loadErrors.push(`fetch ${src}: ${String(e && e.message || e).slice(0, 160)}`); }
  }
}

let py = null;
let which = null;

async function init(name) {
  const t0 = performance.now();
  which = name;
  if (!loaded) await loadByFetch();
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
