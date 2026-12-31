// Effects library. Every effect: { group, update(t, strength) } where t is
// absolute seconds — positions are a pure function of t (scrub / re-render
// safe, no accumulated state). Strength 0..1 fades/scales the effect.
import { mulberry32, clamp } from './core.mjs';
import { glowSprite } from './sky.mjs';

function points(THREE, n, mat) {
  const pos = new Float32Array(n * 3);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const p = new THREE.Points(geo, mat); p.frustumCulled = false;
  return { p, pos, geo };
}
const pmat = (THREE, color, size, opacity = 0.95) => new THREE.PointsMaterial({
  color, size, transparent: true, opacity, depthWrite: false, blending: THREE.AdditiveBlending });

// --- teleport spiral: rising rings + helix particles + light beam -------
export function teleportSpiral(THREE, { colors = [0x35e0ff, 0xff4fa3, 0xffc91f, 0x9b5cff], height = 3.2 } = {}) {
  const group = new THREE.Group(); group.name = 'fx:teleportSpiral';
  const rings = colors.map((c, i) => {
    const r = new THREE.Mesh(new THREE.TorusGeometry(0.95, 0.05, 10, 56),
      new THREE.MeshBasicMaterial({ color: c, transparent: true, opacity: 0 }));
    r.rotation.x = Math.PI / 2; group.add(r); return r;
  });
  const beam = new THREE.Mesh(new THREE.CylinderGeometry(0.55, 1.05, height, 24, 1, true),
    new THREE.MeshBasicMaterial({ color: 0xaef3ff, transparent: true, opacity: 0,
      side: THREE.DoubleSide, depthWrite: false, blending: THREE.AdditiveBlending }));
  beam.position.y = height / 2 - 0.6; group.add(beam);
  const rnd = mulberry32(4242), N = 460, seeds = Array.from({ length: N }, () => [rnd() * 6.283, 0.25 + rnd() * 0.95, rnd()]);
  const { p, pos, geo } = points(THREE, N, pmat(THREE, 0xaef3ff, 0.075));
  group.add(p); group.add(glowSprite(THREE, 0x35e0ff, 3.4, [0, 1.1, 0], 0.35));
  return { group, update(t, s = 1) {
    rings.forEach((r, i) => { const k = (t * 0.9 + i / rings.length) % 1;
      r.position.y = -0.6 + k * height; r.scale.setScalar((0.55 + k * 0.8) * (0.4 + 0.6 * s));
      r.material.opacity = s * Math.sin(k * Math.PI) * 0.95; r.rotation.z = t * 2.4 + i; });
    beam.material.opacity = s * 0.08; beam.rotation.y = t * 3;
    p.material.opacity = s * 0.95;
    seeds.forEach(([a0, rad, ph], i) => { const k = (t * 0.75 + ph) % 1, a = a0 + t * 7 + k * 5.2;
      const rr = rad * (1.18 - k * 0.52) * (0.4 + 0.6 * s);
      pos.set([Math.cos(a) * rr, -0.7 + k * (height + 0.5), Math.sin(a) * rr], i * 3); });
    geo.attributes.position.needsUpdate = true;
  } };
}

// --- generic particle burst / ambient motes ------------------------------
export function particles(THREE, { count = 260, color = 0xffe9a8, size = 0.055, spread = 5.5, height = 5, seed = 7 } = {}) {
  const rnd = mulberry32(seed);
  const seeds = Array.from({ length: count }, () => [(rnd() - 0.5) * spread * 2, rnd() * height, (rnd() - 0.5) * spread, rnd() * 6.28]);
  const { p, pos, geo } = points(THREE, count, pmat(THREE, color, size, 0.85));
  const group = new THREE.Group(); group.name = 'fx:particles'; group.add(p);
  return { group, update(t, s = 1) { p.material.opacity = 0.85 * s;
    seeds.forEach(([x, y, z, ph], i) =>
      pos.set([x + Math.sin(t * 0.7 + ph) * 0.35, y + Math.sin(t * 0.9 + ph * 2) * 0.3, z], i * 3));
    geo.attributes.position.needsUpdate = true; } };
}

