// Graphic/aesthetic tools: toon/cel + outlines, grading/LUT presets,
// palette harmony, grain/vignette/glow post stack, composition QA,
// title/thumbnail design. Post stack is dependency-free (no EffectComposer):
// scene -> RT, bright-pass blur -> RT, composite shader -> screen.
import { clamp, lerp, hexToRgb } from './core.mjs';

// ---- palette harmony ----------------------------------------------------
export function hexToHsl(hex) {
  const [r, g, b] = hexToRgb(hex), mx = Math.max(r, g, b), mn = Math.min(r, g, b);
  const l = (mx + mn) / 2, d = mx - mn;
  if (!d) return [0, 0, l];
  const s = l > 0.5 ? d / (2 - mx - mn) : d / (mx + mn);
  const h = (mx === r ? ((g - b) / d + (g < b ? 6 : 0)) : mx === g ? (b - r) / d + 2 : (r - g) / d + 4) / 6;
  return [h, s, l];
}
export function hslToHex(h, s, l) {
  h = ((h % 1) + 1) % 1;
  const f = (n) => { const k = (n + h * 12) % 12, a = s * Math.min(l, 1 - l);
    return Math.round(255 * (l - a * Math.max(-1, Math.min(k - 3, 9 - k, 1)))); };
  return (f(0) << 16) | (f(8) << 8) | f(4);
}
export function paletteHarmony(planet) {
  const [h, s, l] = hexToHsl(planet.ground[1]);
  return {
    base: planet.ground[1],
    complementary: hslToHex(h + 0.5, Math.min(1, s), l),
    triadic: [hslToHex(h + 1 / 3, s, l), hslToHex(h + 2 / 3, s, l)],
    analogous: [hslToHex(h - 1 / 12, s, l), hslToHex(h + 1 / 12, s, l)],
    accentOnGround: contrastRatio(planet.ground[2], planet.ground[0]),
    skyGroundHueGap: Math.abs(hexToHsl(planet.sky[1])[0] - h),
  };
}
export function contrastRatio(a, b) {
  const lum = (hex) => hexToRgb(hex).map((v) => v <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4)
    .reduce((acc, v, i) => acc + v * [0.2126, 0.7152, 0.0722][i], 0);
  const [x, y] = [lum(a), lum(b)].sort((p, q) => q - p);
  return (x + 0.05) / (y + 0.05);
}

// ---- toon / cel shading + outline pass ----------------------------------
export function toonGradientMap(THREE, steps = 4) {
  const data = new Uint8Array(steps);
  for (let i = 0; i < steps; i++) data[i] = Math.round(255 * (0.32 + 0.68 * (i / (steps - 1))));
  const tex = new THREE.DataTexture(data, steps, 1, THREE.RedFormat);
  tex.minFilter = tex.magFilter = THREE.NearestFilter; tex.needsUpdate = true;
  return tex;
}
// Convert standard materials in-place to MeshToonMaterial (keeps colour /
// emissive / vertex colours). Shader/basic/transparent-glass are skipped.
export function applyToonShading(THREE, root, { steps = 4 } = {}) {
  const gradientMap = toonGradientMap(THREE, steps);
  let converted = 0;
  root.traverse((o) => {
    if (!o.isMesh || !o.material || !o.material.isMeshStandardMaterial) return;
    if (o.material.transparent && o.material.opacity < 0.6) return; // glass / bubbles
    const m = o.material;
    o.material = new THREE.MeshToonMaterial({ color: m.color, emissive: m.emissive,
      emissiveIntensity: m.emissiveIntensity, vertexColors: m.vertexColors, gradientMap,
      transparent: m.transparent, opacity: m.opacity });
    converted++;
  });
  return converted;
}
// Inverted-hull outlines (rubber-hose ink line). Returns handle to toggle.
export function applyOutlines(THREE, root, { width = 0.035, color = 0x1a0b2e, maxRadius = 3.2 } = {}) {
  const outlines = [];
  const targets = [];
  root.traverse((o) => { if (o.isMesh && !o.userData.noOutline) targets.push(o); });
  for (const o of targets) {
    if (!o.geometry || !o.material || o.material.transparent) continue;
    if (o.isInstancedMesh) continue; // scatter stays clean; heroes get ink
    const pa = o.geometry.attributes?.position;
    if (pa && ![0, pa.count >> 1, pa.count - 1].every((i) => Number.isFinite(pa.getX(i)) && Number.isFinite(pa.getY(i)))) continue;
    o.geometry.computeBoundingSphere?.();
    const r = o.geometry.boundingSphere ? o.geometry.boundingSphere.radius : 1;
    if (!Number.isFinite(r)) { continue; }
    if (r > maxRadius || r < 0.05) continue; // skip terrain/sky/eyes-dots
    const hull = new THREE.Mesh(o.geometry, new THREE.MeshBasicMaterial({
      color, side: THREE.BackSide }));
    const k = 1 + width / Math.max(r, 0.18);
    hull.scale.setScalar(k); hull.name = 'outline'; hull.userData.noOutline = true;
    o.add(hull); outlines.push(hull);
  }
  return { outlines, setVisible(v) { outlines.forEach((h) => { h.visible = v; }); } };
}

