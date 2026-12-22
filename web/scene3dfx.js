// 5D-2: 후처리(히터 발광, 초점 흐림), 사진 모드, 성능 프리셋 자동 낮춤. 엔진을 읽거나 쓰지 않는다.
// 규칙: docs/phase5d_preregistration.md 4-1절.
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { BokehPass } from "three/addons/postprocessing/BokehPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";

export function addEffects(S, ctx) {
  const { THREE, host, renderer, camera, controls, scene, canvas } = ctx;
  const PRESET_ORDER = ["high", "standard", "low"];

  // ------------------------------------------------------------ 후처리 구성
  let composer = null, bloom = null, bokeh = null, ao = null;
  const ensureComposer = () => {
    if (composer) return;
    const size = renderer.getSize(new THREE.Vector2());
    const rt = new THREE.WebGLRenderTarget(size.x, size.y, { type: THREE.HalfFloatType, samples: 4 });
    composer = new EffectComposer(renderer, rt);
    composer.addPass(new RenderPass(scene, camera));
    if (S.look && S.look.makeAoPass) { ao = S.look.makeAoPass(size.x, size.y); composer.addPass(ao); }   // 5H: 접촉 그림자(높음 단계)
    bloom = new UnrealBloomPass(new THREE.Vector2(size.x, size.y), 0.1, 0.6, 1.0);
    composer.addPass(bloom);
    bokeh = new BokehPass(scene, camera, { focus: S.focus, aperture: 0.00015, maxblur: 0.008 });
    composer.addPass(bokeh);
    composer.addPass(new OutputPass());
    composer.setPixelRatio(renderer.getPixelRatio());
    composer.setSize(size.x, size.y);
  };
  S._composer = () => composer;   // 시험·점검용
  S.fx = { bloom: true, dof: false };
  S.focus = 8.0;
  // 발광 세기 = 가장 뜨거운 히터 구역의 색 단계 b(0–9) 로: 0 이면 0, 아니면 0.08 + 0.05·b
  S.bloomStrength = () => { const b = Math.max(0, ...S.heaterBuckets); return b === 0 ? 0 : 0.08 + 0.05 * b; };
  S.setBloom = (on) => { S.fx.bloom = !!on; return S.fx.bloom; };
  S.setDof = (on) => { S.fx.dof = !!on; if (S.onDof) S.onDof(S.fx.dof); return S.fx.dof; };
  S.setFocus = (d) => { S.focus = d; if (bokeh) bokeh.uniforms.focus.value = d; return d; };
  S.fxActive = () => ({ bloom: S.fx.bloom && S.bloomStrength() > 0, dof: S.fx.dof });

  const baseRender = S.render;
  S.render = () => {
    const a = S.fxActive();
    const aoOn = !!(S.look && S.look.aoOn);
    if (!a.bloom && !a.dof && !aoOn) { baseRender(); return; }
    ensureComposer();
    if (ao) ao.enabled = aoOn;
    controls.update(); camera.updateMatrixWorld();
    bloom.enabled = a.bloom; if (a.bloom) bloom.strength = S.bloomStrength();
    bokeh.enabled = a.dof; if (a.dof) bokeh.uniforms.focus.value = S.focus;
    composer.render();
  };
  const baseResize = S.resize;
  S.resize = () => { baseResize(); if (composer) { composer.setPixelRatio(renderer.getPixelRatio()); composer.setSize(Math.max(host.clientWidth, 1), Math.max(host.clientHeight, 1)); } };
  // 프리셋: 낮음에서는 효과를 처음부터 끔(올리면 발광만 다시 켬)
  const baseSetPreset = S.setPreset;
  S.setPreset = (name) => {
    baseSetPreset(name);
    if (S.preset === "low") { S.fx.bloom = false; S.fx.dof = false; } else if (!S._fxTouched) { S.fx.bloom = true; }
    if (S.onFx) S.onFx(S.fx);
  };
  const baseBloom = S.setBloom;
  S.setBloom = (on) => { S._fxTouched = true; return baseBloom(on); };
  S.setPreset(S.preset);

  // 초점: Shift+클릭한 부품 위 맞힌 점까지 카메라 거리
  canvas.addEventListener("pointerup", (e) => {
    if (!e.shiftKey) return;
    const id = S.pickPx(e.clientX, e.clientY);
    if (id && S.lastHit) { S.setFocus(S.lastHit.distance); S.focusPart = id; if (S.onFocus) S.onFocus(id, S.focus); }
  });
  const onKeyB = (e) => {
    if (e.target && /INPUT|TEXTAREA|SELECT/.test(e.target.tagName)) return;
    if (e.key === "b" || e.key === "B" || e.key === "ㅠ") S.setDof(!S.fx.dof);
  };
  window.addEventListener("keydown", (e) => { if (host.offsetParent !== null) onKeyB(e); });
  S.onKeyB = onKeyB;

  // ------------------------------------------------------------ 사진 모드(2배 크기, UI 숨김)
  S.photoState = { uiHidden: false, last: null };
  S.photo = async (scale = 2) => {
    const w = Math.max(host.clientWidth, 1), h = Math.max(host.clientHeight, 1);
    const maxDim = renderer.capabilities.maxTextureSize || 4096;
    const k = Math.min(scale, maxDim / Math.max(w, h));
    const W = Math.round(w * k), H = Math.round(h * k);
    const keepHl = S.hl ? S.hl.visible : false;
    S.photoState.uiHidden = true;
    if (S.onPhotoUi) S.onPhotoUi(true);
    if (S.hl) S.hl.visible = false;
    const pr = renderer.getPixelRatio();
    try {
      renderer.setPixelRatio(1);
      renderer.setSize(W, H, false);
      if (composer) { composer.setPixelRatio(1); composer.setSize(W, H); }
      camera.aspect = W / H; camera.updateProjectionMatrix();
      S.render();
      const blob = await new Promise((res) => canvas.toBlob(res, "image/png"));
      S.photoState.last = { width: canvas.width, height: canvas.height, hostW: w, hostH: h, bytes: blob ? blob.size : 0, uiHiddenDuring: S.photoState.uiHidden };
      return { blob, ...S.photoState.last };
    } finally {
      renderer.setPixelRatio(pr);
      S.resize();
      if (S.hl) S.hl.visible = keepHl;
      S.photoState.uiHidden = false;
      if (S.onPhotoUi) S.onPhotoUi(false);
      S.render();
    }
  };

  // ------------------------------------------------------------ 성능: 프레임 기록, 낮은 프리셋으로 자동 낮춤
  const perf = { sum: 0, n: 0, skip: false, fps: null, lowered: [] };
  S.perf = perf;
  let rec = null;
  S.recStart = () => { rec = { sum: 0, n: 0, preset: S.preset }; return true; };
  S.recStop = () => { const r = rec; rec = null; if (!r || r.sum <= 0) return null; return { seconds: r.sum, frames: r.n, avgFps: r.n / r.sum, preset: S.preset, startPreset: r.preset }; };
  S.recActive = () => !!rec;
  S.perfFeed = (dt) => {
    if (!(dt > 0) || dt > 1.0) return;   // 탭이 가려졌다 돌아온 긴 간격은 세지 않음
    if (rec) { rec.sum += dt; rec.n++; }
    perf.sum += dt; perf.n++;
    if (perf.sum >= 2.0) {
      const fps = perf.n / perf.sum;
      perf.fps = fps;
      const was = perf.skip;
      perf.sum = 0; perf.n = 0; perf.skip = false;
      if (S.onPerf) S.onPerf(fps, S.preset);
      if (was) return;                       // 낮춘 직후 2 s 는 보지 않음
      const i = PRESET_ORDER.indexOf(S.preset);
      if (fps < 24 && i >= 0 && i < PRESET_ORDER.length - 1) {
        const to = PRESET_ORDER[i + 1];
        perf.lowered.push({ from: S.preset, to, fps });
        S.setPreset(to);
        perf.skip = true;
      }
    }
  };
  S.perfReset = () => { perf.sum = 0; perf.n = 0; perf.skip = false; perf.fps = null; perf.lowered.length = 0; };
}
