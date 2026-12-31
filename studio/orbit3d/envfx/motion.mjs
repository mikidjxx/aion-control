// Movement tools: easing/timing charts, anticipation & overshoot presets,
// camera rigs, procedural gait/bounce, 2-bone IK, cloth/hair secondary
// motion (spring chains), motion-blur accumulation rendering.
import { clamp, lerp } from './core.mjs';

// ---- easing / timing chart library (k: 0..1 -> 0..1 unless noted) -------
export const EASINGS = {
  linear: (k) => k,
  easeInQuad: (k) => k * k,
  easeOutQuad: (k) => 1 - (1 - k) ** 2,
  easeInOutQuad: (k) => k < 0.5 ? 2 * k * k : 1 - ((-2 * k + 2) ** 2) / 2,
  easeOutCubic: (k) => 1 - (1 - k) ** 3,
  easeInCubic: (k) => k ** 3,
  easeOutBack: (k) => 1 + 2.70158 * (k - 1) ** 3 + 1.70158 * (k - 1) ** 2, // overshoots >1
  easeInBack: (k) => 2.70158 * k ** 3 - 1.70158 * k ** 2,                  // anticipates <0
  easeOutElastic: (k) => k === 0 || k === 1 ? k
    : 2 ** (-10 * k) * Math.sin((k * 10 - 0.75) * (2 * Math.PI / 3)) + 1,
  easeOutBounce: (k) => { const n = 7.5625, d = 2.75;
    if (k < 1 / d) return n * k * k;
    if (k < 2 / d) return n * (k -= 1.5 / d) * k + 0.75;
    if (k < 2.5 / d) return n * (k -= 2.25 / d) * k + 0.9375;
    return n * (k -= 2.625 / d) * k + 0.984375; },
  smoothstep: (k) => { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); },
  // rubber-hose staples: slow-in/slow-out with a held extreme
  holdPop: (k) => k < 0.72 ? (k / 0.72) ** 2 * 0.25 : 0.25 + 0.75 * EASINGS.easeOutBack((k - 0.72) / 0.28),
};
export const ease = (name, k) => {
  const f = EASINGS[name]; if (!f) throw new Error(`unknown easing: ${name}`);
  return f(clamp(k, 0, 1));
};
// Timing chart: sample an easing into a spacing chart (x=t, y=value) for
// xsheet/QA display; spacing = distance between successive frames.
export function timingChart(name, frames = 12) {
  const pts = Array.from({ length: frames + 1 }, (_, i) => ({ frame: i, t: i / frames, v: ease(name, i / frames) }));
  return { name, frames, points: pts,
    spacing: pts.slice(1).map((p, i) => +(p.v - pts[i].v).toFixed(4)) };
}

// ---- anticipation / overshoot presets ------------------------------------
// Returns a value curve over normalised action time: wind-up opposite,
// main move, overshoot past target, settle. Pure function of k.
export const ACTION_PRESETS = {
  jump:      { anticipation: 0.22, overshoot: 0.12, settle: 0.16, ease: 'easeOutCubic' },
  punch:     { anticipation: 0.34, overshoot: 0.2, settle: 0.1, ease: 'easeOutQuad' },
  teleportIn:{ anticipation: 0.1, overshoot: 0.26, settle: 0.22, ease: 'easeOutBack' },
  squashLand:{ anticipation: 0.06, overshoot: 0.3, settle: 0.3, ease: 'easeOutElastic' },
  wave:      { anticipation: 0.14, overshoot: 0.08, settle: 0.12, ease: 'smoothstep' },
};
export function actionCurve(preset, k) {
  const p = typeof preset === 'string' ? ACTION_PRESETS[preset] : preset;
  if (!p) throw new Error(`unknown action preset: ${preset}`);
  k = clamp(k, 0, 1);
  const aEnd = 0.24, mEnd = 0.78;
  if (k < aEnd) return -p.anticipation * Math.sin((k / aEnd) * Math.PI / 2); // wind-up
  if (k < mEnd) return lerp(-p.anticipation, 1 + p.overshoot, ease(p.ease, (k - aEnd) / (mEnd - aEnd)));
  const s = (k - mEnd) / (1 - mEnd); // settle: damped return to 1
  return 1 + p.overshoot * Math.cos(s * Math.PI * 1.5) * (1 - s) ** 1.5 * (p.settle / 0.16);
}
// Squash & stretch from vertical velocity (volume preserving).
export function squashStretch(vy, amount = 0.16) {
  const sy = clamp(1 + vy * amount * 0.22, 0.62, 1.42);
  const sxz = 1 / Math.sqrt(sy);
  return { sx: sxz, sy, sz: sxz };
}

