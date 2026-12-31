// AION ORBIT envfx — expanded environments / effects / lighting / style /
// motion for the three.js 3D pipeline. THREE is injected (the repo loads it
// via importmap from tools/threejs), so these modules stay dependency-free
// and unit-testable in plain Node for their pure parts.
//
//   import { buildPlanetScene } from './envfx/index.mjs';
//   const env = buildPlanetScene(THREE, scene, renderer, 'specchio',
//     { toon: true, outlines: true, grade: 'mirrorIce', weather: 'snow' });
//   env.update(t);            // pose everything at absolute time t
//   env.render(camera, t);    // post stack (grade/grain/vignette/glow)
import { planetById, PLANETS } from './core.mjs';
import { buildSky } from './sky.mjs';
import { buildTerrain, buildSurface, buildScatter, buildProps, buildInhabitant } from './terrain.mjs';
import { buildEffect, weather } from './effects.mjs';
import { buildLighting } from './lights.mjs';
import { applyToonShading, applyOutlines, buildPostStack, PLANET_GRADE } from './style.mjs';
import { applyCameraRig } from './motion.mjs';

export * from './core.mjs';
export * from './sky.mjs';
export * from './terrain.mjs';
export * from './effects.mjs';
export * from './lights.mjs';
export * from './style.mjs';
export * from './motion.mjs';