// --- motion trail: fading ribbon of points along a helix / path fn -------
export function trail(THREE, { color = 0x35e0ff, length = 90, path } = {}) {
  const { p, pos, geo } = points(THREE, length, pmat(THREE, color, 0.11, 0.8));
  const group = new THREE.Group(); group.name = 'fx:trail'; group.add(p);
  const fn = path || ((t) => [Math.sin(t * 2.2) * 1.6, 1.4 + Math.sin(t * 3.1) * 0.7, Math.cos(t * 1.7) * 0.8]);
  return { group, update(t, s = 1) { p.material.opacity = 0.8 * s;
    for (let i = 0; i < length; i++) pos.set(fn(t - i * 0.022), i * 3);
    geo.attributes.position.needsUpdate = true; } };
}

// --- impact rings + shockwave dome ---------------------------------------
export function impactRing(THREE, { color = 0xffffff, period = 1.15, maxR = 2.6 } = {}) {
  const group = new THREE.Group(); group.name = 'fx:impactRing';
  const rings = [0, 1, 2].map((i) => {
    const r = new THREE.Mesh(new THREE.RingGeometry(0.86, 1, 48),
      new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, side: THREE.DoubleSide, depthWrite: false }));
    r.rotation.x = -Math.PI / 2; r.position.y = 0.05 + i * 0.012; group.add(r); return r;
  });
  return { group, update(t, s = 1) { rings.forEach((r, i) => {
    const k = ((t / period) + i / 3) % 1;
    r.scale.setScalar(0.3 + k * maxR); r.material.opacity = s * (1 - k) * 0.85; }); } };
}
export function shockwave(THREE, { color = 0xaef3ff, period = 1.4, maxR = 3.4 } = {}) {
  const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 20),
    new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, side: THREE.BackSide,
      depthWrite: false, blending: THREE.AdditiveBlending }));
  const group = new THREE.Group(); group.name = 'fx:shockwave'; group.add(dome);
  return { group, update(t, s = 1) { const k = (t / period) % 1;
    dome.scale.setScalar(0.4 + k * maxR); dome.material.opacity = s * Math.pow(1 - k, 1.6) * 0.4; } };
}

// --- dust puffs (sprites), sparks (ballistic), bubbles (rising) ----------
export function dust(THREE, { count = 26, color = 0xffe9d0, seed = 11 } = {}) {
  const group = new THREE.Group(); group.name = 'fx:dust';
  const rnd = mulberry32(seed);
  const puffs = Array.from({ length: count }, () => {
    const sp = glowSprite(THREE, color, 0.7, [0, 0, 0], 0.3); group.add(sp);
    return { sp, a: rnd() * 6.28, ph: rnd(), sp2: 0.7 + rnd() * 0.8 };
  });
  return { group, update(t, s = 1) { puffs.forEach(({ sp, a, ph, sp2 }) => {
    const k = (t * 0.55 * sp2 + ph) % 1, r = 0.4 + k * 2.1;
    sp.position.set(Math.cos(a) * r, 0.18 + k * 0.75, Math.sin(a) * r * 0.8);
    const sc = (0.5 + k * 1.5) * s; sp.scale.set(sc, sc * 0.72, 1);
    sp.material.opacity = s * (1 - k) * 0.34; }); } };
}
export function sparks(THREE, { count = 180, color = 0xffc91f, seed = 13, period = 0.9 } = {}) {
  const rnd = mulberry32(seed);
  const seeds = Array.from({ length: count }, () => {
    const a = rnd() * 6.28, v = 1.6 + rnd() * 2.6;
    return [Math.cos(a) * v, 2 + rnd() * 2.8, Math.sin(a) * v, rnd() * period];
  });
  const { p, pos, geo } = points(THREE, count, pmat(THREE, color, 0.07));
  const group = new THREE.Group(); group.name = 'fx:sparks'; group.add(p);
  return { group, update(t, s = 1) { p.material.opacity = 0.95 * s;
    seeds.forEach(([vx, vy, vz, off], i) => { const lt = (t + off) % period;
      pos.set([vx * lt, Math.max(0.03, vy * lt - 4.4 * lt * lt), vz * lt], i * 3); });
    geo.attributes.position.needsUpdate = true; } };
}
export function bubbles(THREE, { count = 34, seed = 17, spread = 4.6 } = {}) {
  const group = new THREE.Group(); group.name = 'fx:bubbles';
  const rnd = mulberry32(seed);
  const mat = new THREE.MeshPhysicalMaterial({ color: 0xcdf6ff, transparent: true, opacity: 0.34,
    roughness: 0.03, clearcoat: 1, depthWrite: false });
  const items = Array.from({ length: count }, () => {
    const r = 0.09 + rnd() * 0.3;
    const m = new THREE.Mesh(new THREE.SphereGeometry(r, 18, 12), mat); group.add(m);
    return { m, x: (rnd() - 0.5) * spread * 2, z: (rnd() - 0.5) * spread - 0.4, ph: rnd(), v: 0.35 + rnd() * 0.55 };
  });
  return { group, update(t, s = 1) { mat.opacity = 0.34 * s; items.forEach(({ m, x, z, ph, v }) => {
    const k = (t * v * 0.22 + ph) % 1;
    m.position.set(x + Math.sin(t * 1.8 + ph * 9) * 0.22, 0.25 + k * 5.2, z);
    const w = 1 + Math.sin(t * 4 + ph * 12) * 0.08; m.scale.set(w, 2 - w, w); }); } };
}

