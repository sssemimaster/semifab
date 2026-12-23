"use strict";
// 5H: 외관과 보기 방식. 밝은 CAD 렌더(기본), 투명 단면, 분해도(선화 포함), 해석 컬러맵(온도 색칠), 품질 3단계.
// 엔진을 읽거나 쓰지 않는다(화면의 재질·조명·위치만 바꾼다). 온도는 상태에 실린 히터 5구간 값을 읽기만 한다.
// 규칙: docs/phase5h_preregistration.md. 표(품질·분해 그룹·색 구간)는 여기 한 곳에만 둔다.
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { GTAOPass } from "three/addons/postprocessing/GTAOPass.js";

// ---------------------------------------------------------------- 고정 표 (사전 등록 1절)
export const TIERS = {
  high:   { preset: "high",     shadowMap: 2048, shadow: true,  env: true, outline: true,  ao: true,  pixelRatioCap: 2.0 },
  normal: { preset: "standard", shadowMap: 1024, shadow: true,  env: true, outline: true,  ao: false, pixelRatioCap: 1.5 },
  light:  { preset: "low",      shadowMap: 0,    shadow: false, env: true, outline: false, ao: false, pixelRatioCap: 1.0 },
};
const PRESET_TIER = { high: "high", standard: "normal", low: "light" };
const EDGE_DEG = 20;   // 이 각도보다 크게 꺾인 모서리만 선으로 그림(둥근 모서리의 3단 깎기는 30°)
export const AUTO_MS = { high: 18, normal: 33 };      // 중앙값 < 18 ms → high, < 33 ms → normal, 그 밖에는 light

// 분해 그룹: 번호 → 이름, 오프셋(mm, +Y)
export const GROUPS = [
  { id: "G0", name: "하부 캐비닛·이송부", off: 0 },
  { id: "G1", name: "로드포트·FOUP", off: 250 },
  { id: "G2", name: "히터·반응관", off: 600 },
  { id: "G3", name: "매니폴드·배기 배관", off: 950 },
  { id: "G4", name: "상부 전원·표시", off: 1300 },
];
// 부품 → 그룹 번호(모든 부품이 정확히 하나). 값은 scenespec.PARTS 의 id 와 장면의 묶음 이름.
export const PART_GROUP = {
  floor: 0, frame: 0, robot: 0, cabinet: 0, "cabinet.panel": 0, "cabinet.door": 0, pump: 0,
  "loadport.1": 1, "loadport.2": 1, opener: 1, "opener.door": 1, stocker: 1, handler: 1,
  furnace: 2, "tube.outer": 2, "tube.inner": 2, injector: 2, "heater.z1": 2, "heater.z2": 2, "heater.z3": 2, "heater.z4": 2, "heater.z5": 2,
  "heater.cap": 2, "tc.sheath": 2, boatLift: 2, sealcap: 2, boat: 2, wafers: 2, "pedestal.motor": 2, elevator: 2, "elevator.carriage": 2, shutter: 2,
  manifold: 3, trap: 3, throttle: 3, vacgauge: 3,
  "tc.box": 4, "heater.power": 4, "heater.cooling": 4, tower: 4, console: 4, emo: 4,
};
// 장면 안에서 부품이 아닌 접속점(포트)의 그룹
const PORT_GROUP = { "port:inject": 3, "port:exhaust": 3, "port:pressure": 3, "port:purge": 3, "port:tc.profile": 2 };
// 웨이퍼가 있는 곳(구역) → 그룹
const ZONE_GROUP = { boat: 2, fork: 0, foup: 1, away: 1 };

// 해석 컬러맵(°C → sRGB). 사이는 sRGB 값을 선형 보간(표시용).
export const HEAT_STOPS = [
  [20, "#2b3a8f"], [150, "#1f78d1"], [300, "#27b5c4"], [450, "#4fbf6a"], [550, "#f2d03b"], [650, "#f08a2c"], [750, "#d7263d"],
];
export const HEAT_NOTE = "표시용 보간 — 구간 사이 값은 측정이 아니라 이은 것";
export const HEAT_NOTE2 = "회색은 온도 값이 없는 부품입니다. 가열부 밖 온도는 실온 20 °C 로 이었습니다";
export const EXPLODE_NOTE = "위치만 띄운 보기 — 실제 조립 간격 아님";
const hexRGB = (h) => [parseInt(h.slice(1, 3), 16), parseInt(h.slice(3, 5), 16), parseInt(h.slice(5, 7), 16)];
const STOPS = HEAT_STOPS.map(([t, h]) => [t, hexRGB(h)]);
export const heatRGB = (T) => {   // 0–255 실수 세 채널
  if (!(T > STOPS[0][0])) return STOPS[0][1].slice();
  const n = STOPS.length;
  if (T >= STOPS[n - 1][0]) return STOPS[n - 1][1].slice();
  for (let i = 0; i < n - 1; i++) {
    if (T <= STOPS[i + 1][0]) {
      const k = (T - STOPS[i][0]) / (STOPS[i + 1][0] - STOPS[i][0]);
      return STOPS[i][1].map((v, c) => v + (STOPS[i + 1][1][c] - v) * k);
    }
  }
  return STOPS[n - 1][1].slice();
};
const rgbHex = (rgb) => "#" + rgb.map((v) => Math.round(v).toString(16).padStart(2, "0")).join("");
const HEAT_CORE = new Set(["tube.outer", "tube.inner", "injector", "tc.sheath", "boat", "sealcap", "manifold", "wafers"]);
const XRAY_CORE = new Set(["tube.outer", "tube.inner", "injector", "tc.sheath", "boat", "sealcap", "manifold", "wafers", "heater.z1", "heater.z2", "heater.z3", "heater.z4", "heater.z5", "heater.cap", "pedestal.motor"]);
const CUT_PARTS = new Set(["frame", "tube.outer", "heater.z1", "heater.z2", "heater.z3", "heater.z4", "heater.z5", "heater.cap"]);
const LIGHTEN = { "도장 패널": 0.55, "스테인리스": 0.22, "알루미늄": 0.1, "세라믹": 0.25, "고분자": 0.3, "고무": 0.35, "콘크리트": 0.6, "단열재": 0.2, "구리": 0.0 };

