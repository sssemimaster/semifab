"use strict";
// 5단계 3D 장비 장면. 물리와 상태는 파이썬이 계산하고, 여기서는 받은 사양(치수·부품)대로 그리기만 한다.
// 모든 형상·재질·환경광·글자 판은 코드로 만든다(외부 이미지·모델 파일 없음). 길이 단위는 mm, 장면 안에서는 m 로 줄인다.
import * as THREE from "three";
import { OrbitControls } from "three/addons/controls/OrbitControls.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { addViewFeatures } from "./scene3dview.js";
import { addEffects } from "./scene3dfx.js";

const MM = 0.001;
const PRESETS = {
  high: { pixelRatio: 2, shadow: 4096, samples: 4, label: "고화질" },
  standard: { pixelRatio: 1.25, shadow: 2048, samples: 4, label: "표준" },
  low: { pixelRatio: 1, shadow: 1024, samples: 0, label: "낮음" },
};

export async function createScene(host, spec, options = {}) {
  const D = Object.fromEntries(Object.entries(spec.dims).map(([k, v]) => [k, v.value]));
  const L = spec.layout;
  const S = { spec, parts: new Map(), stats: { meshes: 0, instances: 0, bolts: 0, nameplates: 0, gauges: 0, pipes: 0 }, families: new Set(), preset: null, flags: {} };

  // ---------------------------------------------------------------- 렌더러·장면·환경
  const canvas = document.createElement("canvas");
  canvas.className = "scene-canvas";
  host.appendChild(canvas);
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: true, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const scene = new THREE.Scene();
  scene.background = new THREE.Color(0x0a0e13);
  scene.fog = new THREE.Fog(0x0a0e13, 9, 24);
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(new RoomEnvironment(), 0.035).texture;
  scene.environmentIntensity = 0.85;
  const camera = new THREE.PerspectiveCamera(38, 1, 0.05, 80);
  camera.position.set(5.2, 3.3, 6.4);
  const controls = new OrbitControls(camera, canvas);
  controls.target.set(0, 1.55, 0.2);
  controls.enableDamping = true;
  controls.dampingFactor = 0.08;
  controls.minDistance = 0.6;
  controls.maxDistance = 14;
  controls.maxPolarAngle = Math.PI * 0.5;
  controls.update();

  // 조명: 주 조명(그림자) + 보조 + 뒤쪽 푸른 빛
  const key = new THREE.DirectionalLight(0xfff1dd, 2.6);
  key.position.set(4.5, 8.5, 6.0);
  key.castShadow = true;
  key.shadow.camera.left = -5; key.shadow.camera.right = 5; key.shadow.camera.top = 6; key.shadow.camera.bottom = -3;
  key.shadow.camera.near = 1; key.shadow.camera.far = 22;
  key.shadow.bias = -0.0004; key.shadow.normalBias = 0.012; key.shadow.radius = 3;
  scene.add(key);
  const fill = new THREE.HemisphereLight(0x8fb2d8, 0x1a1f26, 0.45);
  scene.add(fill);
  const rim = new THREE.DirectionalLight(0x6fa8ff, 1.1);
  rim.position.set(-6, 4, -5);
  scene.add(rim);
  S.key = key;

  // ---------------------------------------------------------------- 글자·무늬 텍스처(코드로 그림)
  const cvs = (w, h) => { const c = document.createElement("canvas"); c.width = w; c.height = h; return [c, c.getContext("2d")]; };
  const noiseTex = (w, h, base, amp, joints) => {
    const [c, g] = cvs(w, h);
    g.fillStyle = base; g.fillRect(0, 0, w, h);
    const img = g.getImageData(0, 0, w, h);
    for (let i = 0; i < img.data.length; i += 4) {
      const n = (Math.random() - 0.5) * amp;
      img.data[i] += n; img.data[i + 1] += n; img.data[i + 2] += n;
    }
    g.putImageData(img, 0, 0);
    if (joints) { g.strokeStyle = "rgba(0,0,0,0.55)"; g.lineWidth = 3; for (let x = 0; x <= w; x += w / joints) { g.beginPath(); g.moveTo(x, 0); g.lineTo(x, h); g.stroke(); g.beginPath(); g.moveTo(0, x); g.lineTo(w, x); g.stroke(); } }
    const t = new THREE.CanvasTexture(c);
    t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8;
    return t;
  };
  const FONT = '"Malgun Gothic","Apple SD Gothic Neo","Noto Sans CJK KR","Noto Sans KR",sans-serif';
  const plateTexture = (title, sub, w = 512, h = 160) => {
    const [c, g] = cvs(w, h);
    const grad = g.createLinearGradient(0, 0, 0, h); grad.addColorStop(0, "#1b2128"); grad.addColorStop(1, "#0d1116");
    g.fillStyle = grad; g.fillRect(0, 0, w, h);
    g.strokeStyle = "#8fa1b3"; g.lineWidth = 6; g.strokeRect(5, 5, w - 10, h - 10);
    g.fillStyle = "#eef4fa"; g.font = `700 ${Math.floor(h * 0.38)}px ${FONT}`; g.textBaseline = "middle"; g.textAlign = "center";
    g.fillText(title, w / 2, h * 0.36);
    g.fillStyle = "#7fd0ff"; g.font = `500 ${Math.floor(h * 0.22)}px ${FONT}`;
    g.fillText(sub, w / 2, h * 0.74);
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t;
  };
  const dialTexture = (label, lo, hi, frac) => {
    const [c, g] = cvs(256, 256);
    g.fillStyle = "#f4f2ea"; g.beginPath(); g.arc(128, 128, 124, 0, Math.PI * 2); g.fill();
    g.strokeStyle = "#222"; g.lineWidth = 2;
    for (let i = 0; i <= 20; i++) {
      const a = Math.PI * 0.75 + (i / 20) * Math.PI * 1.5, r1 = i % 5 === 0 ? 92 : 104;
      g.beginPath(); g.moveTo(128 + Math.cos(a) * r1, 128 + Math.sin(a) * r1); g.lineTo(128 + Math.cos(a) * 116, 128 + Math.sin(a) * 116); g.stroke();
    }
    g.fillStyle = "#222"; g.font = `700 22px ${FONT}`; g.textAlign = "center"; g.fillText(label, 128, 178);
    g.font = `600 16px ${FONT}`; g.fillText(String(lo), 64, 214); g.fillText(String(hi), 192, 214);
    const a = Math.PI * 0.75 + frac * Math.PI * 1.5;
    g.strokeStyle = "#c01818"; g.lineWidth = 5; g.beginPath(); g.moveTo(128, 128); g.lineTo(128 + Math.cos(a) * 88, 128 + Math.sin(a) * 88); g.stroke();
    g.fillStyle = "#222"; g.beginPath(); g.arc(128, 128, 9, 0, Math.PI * 2); g.fill();
    const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t;
  };

  // ---------------------------------------------------------------- 재질(물리 기반)
  const fam = (name, m) => { m.userData.family = name; S.families.add(name); return m; };
  const M = {
    quartz: fam("석영", new THREE.MeshPhysicalMaterial({ color: 0xcfe6ee, roughness: 0.06, metalness: 0, transparent: true, opacity: 0.26, clearcoat: 1, clearcoatRoughness: 0.05, ior: 1.46, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1.6 })),
    quartzDense: fam("석영", new THREE.MeshPhysicalMaterial({ color: 0xe4eef2, roughness: 0.18, metalness: 0, transparent: true, opacity: 0.62, clearcoat: 0.6, side: THREE.DoubleSide, envMapIntensity: 1.2 })),
    steel: fam("스테인리스", new THREE.MeshStandardMaterial({ color: 0xb9c0c6, roughness: 0.32, metalness: 1, envMapIntensity: 1.3 })),
    steelDark: fam("스테인리스", new THREE.MeshStandardMaterial({ color: 0x4d555d, roughness: 0.45, metalness: 1, envMapIntensity: 1.1 })),
    alu: fam("알루미늄", new THREE.MeshStandardMaterial({ color: 0xd2d6da, roughness: 0.42, metalness: 0.85, envMapIntensity: 1.1 })),
    paint: fam("도장 패널", new THREE.MeshStandardMaterial({ color: 0x9aa4ad, roughness: 0.5, metalness: 0.1 })),
    paintDark: fam("도장 패널", new THREE.MeshStandardMaterial({ color: 0x2a3138, roughness: 0.55, metalness: 0.2 })),
    paintBlue: fam("도장 패널", new THREE.MeshStandardMaterial({ color: 0x1f5fae, roughness: 0.4, metalness: 0.3 })),
    sic: fam("세라믹", new THREE.MeshStandardMaterial({ color: 0x2e3a38, roughness: 0.55, metalness: 0.35, envMapIntensity: 0.9 })),
    ceramic: fam("세라믹", new THREE.MeshStandardMaterial({ color: 0xe9e4d6, roughness: 0.85, metalness: 0 })),
    silicon: fam("실리콘 웨이퍼", new THREE.MeshPhysicalMaterial({ color: 0x8e9bb0, roughness: 0.1, metalness: 0.95, clearcoat: 0.5, envMapIntensity: 1.6 })),
    foup: fam("고분자", new THREE.MeshPhysicalMaterial({ color: 0x3a3f46, roughness: 0.25, metalness: 0, transparent: true, opacity: 0.62, clearcoat: 0.6, envMapIntensity: 1.0 })),
    foupDoor: fam("고분자", new THREE.MeshStandardMaterial({ color: 0xd9722a, roughness: 0.4, metalness: 0.05 })),
    rubber: fam("고무", new THREE.MeshStandardMaterial({ color: 0x15181b, roughness: 0.85, metalness: 0 })),
    copper: fam("구리", new THREE.MeshStandardMaterial({ color: 0xc27b4a, roughness: 0.3, metalness: 1, envMapIntensity: 1.3 })),
    glass: fam("유리", new THREE.MeshPhysicalMaterial({ color: 0x9ab8cc, roughness: 0.04, metalness: 0, transparent: true, opacity: 0.07, clearcoat: 0, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 0.25 })),
    insulation: fam("단열재", new THREE.MeshStandardMaterial({ color: 0xd9d2c0, roughness: 0.95, metalness: 0 })),
    floor: fam("콘크리트", new THREE.MeshStandardMaterial({ map: noiseTex(1024, 1024, "#4a5058", 26, 8), roughness: 0.82, metalness: 0.05 })),
  };
  M.floor.map.repeat.set(10, 10);
  const glowMat = (hex, i = 1.6) => fam("발광", new THREE.MeshStandardMaterial({ color: 0x111111, emissive: hex, emissiveIntensity: i, roughness: 0.5 }));

  // ---------------------------------------------------------------- 부품 등록·형상 도우미(mm)
  const rig = new THREE.Group();
  rig.scale.setScalar(MM);
  scene.add(rig);
  const grp = (id, parent = rig) => { const g = new THREE.Group(); g.name = id; g.userData.partId = id; parent.add(g); S.parts.set(id, g); return g; };
  const tag = (o, id) => { o.traverse((c) => { if (c.isMesh || c.isInstancedMesh) { if (!c.userData.partId) c.userData.partId = id; } }); };
  const mesh = (geo, mat, parent, pos, opt = {}) => {
    const m = new THREE.Mesh(geo, mat);
    if (pos) m.position.set(pos[0], pos[1], pos[2]);
    if (opt.rot) m.rotation.set(opt.rot[0], opt.rot[1], opt.rot[2]);
    m.castShadow = opt.cast !== false && !mat.transparent; m.receiveShadow = opt.recv !== false;
    parent.add(m); S.stats.meshes++;
    return m;
  };
  const cyl = (r, h, mat, parent, pos, opt = {}) => mesh(new THREE.CylinderGeometry(r, opt.r2 ?? r, h, opt.seg ?? 48, 1, opt.open ?? false), mat, parent, pos, opt);
  const box = (w, h, d, mat, parent, pos, opt = {}) => mesh(opt.round ? new RoundedBoxGeometry(w, h, d, 3, opt.round) : new THREE.BoxGeometry(w, h, d), mat, parent, pos, opt);
  const sph = (r, mat, parent, pos) => mesh(new THREE.SphereGeometry(r, 24, 16), mat, parent, pos);
  const tube = (pts, r, mat, parent, opt = {}) => {
    const curve = new THREE.CatmullRomCurve3(pts.map((p) => new THREE.Vector3(...p)), false, "catmullrom", opt.tension ?? 0.05);
    const m = mesh(new THREE.TubeGeometry(curve, opt.seg ?? 64, r, 14, false), mat, parent, null);
    S.stats.pipes++;
    return m;
  };

  // 볼트(육각 머리)는 한 번에 모아 InstancedMesh 로 그린다
  const boltList = [];
  const bolt = (x, y, z, nx = 0, ny = 1, nz = 0, r = 7) => { boltList.push([x, y, z, nx, ny, nz, r]); };
  const flushBolts = () => {
    const geo = new THREE.CylinderGeometry(1, 1, 0.7, 6);
    const im = new THREE.InstancedMesh(geo, M.steel, boltList.length);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), up = new THREE.Vector3(0, 1, 0), s = new THREE.Vector3();
    boltList.forEach((b, i) => {
      q.setFromUnitVectors(up, new THREE.Vector3(b[3], b[4], b[5]).normalize());
      s.set(b[6], b[6], b[6]);
      m4.compose(new THREE.Vector3(b[0], b[1], b[2]), q, s);
      im.setMatrixAt(i, m4);
    });
    im.castShadow = true; im.receiveShadow = true; im.userData.partId = "frame";
    rig.add(im); S.stats.instances += boltList.length; S.stats.bolts = boltList.length; S.stats.meshes++;
    return im;
  };
  const boltRing = (cx, y, cz, R, n, r = 8) => { for (let i = 0; i < n; i++) { const a = (i / n) * Math.PI * 2; bolt(cx + Math.sin(a) * R, y, cz + Math.cos(a) * R, 0, 1, 0, r); } };
  const boltGrid = (cx, cy, cz, w, h, nx, ny, normal, r = 6) => {
    for (let i = 0; i < nx; i++) for (let j = 0; j < ny; j++) {
      const u = (nx === 1 ? 0 : i / (nx - 1) - 0.5) * w, v = (ny === 1 ? 0 : j / (ny - 1) - 0.5) * h;
      if (normal === "z") bolt(cx + u, cy + v, cz, 0, 0, 1, r); else bolt(cx, cy + v, cz + u, 1, 0, 0, r);
    }
  };
  const plate = (title, sub, w, h, parent, pos, rot) => {
    const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshStandardMaterial({ map: plateTexture(title, sub), roughness: 0.4, metalness: 0.3 }));
    m.position.set(...pos); if (rot) m.rotation.set(...rot);
    m.userData.family = "글자 판"; S.families.add("글자 판"); parent.add(m); S.stats.nameplates++; S.stats.meshes++;
    return m;
  };
  const gauge = (parent, pos, rot, label, lo, hi, frac, R = 55) => {
    const g = new THREE.Group(); g.position.set(...pos); if (rot) g.rotation.set(...rot); parent.add(g);
    mesh(new THREE.TorusGeometry(R, R * 0.12, 12, 40), M.steel, g, [0, 0, 0]);
    mesh(new THREE.CircleGeometry(R, 40), new THREE.MeshStandardMaterial({ map: dialTexture(label, lo, hi, frac), roughness: 0.3 }), g, [0, 0, 2], { cast: false });
    mesh(new THREE.CircleGeometry(R * 0.98, 40), new THREE.MeshPhysicalMaterial({ color: 0xffffff, transparent: true, opacity: 0.1, roughness: 0.02, clearcoat: 1, depthWrite: false }), g, [0, 0, 5], { cast: false });
    S.stats.gauges++;
  };

  // ---------------------------------------------------------------- 바닥
  {
    const g = grp("floor");
    const fl = new THREE.Mesh(new THREE.CircleGeometry(40000, 96), M.floor);
    fl.rotation.x = -Math.PI / 2; fl.receiveShadow = true; g.add(fl); S.stats.meshes++;
    fl.userData.partId = null;
  }

  // ---------------------------------------------------------------- 반응로 (반응관·내관·히터·매니폴드·실 캡·보트)
  const furnace = grp("furnace");
  const manY = D.flange_y;
  const tubeBase = manY + D.manifold_height;
  {
    const outerR = D.tube_inner_radius + D.tube_wall;
    // 석영 외관: 옆면 + 둥근 윗면(회전체)
    const prof = [];
    const rr = outerR, hh = D.tube_height;
    prof.push(new THREE.Vector2(D.tube_inner_radius, 0), new THREE.Vector2(D.tube_inner_radius, hh - rr));
    for (let i = 1; i <= 14; i++) { const a = (i / 14) * Math.PI / 2; prof.push(new THREE.Vector2(D.tube_inner_radius * Math.cos(a), hh - rr + D.tube_inner_radius * Math.sin(a))); }
    const tubeOuter = grp("tube.outer", furnace);
    mesh(new THREE.LatheGeometry(prof, 72), M.quartz, tubeOuter, [0, tubeBase, 0], { cast: false });
    const prof2 = prof.map((p) => new THREE.Vector2(p.x + D.tube_wall, p.y + (p.y > hh - rr ? D.tube_wall * 0.5 : 0)));
    mesh(new THREE.LatheGeometry(prof2, 72), M.quartz, tubeOuter, [0, tubeBase, 0], { cast: false });
    mesh(new THREE.TorusGeometry(D.tube_inner_radius + D.tube_wall * 0.5 + 8, 14, 16, 72), M.quartzDense, tubeOuter, [0, tubeBase + 6, 0], { rot: [Math.PI / 2, 0, 0], cast: false }); // 아래 플랜지 테두리
    // 석영 내관(라이너)
    const liner = grp("tube.inner", furnace);
    cyl(D.liner_inner_radius + D.liner_wall, 1120, M.quartz, liner, [0, tubeBase + 560, 0], { open: true, seg: 72, cast: false });
    cyl(D.liner_inner_radius, 1120, M.quartz, liner, [0, tubeBase + 560, 0], { open: true, seg: 72, cast: false });
    // 가스 주입관(옆에 세로로 선 가는 석영 관, 구멍은 위로 갈수록 촘촘)
    const inj = new THREE.Group(); liner.add(inj);
    cyl(11, 1080, M.quartzDense, inj, [-150, tubeBase + 540, -95], { seg: 20, cast: false });
    const holes = new THREE.InstancedMesh(new THREE.SphereGeometry(4.5, 8, 6), M.rubber, 26); const mh = new THREE.Matrix4();
    for (let i = 0; i < 26; i++) { mh.setPosition(-150 + 9.2, tubeBase + 60 + (1000 * Math.pow(i / 25, 0.8)), -95 + 2); holes.setMatrixAt(i, mh); }
    inj.add(holes); S.stats.instances += 26; S.stats.meshes++;
    // 매니폴드
    const man = grp("manifold", furnace);
    cyl(D.manifold_outer_radius, D.manifold_height, M.steel, man, [0, manY + D.manifold_height / 2, 0], { seg: 72 });
    cyl(D.manifold_outer_radius + 22, 26, M.steelDark, man, [0, manY + 13, 0], { seg: 72 });
    cyl(D.manifold_outer_radius + 22, 26, M.steelDark, man, [0, manY + D.manifold_height - 13, 0], { seg: 72 });
    boltRing(0, manY + D.manifold_height + 4, 0, D.manifold_outer_radius + 4, 32, 9);
    boltRing(0, manY - 4, 0, D.manifold_outer_radius + 4, 32, 9);
    // 가스 주입구(옆으로 나온 노즐)와 배기구(굵은 관)
    cyl(26, 130, M.steel, man, [-D.manifold_outer_radius - 55, manY + 70, -120], { rot: [0, 0, Math.PI / 2] , seg: 24 });
    cyl(46, 210, M.steel, man, [D.manifold_outer_radius + 80, manY + 62, -60], { rot: [0, 0, Math.PI / 2], seg: 32 });
    cyl(62, 24, M.steelDark, man, [D.manifold_outer_radius + 188, manY + 62, -60], { rot: [0, 0, Math.PI / 2], seg: 32 });
    boltRing(D.manifold_outer_radius + 190, manY + 62, -60, 52, 0, 6);
    // 히터 5구역: 바깥 단열 껍질(앞이 열린 원통) + 안쪽 발열선 고리(구역별 색) + 구역 사이 틈
    const open = (100 * Math.PI) / 180;
    const heaters = [];
    const zoneH = D.heater_zone_height, z0 = tubeBase + 30;
    for (let z = 0; z < D.heater_zones; z++) {
      const hz = grp(`heater.z${z + 1}`, furnace);
      const yc = z0 + zoneH * z + zoneH / 2;
      const shell = new THREE.CylinderGeometry(D.heater_outer_radius, D.heater_outer_radius, zoneH - 14, 72, 1, true, open / 2, Math.PI * 2 - open);
      mesh(shell, M.steel, hz, [0, yc, 0], { recv: true });
      const inner = new THREE.CylinderGeometry(D.heater_inner_radius, D.heater_inner_radius, zoneH - 14, 72, 1, true, open / 2, Math.PI * 2 - open);
      const inMat = M.insulation.clone(); inMat.side = THREE.BackSide;
      mesh(inner, inMat, hz, [0, yc, 0], { recv: true, cast: false });
      const capMat = M.insulation; // 단열 마구리(앞 열린 면의 단면)
      for (const sgn of [-1, 1]) { const a = sgn * (open / 2); const w = D.heater_outer_radius - D.heater_inner_radius; box(w, zoneH - 14, 12, capMat, hz, [Math.sin(a) * (D.heater_inner_radius + w / 2) , yc, Math.cos(a) * (D.heater_inner_radius + w / 2)], { rot: [0, a, 0] }); }
      const coilMat = glowMat(0x2a2a2a, 0.1); coilMat.userData.zone = z;
      const coils = new THREE.InstancedMesh(new THREE.TorusGeometry(D.heater_inner_radius - 9, 3.6, 8, 60, Math.PI * 2 - open), coilMat, 13);
      const m4 = new THREE.Matrix4(), qq = new THREE.Quaternion().setFromEuler(new THREE.Euler(Math.PI / 2, 0, Math.PI / 2 + open / 2));
      for (let k = 0; k < 13; k++) { m4.compose(new THREE.Vector3(0, yc - zoneH / 2 + 22 + k * ((zoneH - 44) / 12), 0), qq, new THREE.Vector3(1, 1, 1)); coils.setMatrixAt(k, m4); }
      hz.add(coils); S.stats.instances += 13; S.stats.meshes++; heaters.push(coilMat);
      // 구역 이름판
      if (z === 2) plate("히터 3구역", "가운데", 150, 48, hz, [D.heater_outer_radius * Math.sin(0.62) , yc, D.heater_outer_radius * Math.cos(0.62) + 2], [0, 0.62, 0]);
    }
    S.heaterMats = heaters;
    // 히터 윗덮개와 받침 판
    const capTop = grp("heater.cap", furnace);
    cyl(D.heater_outer_radius + 10, 70, M.steel, capTop, [0, z0 + zoneH * D.heater_zones + 35, 0], { seg: 72 });
    boltRing(0, z0 + zoneH * D.heater_zones + 73, 0, D.heater_outer_radius - 25, 24, 9);
    cyl(D.heater_outer_radius + 60, 70, M.steelDark, capTop, [0, manY + D.manifold_height - 5, 0], { seg: 72, open: false });
  }

  // ---------------------------------------------------------------- 실 캡·받침·보트·웨이퍼·엘리베이터·셔터
  const lowY = D.elevator_low_y, hiY = manY;
  const lift = grp("boatLift", rig); // 이 묶음이 위아래로 움직인다. 원점 = 실 캡 윗면 높이
  lift.position.y = lowY;
  const sealcap = grp("sealcap", lift);
  cyl(D.manifold_outer_radius + 30, 46, M.steel, sealcap, [0, -23, 0], { seg: 72 });
  cyl(D.manifold_outer_radius + 30, 12, M.steelDark, sealcap, [0, 6, 0], { seg: 72 });
  boltRing(0, 2, 0, D.manifold_outer_radius + 12, 24, 9);
  cyl(40, 220, M.steelDark, sealcap, [0, -150, 0], { seg: 24 }); // 회전축
  const boat = grp("boat", lift);
  {
    // 단열 받침: 얇은 판을 쌓은 열 차폐
    for (let i = 0; i < 9; i++) cyl(150 - (i % 2) * 10, 8, i % 3 ? M.quartzDense : M.ceramic, boat, [0, 10 + i * 36, 0], { seg: 48, cast: false });
    cyl(46, D.pedestal_height, M.quartzDense, boat, [0, D.pedestal_height / 2 + 6, 0], { seg: 24, cast: false });
    const by = D.pedestal_height + 8; // 보트 바닥판 윗면
    const H = D.boat_slots * D.wafer_pitch;
    S.boatBaseY = by; S.boatHeight = H;
    cyl(172, 14, M.sic, boat, [0, by + 7, 0], { seg: 72 });
    cyl(172, 14, M.sic, boat, [0, by + H + 26, 0], { seg: 72 });
    // 보트 기둥 4개(앞쪽은 웨이퍼가 들어가도록 비워 둠: 각도 ±38°, ±142°)
    const angs = [100, -100, 150, -150].map((d) => (d * Math.PI) / 180);  // 앞(+z) 열림 ±100°: 웨이퍼가 기둥 사이로 지나간다
    const rodGeo = new THREE.CylinderGeometry(D.boat_rod_radius, D.boat_rod_radius, H + 34, 14);
    const ledgeList = [];
    angs.forEach((a) => {
      const x = Math.sin(a) * D.boat_rod_center_radius, z = Math.cos(a) * D.boat_rod_center_radius;
      mesh(rodGeo, M.sic, boat, [x, by + (H + 34) / 2, z]);
      ledgeList.push([x, z, a]);
      (S.rods = S.rods || []).push({ x, z, r: D.boat_rod_radius });
    });
    const ledge = new THREE.InstancedMesh(new THREE.BoxGeometry(D.boat_ledge + D.boat_rod_radius, 3, 18), M.sic, D.boat_slots * 4);
    const m4 = new THREE.Matrix4(), q = new THREE.Quaternion(), p = new THREE.Vector3(), sc = new THREE.Vector3(1, 1, 1);
    let n = 0;
    for (let s = 0; s < D.boat_slots; s++) {
      const y = by + 16 + s * D.wafer_pitch;
      ledgeList.forEach(([x, z, a]) => {
        const inward = D.boat_rod_center_radius - (D.boat_ledge + D.boat_rod_radius) / 2 + D.boat_rod_radius / 2 - 1;
        p.set(Math.sin(a) * inward, y - 1.5, Math.cos(a) * inward);
        q.setFromEuler(new THREE.Euler(0, a + Math.PI / 2, 0));
        m4.compose(p, q, sc); ledge.setMatrixAt(n++, m4);
      });
    }
    ledge.castShadow = true; boat.add(ledge); S.stats.instances += n; S.stats.meshes++;
    // 웨이퍼 150장: 하나의 InstancedMesh. 어느 자리에 있는지는 S.waferSlots 에 적는다.
    const waferGeo = new THREE.CylinderGeometry(D.wafer_radius, D.wafer_radius, D.wafer_thickness_visual, 72);
    const wafers = new THREE.InstancedMesh(waferGeo, M.silicon, 150);
    wafers.castShadow = true; wafers.receiveShadow = true; wafers.userData.partId = "wafers"; wafers.name = "wafers";
    rig.add(wafers); S.wafers = wafers; S.parts.set("wafers", wafers); S.stats.instances += 150; S.stats.meshes++;
  }
  // 보트 칸 번호 → 보트 묶음 안의 좌표(mm). 1번이 맨 아래.
  S.boatSlotLocal = (slot) => new THREE.Vector3(0, S.boatBaseY + 16 + (slot - 1) * D.wafer_pitch + D.wafer_thickness_visual / 2, 0);
  S.boatSlotWorldMM = (slot) => S.boatSlotLocal(slot).add(new THREE.Vector3(0, lift.position.y, 0));
  // 보트 엘리베이터: 뒤쪽 이송 나사와 안내 레일, 실 캡을 받치는 팔
  const elev = grp("elevator", rig);
  {
    const bx = 0, bz = -(D.manifold_outer_radius + 330);
    for (const sx of [-90, 90]) { cyl(18, 1700, M.steelDark, elev, [bx + sx, 850 + 100, bz], { seg: 16 }); box(60, 1700, 24, M.alu, elev, [bx + sx * 2.3, 950, bz - 20]); }
    cyl(30, 1650, M.steel, elev, [bx, 900, bz + 10], { seg: 24 });
    box(420, 340, 260, M.paintDark, elev, [bx, 120, bz], { round: 10 });
    plate("보트 엘리베이터", "승강 나사", 300, 70, elev, [bx, 120, bz + 133]);
    boltGrid(bx, 120, bz + 131, 360, 280, 5, 4, "z", 6);
    S.elevCarriage = grp("elevator.carriage", lift);
    box(150, 70, Math.abs(bz) - 20, M.alu, S.elevCarriage, [0, -70, bz / 2 - 30], { round: 6 });
    box(210, 150, 170, M.paintDark, S.elevCarriage, [bx, -70, bz + 40], { round: 8 });
  }
  // 노구 셔터: 매니폴드 아래에서 옆으로 돌아 열리고 닫히는 원판
  const shutter = grp("shutter", rig);
  {
    const pivot = new THREE.Group(); pivot.position.set(D.manifold_outer_radius + 70, manY - 24, 150); shutter.add(pivot);
    const disc = cyl(D.manifold_outer_radius + 30, 26, M.steelDark, pivot, [-(D.manifold_outer_radius + 70), 0, -150], { seg: 64 });
    cyl(22, 150, M.steel, pivot, [0, -70, 0], { seg: 20 });
    S.shutterPivot = pivot; S.shutterDisc = disc;
    pivot.rotation.y = 0; // 닫힘(보트가 내려와 있을 때)
  }

  // ---------------------------------------------------------------- 장비 외장
  const frame = grp("frame");
  {
    const w = D.frame_w, d = D.frame_d, h = D.frame_h;
    const x0 = L.frame.box[0], x1 = L.frame.box[3], z0 = L.frame.box[2], z1 = L.frame.box[5];
    const post = 90;
    for (const [px, pz] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) { box(post, h, post, M.paintDark, frame, [px, h / 2, pz], { round: 6 }); box(post + 30, 40, post + 30, M.steelDark, frame, [px, 20, pz]); }
    const rails = [[0, h - 45, z0, w, 90, 90], [0, h - 45, z1, w, 90, 90], [x0, h - 45, (z0 + z1) / 2, 90, 90, d], [x1, h - 45, (z0 + z1) / 2, 90, 90, d],
      [0, D.lower_chamber_h, z1, w, 70, 80], [0, D.lower_chamber_h, z0, w, 70, 80], [x0, D.lower_chamber_h, (z0 + z1) / 2, 80, 70, d], [x1, D.lower_chamber_h, (z0 + z1) / 2, 80, 70, d]];
    for (const r of rails) box(r[3], r[4], r[5], M.paintDark, frame, [r[0], r[1], r[2]], { round: 5 });
    // 뒤·오른쪽 벽은 도장 패널, 앞·왼쪽은 유리(안이 보이게), 위쪽은 덮개
    box(w - 90, h - 180, 22, M.paint, frame, [0, h / 2, z0 + 2], { round: 4 });
    box(12, h - 180, d - 90, M.glass, frame, [x1 - 6, h / 2, (z0 + z1) / 2], { cast: false });
    box(w - 90, 22, d - 90, M.paint, frame, [0, h - 12, (z0 + z1) / 2], { round: 4, cast: false });
    box(w - 90, D.lower_chamber_h - 140, 12, M.glass, frame, [0, (D.lower_chamber_h + 70) / 2 + 20, z1 - 6], { cast: false });
    box(w - 90, h - D.lower_chamber_h - 190, 12, M.glass, frame, [0, D.lower_chamber_h + (h - D.lower_chamber_h) / 2 - 25, z1 - 6], { cast: false });
    box(12, h - 180, d - 90, M.glass, frame, [x0 + 6, h / 2, (z0 + z1) / 2], { cast: false });
    // 이송실 바닥 판과 아래쪽 다리
    box(w - 40, 60, d - 40, M.paintDark, frame, [0, 110, (z0 + z1) / 2], { round: 4 });
    // 체결 볼트: 기둥과 가로대 가장자리를 따라 촘촘히
    for (const [px, pz] of [[x0, z0], [x1, z0], [x0, z1], [x1, z1]]) boltGrid(px, h / 2, pz + (pz === z1 ? 46 : -46), 40, h - 400, 1, 14, "z", 6);
    boltGrid(0, h / 2, z0 + 16, w - 200, h - 400, 12, 10, "z", 6);
    boltGrid(0, h - 45, z1 + 46, w - 160, 0, 14, 1, "z", 6);
    boltGrid(0, D.lower_chamber_h, z1 + 42, w - 160, 0, 14, 1, "z", 6);
    boltGrid(x1 + 12, h / 2, (z0 + z1) / 2, d - 400, h - 500, 9, 7, "x", 6);
    // 상단 이름판·상태 표시
    plate("종형 저압 증착로", "폴리실리콘 · SiH4", 520, 150, frame, [-420, D.lower_chamber_h + 120, z1 + 8]);
    plate("가정 치수 · 도면 아님", "독립 검증 없음", 420, 120, frame, [520, D.lower_chamber_h + 120, z1 + 8]);
    // 신호등 기둥: 위 덮개 오른쪽 앞
    const tw = grp("tower");
    cyl(14, 260, M.steelDark, tw, [x1 - 160, h + 130, z1 - 200], { seg: 16 });
    const lampCols = [["red", 0xff2a2a], ["amber", 0xffb020], ["green", 0x2ade5a], ["blue", 0x3a8dff]];
    S.lamps = {};
    lampCols.forEach(([name, hex], i) => {
      const m = glowMat(hex, 0.25); m.userData.base = hex;
      cyl(46, 46, m, tw, [x1 - 160, h + 40 + i * 52, z1 - 200], { seg: 32, cast: false });
      S.lamps[name] = m;
    });
    cyl(50, 12, M.rubber, tw, [x1 - 160, h + 40 + 4 * 52 - 8, z1 - 200], { seg: 32 });
    S.lamps.green.emissiveIntensity = 1.8; // 미리 보기: 정상(녹색) 점등
  }

  // ---------------------------------------------------------------- 5F: 조작 모니터(받침대 팔 + 화면)와 비상 정지 버튼. 치수는 [가정].
  {
    const cg = grp("console", rig);
    const [cx, cy, cz] = L.console.pos, W = D.console_w, H = D.console_h, T = D.console_d;
    const zf = L.frame.box[5];
    box(70, 70, cz - zf - 10, M.paintDark, cg, [cx, cy - 20, (zf + cz) / 2 - 5], { round: 8 });     // 외장에서 나온 받침대 팔
    const head = new THREE.Group(); head.position.set(cx, cy, cz); head.rotation.x = -0.14; cg.add(head);  // 살짝 뒤로 눕힘
    box(W, H, T, M.paintDark, head, [0, 0, 0], { round: 10 });
    const [c, g] = cvs(512, 384);
    const gr = g.createLinearGradient(0, 0, 0, 384); gr.addColorStop(0, "#14304d"); gr.addColorStop(1, "#0a1622");
    g.fillStyle = gr; g.fillRect(0, 0, 512, 384);
    g.fillStyle = "#1f5f9e"; g.fillRect(0, 0, 512, 54);
    g.fillStyle = "#eef4fa"; g.font = `700 28px ${FONT}`; g.textBaseline = "middle"; g.textAlign = "left"; g.fillText("조작 모니터", 18, 28);
    const names = ["초기화", "레시피 선택", "시작", "일시 정지", "이어서", "중단", "확인", "복귀"];
    names.forEach((n, i) => {
      const x = 18 + (i % 2) * 244, y = 74 + Math.floor(i / 2) * 74;
      g.fillStyle = "#2a4a68"; g.fillRect(x, y, 232, 60); g.strokeStyle = "#79b8f2"; g.lineWidth = 2; g.strokeRect(x, y, 232, 60);
      g.fillStyle = "#eef4fa"; g.font = `600 24px ${FONT}`; g.textAlign = "center"; g.fillText(n, x + 116, y + 31);
    });
    const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
    const scr = new THREE.Mesh(new THREE.PlaneGeometry(W - 36, (W - 36) * 0.75 > H - 36 ? H - 36 : (W - 36) * 0.75), new THREE.MeshStandardMaterial({ map: tex, emissive: 0xffffff, emissiveMap: tex, emissiveIntensity: 0.55, roughness: 0.3 }));
    scr.position.set(0, 0, T / 2 + 1); scr.userData.family = "글자 판"; S.families.add("글자 판"); head.add(scr); S.stats.meshes++;
    S.consoleScreen = scr;

    const eg = grp("emo", rig);
    const [ex, ey, ez] = L.emo.pos, BR = D.emo_base_radius, KR = D.emo_button_radius;
    const yellow = fam("도장 패널", new THREE.MeshStandardMaterial({ color: 0xf2c200, roughness: 0.45, metalness: 0.1 }));
    const red = fam("고분자", new THREE.MeshStandardMaterial({ color: 0xd8161b, roughness: 0.28, metalness: 0.05, emissive: 0x330000, emissiveIntensity: 0.5 }));
    cyl(BR, 22, yellow, eg, [ex, ey, ez - 11], { rot: [Math.PI / 2, 0, 0], seg: 40 });
    cyl(KR * 0.55, 30, M.steelDark, eg, [ex, ey, ez + 8], { rot: [Math.PI / 2, 0, 0], seg: 24 });
    const btn = new THREE.Group(); btn.position.set(ex, ey, ez); eg.add(btn);
    cyl(KR, 36, red, btn, [0, 0, 22], { rot: [Math.PI / 2, 0, 0], seg: 40, r2: KR * 0.92 });
    const dome = sph(KR * 0.92, red, btn, [0, 0, 40]); dome.scale.set(1, 1, 0.38);
    S.emoButton = btn; S.emoRestZ = 0;
  }

  // ---------------------------------------------------------------- 웨이퍼 이송기(포크 5개, 승강 기둥)
  const robot = grp("robot");
  const RX = L.robot.pos[0], RZ = L.robot.pos[2];
  {
    const base = new THREE.Group(); base.position.set(RX, 0, RZ); robot.add(base);
    box(420, 120, 420, M.paintDark, base, [0, 160, 0], { round: 12 });
    cyl(60, 1560, M.alu, base, [0, 920, 0], { seg: 40 });
    cyl(150, 40, M.steelDark, base, [0, 1720, 0], { seg: 40 });
    const head = new THREE.Group(); head.position.set(0, 900, 0); base.add(head);   // 위아래로 움직임
    const turn = new THREE.Group(); head.add(turn);                                   // 돌아서 웨이퍼 쪽을 향함
    box(240, 70, 300, M.paint, turn, [0, -40, 0], { round: 8 });
    // 포크 5개: 간격 = 보트 웨이퍼 간격. 포크 묶음의 원점 = 맨 아래 포크 끝 웨이퍼 중심, 앞(-z)으로 나아감
    const forkGroup = new THREE.Group(); turn.add(forkGroup);
    S.forks = [];
    for (let i = 0; i < 5; i++) {
      const fk = new THREE.Group(); forkGroup.add(fk); S.forks.push(fk);
      box(60, 3, 260, M.alu, fk, [0, 0, 130]);
      box(120, 3, 120, M.alu, fk, [0, 0, 0]);
    }
    S.robotBase = base; S.robotHead = head; S.robotTurn = turn; S.forkGroup = forkGroup;
    boltGrid(RX, 160, RZ + 211, 360, 0, 5, 1, "z", 6);
    plate("웨이퍼 이송기", "포크 5개", 280, 80, robot, [RX, 160, RZ + 213]);
  }

  // ---------------------------------------------------------------- FOUP·로드포트·오프너·보관 선반
  const FOUP_W = D.foup_w, FOUP_D = D.foup_d, FOUP_H = D.foup_h;
  const FOUP_PITCH = 10, FOUP_Y0 = 40, FOUP_ZW = 20;  // FOUP 안 슬롯 간격, 첫 슬롯 높이, 웨이퍼 중심의 문쪽 치우침
  const makeFoup = (id) => {
    const g = new THREE.Group(); g.name = `foup.${id}`; g.userData.partId = "foup";
    box(FOUP_W, FOUP_H, FOUP_D, M.foup, g, [0, FOUP_H / 2, 0], { round: 14 });
    const door = new THREE.Group(); g.add(door); g.userData.door = door;
    box(FOUP_W - 30, FOUP_H - 40, 12, M.foupDoor, door, [0, FOUP_H / 2, FOUP_D / 2 + 4], { round: 4 });
    for (const sx of [-1, 1]) cyl(7, 5, M.steel, door, [sx * 100, FOUP_H / 2, FOUP_D / 2 + 12], { rot: [Math.PI / 2, 0, 0], seg: 16 });
    plate("FOUP", id, 150, 46, door, [0, FOUP_H * 0.22, FOUP_D / 2 + 11]);
    box(160, 28, 210, M.paintDark, g, [0, FOUP_H + 14, 0], { round: 10 });
    box(180, 10, 120, M.alu, g, [0, FOUP_H + 33, 0], { round: 4 });
    for (const sx of [-1, 1]) box(18, 60, 130, M.paintDark, g, [sx * (FOUP_W / 2 + 6), FOUP_H * 0.6, 0], { round: 6 });
    return g;
  };
  S.makeFoup = makeFoup;
  const frameBars = (parent, cx, cy, cz, w, h, t, mat, axis) => { // 열린 창이 있는 문틀(축 z: 판이 xy 면)
    const pts = [[0, h / 2 - t / 2, w, t], [0, -h / 2 + t / 2, w, t], [-w / 2 + t / 2, 0, t, h - 2 * t], [w / 2 - t / 2, 0, t, h - 2 * t]];
    for (const [u, v, a, b] of pts) { if (axis === "z") box(a, b, 24, mat, parent, [cx + u, cy + v, cz], { round: 3 }); else box(24, b, a, mat, parent, [cx, cy + v, cz + u], { round: 3 }); }
  };
  // 자리 좌표(장면 mm). 각 자리 = FOUP 중심(바닥 높이)과 문 방향(rotation.y)
  S.cells = { port: [], opener: [], stock: [] };
  const lps = [];
  for (const n of [1, 2]) {
    const pid = `loadport.${n}`, lg = grp(pid);
    const [px, , pz] = L[pid].pos;
    box(D.load_port_width, 1000, 320, M.paintDark, lg, [px, 500, pz - 350], { round: 10 });            // 몸체
    frameBars(lg, px, D.load_port_datum_y + FOUP_H / 2, pz - 190, 420, 420, 40, M.paint, "z");                                    // 포트 도어 틀
    box(D.load_port_width - 40, 40, 360, M.paint, lg, [px, D.load_port_datum_y - 20, pz + 20], { round: 6 }); // 이동판
    for (const k of [-1, 0, 1]) cyl(8, 14, M.steel, lg, [px + k * 120, D.load_port_datum_y + 7, pz + 20], { seg: 16 }); // 위치 핀
    plate(`로드포트 ${n}`, "FOUP 올리는 자리", 330, 90, lg, [px, 560, pz - 188]);
    boltGrid(px, 500, pz - 188, 430, 780, 4, 3, "z", 6);
    S.cells.port.push({ pos: [px, D.load_port_datum_y, pz + 20], rotY: Math.PI });
    lps.push([px, pz]);
  }
  const opener = grp("opener");
  {
    const [ox, , oz] = L.opener.pos;
    for (let lv = 0; lv < 2; lv++) {           // 오프너 2개는 위아래로 쌓음(이송기 팔이 같은 방향으로 접근)
      const y = 555 + lv * 450, z = oz;
      frameBars(opener, ox - 215, y + FOUP_H / 2, z, 420, 420, 40, M.paint, "x");                    // 로봇 쪽 문틀(열림)
      box(480, 40, FOUP_W + 60, M.paint, opener, [ox + 20, y - 20, z], { round: 6 });                 // 받침판
      box(380, y - 40, 40, M.paintDark, opener, [ox + 20, (y - 40) / 2, z], { round: 8 });            // 받침 몸체(위쪽은 아래 오프너 위)
      plate("FOUP 오프너", String(lv + 1), 200, 62, opener, [ox - 250, y + 20, z + FOUP_W / 2 + 20], [0, -Math.PI / 2, 0]);
      S.cells.opener.push({ pos: [ox + 20, y, z], rotY: -Math.PI / 2 });
    }
  }
  const stocker = grp("stocker");
  {
    const [sx, , sz] = L.stocker.pos;
    const pitchZ = 400, pitchY = 370, y0 = 250;
    for (let c = 0; c < 4; c++) for (let lv = 0; lv < 4; lv++) {
      const z = sz + (c - 1.5) * pitchZ, y = y0 + lv * pitchY;
      box(FOUP_D + 40, 24, FOUP_W + 10, M.paint, stocker, [sx, y - 12, z], { round: 4 });
      box(FOUP_D - 80, 6, 150, M.alu, stocker, [sx, y + 2, z]);
      S.cells.stock.push({ pos: [sx, y + 3, z], rotY: Math.PI / 2 });
    }
    for (let c = 0; c <= 4; c++) for (const dx of [-1, 1]) box(36, 4 * pitchY - 40, 36, M.paintDark, stocker, [sx + dx * (FOUP_D / 2 + 30), (4 * pitchY) / 2 + 110, sz + (c - 2) * pitchZ], { round: 4 });
    plate("보관 선반", "FOUP 16칸", 300, 86, stocker, [sx + FOUP_D / 2 + 50, 120, sz], [0, Math.PI / 2, 0]);
    boltGrid(sx + FOUP_D / 2 + 49, 760, sz, 4 * pitchZ - 100, 1300, 5, 8, "x", 6);
  }
  // FOUP 이송 장치: 기둥과 가로 팔(몸체만. 이동 애니메이션은 FOUP 이 직선으로 옮겨 가는 것으로 대신함)
  const handler = grp("handler");
  {
    const hz = 1250;
    box(110, 1650, 110, M.paintDark, handler, [0, 825, hz], { round: 8 });
    box(1300, 60, 70, M.alu, handler, [0, 1480, hz], { round: 6 });
    box(300, 50, 60, M.steel, handler, [0, 1380, hz - 90]);
    plate("FOUP 이송 장치", "레일 + 잡는 팔", 300, 80, handler, [0, 1000, hz + 57]);
  }
  // ---------------------------------------------------------------- 가스 캐비닛·진공 펌프
  const cabinet = grp("cabinet");
  {
    const [cx, , cz] = L.cabinet.pos;
    box(D.cabinet_w, D.cabinet_h, D.cabinet_d, M.paint, cabinet, [cx, D.cabinet_h / 2, cz], { round: 10 });
    box(D.cabinet_w - 80, D.cabinet_h - 400, 18, M.glass, cabinet, [cx, D.cabinet_h / 2 + 60, cz + D.cabinet_d / 2 + 14], { cast: false });
    for (const sx of [-1, 1]) cyl(10, 160, M.steel, cabinet, [cx + sx * 330, D.cabinet_h / 2 + 60, cz + D.cabinet_d / 2 + 40], { seg: 16 });
    plate("가스 캐비닛", "SiH4 · N2 · 압축공기", 520, 150, cabinet, [cx, D.cabinet_h - 150, cz + D.cabinet_d / 2 + 12]);
    gauge(cabinet, [cx - 200, 1280, cz + D.cabinet_d / 2 + 18], [0, 0, 0], "SiH4", 0, 100, 0.62);
    gauge(cabinet, [cx, 1280, cz + D.cabinet_d / 2 + 18], [0, 0, 0], "N2", 0, 100, 0.74);
    gauge(cabinet, [cx + 200, 1280, cz + D.cabinet_d / 2 + 18], [0, 0, 0], "압축공기", 0, 100, 0.82);
    // 실린더 밸브 줄
    for (let i = 0; i < 4; i++) { cyl(20, 120, M.steel, cabinet, [cx - 240 + i * 160, 560, cz + D.cabinet_d / 2 + 30], { seg: 16 }); sph(34, M.paintBlue, cabinet, [cx - 240 + i * 160, 650, cz + D.cabinet_d / 2 + 30]); }
    boltGrid(cx, D.cabinet_h / 2, cz + D.cabinet_d / 2 + 4, D.cabinet_w - 40, D.cabinet_h - 60, 6, 10, "z", 5);
  }
  const pump = grp("pump");
  {
    const [px, , pz] = L.pump.pos;
    box(900, 760, 620, M.paintBlue, pump, [px, 380, pz], { round: 14 });
    cyl(150, 220, M.steelDark, pump, [px - 200, 870, pz], { seg: 32 });
    box(300, 140, 300, M.paintDark, pump, [px + 220, 830, pz], { round: 10 });
    plate("진공 펌프", "건식", 360, 100, pump, [px, 380, pz + 313]);
    boltGrid(px, 380, pz + 311, 820, 600, 6, 5, "z", 5);
  }

  // ---------------------------------------------------------------- 배관(가스·배기·냉각수)
  {
    const gx = L.cabinet.pos[0], gz = L.cabinet.pos[2];
    const manX = -D.manifold_outer_radius - 110;
    tube([[gx - 300, 1500, gz + 200], [gx - 700, 2300, gz + 100], [-1000, 2500, 300], [-700, 2500, -120], [manX, manY + 70, -120]], 16, M.steel, rig);
    tube([[gx - 300, 1450, gz + 240], [gx - 650, 2150, gz + 120], [-1060, 2400, 360], [-760, 2400, 0], [manX, manY + 70, -100]], 11, M.paintBlue, rig);
    const ex = D.manifold_outer_radius + 190;
    tube([[ex, manY + 62, -60], [ex + 260, manY + 62, -60], [ex + 260, 700, -60], [1100, 400, -80], [L.pump.pos[0] + 400, 800, L.pump.pos[2]]], 30, M.steel, rig, { tension: 0.2 });
    tube([[-800, 400, -900], [-300, 400, -900], [300, 700, -900], [900, 700, -600]], 24, M.paintBlue, rig, { tension: 0.2 });
    tube([[-800, 460, -900], [-300, 460, -900], [300, 760, -900], [900, 760, -600]], 24, M.copper, rig, { tension: 0.2 });
  }

  // ---------------------------------------------------------------- 5C: 엔진 상태를 받아 장면을 맞춘다(읽기만 하는 쪽. 엔진에 쓰지 않음)
  const CAP = 600;                                   // 웨이퍼 인스턴스 최대(FOUP 24개 분)
  {
    const waferGeo = S.wafers.geometry, mat = S.wafers.material;
    rig.remove(S.wafers); S.wafers.dispose();
    S.wafers = new THREE.InstancedMesh(waferGeo, mat, CAP);
    S.wafers.castShadow = true; S.wafers.receiveShadow = true; S.wafers.userData.partId = "wafers"; S.wafers.name = "wafers";
    S.wafers.frustumCulled = false; S.wafers.count = 0;
    rig.add(S.wafers); S.parts.set("wafers", S.wafers);
  }
  S.waferIndex = new Map();   // 웨이퍼 id → 인스턴스 번호
  S.where = new Map();        // 웨이퍼 id → { zone: boat|fork|foup|away, ... }
  S.foupMeshes = new Map();   // FOUP id → { group, cell, target }
  S.cellOf = new Map();       // FOUP id → { kind, index }
  S.errors = [];
  S.lastState = null;
  S.heaterBuckets = [0, 0, 0, 0, 0];
  S.dropIn = true; S.dropHeight = 500;   // 5F: 처음 나타나는 FOUP 이 목표 자리 500 mm 위에서 내려앉음
  const BUCKET_COLORS = [0x000000, 0x3a0d05, 0x6a1405, 0x9a2208, 0xc4380a, 0xe85a10, 0xff8a1e, 0xffb14a, 0xffd27a, 0xfff0c8];
  S.setHeaterBucket = (z, b) => {
    S.heaterBuckets[z] = b;
    const m = S.heaterMats[z]; m.emissive.setHex(BUCKET_COLORS[b]); m.emissiveIntensity = b === 0 ? 0.05 : 0.6 + b * 0.35;
  };
  const LAMP_OF = { red: "red", yellow: "amber", green: "green", blue: "blue" };
  S.lampOn = null;
  S.setLamp = (name) => {
    S.lampOn = name;
    for (const [k, m] of Object.entries(S.lamps)) { const on = k === LAMP_OF[name]; m.emissive.setHex(m.userData.base); m.emissiveIntensity = on ? 2.2 : 0.06; }
  };
  const ease = (x) => x * x * (3 - 2 * x);
  const R0 = 290;   // 접어 돌 때 이송기 축에서 웨이퍼 중심까지 거리(기둥 반지름 60 + 웨이퍼 반지름 150 + 여유 80)
  const polar = (v) => ({ ang: Math.atan2(v.x - RX, v.z - RZ), r: Math.hypot(v.x - RX, v.z - RZ), y: v.y });
  // 접기 → 돌기 → 펴기. 웨이퍼 중심이 지나는 길(이송기 축 기준)
  const pathPos = (a, b, p) => {
    const A = polar(a), B = polar(b), cl = (x) => Math.min(1, Math.max(0, x));
    let ang, r, y;
    if (p < 0.3) { const u = ease(cl(p / 0.3)); ang = A.ang; r = A.r + (R0 - A.r) * u; y = A.y; }
    else if (p < 0.7) {
      const u = ease(cl((p - 0.3) / 0.4)); let d = B.ang - A.ang;
      while (d > Math.PI) d -= 2 * Math.PI; while (d < -Math.PI) d += 2 * Math.PI;
      ang = A.ang + d * u; r = R0; y = A.y + (B.y - A.y) * u;
    } else { const u = ease(cl((p - 0.7) / 0.3)); ang = B.ang; r = R0 + (B.r - R0) * u; y = B.y; }
    return new THREE.Vector3(RX + Math.sin(ang) * r, y, RZ + Math.cos(ang) * r);
  };
  const foupSlotLocal = (j) => new THREE.Vector3(0, FOUP_Y0 + (j - 1) * FOUP_PITCH, FOUP_ZW);
  const cellWorld = (cell, local) => { // 자리 기준점 + 문 방향 회전
    const c = Math.cos(cell.rotY), s = Math.sin(cell.rotY);
    return new THREE.Vector3(cell.pos[0] + local.x * c + local.z * s, cell.pos[1] + local.y, cell.pos[2] - local.x * s + local.z * c);
  };
  const cellFor = (id, kind) => S.cells[kind];
  const kindOfState = (st) => (st === "PORT" ? "port" : st === "STOCK" ? "stock" : st === "DOCKED" || st === "OPEN" ? "opener" : null);

  S.apply = (st) => {
    S.lastState = st;
    S.errors.length = 0;
    // 보트 높이 · 셔터 · 히터 · 신호등
    const frac = Math.min(1, Math.max(0, st.boat_pos / st.boat_travel));
    lift.position.y = lowY + frac * (hiY - lowY);
    S.shutterClosed = !!st.shutter_closed;
    if (S.emoButton) S.emoButton.position.z = L.emo.pos[2] - (st.emo ? 20 : 0);   // 눌리면 안으로 들어감
    S.shutterPivot.rotation.y = S.shutterClosed ? 0 : 2.0;
    st.heater_bucket.forEach((b, z) => S.setHeaterBucket(z, b));
    S.setLamp(st.lamp);
    S.robotState = st.robot.state;
    // FOUP 자리 배정: 자리를 유지하다가 상태가 바뀌면 같은 종류의 가장 낮은 빈 자리로
    const used = { port: new Set(), stock: new Set(), opener: new Set() };
    const seen = new Set();
    for (const c of st.carriers) {
      seen.add(c.id);
      const kind = kindOfState(c.state);
      let rec = S.foupMeshes.get(c.id);
      if (!rec) {
        const g = makeFoup(c.id); g.visible = false; rig.add(g);
        rec = { group: g, cell: null, target: null }; S.foupMeshes.set(c.id, rec);
      }
      const prev = S.cellOf.get(c.id);
      if (kind === null) { S.cellOf.delete(c.id); rec.cell = null; rec.group.visible = false; continue; }
      if (prev && prev.kind === kind && !used[kind].has(prev.index)) { used[kind].add(prev.index); rec.cell = prev; }
      else rec.cell = null;
    }
    for (const [cid, rec] of S.foupMeshes) {
      if (!seen.has(cid)) { rec.group.visible = false; rec.cell = null; S.cellOf.delete(cid); }
    }
    // 새 자리는 FOUP 이 처음 나타난 순서대로 배정한다(미리보기 상태를 거쳐도 같은 배치가 되도록 순서를 기억)
    if (!S.seenOrder) S.seenOrder = new Map();
    for (const c of st.carriers) if (!S.seenOrder.has(c.id) && kindOfState(c.state) !== null) S.seenOrder.set(c.id, S.seenOrder.size);
    const byFirstSeen = [...st.carriers].sort((a, b) => (S.seenOrder.get(a.id) ?? 1e9) - (S.seenOrder.get(b.id) ?? 1e9));
    for (const c of byFirstSeen) {
      const kind = kindOfState(c.state); if (kind === null) continue;
      const rec = S.foupMeshes.get(c.id);
      if (!rec.cell) {
        let i = 0; while (used[kind].has(i) && i < S.cells[kind].length) i++;
        if (i >= S.cells[kind].length) { S.errors.push(`${c.id}: ${kind} 자리 부족`); rec.group.visible = false; continue; }
        used[kind].add(i); rec.cell = { kind, index: i }; S.cellOf.set(c.id, rec.cell);
      }
      const cell = S.cells[kind][rec.cell.index];
      const target = new THREE.Vector3(cell.pos[0], cell.pos[1], cell.pos[2]);
      const firstShow = !rec.group.visible;
      rec.target = { pos: target, rotY: cell.rotY };
      if (firstShow && S.dropIn) { rec.group.position.copy(target); rec.group.position.y += S.dropHeight; rec.group.rotation.y = cell.rotY; }   // 5F: 새 FOUP 은 위에서 내려앉음
      else if (firstShow || !S.running) { rec.group.position.copy(target); rec.group.rotation.y = cell.rotY; }   // 그리기 반복이 멈춰 있으면(시험) 보간 없이 바로 놓음
      rec.group.visible = true;
      rec.group.userData.door.visible = c.state !== "OPEN";
    }
    // 웨이퍼: 엔진이 아는 id 마다 인스턴스 하나
    S.where.clear();
    const place = (id, w) => {
      if (S.where.has(id)) S.errors.push(`${id}: 두 곳(${S.where.get(id).zone}, ${w.zone})`);
      S.where.set(id, w);
    };
    st.boat.forEach((id, i) => { if (id) place(id, { zone: "boat", slot: i + 1 }); });
    const mv = st.robot.move;
    (st.fork || []).forEach((id, k) => place(id, { zone: "fork", k }));
    for (const c of byFirstSeen) c.slots.forEach((id, i) => { if (id) place(id, c.state === "AWAY" ? { zone: "away", carrier: c.id, slot: i + 1 } : { zone: "foup", carrier: c.id, slot: i + 1 }); });
    // 더 이상 없는 웨이퍼의 번호를 풀고, 새 웨이퍼에 빈 번호를 준다(같은 id 는 같은 번호를 유지)
    for (const id of [...S.waferIndex.keys()]) if (!S.where.has(id)) S.waferIndex.delete(id);
    const taken = new Set(S.waferIndex.values());
    let nextFree = 0;
    for (const id of S.where.keys()) {
      if (S.waferIndex.has(id)) continue;
      while (taken.has(nextFree)) nextFree++;
      if (nextFree >= CAP) { S.errors.push("웨이퍼 인스턴스 부족"); break; }
      S.waferIndex.set(id, nextFree); taken.add(nextFree);
    }
    S.mv = mv;
    S.assign = [];
    S.wafers.count = S.waferIndex.size ? Math.max(...S.waferIndex.values()) + 1 : 0;
    S.frame(0);
  };

  S.foupSlotWorld = (cid, j) => {
    const rec = S.foupMeshes.get(cid);
    const cell = { pos: [rec.group.position.x, rec.group.position.y, rec.group.position.z], rotY: rec.group.rotation.y };
    return cellWorld(cell, foupSlotLocal(j));
  };
  S.boatSlotWorld = (slot) => S.boatSlotWorldMM(slot);
  S.pathPos = pathPos;
  // 한 장면 프레임: FOUP 이동(보기용 보간), 웨이퍼 위치, 이송기 자세. S.settle() 은 보간을 건너뛰고 목표에 바로 놓는다.
  const tmp = new THREE.Vector3(), q0 = new THREE.Quaternion(), s1 = new THREE.Vector3(1, 1, 1), m4 = new THREE.Matrix4();
  S.frame = (dt) => {
    for (const rec of S.foupMeshes.values()) {
      if (!rec.group.visible || !rec.target) continue;
      const k = dt <= 0 ? 0 : Math.min(1, dt * 3);
      rec.group.position.lerp(rec.target.pos, k);
      rec.group.rotation.y += (rec.target.rotY - rec.group.rotation.y) * k;
    }
    const mv = S.mv; S.forkWorld = null;
    const foupSlotWorld = S.foupSlotWorld, boatSlotWorld = S.boatSlotWorld;
    S.assign = [];
    const inUse = new Set(S.waferIndex.values());
    for (let i = 0; i < S.wafers.count; i++) if (!inUse.has(i)) { m4.compose(tmp.set(0, -5000, 0), q0, s1); S.wafers.setMatrixAt(i, m4); }
    for (const [id, w] of S.where) {
      const idx = S.waferIndex.get(id); if (idx === undefined) continue;
      let p;
      if (w.zone === "boat") p = boatSlotWorld(w.slot);
      else if (w.zone === "foup") p = foupSlotWorld(w.carrier, w.slot);
      else if (w.zone === "fork" && mv) {
        const a = mv.op === "charge" ? foupSlotWorld(mv.carrier, mv.src[w.k]) : boatSlotWorld(mv.src[w.k]);
        const b = mv.op === "charge" ? boatSlotWorld(mv.dst[w.k]) : foupSlotWorld(mv.carrier, mv.dst[w.k]);
        p = pathPos(a, b, Math.min(1, Math.max(0, mv.progress)));
        (S.forkWorld = S.forkWorld || []).push(p.clone());
      } else p = tmp.set(0, -5000, 0).clone();
      m4.compose(p, q0, s1); S.wafers.setMatrixAt(idx, m4);
      S.assign[idx] = { kind: w.zone === "foup" || w.zone === "away" ? "foup" : w.zone, id, slot: w.slot };
    }
    S.wafers.instanceMatrix.needsUpdate = true;
    // 이송기 자세
    const head = S.robotHead, turn = S.robotTurn, fg = S.forkGroup;
    if (S.forkWorld && S.forkWorld.length) {
      const c = new THREE.Vector3(); S.forkWorld.forEach((v) => c.add(v)); c.multiplyScalar(1 / S.forkWorld.length);
      const low = Math.min(...S.forkWorld.map((v) => v.y));
      const dx = c.x - RX, dz = c.z - RZ;
      turn.rotation.y = Math.atan2(-dx, -dz);
      fg.position.set(0, 0, -Math.hypot(dx, dz));
      head.position.y = low;
      S.forks.forEach((fk, i) => { fk.position.y = (i < S.forkWorld.length ? S.forkWorld[i].y - low : i * D.wafer_pitch) - 2.3; });
    } else {
      turn.rotation.y = 0; fg.position.set(0, 0, -R0); head.position.y = 900;
      S.forks.forEach((fk, i) => { fk.position.y = i * D.wafer_pitch - 2.3; });
    }
  };
  S.settle = () => { S.apply(S.lastState); for (const rec of S.foupMeshes.values()) if (rec.target && rec.group.visible) { rec.group.position.copy(rec.target.pos); rec.group.rotation.y = rec.target.rotY; } S.frame(0); };

  // 미리 보기 상태(엔진 상태를 받기 전·5B 판정용): 보트 아래에 웨이퍼 120장, 오프너에 열린 FOUP 1개
  S.previewState = () => {
    const ids = Array.from({ length: 150 }, (_, i) => `W${String(i + 1).padStart(3, "0")}`);
    return {
      t: 0, state_code: "IDLE", lamp: "green", boat_pos: 0, boat_travel: 1500, shutter_closed: true, heater_C: [615, 615, 615, 615, 615], heater_bucket: [7, 7, 7, 7, 7],
      robot: { state: "IDLE", move: null }, fork: [], boat: ids.slice(0, 120),
      carriers: [{ id: "P1", kind: "product", state: "OPEN", order: 1, slots: ids.slice(120, 145) },
        { id: "P2", kind: "product", state: "PORT", order: 2, slots: [...ids.slice(145, 150), ...Array(20).fill(null)] }],
      limits: {},
    };
  };
  S.liftRange = { low: lowY, high: hiY };
  S.setLift = (yMM) => { lift.position.y = yMM; S.frame(0); };
  // 시험용 읽기: 장면 물체에서 직접 읽은 값(엔진 값과 F1 에서 비교)
  S.readout = () => {
    const lo = S.liftRange.low, hi = S.liftRange.high, st = S.lastState;
    const boat = Array(D.boat_slots).fill(null), fork = [], zones = { boat: 0, fork: 0, foup: 0, away: 0 };
    const carriers = {}, cellUse = new Map(), dup = [], per = {};
    for (const [id, w] of S.where) {
      zones[w.zone]++;
      if (w.carrier) per[w.carrier] = (per[w.carrier] || 0) + 1;
      if (w.zone === "boat") boat[w.slot - 1] = id; else if (w.zone === "fork") fork.push(id);
      const key = w.zone === "boat" ? `boat:${w.slot}` : w.zone === "foup" || w.zone === "away" ? `${w.zone}:${w.carrier}:${w.slot}` : null;
      if (key) { if (cellUse.has(key)) dup.push(key); cellUse.set(key, id); }
    }
    const foupCells = new Set();
    for (const [cid, rec] of S.foupMeshes) {
      const c = S.cellOf.get(cid);
      carriers[cid] = { zone: rec.group.visible && c ? c.kind : "away", index: c ? c.index : null, doorOpen: !rec.group.userData.door.visible, count: per[cid] || 0 };
      if (c) { const k = `${c.kind}:${c.index}`; if (foupCells.has(k)) dup.push("자리 " + k); foupCells.add(k); }
    }
    return {
      boatMM: (S.rig.children.find((o) => o.name === "boatLift").position.y - lo) / (hi - lo) * (st ? st.boat_travel : 1500),
      liftMM: S.rig.children.find((o) => o.name === "boatLift").position.y,
      shutterClosed: Math.abs(S.shutterPivot.rotation.y) < 1e-6,
      robotState: S.robotState, fork, boat, zones, carriers, heater: [...S.heaterBuckets], lamp: S.lampOn, dup, errors: [...S.errors],
      waferIds: S.where.size, instances: S.waferIndex.size, instanceSpan: S.wafers.count,
    };
  };
  S.apply(S.previewState());
  S.settle();

  flushBolts();
  rig.traverse((o) => { if (o.isMesh && !o.userData.partId) { let p = o.parent; while (p && !p.userData.partId) p = p.parent; if (p) o.userData.partId = p.userData.partId; } });

  // ---------------------------------------------------------------- 크기·화질 프리셋·그리기
  S.setPreset = (name) => {
    const p = PRESETS[name] || PRESETS.standard;
    S.preset = name in PRESETS ? name : "standard";
    renderer.setPixelRatio(Math.min(p.pixelRatio, window.devicePixelRatio * (name === "high" ? 2 : 1.25) || 1));
    key.shadow.mapSize.set(p.shadow, p.shadow);
    if (key.shadow.map) { key.shadow.map.dispose(); key.shadow.map = null; }
    S.resize();
  };
  S.resize = () => {
    const w = Math.max(host.clientWidth, 1), h = Math.max(host.clientHeight, 1);
    renderer.setSize(w, h, false);
    camera.aspect = w / h; camera.updateProjectionMatrix();
  };
  S.render = () => { controls.update(); renderer.render(scene, camera); };
  S.dispose = () => { renderer.dispose(); canvas.remove(); };
  let lastT = performance.now();
  const loop = () => { if (S.running) { const n = performance.now(); const real = (n - lastT) / 1000; S.frame(Math.min(0.1, real)); lastT = n; S.render(); S.perfFeed(real); S.raf = requestAnimationFrame(loop); } };
  S.start = () => { if (!S.running) { S.running = true; lastT = performance.now(); S.raf = requestAnimationFrame(loop); } };
  S.stop = () => { S.running = false; cancelAnimationFrame(S.raf); };
  S.THREE = THREE; S.scene = scene; S.camera = camera; S.renderer = renderer; S.controls = controls; S.rig = rig;
  S.setPreset(options.preset || "standard");
  new ResizeObserver(() => { if (!(S.photoState && S.photoState.uiHidden)) S.resize(); }).observe(host);   // 사진을 찍는 동안에는 크기를 되돌리지 않음
  // F4: 장면에 실제로 만들어진 물체의 위치에서 최소 간격(mm)을 잰다
  S.clearances = () => {
    const out = { rodToWafer: Infinity, rodToLiner: Infinity, waferToLiner: Infinity, waferTopToTube: Infinity, bad: [] };
    const linerIn = D.liner_inner_radius, tubeTop = tubeBase + D.tube_height - D.tube_inner_radius;
    const v = new THREE.Vector3(), m4 = new THREE.Matrix4();
    for (let i = 0; i < S.assign.length; i++) {
      if (!S.assign[i] || S.assign[i].kind !== "boat") continue;
      S.wafers.getMatrixAt(i, m4); v.setFromMatrixPosition(m4);
      out.waferToLiner = Math.min(out.waferToLiner, linerIn - (Math.hypot(v.x, v.z) + D.wafer_radius));
      out.waferTopToTube = Math.min(out.waferTopToTube, tubeTop - (v.y + D.wafer_thickness_visual / 2));
      for (const r of S.rods) out.rodToWafer = Math.min(out.rodToWafer, Math.hypot(r.x - v.x, r.z - v.z) - r.r - D.wafer_radius);
    }
    for (const r of S.rods) out.rodToLiner = Math.min(out.rodToLiner, linerIn - (Math.hypot(r.x, r.z) + r.r));
    const box = new THREE.Box3(), size = new THREE.Vector3();
    for (const [id, o] of S.parts) {
      box.setFromObject(o);
      if (![...box.min.toArray(), ...box.max.toArray()].every(Number.isFinite)) out.bad.push(id + ":유한하지 않음");
      else if (id !== "floor" && (box.min.y < -50 || box.max.y > 4500 || Math.abs(box.min.x) > 4000 || Math.abs(box.max.x) > 4000 || Math.abs(box.min.z) > 4000 || Math.abs(box.max.z) > 4000)) out.bad.push(id + ":장면 밖");
    }
    return out;
  };
  // F4(이송 중): 이송기에 실린 웨이퍼의 실제 위치에서 최소 간격(mm). 판정 도구가 표본마다 부른다.
  S.moveClearances = (pts, yaw, out0) => {
    const out = out0 || { rodToWafer: Infinity, columnToWafer: Infinity, ledgeTipToFork: Infinity, windowToWafer: Infinity, n: 0 };
    pts = pts || S.forkWorld; yaw = yaw === undefined ? S.robotTurn.rotation.y : yaw;
    if (!pts || !pts.length) return out;
    out.n = pts.length;
    const by = S.boatBaseY + S.rig.children.find((o) => o.name === "boatLift").position.y;
    for (const p of pts) {
      out.columnToWafer = Math.min(out.columnToWafer, Math.hypot(p.x - RX, p.z - RZ) - 60 - D.wafer_radius);
      if (p.y >= by && p.y <= by + S.boatHeight + 40) for (const r of S.rods) out.rodToWafer = Math.min(out.rodToWafer, Math.hypot(r.x - p.x, r.z - p.z) - r.r - D.wafer_radius);
      for (const c of S.cells.opener) {   // 오프너 창(안쪽 폭 340, 높이 340): 웨이퍼가 창 가까이 있을 때 옆 간격
        const wx = c.pos[0] - 235, wz = c.pos[2], wy = c.pos[1] + FOUP_H / 2;
        if (Math.abs(p.x - wx) < 120 && Math.abs(p.y - wy) < 200) out.windowToWafer = Math.min(out.windowToWafer, 170 - (Math.abs(p.z - wz) + D.wafer_radius), 170 - Math.abs(p.y - wy));
      }
    }
    // 포크(앞 끝 120 폭 × 앞뒤 320, 두께 3)와 보트 받침턱(길이 14, 폭 18, 두께 3)의 3차원 최소 간격. 같은 칸 근처 ±3 칸만 본다.
    const th = yaw, back = [Math.sin(th), Math.cos(th)], perp = [Math.cos(th), -Math.sin(th)];
    const liftY = S.rig.children.find((o) => o.name === "boatLift").position.y;
    pts.forEach((p) => {
      const slot0 = Math.round((p.y - (liftY + S.boatBaseY + 16)) / D.wafer_pitch);
      for (let sl = slot0 - 3; sl <= slot0 + 3; sl++) {
        if (sl < 0 || sl >= D.boat_slots) continue;
        const yl = liftY + S.boatBaseY + 16 + sl * D.wafer_pitch - 1.5;
        const dy = Math.max(0, Math.abs((p.y - 2.3) - yl) - 3);
        for (const r of S.rods) for (const f of [0, 0.5, 1]) {
          const inward = D.boat_ledge * f, rr = Math.hypot(r.x, r.z);
          const qx = r.x * (1 - inward / rr), qz = r.z * (1 - inward / rr);
          const u = (qx - p.x) * back[0] + (qz - p.z) * back[1], v = (qx - p.x) * perp[0] + (qz - p.z) * perp[1];
          const h = Math.hypot(Math.max(Math.abs(v) - 60, 0), Math.max(-60 - u, u - 260, 0)) - 9;
          out.ledgeTipToFork = Math.min(out.ledgeTipToFork, Math.hypot(Math.max(h, 0), dy) * (h < 0 && dy === 0 ? -1 : 1));
        }
      }
    });
    return out;
  };
  // 지금 진행 중인 이동의 길 전체를 200 걸음으로 훑어 최소 간격을 잰다(표본 시각에 걸리지 않는 구간까지 포함)
  S.sweepMove = () => {
    const mv = S.mv; if (!mv) return null;
    const out = { rodToWafer: Infinity, columnToWafer: Infinity, ledgeTipToFork: Infinity, windowToWafer: Infinity, n: 0 };
    const k = mv.wafers.length;
    for (let i = 0; i <= 200; i++) {
      const p = i / 200, pts = [];
      for (let w = 0; w < k; w++) {
        const a = mv.op === "charge" ? S.foupSlotWorld(mv.carrier, mv.src[w]) : S.boatSlotWorld(mv.src[w]);
        const b = mv.op === "charge" ? S.boatSlotWorld(mv.dst[w]) : S.foupSlotWorld(mv.carrier, mv.dst[w]);
        pts.push(S.pathPos(a, b, p));
      }
      const c = new THREE.Vector3(); pts.forEach((v) => c.add(v)); c.multiplyScalar(1 / pts.length);
      S.moveClearances(pts, Math.atan2(-(c.x - RX), -(c.z - RZ)), out);
    }
    return out;
  };
  S.info = () => ({
    toneMapping: renderer.toneMapping === THREE.ACESFilmicToneMapping ? "ACES" : String(renderer.toneMapping),
    outputColorSpace: renderer.outputColorSpace,
    shadowsEnabled: renderer.shadowMap.enabled, keyCastsShadow: key.castShadow, shadowMap: key.shadow.mapSize.x,
    environment: !!scene.environment, antialias: renderer.getContext().getContextAttributes().antialias,
    pixelRatio: renderer.getPixelRatio(), preset: S.preset, presets: Object.keys(PRESETS),
    families: [...S.families], stats: { ...S.stats }, wafers: 150, drawCalls: renderer.info.render.calls, triangles: renderer.info.render.triangles,
  });
  addViewFeatures(S, { THREE, host, renderer, camera, controls, scene, rig, canvas, spec });
  addEffects(S, { THREE, host, renderer, camera, controls, scene, canvas });
  return S;
}