// Minimal rubber-hose astronaut for scale / gag staging (white suit, glass
// helmet, azure pack, red boots). Full hero rig lives in scene.html.
export function buildAstronaut(THREE) {
  const g = new THREE.Group(); g.name = 'astronaut';
  const M = (c, r = 0.42) => new THREE.MeshStandardMaterial({ color: c, roughness: r });
  const add = (geo, mat, x, y, z, parent = g) => {
    const o = new THREE.Mesh(geo, mat); o.position.set(x, y, z);
    o.castShadow = true; o.receiveShadow = true; parent.add(o); return o;
  };
  const hips = new THREE.Group(); hips.position.y = 0.92; g.add(hips);
  add(new THREE.SphereGeometry(0.56, 32, 22), M(0xf4f7ff, 0.38), 0, 0.38, 0, hips).scale.set(0.95, 1.08, 0.85);
  add(new THREE.SphereGeometry(0.45, 28, 20), M(0x1e9be0, 0.35), 0, 0.3, 0.28, hips).scale.set(0.78, 0.92, 0.55);
  add(new THREE.BoxGeometry(0.7, 0.92, 0.38), M(0x7c3aed), 0, 0.46, -0.5, hips);
  add(new THREE.CapsuleGeometry(0.12, 0.46, 5, 12), M(0xff4fa3, 0.3), -0.22, 0.56, -0.74, hips);
  add(new THREE.CapsuleGeometry(0.12, 0.46, 5, 12), M(0x35c4ff, 0.3), 0.22, 0.56, -0.74, hips);
  [[0xff4fa3, -0.16], [0xffc91f, 0], [0x35e08a, 0.16]].forEach(([c, x]) =>
    add(new THREE.SphereGeometry(0.065, 14, 10), M(c, 0.2), x, 0.56, 0.56, hips).scale.z = 0.5);
  const headG = new THREE.Group(); headG.position.y = 1.2; hips.add(headG);
  add(new THREE.SphereGeometry(0.42, 32, 22), M(0xffc79a, 0.55), 0, 0.16, 0, headG);
  add(new THREE.SphereGeometry(0.27, 22, 14), M(0x5b3418, 0.7), 0, 0.42, -0.07, headG).scale.set(1.05, 0.62, 1);
  add(new THREE.SphereGeometry(0.07, 16, 12), M(0x14082e, 0.15), -0.15, 0.22, 0.38, headG);
  add(new THREE.SphereGeometry(0.07, 16, 12), M(0x14082e, 0.15), 0.15, 0.22, 0.38, headG);
  add(new THREE.SphereGeometry(0.065, 14, 10), M(0xffc79a, 0.55), 0, 0.09, 0.42, headG);
  const mouth = add(new THREE.TorusGeometry(0.12, 0.03, 8, 22, Math.PI), M(0x7a2b1d, 0.5), 0, -0.02, 0.39, headG);
  mouth.rotation.z = Math.PI;
  const helmet = add(new THREE.SphereGeometry(0.57, 36, 24),
    new THREE.MeshPhysicalMaterial({ color: 0xbfe9ff, transparent: true, opacity: 0.26, roughness: 0.05, clearcoat: 1 }),
    0, 0.18, 0, headG);
  helmet.castShadow = false;
  add(new THREE.TorusGeometry(0.4, 0.05, 10, 36), M(0xffc91f, 0.3), 0, -0.31, 0, headG).rotation.x = Math.PI / 2;
  const limb = (x, y, r, len, mat, endMat, endR, parent) => {
    const piv = new THREE.Group(); piv.position.set(x, y, 0.08); parent.add(piv);
    add(new THREE.CapsuleGeometry(r, len, 5, 12), mat, 0, -len / 2 - r * 0.4, 0, piv);
    const joint = new THREE.Group(); joint.position.y = -len - r * 0.8; piv.add(joint);
    add(new THREE.SphereGeometry(endR, 18, 12), endMat, 0, -endR * 0.5, 0, joint);
    return { piv, joint };
  };
  const armL = limb(-0.55, 0.74, 0.135, 0.46, M(0xf4f7ff), M(0xffffff), 0.19, hips);
  const armR = limb(0.55, 0.74, 0.135, 0.46, M(0xf4f7ff), M(0xffffff), 0.19, hips);
  const legL = limb(-0.25, -0.04, 0.14, 0.36, M(0xf4f7ff), M(0xe63b3b, 0.35), 0.19, hips);
  const legR = limb(0.25, -0.04, 0.14, 0.36, M(0xf4f7ff), M(0xe63b3b, 0.35), 0.19, hips);
  legL.joint.children[0].scale.set(1, 0.72, 1.45); legR.joint.children[0].scale.set(1, 0.72, 1.45);
  // teleport remote on the right wrist: red button, emissive
  add(new THREE.BoxGeometry(0.16, 0.1, 0.16), M(0x33415e, 0.4), 0, 0.02, 0.1, armR.joint);
  add(new THREE.SphereGeometry(0.055, 14, 10),
    new THREE.MeshStandardMaterial({ color: 0xff2b2b, emissive: 0xff2b2b, emissiveIntensity: 1.6 }),
    0, 0.09, 0.1, armR.joint);
  return { group: g, hips, headG, armL, armR, legL, legR,
    update(t, energy = 1) {
      g.position.y = Math.abs(Math.sin(t * 2.6)) * 0.34 * energy;
      const sq = 1 - Math.pow(Math.abs(Math.cos(t * 2.6)), 6) * 0.16 * energy;
      g.scale.set(1 / Math.sqrt(sq), sq, 1 / Math.sqrt(sq));
      armL.piv.rotation.z = 0.6 + Math.sin(t * 7) * 0.75 * energy;
      armR.piv.rotation.z = -0.6 - Math.cos(t * 7) * 0.75 * energy - 0.7 * energy;
      legL.piv.rotation.x = Math.sin(t * 6.4) * 0.55 * energy;
      legR.piv.rotation.x = -Math.sin(t * 6.4) * 0.55 * energy;
      headG.rotation.z = Math.sin(t * 2.2) * 0.09;
    } };
}