// ---- camera rigs ----------------------------------------------------------
// Each rig: pose(t, target) -> {pos:[x,y,z], look:[x,y,z]}. Deterministic.
export const CAMERA_RIGS = {
  pushIn: (t, tg = [0, 1.7, 0], { from = 13.2, to = 9.6, dur = 15, height = 3.2 } = {}) => {
    const d = lerp(from, to, ease('smoothstep', clamp(t / dur, 0, 1)));
    const a = Math.sin(t * 0.22) * 0.15;
    return { pos: [Math.sin(a) * d, height + Math.sin(t * 0.5) * 0.22, Math.cos(a) * d], look: tg };
  },
  dolly: (t, tg = [0, 1.7, 0], { span = 4.4, dur = 6, dist = 11, height = 3 } = {}) => {
    const k = ease('easeInOutQuad', clamp(t / dur, 0, 1));
    return { pos: [lerp(-span, span, k), height, dist - Math.abs(k - 0.5) * 1.6], look: tg };
  },
  orbit: (t, tg = [0, 1.7, 0], { radius = 11, speed = 0.32, height = 3.4, arc = Math.PI * 0.9 } = {}) => {
    const a = Math.sin(t * speed) * arc * 0.5;
    return { pos: [Math.sin(a) * radius, height + Math.sin(t * 0.7) * 0.3, Math.cos(a) * radius], look: tg };
  },
  crane: (t, tg = [0, 1.7, 0], { dur = 8, dist = 11.5 } = {}) => {
    const k = ease('smoothstep', clamp(t / dur, 0, 1));
    return { pos: [Math.sin(k * 1.2) * 3.4, lerp(1.1, 6.4, k), dist - k * 1.8],
      look: [tg[0], lerp(tg[1], tg[1] + 0.7, k), tg[2]] };
  },
  handheld: (t, tg = [0, 1.7, 0], { dist = 10.8, height = 3.1, amp = 0.09 } = {}) => ({
    pos: [Math.sin(t * 1.7) * amp + Math.sin(t * 4.3) * amp * 0.4,
      height + Math.sin(t * 2.3 + 1) * amp, dist + Math.sin(t * 1.1) * amp * 1.6],
    look: [tg[0] + Math.sin(t * 1.9) * amp * 0.7, tg[1] + Math.cos(t * 2.7) * amp * 0.5, tg[2]],
  }),
  // impact shake: decaying sine burst from an event time (landing/KO)
  shake: (t, tg = [0, 1.7, 0], { at = 0, amp = 0.14, dist = 10.8, height = 3.1 } = {}) => {
    const dt = t - at, decay = dt > 0 ? Math.exp(-dt * 5.5) : 0;
    return { pos: [Math.sin(dt * 52) * amp * decay, height + Math.cos(dt * 61) * amp * 0.8 * decay, dist],
      look: tg };
  },
  // DINAMISMO (gate Mirko 2026-12-31): whip pan = fast swing between
  // two angles with motion-blur-friendly peak speed mid-move.
  whipPan: (t, tg = [0, 1.7, 0], { at = 0, dur = 0.45, fromA = -0.9, toA = 0.55, dist = 10.8, height = 3.1 } = {}) => {
    const k = ease('easeInOutQuad', clamp((t - at) / dur, 0, 1));
    const a = lerp(fromA, toA, k);
    return { pos: [Math.sin(a) * dist, height, Math.cos(a) * dist], look: tg };
  },
  // tracking: lateral follow keeping subject framed, slight push.
  tracking: (t, tg = [0, 1.7, 0], { speed = 1.6, dist = 10.4, height = 3.0 } = {}) => ({
    pos: [tg[0] + Math.sin(t * 0.35) * 1.2, height + Math.sin(t * 0.8) * 0.15,
      dist - Math.min(t * 0.12, 1.4)],
    look: [tg[0] + Math.cos(t * 0.35) * speed * 0.4, tg[1], tg[2]],
  }),
};
export function applyCameraRig(camera, name, t, target, opts) {
  const rig = CAMERA_RIGS[name];
  if (!rig) throw new Error(`unknown camera rig: ${name} (have: ${Object.keys(CAMERA_RIGS).join(', ')})`);
  const { pos, look } = rig(t, target, opts);
  camera.position.set(...pos); camera.lookAt(...look);
  return { pos, look };
}