// --- confetti (instanced, tumbling) --------------------------------------
export function confetti(THREE, { count = 220, seed = 19, colors = [0xff4fa3, 0x35c4ff, 0xffc91f, 0x51e07a, 0x9b5cff] } = {}) {
  const rnd = mulberry32(seed);
  const im = new THREE.InstancedMesh(new THREE.PlaneGeometry(0.13, 0.2),
    new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }), count);
  im.frustumCulled = false;
  const seeds = Array.from({ length: count }, (_, i) => {
    im.setColorAt(i, new THREE.Color(colors[i % colors.length]));
    return { x: (rnd() - 0.5) * 8, z: (rnd() - 0.5) * 4.5, ph: rnd(), v: 0.5 + rnd() * 0.7, rot: rnd() * 6.28 };
  });
  if (im.instanceColor) im.instanceColor.needsUpdate = true;
  const group = new THREE.Group(); group.name = 'fx:confetti'; group.add(im);
  const d = new THREE.Object3D();
  return { group, update(t, s = 1) { im.visible = s > 0.02; seeds.forEach((sd, i) => {
    const k = (t * sd.v * 0.16 + sd.ph) % 1;
    d.position.set(sd.x + Math.sin(t * 2 + sd.rot) * 0.4, 5.6 - k * 5.6, sd.z);
    d.rotation.set(t * 3.1 + sd.rot, t * 2.3 + sd.rot * 2, sd.rot);
    d.scale.setScalar(Math.max(0.001, s)); d.updateMatrix(); im.setMatrixAt(i, d.matrix); });
    im.instanceMatrix.needsUpdate = true; } };
}

// --- speed lines (radial streaks around a centre) -------------------------
export function speedLines(THREE, { count = 64, color = 0xffffff, seed = 23 } = {}) {
  const rnd = mulberry32(seed);
  const pos = new Float32Array(count * 6);
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  const lines = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({
    color, transparent: true, opacity: 0.75, depthWrite: false }));
  lines.frustumCulled = false;
  const seeds = Array.from({ length: count }, () => [rnd() * 6.28, 1.5 + rnd() * 2.6, (rnd() - 0.5) * 3.4, rnd()]);
  const group = new THREE.Group(); group.name = 'fx:speedLines'; group.add(lines);
  return { group, update(t, s = 1) { lines.material.opacity = 0.75 * s;
    seeds.forEach(([a, r, y, ph], i) => { const rr = r + ((t * 2.4 + ph) % 1) * 1.6;
      const x = Math.cos(a), yy = Math.sin(a);
      pos.set([x * rr, 1.6 + yy * rr * 0.62 + y * 0.2, -1.2, x * (rr + 0.85), 1.6 + yy * (rr + 0.85) * 0.62 + y * 0.2, -1.2], i * 6); });
    geo.attributes.position.needsUpdate = true; } };
}