// 보기 방식마다 배경·조명
const LOOKS = {
  solid:    { bg: 0xe6eaee, fog: [14, 36], key: [0xffffff, 1.5], fill: [0xffffff, 0xaab3bb, 0.35], rim: [0xdfe8f5, 0.3], env: 0.45, exposure: 0.92, line: [0x2c3640, 0.5] },
  explode:  { bg: 0xe6eaee, fog: [14, 36], key: [0xffffff, 1.5], fill: [0xffffff, 0xaab3bb, 0.35], rim: [0xdfe8f5, 0.3], env: 0.45, exposure: 0.92, line: [0x2c3640, 0.5] },
  drawing:  { bg: 0x0b0f14, fog: null, key: [0xffffff, 1.0], fill: [0xffffff, 0x8a96a3, 0.6], rim: [0xffffff, 0.2], env: 0.3, exposure: 1.0, line: [0xf2f5f8, 0.95] },
  xray:     { bg: 0x141c24, fog: [14, 36], key: [0xcfe8ff, 1.6], fill: [0x9fc6e8, 0x1b2630, 0.6], rim: [0x4fd0ff, 1.2], env: 0.6, exposure: 1.05, line: [0x35e0f0, 0.8] },
  gas:      { bg: 0x10171e, fog: [14, 36], key: [0xcfe8ff, 1.3], fill: [0x9fc6e8, 0x1b2630, 0.6], rim: [0x4fd0ff, 0.9], env: 0.5, exposure: 1.0, line: [0x35e0f0, 0.45] },
  film:     { bg: 0x10171e, fog: [14, 36], key: [0xffffff, 1.8], fill: [0xffffff, 0x3a4450, 0.7], rim: [0xdfe8f5, 0.5], env: 0.8, exposure: 1.0, line: [0x35e0f0, 0.45] },
  heat:     { bg: 0x1a2027, fog: [14, 36], key: [0xffffff, 2.0], fill: [0xffffff, 0x3a4450, 0.7], rim: [0xdfe8f5, 0.5], env: 0.9, exposure: 1.0, line: [0x0d1218, 0.35] },
};