// ---- procedural gait / bounce cycles -------------------------------------
// phase in cycles. Returns joint angles + body bob for a rubber-hose rig
// with pivots named like terrain.mjs inhabitants (armL/armR/legL/legR).
export function gaitCycle(phase, { style = 'walk', energy = 1 } = {}) {
  const w = phase * Math.PI * 2;
  const P = {
    walk: { stride: 0.62, arm: 0.55, bob: 0.055, lean: 0.06, knee: 0.7 },
    run: { stride: 1.05, arm: 0.95, bob: 0.13, lean: 0.22, knee: 1.25 },
    sneak: { stride: 0.4, arm: 0.22, bob: 0.025, lean: 0.3, knee: 0.9 },
    bounce: { stride: 0.18, arm: 0.8, bob: 0.22, lean: 0.02, knee: 0.35 },
    moonwalk: { stride: 0.7, arm: 0.4, bob: 0.04, lean: -0.1, knee: 0.5 },
  }[style];
  if (!P) throw new Error(`unknown gait style: ${style}`);
  const s = Math.sin(w), c = Math.cos(w);
  return {
    legL: s * P.stride * energy, legR: -s * P.stride * energy,
    kneeL: Math.max(0, -c) * P.knee * energy, kneeR: Math.max(0, c) * P.knee * energy,
    armL: -s * P.arm * energy, armR: s * P.arm * energy,
    elbowL: (0.35 + Math.max(0, s) * 0.5) * energy, elbowR: (0.35 + Math.max(0, -s) * 0.5) * energy,
    bobY: Math.abs(c) * P.bob * energy, lean: P.lean * energy,
    swayZ: s * 0.05 * energy, headBob: Math.sin(w * 2) * 0.04 * energy,
    squash: 1 - Math.pow(Math.abs(c), 6) * 0.07 * energy,
  };
}

// ---- 2-bone IK (analytic, law of cosines) ---------------------------------
// Returns shoulder/elbow angles (radians, in the limb plane) to reach (x,y)
// with segment lengths l1,l2. bend=+1 elbow one way, -1 the other.
export function solveIK2Bone(x, y, l1, l2, bend = 1) {
  const d = clamp(Math.hypot(x, y), Math.abs(l1 - l2) + 1e-4, l1 + l2 - 1e-4);
  const cosElbow = clamp((d * d - l1 * l1 - l2 * l2) / (2 * l1 * l2), -1, 1);
  const elbow = bend * Math.acos(cosElbow);
  const shoulder = Math.atan2(y, x) - Math.atan2(l2 * Math.sin(elbow), l1 + l2 * Math.cos(elbow));
  // forward-kinematics check point (exact reach when target is in range)
  const ex = Math.cos(shoulder) * l1, ey = Math.sin(shoulder) * l1;
  const tip = [ex + Math.cos(shoulder + elbow) * l2, ey + Math.sin(shoulder + elbow) * l2];
  return { shoulder, elbow, tip, reachable: Math.hypot(x, y) <= l1 + l2 };
}

// ---- cloth / hair secondary motion: spring chain --------------------------
// Verlet-ish damped springs per segment; drive with anchor motion, read
// segment angles. Fixed-step substeps keep it deterministic per call count.
export class SpringChain {
  constructor(segments = 5, { stiffness = 42, damping = 5.5, gravity = -3.2, length = 0.22 } = {}) {
    this.n = segments; this.k = stiffness; this.c = damping; this.g = gravity; this.len = length;
    this.pts = Array.from({ length: segments + 1 }, (_, i) => ({ x: 0, y: -i * length, vx: 0, vy: 0 }));
    this.anchor = { x: 0, y: 0 };
  }
  update(dt, anchorX, anchorY, windX = 0) {
    const steps = Math.max(1, Math.round(dt / (1 / 240))), h = dt / steps;
    for (let s = 0; s < steps; s++) {
      this.pts[0].x = anchorX; this.pts[0].y = anchorY;
      for (let i = 1; i <= this.n; i++) {
        const p = this.pts[i], q = this.pts[i - 1];
        const dx = p.x - q.x, dy = p.y - q.y, d = Math.hypot(dx, dy) || 1e-5;
        const f = this.k * (d - this.len);
        p.vx += ((-f * dx / d) + windX - this.c * p.vx * 0.12) * h;
        p.vy += ((-f * dy / d) + this.g - this.c * p.vy * 0.12) * h;
        p.x += p.vx * h; p.y += p.vy * h;
      }
    }
    return this.angles();
  }
  angles() {
    const out = [];
    for (let i = 1; i <= this.n; i++) {
      const p = this.pts[i], q = this.pts[i - 1];
      out.push(Math.atan2(p.x - q.x, -(p.y - q.y))); // 0 = hanging straight down
    }
    return out;
  }
}