// ---- grading / LUT presets ----------------------------------------------
// Polynomial "LUT" per preset: lift/gamma/gain + saturation + temp/tint +
// split-tone shadows/highlights. Deterministic, no .cube files to ship.
export const GRADE_PRESETS = {
  none:        { lift: 0, gamma: 1, gain: 1, sat: 1, temp: 0, tint: 0, shadow: 0x000000, high: 0xffffff, split: 0 },
  candyPop:    { lift: 0.02, gamma: 0.96, gain: 1.08, sat: 1.32, temp: 0.04, tint: 0.03, shadow: 0x3a1160, high: 0xffe9f6, split: 0.16 },
  mirrorIce:   { lift: 0.03, gamma: 1.02, gain: 1.04, sat: 0.88, temp: -0.14, tint: -0.02, shadow: 0x0a2e4a, high: 0xeaf7ff, split: 0.2 },
  lagoonTeal:  { lift: 0.01, gamma: 0.98, gain: 1.06, sat: 1.18, temp: -0.05, tint: -0.06, shadow: 0x04263b, high: 0xd8fff2, split: 0.18 },
  goldenCheese:{ lift: 0.02, gamma: 0.97, gain: 1.1, sat: 1.22, temp: 0.16, tint: 0.02, shadow: 0x4a2408, high: 0xfff2c8, split: 0.18 },
  nightNeon:   { lift: -0.02, gamma: 1.06, gain: 1.12, sat: 1.4, temp: -0.06, tint: 0.08, shadow: 0x12082e, high: 0xaef3ff, split: 0.24 },
  retroRubber: { lift: 0.06, gamma: 1.04, gain: 0.96, sat: 0.82, temp: 0.1, tint: 0.04, shadow: 0x2e1a12, high: 0xfff4d8, split: 0.22 },
};
export const PLANET_GRADE = { gelatina: 'candyPop', specchio: 'mirrorIce', bolle: 'lagoonTeal', formaggio: 'goldenCheese' };

const POST_VERT = `varying vec2 vUv; void main(){ vUv=uv; gl_Position=vec4(position.xy,0.0,1.0); }`;
const BRIGHT_FRAG = `varying vec2 vUv; uniform sampler2D uTex; uniform vec2 uTexel;
  void main(){ vec3 c=vec3(0.0); float w=0.0;
    for(int x=-2;x<=2;x++) for(int y=-2;y<=2;y++){
      vec3 s=texture2D(uTex, vUv+vec2(float(x),float(y))*uTexel*2.2).rgb;
      float l=max(s.r,max(s.g,s.b)); float k=smoothstep(0.62,1.05,l);
      c+=s*k; w+=1.0; }
    gl_FragColor=vec4(c/w,1.0); }`;
const COMP_FRAG = `
  varying vec2 vUv; uniform sampler2D uTex; uniform sampler2D uBloom;
  uniform float uTime,uGrain,uVignette,uGlow,uSat,uLift,uGamma,uGain,uTemp,uTint,uSplit;
  uniform vec3 uShadow,uHigh;
  float hash(vec2 p){ return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453); }
  void main(){
    vec3 c=texture2D(uTex,vUv).rgb;
    c+=texture2D(uBloom,vUv).rgb*uGlow;                       // glow / bloom
    c=c*uGain+uLift; c=pow(max(c,0.0),vec3(uGamma));          // lift/gamma/gain
    float l=dot(c,vec3(0.2126,0.7152,0.0722));
    c=mix(vec3(l),c,uSat);                                    // saturation
    c.r+=uTemp*0.08; c.b-=uTemp*0.08; c.g+=uTint*0.05;        // temp / tint
    c=mix(c, c*mix(uShadow*2.2,uHigh,clamp(l,0.0,1.0)), uSplit); // split tone
    float d=distance(vUv,vec2(0.5));
    c*=1.0-uVignette*smoothstep(0.42,0.86,d);                 // vignette
    c+=(hash(vUv*vec2(1920.0,1080.0)+fract(uTime)*371.0)-0.5)*uGrain; // grain
    gl_FragColor=vec4(clamp(c,0.0,1.0),1.0);
  }`;

