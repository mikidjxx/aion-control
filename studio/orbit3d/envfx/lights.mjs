// Lighting rigs: key / fill / rim + coloured practicals + soft shadows +
// fog + fake-volumetric cones + day/night/colour scripts (keyframed, lerped).
import { clamp, lerp, lerpHex, smooth } from './core.mjs';
import { glowSprite } from './sky.mjs';

// key: [color, intensity, pos]  fill/rim similar; hemi: [sky, ground, int]
export const RIGS = {
  candyDusk:   { hemi: [0xbfd9ff, 0xff7ac0, 0.78], key: [0xfff2d0, 2.4, [5, 9, 6]],
    fill: [0xff8ac2, 0.55, [-6, 3, 5]], rim: [0x35c4ff, 90, [-6, 4.5, -5]],
    exposure: 1.14, shadow: 2048, fogMul: 1 },
  mirrorNoon:  { hemi: [0xeaf7ff, 0x7ab8d8, 0.95], key: [0xffffff, 2.6, [4, 10, 5]],
    fill: [0xbfe9ff, 0.8, [-6, 4, 6]], rim: [0x35e0ff, 70, [-5, 5, -6]],
    exposure: 1.05, shadow: 2048, fogMul: 0.85 },
  lagoon:      { hemi: [0xbdf3ff, 0x1d7a8c, 0.95], key: [0xfff6d8, 2.5, [6, 8, 5]],
    fill: [0x35e0c8, 0.65, [-6, 3, 5]], rim: [0xff8ac2, 80, [-6, 4, -5]],
    exposure: 1.1, shadow: 2048, fogMul: 1.15 },
  goldenHour:  { hemi: [0xffe0b0, 0xa85f1d, 0.72], key: [0xffb03a, 2.45, [-7, 4.5, 5]],
    fill: [0xffd75e, 0.5, [6, 3, 6]], rim: [0xff5f45, 85, [5, 4, -6]],
    exposure: 1.0, shadow: 2048, fogMul: 1 },
  night:       { hemi: [0x4a5fa8, 0x1b0b45, 0.5], key: [0xaec6ff, 1.5, [-5, 9, 4]],
    fill: [0x5f7ad8, 0.35, [6, 3, 5]], rim: [0xffc91f, 95, [0, 5, -7]],
    exposure: 0.98, shadow: 1024, fogMul: 1.35 },
  teleportFlash:{ hemi: [0xd8f6ff, 0x9b5cff, 1.25], key: [0xffffff, 3.6, [0, 8, 7]],
    fill: [0x35e0ff, 1.1, [-6, 4, 5]], rim: [0xff4fa3, 130, [6, 4, -5]],
    exposure: 1.28, shadow: 2048, fogMul: 0.7 },
};

// Colour script: keyframes over episode time; sampleColorScript lerps them.
export const COLOR_SCRIPTS = {
  // arrival flash -> planet noon -> dusk twist -> teleport-out flash
  orbitDefault: [
    { t: 0, rig: 'teleportFlash' }, { t: 2.2, rig: 'candyDusk' },
    { t: 13.5, rig: 'goldenHour' }, { t: 16.2, rig: 'night' }, { t: 17.4, rig: 'teleportFlash' },
  ],
  dayNight: [
    { t: 0, rig: 'mirrorNoon' }, { t: 8, rig: 'goldenHour' },
    { t: 14, rig: 'night' }, { t: 20, rig: 'mirrorNoon' },
  ],
};
export function blendRigs(a, b, k) {
  k = clamp(k, 0, 1);
  const tri = (x, y) => [lerpHex(x[0], y[0], k), lerp(x[1], y[1], k),
    x[2] ? x[2].map((v, i) => lerp(v, y[2][i], k)) : undefined];
  return { hemi: [lerpHex(a.hemi[0], b.hemi[0], k), lerpHex(a.hemi[1], b.hemi[1], k), lerp(a.hemi[2], b.hemi[2], k)],
    key: tri(a.key, b.key), fill: tri(a.fill, b.fill), rim: tri(a.rim, b.rim),
    exposure: lerp(a.exposure, b.exposure, k), shadow: a.shadow, fogMul: lerp(a.fogMul, b.fogMul, k) };
}
export function sampleColorScript(script, t) {
  const frames = typeof script === 'string' ? COLOR_SCRIPTS[script] : script;
  if (!frames) throw new Error(`unknown color script: ${script}`);
  if (t <= frames[0].t) return RIGS[frames[0].rig];
  for (let i = 1; i < frames.length; i++) {
    if (t <= frames[i].t) {
      const span = frames[i].t - frames[i - 1].t || 1;
      return blendRigs(RIGS[frames[i - 1].rig], RIGS[frames[i].rig], smooth((t - frames[i - 1].t) / span));
    }
  }
  return RIGS[frames[frames.length - 1].rig];
}

// Fake volumetric cone (additive fresnel-ish falloff shader).
const CONE_VERT = `varying vec2 vUv; varying vec3 vN; varying vec3 vW;
  void main(){ vUv=uv; vN=normalize(normalMatrix*normal);
    vec4 w=modelMatrix*vec4(position,1.0); vW=w.xyz;
    gl_Position=projectionMatrix*viewMatrix*w; }`;