// ---- motion-blur accumulation ---------------------------------------------
// Renders the scene N times across the shutter interval and averages in a
// composite shader. renderAt(t) must pose+render the scene for time t.
export function motionBlurRender(THREE, renderer, width, height, renderAt,
  { t = 0, shutter = 1 / 48, samples = 6 } = {}) {
  if (!motionBlurRender._cache || motionBlurRender._cache.w !== width || motionBlurRender._cache.h !== height) {
    const rt = new THREE.WebGLRenderTarget(width, height, { samples: 2 });
    const acc = new THREE.WebGLRenderTarget(width, height);
    const scene = new THREE.Scene();
    const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
    const mat = new THREE.ShaderMaterial({
      vertexShader: 'varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.,1.); }',
      fragmentShader: `varying vec2 vUv; uniform sampler2D uA; uniform sampler2D uB; uniform float uMix;
        void main(){ gl_FragColor=vec4(mix(texture2D(uA,vUv).rgb, texture2D(uB,vUv).rgb, uMix),1.0); }`,
      uniforms: { uA: { value: acc.texture }, uB: { value: rt.texture }, uMix: { value: 1 } },
      depthTest: false, depthWrite: false });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); scene.add(quad);
    motionBlurRender._cache = { rt, acc, scene, cam, mat, w: width, h: height };
  }
  const { rt, acc, scene, cam, mat } = motionBlurRender._cache;
  for (let i = 0; i < samples; i++) {
    const ti = t - shutter / 2 + (shutter * (i + 0.5)) / samples;
    renderer.setRenderTarget(rt); renderAt(ti);
    mat.uniforms.uMix.value = 1 / (i + 1); // running average
    renderer.setRenderTarget(acc); renderer.render(scene, cam);
  }
  // final blit: mix=0 shows the accumulator
  mat.uniforms.uMix.value = 0;
  renderer.setRenderTarget(null); renderer.render(scene, cam);
  return { samples, shutter };
}

// ---- DINAMISMO helpers (quality gate, Mirko 2026-12-31) ------------------
// Speed ramp: remap wall time t through segments [{until, rate}]
// (rate<1 slow-mo, >1 scatto). Pure, monotonic, scrub-safe.
export function speedRamp(t, segments = [{ until: 1, rate: 0.35 }, { until: 1.6, rate: 2.4 }, { until: Infinity, rate: 1 }]) {
  let prev = 0, acc = 0;
  for (const seg of segments) {
    const end = Math.min(t, seg.until);
    if (end > prev) acc += (end - prev) * seg.rate;
    if (t <= seg.until) break;
    prev = seg.until;
  }
  return acc;
}
// Beat cutting: cut times on the musical grid (bpm, subdivision per beat).
export function beatCutTimes(bpm = 120, duration = 15, { subdivision = 1, offset = 0 } = {}) {
  const step = 60 / bpm / subdivision, out = [];
  for (let t = offset; t < duration; t += step) out.push(+t.toFixed(4));
  return out;
}
// Dynamism QA metrics from per-frame diffs (0..1) + cut times.
// Gate: frozenPct high or motionEnergy flat/low => reject the short.
export function dynamismQA(frameDiffs, { duration = 15, cutTimes = [], frozenBelow = 0.004 } = {}) {
  const n = frameDiffs.length || 1;
  const motionEnergy = frameDiffs.reduce((a, b) => a + b, 0) / n;
  const frozenPct = 100 * frameDiffs.filter(d => d < frozenBelow).length / n;
  let jerk = 0;
  for (let i = 2; i < frameDiffs.length; i++)
    jerk += Math.abs(frameDiffs[i] - 2 * frameDiffs[i - 1] + frameDiffs[i - 2]);
  jerk = frameDiffs.length > 2 ? jerk / (frameDiffs.length - 2) : 0;
  const cutRate = duration > 0 ? cutTimes.length / duration * 60 : 0;
  return { motionEnergy: +motionEnergy.toFixed(5), frozenPct: +frozenPct.toFixed(2),
    jerk: +jerk.toFixed(5), cutRatePerMin: +cutRate.toFixed(2),
    pass: frozenPct < 25 && motionEnergy > 0.01 };
}