export function buildPostStack(THREE, renderer, width, height,
  { grade = 'candyPop', grain = 0.035, vignette = 0.42, glow = 0.85 } = {}) {
  const rt = new THREE.WebGLRenderTarget(width, height, { samples: 4 });
  const bloomRt = new THREE.WebGLRenderTarget(Math.max(2, width >> 2), Math.max(2, height >> 2));
  const quadScene = new THREE.Scene();
  const quadCam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), null);
  quadScene.add(quad);
  const brightMat = new THREE.ShaderMaterial({ vertexShader: POST_VERT, fragmentShader: BRIGHT_FRAG,
    uniforms: { uTex: { value: rt.texture }, uTexel: { value: new THREE.Vector2(1 / width, 1 / height) } },
    depthTest: false, depthWrite: false });
  const compMat = new THREE.ShaderMaterial({ vertexShader: POST_VERT, fragmentShader: COMP_FRAG,
    uniforms: { uTex: { value: rt.texture }, uBloom: { value: bloomRt.texture },
      uTime: { value: 0 }, uGrain: { value: grain }, uVignette: { value: vignette }, uGlow: { value: glow },
      uSat: { value: 1 }, uLift: { value: 0 }, uGamma: { value: 1 }, uGain: { value: 1 },
      uTemp: { value: 0 }, uTint: { value: 0 }, uSplit: { value: 0 },
      uShadow: { value: new THREE.Color(0) }, uHigh: { value: new THREE.Color(0xffffff) } },
    depthTest: false, depthWrite: false });
  function setGrade(name) {
    const g = GRADE_PRESETS[name];
    if (!g) throw new Error(`unknown grade: ${name} (have: ${Object.keys(GRADE_PRESETS).join(', ')})`);
    const u = compMat.uniforms;
    u.uSat.value = g.sat; u.uLift.value = g.lift; u.uGamma.value = g.gamma; u.uGain.value = g.gain;
    u.uTemp.value = g.temp; u.uTint.value = g.tint; u.uSplit.value = g.split;
    u.uShadow.value.setHex(g.shadow); u.uHigh.value.setHex(g.high);
    return name;
  }
  setGrade(grade);
  return { setGrade, uniforms: compMat.uniforms,
    setSize(w, h) { rt.setSize(w, h); bloomRt.setSize(Math.max(2, w >> 2), Math.max(2, h >> 2));
      brightMat.uniforms.uTexel.value.set(1 / w, 1 / h); },
    render(scene, camera, t = 0) {
      compMat.uniforms.uTime.value = t;
      renderer.setRenderTarget(rt); renderer.render(scene, camera);
      quad.material = brightMat;
      renderer.setRenderTarget(bloomRt); renderer.render(quadScene, quadCam);
      quad.material = compMat;
      renderer.setRenderTarget(null); renderer.render(quadScene, quadCam);
    } };
}

// ---- composition QA (rule of thirds / safe zones, 9:16 aware) -----------
export const SAFE_ZONES = { // fractions of frame; platform UI eats these
  top: 0.09, bottom: 0.16, left: 0.05, right: 0.14, // right = action rail
};
export function thirdsPoints() {
  return [1 / 3, 2 / 3].flatMap((x) => [1 / 3, 2 / 3].map((y) => ({ x, y })));
}
// points: [{x,y,label}] in 0..1 frame space (y down). Score 0..100.
export function compositionQA(points, safe = SAFE_ZONES) {
  const issues = []; let score = 100;
  for (const p of points) {
    if (p.x < safe.left || p.x > 1 - safe.right || p.y < safe.top || p.y > 1 - safe.bottom) {
      issues.push(`${p.label || 'subject'} outside safe zone (${p.x.toFixed(2)},${p.y.toFixed(2)})`); score -= 18;
    }
    const d = Math.min(...thirdsPoints().map((q) => Math.hypot(p.x - q.x, p.y - q.y)));
    if (d > 0.21) { issues.push(`${p.label || 'subject'} far from thirds (d=${d.toFixed(2)})`); score -= 8; }
  }
  if (points.length >= 2) {
    const xs = points.map((p) => p.x);
    if (Math.max(...xs) - Math.min(...xs) < 0.18) { issues.push('subjects clustered — no depth spread'); score -= 10; }
  }
  return { score: clamp(score, 0, 100), issues, thirds: thirdsPoints(), safe };
}
// Project world points through a camera into QA space.
export function projectToFrame(THREE, camera, worldPoints) {
  return worldPoints.map(({ pos, label }) => {
    const v = new THREE.Vector3(...pos).project(camera);
    return { x: (v.x + 1) / 2, y: (1 - v.y) / 2, label, behind: v.z > 1 };
  });
}