// --- weather: rain (streaks) / snow (drift) / embers (rise) / sparkle ---
export function weather(THREE, kind, { count = 420, seed = 29 } = {}) {
  if (kind === 'bubbles') return bubbles(THREE, { count: 40, seed });
  if (kind === 'sparkle') return particles(THREE, { count: 300, seed, color: 0xffe9a8 });
  const group = new THREE.Group(); group.name = `fx:weather:${kind}`;
  const rnd = mulberry32(seed);
  const seeds = Array.from({ length: count }, () =>
    [(rnd() - 0.5) * 13, rnd() * 7, (rnd() - 0.5) * 8 - 0.5, rnd()]);
  if (kind === 'rain') {
    const pos = new Float32Array(count * 6);
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.BufferAttribute(pos, 3));
    const lines = new THREE.LineSegments(geo, new THREE.LineBasicMaterial({
      color: 0xaedcff, transparent: true, opacity: 0.55, depthWrite: false }));
    lines.frustumCulled = false; group.add(lines);
    return { group, update(t, s = 1) { lines.material.opacity = 0.55 * s;
      seeds.forEach(([x, y, z, ph], i) => { const yy = 7 - ((t * 6.5 + ph * 7) % 7);
        pos.set([x + yy * 0.06, yy, z, x + yy * 0.06 - 0.05, yy - 0.42, z], i * 6); });
      geo.attributes.position.needsUpdate = true; } };
  }
  const isSnow = kind === 'snow';
  const { p, pos, geo } = points(THREE, count,
    pmat(THREE, isSnow ? 0xffffff : 0xff9a3a, isSnow ? 0.085 : 0.07, 0.9));
  if (isSnow) p.material.blending = THREE.NormalBlending;
  group.add(p);
  return { group, update(t, s = 1) { p.material.opacity = 0.9 * s;
    seeds.forEach(([x, y, z, ph], i) => {
      const yy = isSnow ? 7 - ((t * (0.55 + ph * 0.5) + ph * 7) % 7)
        : (t * (0.8 + ph) + ph * 7) % 6.4; // embers rise
      pos.set([x + Math.sin(t * (isSnow ? 1.1 : 2.2) + ph * 11) * (isSnow ? 0.45 : 0.3), yy, z], i * 3); });
    geo.attributes.position.needsUpdate = true; } };
}

export const EFFECT_BUILDERS = {
  teleportSpiral, particles, trail, impactRing, shockwave, dust, sparks,
  bubbles, confetti, speedLines,
  glow: (THREE, o = {}) => { const g = new THREE.Group(); g.name = 'fx:glow';
    const sp = glowSprite(THREE, o.color ?? 0xffe9a8, o.scale ?? 3, [0, 1.2, 0], 0.45); g.add(sp);
    return { group: g, update(t, s = 1) { const sc = (o.scale ?? 3) * (1 + Math.sin(t * 3) * 0.12) * s;
      sp.scale.set(sc, sc, 1); sp.material.opacity = 0.45 * clamp(s, 0, 1); } }; },
  rain: (THREE, o) => weather(THREE, 'rain', o),
  snow: (THREE, o) => weather(THREE, 'snow', o),
  embers: (THREE, o) => weather(THREE, 'embers', o),
  sparkle: (THREE, o) => weather(THREE, 'sparkle', o),
};
export function buildEffect(THREE, name, opts) {
  const b = EFFECT_BUILDERS[name];
  if (!b) throw new Error(`unknown effect: ${name} (have: ${Object.keys(EFFECT_BUILDERS).join(', ')})`);
  return b(THREE, opts);
}