const HIDE_NEAR = new Set(["frame", "stocker", "loadport.1", "loadport.2", "opener", "opener.door", "handler", "robot", "cabinet", "cabinet.panel", "cabinet.door", "console", "tower", "floor", "pump", "trap", "elevator", "heater.power", "heater.cooling", "foup", "emo", "tc.box"]);
export function addLook(S, ctx) {
  const { THREE, host, renderer, camera, scene, rig, controls } = ctx;
  const look = (S.look = {});
  const lights = scene.children.filter((o) => o.isLight);
  const key = S.key, fill = lights.find((o) => o.isHemisphereLight), rim = lights.find((o) => o.isDirectionalLight && o !== key);
  const MM = 0.001;

  // ------------------------------------------------------------ 분해용 묶음: 맨 위 부품들을 그룹별 묶음 아래로 옮긴다(좌표는 그대로)
  const wraps = GROUPS.map((g, i) => { const w = new THREE.Group(); w.name = `look.${g.id}`; rig.add(w); return w; });
  const partOfObj = (o) => { for (let p = o; p; p = p.parent) { if (p.userData && p.userData.partId) return p.userData.partId; if (p === rig) break; } return null; };
  const nested = [];   // 맨 위가 아닌 부품: 부모 묶음 기준 상대 이동
  for (const [id, obj] of [...S.parts]) {
    const gi = PART_GROUP[id];
    if (gi === undefined) continue;
    if (obj.parent === rig) wraps[gi].add(obj);
    else {
      // 가장 가까운 윗부품(부모 부품)의 그룹과 다를 때만 상대 이동
      let pg = null;
      for (let p = obj.parent; p && p !== rig; p = p.parent) { const pid = [...S.parts].find(([, v]) => v === p); if (pid) { pg = PART_GROUP[pid[0]]; break; } }
      if (pg === null) pg = gi;
      nested.push({ id, obj, base: obj.position.y, rel: GROUPS[gi].off - GROUPS[pg].off, gi, pg });
    }
  }
  for (const c of [...rig.children]) {   // 부품 이름이 없는 맨 위 물체
    if (wraps.includes(c)) continue;
    if (c.name && c.name in PORT_GROUP) { wraps[PORT_GROUP[c.name]].add(c); continue; }
    const pid = c.userData && c.userData.partId;
    if (pid && pid !== "foup" && PART_GROUP[pid] !== undefined) wraps[PART_GROUP[pid]].add(c);
    else if (c.name && c.name.startsWith("port:tc.spike")) wraps[2].add(c);
    else if (c.isMesh && !pid) look.loose = (look.loose || []).concat(c);   // 이름 없는 배관류: 분해 중에는 숨김
  }
  look.foupParent = wraps[1];
  for (const rec of S.foupMeshes.values()) wraps[1].add(rec.group);
  const looseVis = new Map();

  // ------------------------------------------------------------ 품질 단계
  const state0 = { by: null };
  look.tier = "normal";
  look.tierTable = TIERS;
  const applyTier = () => {
    const T = TIERS[look.tier];
    key.castShadow = T.shadow;
    scene.environmentIntensity = LOOKS[currentLookKey()].env;
    outlinesVisible = T.outline;
    for (const l of lines) l.visible = outlinesVisible && !(look.near && lineHidden(l));
    look.aoOn = T.ao && (look.mode === "solid" || (look.mode === "explode" && !look.line));
  };
  const baseSetPreset = S.setPreset;
  S.setPreset = (name) => {
    baseSetPreset(name);
    look.tier = PRESET_TIER[S.preset] || "normal";
    applyTier();
  };
  look.setTier = (t, by = "user") => {
    if (!TIERS[t]) return null;
    if (by === "user") state0.by = "user";
    S.setPreset(TIERS[t].preset);
    return look.tier;
  };
  look.autoPick = (ms) => {
    if (state0.by) return null;             // 처음 한 번만, 사용자가 고른 뒤에는 덮어쓰지 않음
    const a = [...ms].filter((v) => Number.isFinite(v)).sort((x, y) => x - y);
    if (!a.length) return null;
    const m = a.length % 2 ? a[(a.length - 1) / 2] : (a[a.length / 2 - 1] + a[a.length / 2]) / 2;
    const t = m < AUTO_MS.high ? "high" : m < AUTO_MS.normal ? "normal" : "light";
    state0.by = "auto";
    look.autoMedian = m;
    look.setTier(t, "auto");
    return t;
  };
  look.resetAuto = () => { state0.by = null; look.autoMedian = null; };
  // 처음 60프레임의 프레임 시간(ms) 중앙값으로 고름. 자동화 브라우저(시험)에서는 돌리지 않음(시험이 autoPick 을 직접 부름).
  const feed = [];
  const basePerfFeed = S.perfFeed;
  S.perfFeed = (dt) => {
    basePerfFeed(dt);
    if (state0.by || navigator.webdriver || !(dt > 0) || dt > 1.0) return;
    feed.push(dt * 1000);
    if (feed.length >= 60) look.autoPick(feed);
  };

  // ------------------------------------------------------------ 재질 보관과 밝은 팔레트
  const mats = new Set();
  const meshes = [];
  rig.traverse((o) => { if ((o.isMesh || o.isInstancedMesh) && !Array.isArray(o.material)) { meshes.push({ o, orig: o.material, part: partOfObj(o) }); mats.add(o.material); } });
  const palette = new Map();
  const floorMesh = meshes.find((r) => r.part === "floor");   // 바닥은 무늬 그림이 있어 색을 섞지 않고 밝기를 더해 밝힘
  if (floorMesh && floorMesh.orig.map) { const fm = floorMesh.orig; fm.emissive = new THREE.Color(0xb9c1c9); fm.emissiveMap = fm.map; fm.emissiveIntensity = 0.85; fm.needsUpdate = true; }
  const WHITE = new THREE.Color(0xffffff), hsl = {};
  for (const m of mats) {
    if (!m.color || m.isMeshBasicMaterial || m.map || (m.emissive && m.emissive.getHex() !== 0)) continue;
    const fam = m.userData && m.userData.family;
    if (fam === "발광") continue;
    let k = LIGHTEN[fam] ?? 0;
    m.color.getHSL(hsl);
    if (k > 0 && hsl.l < 0.22) k = Math.max(k, 0.45);
    if (hsl.s > 0.5 && hsl.l > 0.2) k = Math.min(k, 0.12);   // 파란 도장 같은 강조색은 거의 그대로
    if (k <= 0) continue;
    palette.set(m, { dark: m.color.clone() });
    m.color.lerp(WHITE, k);
  }

  // ------------------------------------------------------------ 외곽선(둘레선)
  const lines = [];
  const lineHidden = (l) => { const id = partOfObj(l); return id === null || HIDE_NEAR.has(id); };   // 가까이 보기에서 숨길 외곽선
  let outlinesVisible = true;
  look.outlineReady = false;
  const lineMat = new THREE.LineBasicMaterial({ color: LOOKS.solid.line[0], transparent: true, opacity: LOOKS.solid.line[1], polygonOffset: true, polygonOffsetFactor: -2, polygonOffsetUnits: -4 });   // 면과 같은 깊이에 놓인 선이 면에 묻히지 않게 살짝 앞으로
  const sectionPlane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  const lineMatCut = lineMat.clone();
  let buildQueue = null;
  const prepOutlines = () => {
    const byKey = new Map();
    for (const r of meshes) {
      if (r.o.isInstancedMesh || r.o.userData.lookTag || !r.o.parent) continue;
      const cut = CUT_PARTS.has(r.part);
      const k = r.o.parent.uuid + (cut ? ":c" : "");
      if (!byKey.has(k)) byKey.set(k, { parent: r.o.parent, cut, list: [] });
      byKey.get(k).list.push(r.o);
    }
    buildQueue = [...byKey.values()];
  };
  const buildOne = () => {
    const it = buildQueue.shift();
    const geos = [];
    for (const m of it.list) {
      m.updateMatrix();
      const e = new THREE.EdgesGeometry(m.geometry, EDGE_DEG);
      e.applyMatrix4(m.matrix);
      if (e.attributes.position.count) geos.push(e); else e.dispose();
    }
    if (!geos.length) return;
    const mg = mergeGeometries(geos, false);
    geos.forEach((g) => g.dispose());
    if (!mg) return;
    const ls = new THREE.LineSegments(mg, it.cut ? lineMatCut : lineMat);
    ls.userData.lookTag = true; ls.name = "look-outline";
    ls.raycast = () => {};                       // 선택·가리킴 광선은 선에 걸리지 않음
    ls.matrixAutoUpdate = true; ls.frustumCulled = true;
    ls.visible = outlinesVisible && !(look.near && lineHidden(ls));
    it.parent.add(ls); lines.push(ls); if (look.near) ls.visible = outlinesVisible && !lineHidden(ls);
  };
  look.ensureOutlines = () => {   // 한 번에 전부(시험·처음 켤 때)
    if (!buildQueue) prepOutlines();
    while (buildQueue.length) buildOne();
    look.outlineReady = true;
  };
  const slice = () => {            // 처음 그릴 때 끊기지 않게 조금씩
    if (!buildQueue) prepOutlines();
    const t0 = performance.now();
    while (buildQueue.length && performance.now() - t0 < 6) buildOne();
    if (buildQueue.length) setTimeout(slice, 30); else look.outlineReady = true;
  };
  setTimeout(slice, 120);

  // ------------------------------------------------------------ 투명 단면 재질(원래 재질마다 하나씩)
  const ghosts = new Map();
  const ghostOf = (orig, op = 0.14, tint = 0x8fdcf0, mix = 0.3) => {
    const key2 = `${orig.uuid}:${op}:${tint}`;
    let g = ghosts.get(key2);
    if (!g) {
      g = new THREE.MeshStandardMaterial({ color: orig.color ? orig.color.clone().lerp(new THREE.Color(tint), mix) : tint, roughness: 0.55, metalness: 0, transparent: true, opacity: Math.min(op, orig.opacity ?? 1), depthWrite: false, side: THREE.DoubleSide, envMapIntensity: 0.5 });
      g.userData = { ghostOf: orig };
      ghosts.set(key2, g);
    }
    return g;
  };
  const syncClip = () => {
    const sec = S.section > 0;
    sectionPlane.constant = (1 - S.section) * 1.8;
    lineMatCut.clippingPlanes = sec ? [sectionPlane] : null;
    for (const g of ghosts.values()) {
      const want = g.userData.ghostOf.clippingPlanes || null;
      if ((g.clippingPlanes || null) !== want) { g.clippingPlanes = want; g.needsUpdate = true; }
    }
    for (const m of heatMats()) {
      const has = !!m.clippingPlanes;
      if (has !== sec) { m.clippingPlanes = sec ? [sectionPlane] : null; m.needsUpdate = true; }
    }
  };

  // ------------------------------------------------------------ 해석 컬러맵 재질
  const U = { uHT: { value: [20, 20, 20, 20, 20] }, uHY: { value: [0, 1, 2, 3, 4] }, uAmb: { value: 20 }, uAx: { value: new THREE.Vector2() }, uR: { value: 1 }, uSp: { value: 1 },
    uWT: { value: new Array(120).fill(20) }, uWY: { value: new THREE.Vector2(0, 1) }, uUseW: { value: 0 } };   // 5J-1: 웨이퍼 슬롯별 온도(엔진 계산값)
  const glslStops = `const float CT[7] = float[7](${STOPS.map(([t]) => t.toFixed(1)).join(",")});\nconst vec3 CC[7] = vec3[7](${STOPS.map(([, c]) => `vec3(${c.map((v) => (v / 255).toFixed(6)).join(",")})`).join(",")});`;
  const mkHeat = (isWafer) => {
  const heatGrad = new THREE.MeshStandardMaterial({ color: 0xffffff, roughness: 0.55, metalness: 0.05, side: THREE.DoubleSide });
  heatGrad.name = isWafer ? "look-heat-wafer" : "look-heat";
  heatGrad.customProgramCacheKey = () => (isWafer ? "look-heat-w-v1" : "look-heat-v1");
  heatGrad.onBeforeCompile = (sh) => {
    Object.assign(sh.uniforms, U);
    sh.vertexShader = sh.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vHeatP;")
      .replace("#include <begin_vertex>", "#include <begin_vertex>\nvec4 hp = vec4(transformed, 1.0);\n#ifdef USE_INSTANCING\nhp = instanceMatrix * hp;\n#endif\nvHeatP = (modelMatrix * hp).xyz;");
    sh.fragmentShader = sh.fragmentShader
      .replace("#include <common>", `#include <common>
varying vec3 vHeatP; uniform float uHT[5]; uniform float uHY[5]; uniform float uAmb; uniform vec2 uAx; uniform float uR; uniform float uSp; uniform float uWT[120]; uniform vec2 uWY; uniform float uUseW;
${glslStops}
vec3 heatMap(float T){ T = clamp(T, CT[0], CT[6]); for (int i = 0; i < 6; i++) { if (T <= CT[i+1]) return mix(CC[i], CC[i+1], (T - CT[i]) / (CT[i+1] - CT[i])); } return CC[6]; }
float tempAt(float y){
  if (y <= uHY[0]) return mix(uAmb, uHT[0], clamp((y - (uHY[0] - uSp)) / uSp, 0.0, 1.0));
  if (y >= uHY[4]) return mix(uAmb, uHT[4], clamp(1.0 - (y - uHY[4]) / uSp, 0.0, 1.0));
  for (int i = 0; i < 4; i++) { if (y <= uHY[i+1]) return mix(uHT[i], uHT[i+1], (y - uHY[i]) / (uHY[i+1] - uHY[i])); }
  return uHT[4];
}
float waferAt(float y){
  float s = clamp((y - uWY.x) / max(uWY.y - uWY.x, 1e-6), 0.0, 1.0) * 119.0;
  int i0 = int(floor(s)); int i1 = min(i0 + 1, 119);
  return mix(uWT[i0], uWT[i1], s - float(i0));
}
vec3 s2l(vec3 c){ return mix(c / 12.92, pow((c + 0.055) / 1.055, vec3(2.4)), step(0.04045, c)); }`)
      .replace("#include <color_fragment>", `#include <color_fragment>
float hT = ${isWafer ? "(uUseW > 0.5 ? waferAt(vHeatP.y) : tempAt(vHeatP.y))" : "tempAt(vHeatP.y)"}; float hm = 1.0 - smoothstep(uR, uR * 1.25, length(vHeatP.xz - uAx));
diffuseColor.rgb = s2l(heatMap(mix(uAmb, hT, hm)));`);
  };
  return heatGrad;
  };
  const heatGrad = mkHeat(false);
  const heatWaf = mkHeat(true);
  const heatFlat = [0, 1, 2, 3, 4].map((z) => new THREE.MeshStandardMaterial({ color: 0x2b3a8f, roughness: 0.5, metalness: 0.05 }));
  // 5K: 정밀 엔진의 온도 보기에서는 관·히터를 비치게 해 안쪽 웨이퍼 120장이 보이게 한다(색은 그대로)
  const clear = (m, op) => { m.transparent = true; m.opacity = op; m.depthWrite = false; m.side = THREE.BackSide; m.name += "-clear"; return m; };   // 뒷면만 그려 안쪽을 가리지 않는다
  const heatGradClear = clear(mkHeat(false), 0.16);
  const heatFlatClear = heatFlat.map((m) => clear(m.clone(), 0.3));
  const shellGhost = new THREE.MeshBasicMaterial({ color: 0x4f8fa8, transparent: true, opacity: 0.1, depthWrite: false, side: THREE.BackSide });
  const isShell = (part) => SHELL.has(part) || /^heater\.z[1-5]$/.test(part || "");
  const heatGrey = new THREE.MeshStandardMaterial({ color: 0x9aa5b1, roughness: 0.6, metalness: 0, transparent: true, opacity: 0.16, depthWrite: false, side: THREE.DoubleSide });
  const heatMats = () => [heatGrad, heatWaf, ...heatFlat, heatGradClear, ...heatFlatClear];
  const SHELL = new Set(["tube.outer", "tube.inner", "heater.cap", "manifold"]);
  look.near = false;   // 반응관 가까이 보기: 앞을 가리는 외장·이송부를 숨긴 상태
  const nearView = () => {
    const z = measureZones(), c = S.partBox("tube.outer").getCenter(new THREE.Vector3());
    const h = z.ys[4] - z.ys[0] + 2 * z.sp;
    const wide = host.clientWidth / Math.max(1, host.clientHeight);
    const d = h * (wide > 1 ? 1.7 : 2.0);
    S.views.tube = { label: "반응관", pos: new THREE.Vector3(c.x + d * 0.72, c.y + h * 0.28, c.z + d * 0.72), tgt: new THREE.Vector3(c.x + (wide > 1 ? h * 0.12 : 0), c.y - h * (wide > 1 ? 0.03 : 0.12), c.z) };
  };
  let bloomWas = null;
  look.setNear = (on) => {
    look.near = !!on; legend.classList.toggle("near", look.near);
    if (S.setBloom && S.fx) {   // 값 색이 번지지 않게 발광을 잠시 끈다
      if (look.near && bloomWas === null) { bloomWas = S.fx.bloom; if (bloomWas) S.setBloom(false); }
      else if (!look.near && bloomWas !== null) { if (bloomWas) S.setBloom(true); bloomWas = null; }
    }
    if (look.near) { nearView(); S.goView("tube"); }
    applyLook(); return look.near;
  };
  let zoneInfo = null;
  const measureZones = () => {
    if (zoneInfo) return zoneInfo;
    const ys = [], bs = [];
    for (let z = 1; z <= 5; z++) { const b = S.partBox(`heater.z${z}`); bs.push(b); ys.push((b.min.y + b.max.y) / 2); }
    const sp = (ys[4] - ys[0]) / 4;
    const tb = S.partBox("tube.outer"), hb = bs[2];
    zoneInfo = { ys, sp, ax: [(tb.min.x + tb.max.x) / 2, (tb.min.z + tb.max.z) / 2], r: Math.max(hb.max.x - hb.min.x, hb.max.z - hb.min.z) / 2 };
    return zoneInfo;
  };
  const temps = () => { const t = S.lastState && S.lastState.heater_C; return t && t.length === 5 ? t : [20, 20, 20, 20, 20]; };
  let lastHeat = "";
  look.zoneTemps = () => temps().slice();
  look.heatColor = (id) => {   // 히터 구역 부품의 지금 색(#rrggbb), 그 밖의 부품은 null
    const m = /^heater\.z([1-5])$/.exec(id);
    if (!m) return null;
    return rgbHex(heatRGB(temps()[Number(m[1]) - 1]));
  };
  look.zoneY = () => measureZones().ys.slice();   // 히터 5구간 중심의 높이(세계 좌표, m)
  look.heatColorAt = (T) => rgbHex(heatRGB(T));
  look.tempAt = (y) => {
    const z = measureZones(), T = temps();
    if (y <= z.ys[0]) return 20 + (T[0] - 20) * Math.min(1, Math.max(0, (y - (z.ys[0] - z.sp)) / z.sp));
    if (y >= z.ys[4]) return 20 + (T[4] - 20) * Math.min(1, Math.max(0, 1 - (y - z.ys[4]) / z.sp));
    for (let i = 0; i < 4; i++) if (y <= z.ys[i + 1]) return T[i] + (T[i + 1] - T[i]) * (y - z.ys[i]) / (z.ys[i + 1] - z.ys[i]);
    return T[4];
  };
  // 5K: 정밀 엔진의 지금 값(온도·막·분압). 없으면(기본 모형, 고장 진단 연습 중) null
  const field = () => (S.lastState && S.lastState.field) || null;
  look.field = field;
  // 0…최댓값을 온도 색띠(20…750)에 편다. 막·가스 보기도 같은 색띠를 쓴다
  const span = (v, max) => 20 + 730 * (max > 0 ? Math.min(1, Math.max(0, v / max)) : 0);
  const niceMax = (v) => { if (!(v > 0)) return 1; const e = 10 ** Math.floor(Math.log10(v)); const m = v / e; return (m <= 1 ? 1 : m <= 2 ? 2 : m <= 5 ? 5 : 10) * e; };
  look.filmMax = () => { const f = field(); return f ? niceMax(Math.max(0, ...f.film_nm.map((x) => x || 0))) : 1; };
  look.gasMax = () => { const f = field(); return f ? niceMax(Math.max(0, ...f.sih4_Pa)) : 1; };
  const waferData = () => {
    const f = field();
    if (f && look.mode === "film") { const m = look.filmMax(); return { T_C: f.film_nm.map((x) => span(x || 0, m)) }; }
    if (f) return { T_C: f.T_C.map((x) => (x === null ? 20 : x)) };
    const w = S.lastState && S.lastState.wafer_T; return w && Array.isArray(w.T_C) && w.T_C.length === 120 ? w : null;
  };
  look.waferTemps = () => { const w = waferData(); return w ? w.T_C.slice() : null; };
  look.waferTempAt = (slot) => { const w = waferData(); return w && slot >= 1 && slot <= 120 ? w.T_C[slot - 1] : null; };
  look.waferColorAt = (slot) => { const T = look.waferTempAt(slot); return T === null ? null : rgbHex(heatRGB(T)); };
  look.slotWorldY = (slot) => { const lift = S.parts.get("boatLift"), v = S.boatSlotLocal(slot).clone(); lift.updateWorldMatrix(true, false); lift.localToWorld(v); return v.y; };
  look.waferUniform = () => ({ use: U.uUseW.value, t: U.uWT.value.slice(), y: [U.uWY.value.x, U.uWY.value.y] });
  look.waferSource = () => { if (field()) return "정밀"; const w = S.lastState && S.lastState.wafer_T; if (!w) return "보간"; return w.error ? "오류: " + w.error : "엔진"; };
  const updateHeat = () => {
    const T = temps(), w = waferData();
    if (w && S.boatSlotLocal && S.parts.get("boatLift")) {   // 보트가 움직이면 슬롯 높이도 움직인다: 슬롯 1·120 의 세계 높이를 매번 갱신
      const lift = S.parts.get("boatLift"), v1 = S.boatSlotLocal(1).clone(), v2 = S.boatSlotLocal(120).clone();
      lift.updateWorldMatrix(true, false); lift.localToWorld(v1); lift.localToWorld(v2);
      U.uWY.value.set(v1.y, v2.y);
    }
    const sig = T.join(",") + "|" + (w ? w.T_C.reduce((a, b) => a + b, 0).toFixed(3) : "-") + "|" + look.waferSource() + "|" + look.mode + (field() ? look.filmMax() : "");
    if (sig === lastHeat) return;
    lastHeat = sig;
    const z = measureZones();
    if (w) {
      U.uWT.value = w.T_C.slice(); U.uUseW.value = 1;
    } else U.uUseW.value = 0;
    U.uHT.value = T.slice(); U.uHY.value = z.ys.slice(); U.uSp.value = z.sp; U.uAx.value.set(z.ax[0], z.ax[1]); U.uR.value = z.r;
    [heatFlat, heatFlatClear].forEach((set) => set.forEach((m, i) => { const c = heatRGB(T[i]); m.color.setRGB(c[0] / 255, c[1] / 255, c[2] / 255, THREE.SRGBColorSpace); }));
    paintLegend();
  };

  // ------------------------------------------------------------ 5K 가스 보기: 관 안 40칸의 SiH4 분압(원통 띠)과 흐르는 점
  const NG = 40, NP = 260;
  let gasObj = null;
  const gasBuild = () => {
    if (gasObj) return gasObj;
    const g = new THREE.Group(); g.name = "look-gas"; g.visible = false; g.userData.lookTag = true;
    const f = field(), h = f.L_mm / NG;
    const shell = new THREE.InstancedMesh(new THREE.CylinderGeometry(168, 168, h * 0.96, 48, 1, true),
      new THREE.MeshBasicMaterial({ transparent: true, opacity: 0.34, depthWrite: false, side: THREE.DoubleSide, toneMapped: false }), NG);
    const dots = new THREE.InstancedMesh(new THREE.SphereGeometry(3.2, 6, 5), new THREE.MeshBasicMaterial({ toneMapped: false }), NP);
    for (const m of [shell, dots]) { m.raycast = () => {}; m.frustumCulled = false; m.userData.lookTag = true; g.add(m); }
    const m4 = new THREE.Matrix4(), c = new THREE.Color();
    for (let i = 0; i < NG; i++) { m4.makeTranslation(0, (i + 0.5) * h, 0); shell.setMatrixAt(i, m4); shell.setColorAt(i, c.set(0x2b3a8f)); }
    const seed = [];
    let r = 12345; const rnd = () => { r = (r * 1103515245 + 12345) % 2147483648; return r / 2147483648; };
    for (let i = 0; i < NP; i++) { seed.push({ a: rnd() * Math.PI * 2, r: 156 + 24 * rnd(), y: rnd(), v: 0.7 + 0.6 * rnd() }); dots.setColorAt(i, c); }
    S.parts.get("boatLift").parent.add(g);
    gasObj = { g, shell, dots, seed, h, L: f.L_mm, z0: f.z0_mm };
    return gasObj;
  };
  look.gasColors = () => { if (!gasObj) return null; const c = new THREE.Color(), o = []; for (let i = 0; i < NG; i++) { gasObj.shell.getColorAt(i, c); o.push("#" + c.getHexString(THREE.SRGBColorSpace)); } return o; };
  look.gasColorOf = (v) => rgbHex(heatRGB(span(v, look.gasMax())));
  look.gasDots = () => (gasObj && gasObj.g.visible ? gasObj.dots.count : 0);
  let gasKey = "";
  const updateGas = (dt) => {
    const on = look.mode === "gas" && !!field();
    if (!on) { if (gasObj) gasObj.g.visible = false; return; }
    const G = gasBuild(), f = field(), lift = S.parts.get("boatLift"), st = S.lastState;
    G.g.visible = true;
    G.g.position.set(lift.position.x, lift.position.y + (st.boat_travel - st.boat_pos) + S.boatSlotLocal(1).y - G.z0, lift.position.z);   // 보트가 다 들어갔을 때의 1번 슬롯에 맞춤
    const max = look.gasMax(), key = f.sih4_Pa.join(",") + max;
    const col = new THREE.Color(), set = (rgb) => col.setRGB(rgb[0] / 255, rgb[1] / 255, rgb[2] / 255, THREE.SRGBColorSpace);
    if (key !== gasKey) {
      gasKey = key;
      f.sih4_Pa.forEach((v, i) => { G.shell.setColorAt(i, set(heatRGB(span(v, max)))); });
      G.shell.instanceColor.needsUpdate = true;
      paintLegend();
    }
    // 점: 유량이 있을 때만 아래에서 위로. 빠르기는 표시용(실제 속도를 줄인 것)
    const n = f.flow > 0 ? Math.min(NP, 60 + Math.round(f.flow * 1.5)) : 0;
    G.dots.count = n; G.dots.visible = n > 0;
    const m4 = new THREE.Matrix4();
    for (let i = 0; i < n; i++) {
      const p = G.seed[i];
      p.y = (p.y + dt * 0.12 * p.v) % 1;
      m4.makeTranslation(p.r * Math.cos(p.a), p.y * G.L, p.r * Math.sin(p.a)); G.dots.setMatrixAt(i, m4);
      G.dots.setColorAt(i, set(heatRGB(span(f.sih4_Pa[Math.min(NG - 1, Math.floor(p.y * NG))], max))));
    }
    if (n) { G.dots.instanceMatrix.needsUpdate = true; G.dots.instanceColor.needsUpdate = true; }
  };

  // ------------------------------------------------------------ 화면 글(범례·분해 안내·그룹 이름표)
  const mk = (tag, cls, parent) => { const e = document.createElement(tag); e.className = cls; parent.appendChild(e); return e; };
  const legend = mk("div", "look-legend", host); legend.hidden = true; legend.setAttribute("aria-label", "온도 색 범례");
  const bar = mk("div", "bar", legend);
  bar.style.background = `linear-gradient(to right, ${HEAT_STOPS.map(([t, h]) => `${h} ${((t - 20) / 730 * 100).toFixed(1)}%`).join(", ")})`;
  const ticks = mk("div", "ticks", legend);
  for (const [t] of HEAT_STOPS) { const s = mk("span", "tk", ticks); s.textContent = String(t); s.style.left = `${((t - 20) / 730 * 100).toFixed(1)}%`; }
  const unit = mk("div", "unit", legend); unit.textContent = "섭씨(°C)";
  const note1 = mk("p", "note", legend); note1.textContent = HEAT_NOTE;
  const note2 = mk("p", "note", legend); note2.textContent = HEAT_NOTE2;
  const zl = mk("p", "zones", legend);
  const wl = mk("p", "note", legend);
  let scaleKey = "";
  const paintScale = () => {   // 5K: 막·가스 보기에서는 같은 색띠에 nm·Pa 눈금을 단다
    const m = look.mode, f = field();
    const k = m === "film" ? `film${look.filmMax()}` : m === "gas" ? `gas${look.gasMax()}` : "heat";
    if (k === scaleKey) return;
    scaleKey = k;
    const heat = k === "heat", max = m === "film" ? look.filmMax() : look.gasMax();
    const marks = heat ? HEAT_STOPS.map(([t]) => [(t - 20) / 730, String(t)]) : [0, 0.25, 0.5, 0.75, 1].map((q) => [q, Number((q * max).toPrecision(3)).toString()]);
    ticks.replaceChildren(...marks.map(([q, t]) => { const e = document.createElement("span"); e.className = "tk"; e.textContent = t; e.style.left = `${(q * 100).toFixed(1)}%`; return e; }));
    unit.textContent = heat ? "섭씨(°C)" : m === "film" ? "웨이퍼 막 두께(nm), 정밀 엔진 실시간 값" : "SiH4 분압(Pa), 정밀 엔진 실시간 값";
    legend.setAttribute("aria-label", heat ? "온도 색 범례" : m === "film" ? "막 두께 색 범례" : "가스 분압 색 범례");
    note1.hidden = note2.hidden = !heat;
    void f;
  };
  const paintLegend = () => { paintScale(); wl.textContent = !field() && (look.mode === "gas" || look.mode === "film") ? "고장 진단 연습 중에는 실제 값을 볼 수 없습니다" : look.mode === "gas" ? "점의 빠르기는 표시용입니다. 확신도 [미규명 가설], 독립 검증 없음" : look.waferSource() === "정밀" ? (look.mode === "film" ? "확신도 [미규명 가설], 독립 검증 없음" : "웨이퍼 색: 정밀 엔진의 지금 온도(확신도 [미규명 가설], 독립 검증 없음)") : look.waferSource() === "엔진" ? "웨이퍼 색: 엔진 복사 계산값(확신도 [미규명 가설], 독립 검증 없음)" : look.waferSource() === "보간" ? "웨이퍼 색: 보간 표시(웨이퍼 온도 반영 꺼짐)" : "웨이퍼 색: " + look.waferSource(); zl.textContent = "히터 " + temps().map((t, i) => `${i + 1}구간 ${Math.round(t)}`).join(" · ") + " °C"; };
  paintLegend();
  const exNote = mk("div", "look-note", host); exNote.hidden = true; exNote.textContent = EXPLODE_NOTE;
  const labelLayer = mk("div", "look-labels", host); labelLayer.hidden = true;
  const labelEls = GROUPS.map((g) => { const s = mk("span", "lb", labelLayer); s.textContent = g.name; return s; });

  // ------------------------------------------------------------ 분해 가이드 선(점선)
  const guides = [];
  const groupBox = (gi) => {
    const b = new THREE.Box3(), t = new THREE.Box3();
    for (const [id, gidx] of Object.entries(PART_GROUP)) { if (gidx !== gi || id === "floor" || id === "furnace" || id === "frame") continue; const bb = S.partBox(id); if (bb && Number.isFinite(bb.min.x)) { t.copy(bb); b.union(t); } }
    return b;
  };
  let guideInfo = null;
  const buildGuides = () => {
    if (guideInfo) return guideInfo;
    guideInfo = GROUPS.map((g, i) => { const b = groupBox(i); const c = b.getCenter(new THREE.Vector3()); return { c, top: b.max.clone(), bottom: b.min.y }; });
    const m = new THREE.LineDashedMaterial({ color: 0x5a6672, dashSize: 60, gapSize: 45, transparent: true, opacity: 0.85 });
    look.guideMat = m;
    GROUPS.forEach((g, i) => {
      if (i === 0) return;
      const info = guideInfo[i];
      // 그룹의 처음 중심에서 위로 오프셋만큼(원래 위치 → 띄운 위치). 좌표는 rig(mm)
      const base = rig.worldToLocal(info.c.clone());
      const geo = new THREE.BufferGeometry().setFromPoints([new THREE.Vector3(0, 0, 0), new THREE.Vector3(0, g.off, 0)]);
      const ln = new THREE.Line(geo, m); ln.computeLineDistances();
      ln.position.copy(base); ln.userData.lookTag = true; ln.name = "look-guide"; ln.raycast = () => {}; ln.visible = false; ln.frustumCulled = false;
      rig.add(ln); guides.push({ ln, gi: i });
    });
    return guideInfo;
  };

  // ------------------------------------------------------------ 보기 방식
  look.mode = "solid";
  look.line = false;
  look.settled = true;
  look.aoOn = false;
  let prog = 0, eff = 0, target = 0, pending = false, camSaved = false;   // prog: 0–1 직선 진행, eff: 부드럽게 다듬은 위치 값
  const currentLookKey = () => (look.mode === "explode" && look.line ? "drawing" : look.mode);
  const lineHex = () => LOOKS[currentLookKey()].line;
  const hollowMat = new THREE.MeshBasicMaterial({ colorWrite: false, depthWrite: false });
  const drawingMat = new THREE.MeshBasicMaterial({ color: 0x0d1117, polygonOffset: true, polygonOffsetFactor: 2, polygonOffsetUnits: 4 });

  const matFor = (r) => {
    const m = look.mode, part = r.part;
    if (m === "explode" && look.line) return part === "frame" ? hollowMat : drawingMat;   // 외장 판은 속이 비치도록 면을 그리지 않고 선만
    if (look.near && ["film", "gas", "xray", "solid"].includes(m) && (part === null || HIDE_NEAR.has(part))) return hollowMat;
    if (m === "film" && part === "wafers") return heatWaf;
    if ((m === "gas" || m === "film") && isShell(part)) return shellGhost;
    if (m === "xray" || m === "gas" || m === "film") {
      if (part && (m === "xray" ? XRAY_CORE.has(part) : part === "wafers")) return r.orig;
      return ghostOf(r.orig);
    }
    if (look.near && (part === null || HIDE_NEAR.has(part))) return hollowMat;
    if (m === "heat" && field()) {
      if (part && /^heater\.z[1-5]$/.test(part)) return heatFlatClear[Number(part.slice(-1)) - 1];
      if (part && SHELL.has(part)) return heatGradClear;
    }
    if (m === "heat") {
      if (part && /^heater\.z[1-5]$/.test(part)) return heatFlat[Number(part.slice(-1)) - 1];
      if (part === "wafers") return heatWaf;
      if (part && HEAT_CORE.has(part)) return heatGrad;
      return heatGrey;
    }
    return r.orig;
  };
  const applyLook = () => {
    const k = currentLookKey(), L = LOOKS[k];
    for (const r of meshes) {
      const m = matFor(r);
      if (r.o.material !== m) r.o.material = m;
    }
    scene.background.setHex(L.bg);
    if (L.fog) { if (!scene.fog) scene.fog = new THREE.Fog(L.bg, L.fog[0], L.fog[1]); scene.fog.color.setHex(L.bg); scene.fog.near = L.fog[0]; scene.fog.far = L.fog[1]; } else scene.fog = null;
    key.color.setHex(L.key[0]); key.intensity = L.key[1];
    fill.color.setHex(L.fill[0]); fill.groundColor.setHex(L.fill[1]); fill.intensity = L.fill[2];
    rim.color.setHex(L.rim[0]); rim.intensity = L.rim[1];
    scene.environmentIntensity = L.env; renderer.toneMappingExposure = L.exposure;
    lineMat.color.setHex(L.line[0]); lineMat.opacity = L.line[1]; lineMatCut.color.copy(lineMat.color); lineMatCut.opacity = lineMat.opacity;
    legend.hidden = !["heat", "gas", "film"].includes(look.mode);
    exNote.hidden = look.mode !== "explode";
    labelLayer.hidden = look.mode !== "explode";
    if (look.mode === "heat" || look.mode === "film") { lastHeat = ""; updateHeat(); }
    gasKey = ""; updateGas(0); paintLegend();
    applyTier();
  };
  look.setMode = (m) => {
    if (!["solid", "xray", "explode", "heat"].includes(m) && !((m === "gas" || m === "film") && field())) return null;
    const was = look.mode;
    look.mode = m;
    if (m !== "explode") look.line = false;
    if (m === "explode" || was === "explode") buildGuides();
    target = m === "explode" ? 1 : 0;
    if (m === "explode") {   // 이름 없는 배관류는 분해 중 숨김
      for (const c of look.loose || []) { if (!looseVis.has(c)) looseVis.set(c, c.visible); c.visible = false; }
      if (!camSaved) { camSaved = true; S.views.explode = { label: "분해", pos: new THREE.Vector3(6.6, 4.4, 8.2), tgt: new THREE.Vector3(0, 2.4, 0.2) }; S.goView("explode"); }
    } else if (was === "explode" && camSaved) { camSaved = false; S.goView("all"); }
    if (m === "heat" || m === "film") measureZones();
    applyLook();
    look.settled = false; pending = true;
    if (field() && ["heat", "gas", "film"].includes(m)) { if (!look.near) look.setNear(true); }   // 5K: 정밀 엔진 값은 반응관 가까이에서 본다
    else if (look.near) { look.setNear(false); if (m !== "explode") S.goView("all"); }
    if (S.onLook) S.onLook(look.state());
    return look.mode;
  };
  look.setLine = (on) => {
    look.line = !!on && look.mode === "explode";
    applyLook();
    look.settled = false; pending = true;
    if (S.onLook) S.onLook(look.state());
    return look.line;
  };

  const setOffsets = (e) => {
    GROUPS.forEach((g, i) => { wraps[i].position.y = e === 0 ? 0 : g.off * e; });
    for (const n of nested) n.obj.position.y = e === 0 ? n.base : n.base + n.rel * e;
    guides.forEach((g) => { g.ln.visible = e > 0.001; g.ln.scale.y = e === 0 ? 1e-6 : e; });
  };
  look.zoneDy = (zone) => { const gi = ZONE_GROUP[zone]; return gi === undefined ? 0 : (GROUPS[gi].off - GROUPS[2].off) * eff; };
  look.groupOf = (id) => PART_GROUP[id];
  look.groups = GROUPS; look.partGroup = PART_GROUP;
  look.explodeAmount = () => eff;
  look.explodeOffsets = () => { const o = {}; for (const id of Object.keys(PART_GROUP)) o[id] = GROUPS[PART_GROUP[id]].off * eff; return o; };

  const placeLabels = () => {
    if (labelLayer.hidden || !guideInfo) return;
    const r = host.getBoundingClientRect(), v = new THREE.Vector3();
    camera.updateMatrixWorld();
    const rows = [];
    guideInfo.forEach((info, i) => {
      v.set(info.top.x, info.c.y + GROUPS[i].off * MM * eff, info.c.z).project(camera);
      const vis = eff > 0.35 && v.z < 1 && Math.abs(v.x) < 1.05 && Math.abs(v.y) < 1.05;
      rows.push({ i, vis, x: ((v.x + 1) / 2) * r.width + 14, y: ((1 - v.y) / 2) * r.height - 9 });
    });
    // 이름표끼리 겹치지 않게 위에서 아래로 훑으며 최소 간격을 둔다
    rows.sort((a, b) => a.y - b.y);
    let last = -1e9;
    for (const q of rows) { if (q.y < last + 24) q.y = last + 24; last = q.y; }
    for (const q of rows) {
      const el = labelEls[q.i];
      el.style.opacity = q.vis ? "1" : "0";
      if (q.vis) el.style.transform = `translate(${Math.round(q.x)}px, ${Math.round(q.y)}px)`;
    }
  };

  look.step = (dt) => {
    if (prog !== target) {
      prog = target > prog ? Math.min(target, prog + dt / 0.5) : Math.max(target, prog - dt / 0.5);
      eff = prog <= 0 ? 0 : prog >= 1 ? 1 : prog * prog * (3 - 2 * prog);
      setOffsets(eff);
    }
    if (target === 0 && prog === 0 && looseVis.size) { for (const [c, v] of looseVis) c.visible = v; looseVis.clear(); }
    if (look.mode === "heat" || look.mode === "film") updateHeat();
    updateGas(dt);
    syncClip();
    if (pending && prog === target) { look.settled = true; pending = false; if (S.onLook) S.onLook(look.state()); }
    placeLabels();
  };
  const baseFrame = S.frame;
  S.frame = (dt) => { look.step(dt); baseFrame(dt); };

  // ------------------------------------------------------------ 접촉 그림자(AO): 후처리 한 단계(높음 단계에서만)
  look.makeAoPass = (w, h) => {
    const p = new GTAOPass(scene, camera, w, h);
    p.output = GTAOPass.OUTPUT.Default;
    look.aoPass = p;
    return p;
  };

  look.state = () => {
    const T = TIERS[look.tier], p = renderer.getPixelRatio();
    return {
      tier: look.tier, preset: S.preset, by: state0.by, autoMedian: look.autoMedian ?? null,
      mode: look.mode, line: look.line, settled: look.settled,
      shadowMap: key.castShadow ? key.shadow.mapSize.x : 0, shadowOn: key.castShadow,
      env: !!scene.environment && scene.environmentIntensity > 0, outline: outlinesVisible, outlineObjects: lines.length, outlineReady: look.outlineReady,
      ao: !!look.aoOn, pixelRatioCap: T.pixelRatioCap, pixelRatio: p, explode: look.explodeAmount(),
    };
  };
  look.register = (group) => {   // 나중에 생기는 FOUP 묶음의 재질도 보기 방식을 따르게
    group.traverse((o) => { if ((o.isMesh || o.isInstancedMesh) && !Array.isArray(o.material)) { const r = { o, orig: o.material, part: "foup" }; meshes.push(r); const m = matFor(r); if (o.material !== m) o.material = m; } });
  };
  look.dispose = () => { legend.remove(); exNote.remove(); labelLayer.remove(); };

  // 모두 처음으로: 보기 방식도 기본(solid)으로
  const baseReset = S.resetAll;
  S.resetAll = () => { baseReset(); look.setMode("solid"); };

  applyLook();
  S.setPreset(S.preset);
  return look;
}