const CONE_FRAG = `varying vec2 vUv; varying vec3 vN; varying vec3 vW;
  uniform vec3 uColor; uniform float uStrength; uniform float uTime;
  void main(){ float axial=pow(vUv.y,1.7);
    float rim=abs(normalize(vN).z);
    float flicker=0.92+0.08*sin(uTime*7.0+vUv.y*9.0);
    gl_FragColor=vec4(uColor, axial*rim*uStrength*flicker); }`;
export function volumetricCone(THREE, color, { radius = 1.7, height = 5.2, strength = 0.34 } = {}) {
  const uniforms = { uColor: { value: new THREE.Color(color) },
    uStrength: { value: strength }, uTime: { value: 0 } };
  const m = new THREE.Mesh(new THREE.ConeGeometry(radius, height, 28, 1, true),
    new THREE.ShaderMaterial({ vertexShader: CONE_VERT, fragmentShader: CONE_FRAG, uniforms,
      transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending }));
  m.name = 'volumetricCone';
  return { group: m, uniforms, update(t, s = 1) { uniforms.uTime.value = t; uniforms.uStrength.value = strength * s; } };
}

// Build + apply a rig. Returns handles so a colour script can re-apply per frame.
export function buildLighting(THREE, scene, renderer, planet, rigName = planet.lightRig) {
  const group = new THREE.Group(); group.name = 'lighting'; scene.add(group);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap; // soft shadows
  renderer.toneMapping = THREE.ACESFilmicToneMapping;

  const hemi = new THREE.HemisphereLight(0xffffff, 0x444444, 1); group.add(hemi);
  const key = new THREE.DirectionalLight(0xffffff, 2.6); key.castShadow = true;
  key.shadow.bias = -0.0006; key.shadow.normalBias = 0.025; key.shadow.radius = 4;
  Object.assign(key.shadow.camera, { left: -8, right: 8, top: 10, bottom: -4, near: 1, far: 30 });
  group.add(key, key.target);
  const fill = new THREE.DirectionalLight(0xffffff, 0.6); group.add(fill);
  const rim = new THREE.PointLight(0xffffff, 80, 34, 1.7); group.add(rim);
  // coloured practicals: visible glowing orbs + point lights at the arch sides
  const practicals = planet.practicals.map((c, i) => {
    const x = i % 2 ? 3.9 : -3.9, y = 2.15 + i * 0.5, z = -2.5;
    const pl = new THREE.PointLight(c, 20, 15, 1.8); pl.position.set(x, y, z); group.add(pl);
    const orb = new THREE.Mesh(new THREE.SphereGeometry(0.17, 18, 12),
      new THREE.MeshStandardMaterial({ color: c, emissive: c, emissiveIntensity: 2.4, roughness: 0.2 }));
    orb.position.set(x, y, z); group.add(orb);
    group.add(glowSprite(THREE, c, 1.9, [x, y, z], 0.5));
    const cone = volumetricCone(THREE, c, { radius: 1.45, height: 4.6, strength: 0.26 });
    cone.group.position.set(x * 0.82, y + 1.4, z + 0.7); cone.group.rotation.z = x > 0 ? 0.34 : -0.34;
    group.add(cone.group);
    return { pl, orb, cone, base: 20, phase: i * 2.4 };
  });
  scene.fog = new THREE.Fog(planet.fog, planet.fogNear, planet.fogFar);

  function apply(rig) {
    hemi.color.setHex(rig.hemi[0]); hemi.groundColor.setHex(rig.hemi[1]); hemi.intensity = rig.hemi[2];
    key.color.setHex(rig.key[0]); key.intensity = rig.key[1]; key.position.set(...rig.key[2]);
    if (key.shadow.mapSize.x !== rig.shadow) { key.shadow.mapSize.set(rig.shadow, rig.shadow);
      if (key.shadow.map) { key.shadow.map.dispose(); key.shadow.map = null; } }
    fill.color.setHex(rig.fill[0]); fill.intensity = rig.fill[1]; fill.position.set(...rig.fill[2]);
    rim.color.setHex(rig.rim[0]); rim.intensity = rig.rim[1]; rim.position.set(...rig.rim[2]);
    renderer.toneMappingExposure = rig.exposure;
    scene.fog.near = planet.fogNear / rig.fogMul; scene.fog.far = planet.fogFar / rig.fogMul;
  }
  apply(RIGS[rigName] || RIGS.candyDusk);
  return { group, hemi, key, fill, rim, practicals, apply,
    applyScript(script, t) { apply(sampleColorScript(script, t)); },
    update(t) { practicals.forEach(({ pl, orb, cone, base, phase }) => {
      const pulse = 0.86 + 0.14 * Math.sin(t * 2.7 + phase);
      pl.intensity = base * pulse; orb.material.emissiveIntensity = 2.4 * pulse; cone.update(t, pulse); }); } };
}
