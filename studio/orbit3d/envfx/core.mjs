// AION ORBIT envfx — pure, deterministic core (no THREE dependency).
// Same seed + same t => same frame, on every machine. Scrub-safe.

export function mulberry32(seed) {
  let a = (seed >>> 0) || 1;
  return function next() {
    a |= 0; a = (a + 0x6D2B79F5) | 0;
    let t = Math.imul(a ^ (a >>> 15), 1 | a);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}
export const hashSeed = (str) => {
  let h = 2166136261;
  for (const ch of String(str)) { h ^= ch.codePointAt(0); h = Math.imul(h, 16777619); }
  return h >>> 0;
};
export const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
export const lerp = (a, b, k) => a + (b - a) * k;
export const smooth = (k) => { k = clamp(k, 0, 1); return k * k * (3 - 2 * k); };

// Value noise + fbm, seeded by integer lattice hash (deterministic).
function lattice(ix, iz, seed) {
  let h = Math.imul(ix, 374761393) + Math.imul(iz, 668265263) + Math.imul(seed | 0, 1442695041);
  h = Math.imul(h ^ (h >>> 13), 1274126177);
  return ((h ^ (h >>> 16)) >>> 0) / 4294967295;
}
export function valueNoise(x, z, seed = 1) {
  const ix = Math.floor(x), iz = Math.floor(z), fx = x - ix, fz = z - iz;
  const sx = fx * fx * (3 - 2 * fx), sz = fz * fz * (3 - 2 * fz);
  return lerp(
    lerp(lattice(ix, iz, seed), lattice(ix + 1, iz, seed), sx),
    lerp(lattice(ix, iz + 1, seed), lattice(ix + 1, iz + 1, seed), sx), sz);
}
export function fbm(x, z, seed = 1, octaves = 4) {
  let v = 0, amp = 0.5, f = 1, norm = 0;
  for (let i = 0; i < octaves; i++) { v += amp * valueNoise(x * f, z * f, seed + i * 101); norm += amp; amp *= 0.5; f *= 2.03; }
  return v / norm; // 0..1
}

// Terrain height: flat stage in the middle (actors), hills + rim outside,
// edge falls away like a little planet cap. Pure => scatter sits exactly on it.
export function terrainHeight(planet, x, z) {
  const r = Math.hypot(x, z);
  const stage = smooth((r - 2.1) / 2.4);                 // 0 on stage, 1 outside
  const hills = (fbm(x * planet.terrain.freq, z * planet.terrain.freq, planet.seed) - 0.5)
    * 2 * planet.terrain.amp * stage;
  const rim = Math.pow(smooth((r - 4.6) / 2.2), 2) * planet.terrain.rim
    * (1 - smooth((r - 6.1) / 1.5)); // rim hills, then the cap falls away
  const fall = -Math.pow(smooth((r - 6.2) / 1.5), 2) * 3.2;
  const crater = planet.terrain.crater
    ? -Math.exp(-((x - planet.terrain.crater[0]) ** 2 + (z - planet.terrain.crater[1]) ** 2) / 1.4) * 0.55 : 0;
  return hills + rim + fall + crater * stage;
}

// Deterministic scatter placements (ring outside the stage, min spacing by
// rejection on the seeded stream — identical for a given seed/count).
export function scatterPoints(seed, count, { rMin = 2.5, rMax = 6.1, squashZ = 0.82 } = {}) {
  const rnd = mulberry32(seed), pts = [];
  let guard = count * 40;
  while (pts.length < count && guard-- > 0) {
    const a = rnd() * Math.PI * 2, r = rMin + Math.pow(rnd(), 0.72) * (rMax - rMin);
    const x = Math.cos(a) * r, z = Math.sin(a) * r * squashZ - 0.4;
    if (pts.some((p) => (p.x - x) ** 2 + (p.z - z) ** 2 < 0.16)) continue;
    pts.push({ x, z, rot: rnd() * Math.PI * 2, scale: 0.65 + rnd() * 0.9, variant: Math.floor(rnd() * 4) });
  }
  return pts;
}

export const hexToRgb = (hex) => [((hex >> 16) & 255) / 255, ((hex >> 8) & 255) / 255, (hex & 255) / 255];
export function lerpHex(a, b, k) {
  const A = hexToRgb(a), B = hexToRgb(b);
  const c = A.map((v, i) => Math.round(clamp(lerp(v, B[i], k), 0, 1) * 255));
  return (c[0] << 16) | (c[1] << 8) | c[2];
}

// ---------------------------------------------------------------- planets
// palette: sky[zenith,horizon,nebulaA,nebulaB] ground[low,high,accent]
// surface: jelly | mirror | water | cheese ; weather default; inhabitants kinds
export const PLANETS = {
  gelatina: {
    id: 'gelatina', name: 'Pianeta Gelatina', ep: 1, seed: 1101, rule: 'il suolo rimbalza',
    sky: [0x1b0b45, 0x6d1b7a, 0xff4fa3, 0x35c4ff], fog: 0x3a1160, fogNear: 13, fogFar: 34,
    ground: [0xb81e6e, 0xff5fa8, 0xffc91f], surface: 'jelly', surfaceColor: 0xff7ac0,
    terrain: { amp: 0.55, freq: 0.34, rim: 0.9, crater: null },
    scatter: { crystals: 0x35c4ff, rocks: 0x9b5cff, veg: 0xff8ac2, vegKind: 'mushroom' },
    props: ['eyeHill', 'jellyArch', 'bouncePad'], inhabitants: ['jellyBlob', 'alien', 'jellyBlob'],
    weather: 'sparkle', lightRig: 'candyDusk', practicals: [0xff4fa3, 0x35c4ff],
  },
  specchio: {
    id: 'specchio', name: 'Pianeta Specchio', ep: 2, seed: 2202, rule: 'tutto si muove al contrario',
    sky: [0x061a33, 0x1d5f7a, 0x35e0ff, 0xbfe9ff], fog: 0x14425e, fogNear: 12, fogFar: 32,
    ground: [0x2b6f8e, 0x9fd8ef, 0xffffff], surface: 'mirror', surfaceColor: 0xcfefff,
    terrain: { amp: 0.34, freq: 0.28, rim: 1.25, crater: [3.4, -2.6] },
    scatter: { crystals: 0xdff6ff, rocks: 0x5f93b8, veg: 0x35e0ff, vegKind: 'shardTree' },
    props: ['mirrorMonoliths', 'mirrorArch', 'prism'], inhabitants: ['mirrorTwin', 'alien', 'mirrorTwin'],
    weather: 'snow', lightRig: 'mirrorNoon', practicals: [0x35e0ff, 0xffffff],
  },
  bolle: {
    id: 'bolle', name: 'Pianeta Bolle', ep: 6, seed: 6606, rule: 'tutto vive dentro bolle',
    sky: [0x04263b, 0x0e6e8c, 0x35e0c8, 0xff8ac2], fog: 0x0a4a66, fogNear: 11, fogFar: 30,
    ground: [0x0e5f74, 0x2fb8a6, 0xffe9a8], surface: 'water', surfaceColor: 0x35c4e0,
    terrain: { amp: 0.42, freq: 0.4, rim: 0.7, crater: [-3.2, -2.2] },
    scatter: { crystals: 0x8ff3ff, rocks: 0x1d7a8c, veg: 0x2fb8a6, vegKind: 'coral' },
    props: ['bubbleDomes', 'bubbleArch', 'pearl'], inhabitants: ['bubbleFish', 'alien', 'bubbleFish'],
    weather: 'bubbles', lightRig: 'lagoon', practicals: [0x35e0c8, 0xff8ac2],
  },
  formaggio: {
    id: 'formaggio', name: 'Pianeta Formaggio', ep: 9, seed: 9909, rule: 'topi giganti astronauti',
    sky: [0x2b1408, 0x8c4a12, 0xffb03a, 0xff5f45], fog: 0x5e3410, fogNear: 12, fogFar: 32,
    ground: [0xc47f16, 0xffc93a, 0xfff2c8], surface: 'cheese', surfaceColor: 0xffd75e,
    terrain: { amp: 0.6, freq: 0.46, rim: 1.0, crater: [2.8, -3.0] },
    scatter: { crystals: 0xffe9a8, rocks: 0xa85f1d, veg: 0xff8a3a, vegKind: 'cheeseWedge' },
    props: ['cheeseHoles', 'cheeseArch', 'crackerTower'], inhabitants: ['cheeseMouse', 'alien', 'cheeseMouse'],
    weather: 'embers', lightRig: 'goldenHour', practicals: [0xffb03a, 0xff5f45],
  },
};
export const planetById = (id) => {
  const p = PLANETS[id];
  if (!p) throw new Error(`unknown planet: ${id} (have: ${Object.keys(PLANETS).join(', ')})`);
  return p;
};

export const EFFECTS = ['teleportSpiral', 'particles', 'trail', 'impactRing', 'shockwave',
  'dust', 'sparks', 'bubbles', 'confetti', 'speedLines', 'glow', 'rain', 'snow', 'embers', 'sparkle'];
export const WEATHERS = ['none', 'rain', 'snow', 'embers', 'bubbles', 'sparkle'];
export const LIGHT_RIGS = ['candyDusk', 'mirrorNoon', 'lagoon', 'goldenHour', 'night', 'teleportFlash'];
