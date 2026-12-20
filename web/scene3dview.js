// 5D-1: 입체 장면의 보기·조작 기능(클릭 선택, 단면, 분해, 시점, 숨김, 이름표).
// 엔진을 읽거나 쓰지 않는다. 장면의 보기 상태만 바꾼다. 규칙: docs/phase5d_preregistration.md
export function addViewFeatures(S, ctx) {
  const { THREE, host, renderer, camera, controls, scene, rig, canvas, spec } = ctx;
  const MM = 0.001;
  const partName = new Map(spec.parts.map((p) => [p.id, p.name]));

  // ------------------------------------------------------------ 부품 식별
  const foupIdOf = (g) => { for (const [cid, rec] of S.foupMeshes) if (rec.group === g) return `foup.${cid}`; return null; };
  const partOf = (obj) => {
    // FOUP 은 장면의 FOUP 묶음이 지금 어느 운반체(엔진 id)에 묶여 있는지로 식별자를 얻는다.
    for (let o = obj; o; o = o.parent) {
      if (o.userData && o.userData.partId === "foup") { for (let g = o; g; g = g.parent) { const r = foupIdOf(g); if (r) return r; if (g === rig) break; } return null; }
      if (o.userData && o.userData.partId) return o.userData.partId;
      if (o === rig) break;
    }
    return null;
  };
  S.partOf = partOf;
  const visibleDeep = (o) => { for (let p = o; p; p = p.parent) if (!p.visible) return false; return true; };
  const isGlass = (m) => m && m.userData && m.userData.family === "유리";

  // ------------------------------------------------------------ G14 숨김
  S.hidden = new Set();
  S.setHidden = (id, on) => {
    const g = S.parts.get(id);
    if (!g) return false;
    g.visible = !on;
    if (on) S.hidden.add(id); else S.hidden.delete(id);
    return true;
  };

  // ------------------------------------------------------------ F5 클릭 선택
  const ray = new THREE.Raycaster();
  const ndc = new THREE.Vector2();
  const hitList = [];
  // 웨이퍼 인스턴스는 상태에 따라 계속 움직이므로, 광선 시험 전에 경계를 다시 계산해야 한다(안 하면 처음 계산한 경계 밖은 못 맞힘).
  const refreshInstanceBounds = () => { if (S.wafers) { S.wafers.boundingSphere = null; S.wafers.boundingBox = null; } };
  // 광선이 처음 닿는 부품. 유리는 건너뛰고, 투명한 석영은 그 뒤에 불투명 부품이 있으면 그쪽을 고른다.
  S.pickNDC = (x, y) => {
    ndc.set(x, y);
    camera.updateMatrixWorld(); rig.updateMatrixWorld(true);
    refreshInstanceBounds();
    ray.setFromCamera(ndc, camera);
    hitList.length = 0;
    ray.intersectObject(rig, true, hitList);
    let weak = null;
    for (const h of hitList) {
      const o = h.object;
      if (!visibleDeep(o)) continue;   // 광선 시험은 숨긴 부품도 맞히므로 위쪽 묶음까지 보인다고 확인
      const mats = Array.isArray(o.material) ? o.material : [o.material];
      const m = mats[0];
      if (isGlass(m)) continue;
      // 잘려 나간 쪽은 맞히지 않는다
      if (m && m.clippingPlanes && m.clippingPlanes.length) {
        const pl = m.clippingPlanes[0];
        if (pl.distanceToPoint(h.point) < 0) continue;
      }
      const id = partOf(o);
      if (!id || id === "floor") continue;
      const transparent = m && m.transparent && m.opacity < 0.5;
      if (transparent) { if (!weak) weak = { id, d: h.distance }; continue; }
      S.lastHit = { id, distance: h.distance };
      return id;
    }
    S.lastHit = weak ? { id: weak.id, distance: weak.d } : null;
    return weak ? weak.id : null;
  };
  S.pickPx = (px, py) => {
    const r = canvas.getBoundingClientRect();
    return S.pickNDC(((px - r.left) / r.width) * 2 - 1, -(((py - r.top) / r.height) * 2 - 1));
  };
  // 부품 중심의 화면 좌표(시험 도구가 클릭 좌표를 만드는 데 씀)
  const box = new THREE.Box3(), cen = new THREE.Vector3();
  S.partBox = (id) => {
    let o = S.parts.get(id) || (id.startsWith('foup.') && S.foupMeshes.has(id.slice(5)) ? S.foupMeshes.get(id.slice(5)).group : null);
    if (!o) return null;
    rig.updateMatrixWorld(true); refreshInstanceBounds();
    box.makeEmpty(); box.expandByObject(o, true);
    return box.isEmpty() ? null : box.clone();
  };
  S.partScreen = (id) => {
    const b = S.partBox(id);
    if (!b) return null;
    camera.updateMatrixWorld();
    const r = canvas.getBoundingClientRect();
    b.getCenter(cen);
    cen.project(camera);
    return { x: r.left + ((cen.x + 1) / 2) * r.width, y: r.top + ((1 - cen.y) / 2) * r.height, behind: cen.z > 1 };
  };
  // 값 표시용: 부품 중심(세계 좌표)을 따로 구해 두고, 화면 좌표는 그 점을 투영만 한다(상자 계산은 비싸서 자주 하지 않기 위함)
  S.partCenter = (id) => { const b = S.partBox(id); return b ? b.getCenter(new THREE.Vector3()) : null; };
  S.projectPoint = (c) => {
    camera.updateMatrixWorld();
    const r = canvas.getBoundingClientRect(), v = c.clone().project(camera);
    return { x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height, behind: v.z > 1 };
  };
  // 부품 겉면 위의 여러 점을 화면 좌표로(중심이 다른 부품에 가려질 때 시험 도구가 다른 점을 시도)
  S.partSamples = (id, n = 9) => {
    const b = S.partBox(id);
    if (!b) return [];
    camera.updateMatrixWorld();
    const r = canvas.getBoundingClientRect(), out = [];
    const v = new THREE.Vector3();
    for (let i = 0; i < n * n * n; i++) {
      const a = i % n, bb = Math.floor(i / n) % n, c = Math.floor(i / (n * n));
      v.set(b.min.x + ((a + 0.5) / n) * (b.max.x - b.min.x), b.min.y + ((bb + 0.5) / n) * (b.max.y - b.min.y), b.min.z + ((c + 0.5) / n) * (b.max.z - b.min.z));
      v.project(camera);
      if (v.z > 1 || Math.abs(v.x) > 1 || Math.abs(v.y) > 1) continue;
      out.push({ x: r.left + ((v.x + 1) / 2) * r.width, y: r.top + ((1 - v.y) / 2) * r.height, d: v.z });
    }
    return out;
  };
  const hl = new THREE.Box3Helper(new THREE.Box3(), 0xffd24a);
  hl.visible = false; hl.material.depthTest = false; hl.renderOrder = 999;
  scene.add(hl);
  S.hl = hl;
  S.lastHit = null;
  S.selected = null;
  S.onSelect = null;
  S.select = (id) => {
    S.selected = id || null;
    const b = id ? S.partBox(id) : null;
    if (b) { hl.box.copy(b); hl.visible = true; } else hl.visible = false;
    if (S.onSelect) S.onSelect(S.selected);
    return S.selected;
  };
  S.refreshSelectionBox = () => {
    if (!S.selected) return;
    const b = S.partBox(S.selected);
    if (b) hl.box.copy(b);
  };
  // 클릭(끌기가 아닌 짧은 누름)만 선택으로 센다
  let down = null;
  canvas.addEventListener("pointerdown", (e) => { down = { x: e.clientX, y: e.clientY, t: performance.now() }; });
  canvas.addEventListener("pointerup", (e) => {
    if (!down) return;
    const moved = Math.hypot(e.clientX - down.x, e.clientY - down.y);
    down = null;
    if (moved > 5 || e.shiftKey) return; // Shift+클릭은 5D-2 의 초점 지정에 쓴다
    S.select(S.pickPx(e.clientX, e.clientY));
  });

  // ------------------------------------------------------------ 5F 포인터 올림: 조작할 수 있는 부품이면 손 모양 커서와 옅은 테두리
  const hv = new THREE.Box3Helper(new THREE.Box3(), 0x7fe0c8);
  hv.visible = false; hv.material.depthTest = false; hv.renderOrder = 998;
  scene.add(hv);
  S.hoverId = null;
  S.opsIds = new Set();      // 앱이 엔진의 ops_parts 로 채움
  S.setHover = (id) => {
    S.hoverId = id || null;
    const op = !!id && S.opsIds.has(id);
    canvas.style.cursor = op ? "pointer" : "";
    const b = op && id !== S.selected ? S.partBox(id) : null;
    if (b) { hv.box.copy(b); hv.visible = true; } else hv.visible = false;
  };
  S.hoverAt = (x, y) => {
    const keep = S.lastHit;
    const id = S.pickPx(x, y);
    S.lastHit = keep;
    S.setHover(id);
    return id;
  };
  let hvRaf = 0, hvEv = null;
  canvas.addEventListener("pointermove", (e) => {
    if (e.buttons) return;
    hvEv = e;
    if (!hvRaf) hvRaf = requestAnimationFrame(() => { hvRaf = 0; if (hvEv) S.hoverAt(hvEv.clientX, hvEv.clientY); });
  });
  canvas.addEventListener("pointerleave", () => { hvEv = null; S.setHover(null); });

  // ------------------------------------------------------------ G10 단면 (앞 절반을 걷어 냄)
  const CUT_PARTS = ["frame", "tube.outer", "heater.z1", "heater.z2", "heater.z3", "heater.z4", "heater.z5", "heater.cap"];
  const plane = new THREE.Plane(new THREE.Vector3(0, 0, -1), 0);
  const cutMats = [];
  renderer.localClippingEnabled = true;
  for (const id of CUT_PARTS) {
    const g = S.parts.get(id);
    if (!g) continue;
    g.traverse((o) => {
      if (!(o.isMesh || o.isInstancedMesh) || !o.material) return;
      if (Array.isArray(o.material)) return;
      if (o.material.userData && o.material.userData.zone !== undefined) { cutMats.push(o.material); return; } // 구역마다 따로인 발열선 재질
      o.material = o.material.clone();   // 다른 부품과 같이 쓰던 재질은 복사해서 이 부품만 자른다
      o.material.clipShadows = true;
      cutMats.push(o.material);
    });
  }
  S.section = 0;
  S.setSection = (t) => {
    t = Math.max(0, Math.min(1, t));
    S.section = t;
    // 면의 위치: 0 → 외장 맨 앞(1.8 m, 자르지 않음), 1 → 장비 축 (z=0)
    plane.constant = (1 - t) * 1.8;
    for (const m of cutMats) {
      m.clippingPlanes = t > 0 ? [plane] : null;
      m.needsUpdate = true;
    }
    S.refreshSelectionBox();
    return t;
  };
  S.sectionInfo = () => ({ value: S.section, enabled: S.section > 0, planeConstant: plane.constant, cutParts: CUT_PARTS.filter((i) => S.parts.has(i)), materials: cutMats.length });

  // ------------------------------------------------------------ G6 분해 (mm). 상태로 움직이는 묶음(보트 리프트·셔터·이송기·FOUP)은 건드리지 않는다.
  const EXPLODE = {
    "tube.outer": [0, 1000, 0],
    "tube.inner": [0, 520, 0],
    "heater.cap": [0, 1500, 0],
    "heater.z1": [650, -260, 0],
    "heater.z2": [650, -130, 0],
    "heater.z3": [650, 0, 0],
    "heater.z4": [650, 130, 0],
    "heater.z5": [650, 260, 0],
    "manifold": [0, -420, 0],
    "cabinet": [700, 0, 0],
    "pump": [-700, 0, 0],
    "tower": [0, 500, 0],
  };
  S.explodeTable = EXPLODE;
  const base = new Map();
  for (const id of Object.keys(EXPLODE)) { const g = S.parts.get(id); if (g) base.set(id, g.position.clone()); }
  S.explode = 0;
  S.setExplode = (t) => {
    t = Math.max(0, Math.min(1, t));
    S.explode = t;
    for (const [id, v] of Object.entries(EXPLODE)) {
      const g = S.parts.get(id), b = base.get(id);
      if (!g || !b) continue;
      if (t === 0) g.position.copy(b); else g.position.set(b.x + v[0] * t, b.y + v[1] * t, b.z + v[2] * t);
    }
    S.refreshSelectionBox();
    return t;
  };
  S.explodeOffset = (id) => { const g = S.parts.get(id), b = base.get(id); return g && b ? [g.position.x - b.x, g.position.y - b.y, g.position.z - b.z] : null; };
  S.partPositions = () => { const o = {}; for (const [id, g] of S.parts) o[id] = [g.position.x, g.position.y, g.position.z, g.rotation.x, g.rotation.y, g.rotation.z]; return o; };

  // ------------------------------------------------------------ G12 시점
  const home = { pos: camera.position.clone(), tgt: controls.target.clone() };
  const VIEWS = {
    all: { label: "전체", pos: home.pos.clone(), tgt: home.tgt.clone() },
    front: { label: "정면", pos: new THREE.Vector3(0, 1.9, 8.6), tgt: new THREE.Vector3(0, 1.75, 0.2) },
    back: { label: "후면", pos: new THREE.Vector3(0, 1.9, -8.6), tgt: new THREE.Vector3(0, 1.75, 0.2) },
    top: { label: "위", pos: new THREE.Vector3(0.0, 10.5, 0.6), tgt: new THREE.Vector3(0, 1.6, 0.2) },
  };
  S.views = VIEWS; S.homeView = home;
  let tw = null;
  S.goView = (name, instant = false) => {
    const v = name === "home" ? home : VIEWS[name];
    if (!v) return false;
    if (instant) { camera.position.copy(v.pos); controls.target.copy(v.tgt); controls.update(); camera.updateMatrixWorld(); tw = null; return true; }
    tw = { p0: camera.position.clone(), t0: controls.target.clone(), p1: v.pos.clone(), t1: v.tgt.clone(), t: 0, dur: 0.6 };
    return true;
  };
  S.resetView = () => S.goView("home");
  S.viewMoving = () => !!tw;
  S.stepView = (dt) => {
    if (!tw) return;
    tw.t = Math.min(1, tw.t + dt / tw.dur);
    const e = tw.t * tw.t * (3 - 2 * tw.t);
    if (tw.t >= 1) { camera.position.copy(tw.p1); controls.target.copy(tw.t1); tw = null; }
    else { camera.position.lerpVectors(tw.p0, tw.p1, e); controls.target.lerpVectors(tw.t0, tw.t1, e); }
    controls.update(); camera.updateMatrixWorld();
  };
  const baseFrame = S.frame;
  S.frame = (dt) => { S.stepView(dt); S.refreshSelectionBox(); baseFrame(dt); if (S.labelsOn) S.updateLabels(); };

  // ------------------------------------------------------------ G8/G11 설명선 이름표
  const layer = document.createElement("div");
  layer.className = "scene-labels"; layer.hidden = true;
  const svgNS = "http://www.w3.org/2000/svg";
  const svg = document.createElementNS(svgNS, "svg"); svg.setAttribute("class", "scene-leaders");
  layer.appendChild(svg);
  host.appendChild(layer);
  S.labelsOn = false;
  const labels = [];
  const ORDER = spec.parts.map((p) => p.id);
  for (let i = 0; i < ORDER.length; i++) {
    const id = ORDER[i];
    if (!S.parts.has(id)) continue;
    const el = document.createElement("div"); el.className = "scene-label"; el.dataset.part = id; el.textContent = partName.get(id);
    const ln = document.createElementNS(svgNS, "line");
    layer.appendChild(el); svg.appendChild(ln);
    labels.push({ id, el, ln, side: i % 2 ? 1 : -1, lane: i });
  }
  S.labels = labels;
  const anchor = new THREE.Vector3(), bb = new THREE.Box3();
  S.updateLabels = () => {
    const r = host.getBoundingClientRect();
    svg.setAttribute("width", r.width); svg.setAttribute("height", r.height);
    const slots = { "-1": [], "1": [] };
    for (const L of labels) {
      const g = S.parts.get(L.id);
      const vis = g && g.visible && (!S.hidden.has(L.id));
      if (!vis) { L.el.style.display = "none"; L.ln.setAttribute("visibility", "hidden"); L.shown = false; continue; }
      rig.updateMatrixWorld(true);
      bb.makeEmpty(); bb.expandByObject(g, true);
      if (bb.isEmpty()) { L.el.style.display = "none"; L.ln.setAttribute("visibility", "hidden"); L.shown = false; continue; }
      bb.getCenter(anchor); anchor.project(camera);
      const ax = ((anchor.x + 1) / 2) * r.width, ay = ((1 - anchor.y) / 2) * r.height;
      const ok = anchor.z < 1 && ax > -50 && ax < r.width + 50;
      if (!ok) { L.el.style.display = "none"; L.ln.setAttribute("visibility", "hidden"); L.shown = false; continue; }
      L.shown = true; L.ax = ax; L.ay = ay;
      slots[L.side].push(L);
    }
    // 왼쪽·오른쪽 가장자리 열에 세로로 겹치지 않게 쌓는다
    for (const sd of [-1, 1]) {
      const list = slots[sd].sort((a, b) => a.ay - b.ay);
      let y = 8;
      for (const L of list) {
        y = Math.max(y, 0);
        const ly = Math.max(y, Math.min(L.ay - 9, r.height - 24)); y = ly + 22;
        const lx = sd < 0 ? 8 : r.width - 8;
        L.el.style.display = "block"; L.el.style.top = ly + "px";
        L.el.style[sd < 0 ? "left" : "right"] = "8px"; L.el.style[sd < 0 ? "right" : "left"] = "auto";
        const w = L.el.offsetWidth || 90;
        const ex = sd < 0 ? lx + w : lx - w;
        L.ln.setAttribute("visibility", "visible");
        L.ln.setAttribute("x1", ex); L.ln.setAttribute("y1", ly + 10); L.ln.setAttribute("x2", L.ax); L.ln.setAttribute("y2", L.ay);
        L.el.classList.toggle("sel", S.selected === L.id);
      }
    }
  };
  S.setLabels = (on) => { S.labelsOn = !!on; layer.hidden = !on; if (on) S.updateLabels(); return S.labelsOn; };
  S.labelTexts = () => labels.filter((L) => L.shown).map((L) => L.el.textContent);

  // ------------------------------------------------------------ 한꺼번에 처음으로
  S.viewState = () => ({ section: S.section, explode: S.explode, hidden: [...S.hidden], labels: S.labelsOn, selected: S.selected, moving: S.viewMoving() });
  S.resetAll = () => { S.setSection(0); S.setExplode(0); for (const id of [...S.hidden]) S.setHidden(id, false); S.setLabels(false); S.select(null); S.goView("home", true); };

  // 키: L = 이름표
  const onKey = (e) => {
    if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
    if (e.key === "l" || e.key === "L" || e.key === "ㅣ") { S.setLabels(!S.labelsOn); S.onLabels && S.onLabels(S.labelsOn); }
  };
  S.onKey = onKey;
  window.addEventListener("keydown", (e) => { if (host.offsetParent !== null) onKey(e); });
}