// Assemble a full planet environment. opts:
//  rich:false  -> "before" baseline (flat disc, one light, no fx/post)
//  toon, outlines, grade, weather, effects:[names], rig, colorScript,
//  inhabitants:bool, astronaut:bool, density, width/height for post stack
export function buildPlanetScene(THREE, scene, renderer, planetId, opts = {}) {
  const planet = planetById(planetId);
  const rich = opts.rich !== false;
  const updaters = [];
  scene.background = new THREE.Color(planet.sky[0]);

  if (!rich) { // baseline for before/after sheets: what Ep.1 started from
    scene.fog = null;
    const ground = new THREE.Mesh(new THREE.CircleGeometry(7, 40),
      new THREE.MeshStandardMaterial({ color: planet.ground[1], roughness: 0.7 }));
    ground.rotation.x = -Math.PI / 2; ground.receiveShadow = true; scene.add(ground);
    renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
    const sun = new THREE.DirectionalLight(0xffffff, 2.4);
    sun.position.set(5, 9, 6); sun.castShadow = true; scene.add(sun);
    scene.add(new THREE.HemisphereLight(0xffffff, 0x666666, 0.8));
    let astro = null;
    if (opts.astronaut !== false) { astro = buildAstronaut(THREE); astro.group.position.set(0, 0, 0.6); scene.add(astro.group); }
    return { planet, astronaut: astro, rich: false,
      update(t) { astro?.update(t, 0.6); },
      render(camera) { renderer.setRenderTarget(null); renderer.render(scene, camera); } };
  }

  const sky = buildSky(THREE, planet); scene.add(sky.group); updaters.push((t) => sky.update(t));
  scene.add(buildTerrain(THREE, planet));
  const surface = buildSurface(THREE, planet); scene.add(surface.group); updaters.push((t) => surface.update(t));
  const scatter = buildScatter(THREE, planet, opts.density ?? 1);
  scene.add(scatter.group); updaters.push((t) => scatter.update(t));
  const props = buildProps(THREE, planet); scene.add(props.group); updaters.push((t) => props.update(t));

  const lighting = buildLighting(THREE, scene, renderer, planet, opts.rig || planet.lightRig);
  updaters.push((t) => { lighting.update(t);
    if (opts.colorScript) lighting.applyScript(opts.colorScript, t); });

  const inhabitants = [];
  if (opts.inhabitants !== false) {
    const spots = [[-1.95, 0.35], [2.0, 0.25], [-1.3, -1.65]];
    planet.inhabitants.forEach((kind, i) => {
      const inh = buildInhabitant(THREE, kind, planet, i);
      inh.group.position.set(spots[i][0], 0, spots[i][1]);
      inh.group.userData.baseY = 0; inh.group.rotation.y = i === 1 ? -0.35 : 0.35;
      scene.add(inh.group); inhabitants.push(inh);
      updaters.push((t) => inh.update(t, 1));
    });
  }
  let astro = null;
  if (opts.astronaut !== false) {
    astro = buildAstronaut(THREE); astro.group.position.set(0, 0, 0.65); scene.add(astro.group);
    updaters.push((t) => astro.update(t, 1));
  }

  const fx = {};
  const fxNames = opts.effects ?? ['teleportSpiral', 'impactRing', 'dust', 'sparks'];
  for (const name of fxNames) {
    const e = buildEffect(THREE, name, opts.effectOpts?.[name]);
    if (name === 'teleportSpiral') e.group.position.set(0, 0.15, 0.65);
    if (name === 'impactRing' || name === 'dust' || name === 'shockwave') e.group.position.set(0, 0.02, 0.65);
    if (name === 'sparks') e.group.position.set(0, 0.1, 0.65);
    scene.add(e.group); fx[name] = e;
    updaters.push((t) => e.update(t, opts.effectStrength ?? 0.9));
  }
  const weatherKind = opts.weather ?? planet.weather;
  let weatherFx = null;
  if (weatherKind && weatherKind !== 'none') {
    weatherFx = weather(THREE, weatherKind);
    scene.add(weatherFx.group); updaters.push((t) => weatherFx.update(t, 0.95));
  }

  let toonCount = 0, outlineHandle = null;
  if (opts.toon) toonCount = applyToonShading(THREE, scene, { steps: opts.toonSteps ?? 4 });
  if (opts.outlines) outlineHandle = applyOutlines(THREE, scene, { width: opts.outlineWidth ?? 0.035 });

  const post = opts.post === false ? null
    : buildPostStack(THREE, renderer, opts.width ?? 540, opts.height ?? 960,
      { grade: opts.grade || PLANET_GRADE[planet.id] || 'candyPop',
        grain: opts.grain, vignette: opts.vignette, glow: opts.glow });

  return { planet, rich: true, sky, surface, scatter, props, lighting, inhabitants,
    astronaut: astro, fx, weatherFx, post, toonCount, outlineHandle,
    update(t) { updaters.forEach((f) => f(t)); },
    render(camera, t = 0) {
      if (post) post.render(scene, camera, t);
      else { renderer.setRenderTarget(null); renderer.render(scene, camera); }
    },
    // convenience: pose camera with a named rig then update+render
    frameAt(camera, t, rig = 'pushIn', target = [0, 1.65, 0]) {
      applyCameraRig(camera, rig, t, target); this.update(t); this.render(camera, t);
    } };
}
export { PLANETS };