// ---- title / thumbnail design -------------------------------------------
export const THUMB_PRESETS = {
  vertical: { w: 720, h: 1280, titleSize: 0.105, titleY: 0.13 },
  landscape: { w: 1280, h: 720, titleSize: 0.115, titleY: 0.3 },
  square: { w: 1080, h: 1080, titleSize: 0.11, titleY: 0.14 },
};
const cssHex = (hex) => `#${hex.toString(16).padStart(6, '0')}`;
// Draws a bold cartoon thumbnail: planet gradient sky, ground cap, glow,
// outlined stacked title, episode badge. Character art is composited by the
// caller (render frame) — this lays out type/zones deterministically.
export function drawThumbnail(ctx, planet, { preset = 'vertical', title, epLabel } = {}) {
  const { w, h, titleSize, titleY } = THUMB_PRESETS[preset];
  ctx.canvas.width = w; ctx.canvas.height = h;
  const sky = ctx.createLinearGradient(0, 0, 0, h);
  sky.addColorStop(0, cssHex(planet.sky[0])); sky.addColorStop(0.62, cssHex(planet.sky[1]));
  sky.addColorStop(1, cssHex(planet.ground[0]));
  ctx.fillStyle = sky; ctx.fillRect(0, 0, w, h);
  // nebula blobs + stars (seeded by planet id length — stable per planet)
  let s = planet.seed;
  const rnd = () => { s = (Math.imul(s, 1664525) + 1013904223) >>> 0; return s / 4294967296; };
  for (const [c, x, y, r] of [[planet.sky[2], 0.22, 0.3, 0.42], [planet.sky[3], 0.82, 0.22, 0.36]]) {
    const g = ctx.createRadialGradient(w * x, h * y, 4, w * x, h * y, w * r);
    g.addColorStop(0, `${cssHex(c)}aa`); g.addColorStop(1, `${cssHex(c)}00`);
    ctx.fillStyle = g; ctx.fillRect(0, 0, w, h);
  }
  ctx.fillStyle = '#ffffff';
  for (let i = 0; i < 130; i++) { ctx.globalAlpha = 0.35 + rnd() * 0.65;
    ctx.beginPath(); ctx.arc(rnd() * w, rnd() * h * 0.72, 1 + rnd() * 2.2, 0, 7); ctx.fill(); }
  ctx.globalAlpha = 1;
  // ground cap
  ctx.fillStyle = cssHex(planet.ground[1]);
  ctx.beginPath(); ctx.ellipse(w / 2, h * 1.06, w * 0.78, h * 0.3, 0, 0, 7); ctx.fill();
  ctx.fillStyle = cssHex(planet.ground[2]);
  ctx.beginPath(); ctx.ellipse(w / 2, h * 0.86, w * 0.34, h * 0.045, 0, 0, 7); ctx.fill();
  // title: stacked words, heavy outline + offset shadow (readable at 10%)
  const words = (title || planet.name.toUpperCase()).split(/\s+/);
  const size = Math.round(w * titleSize);
  ctx.textAlign = 'center'; ctx.font = `900 ${size}px system-ui, sans-serif`;
  words.forEach((word, i) => {
    const y = h * titleY + i * size * 1.04;
    ctx.lineWidth = size * 0.22; ctx.strokeStyle = '#1a0b2e'; ctx.lineJoin = 'round';
    ctx.strokeText(word, w / 2 + size * 0.05, y + size * 0.07);
    ctx.fillStyle = i % 2 ? cssHex(planet.ground[2]) : '#ffffff';
    ctx.fillText(word, w / 2, y);
  });
  if (epLabel) { // episode badge, lower-left clear of the title block
    ctx.font = `800 ${Math.round(size * 0.42)}px system-ui, sans-serif`;
    const tw = ctx.measureText(epLabel).width + size * 0.5;
    ctx.fillStyle = cssHex(planet.sky[2]);
    ctx.beginPath(); ctx.roundRect(w * 0.06, h * 0.76, tw, size * 0.72, size * 0.36); ctx.fill();
    ctx.fillStyle = '#ffffff'; ctx.textAlign = 'left';
    ctx.fillText(epLabel, w * 0.06 + size * 0.25, h * 0.76 + size * 0.52);
  }
  return { w, h, safe: SAFE_ZONES, titleWords: words.length };
}
export { lerp };
