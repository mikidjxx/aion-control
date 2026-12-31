// Terrain (displaced, vertex-coloured), animated surface, instanced scatter
// (crystals / rocks / vegetation), hero props and inhabitant variants.
import { terrainHeight, scatterPoints, fbm, clamp, lerp } from './core.mjs';
import { glowSprite } from './sky.mjs';

const std = (THREE, c, r = 0.5, extra = {}) =>
  new THREE.MeshStandardMaterial({ color: c, roughness: r, ...extra });
function mesh(THREE, geo, mat, x = 0, y = 0, z = 0, parent) {
  const o = new THREE.Mesh(geo, mat); o.position.set(x, y, z);
  o.castShadow = true; o.receiveShadow = true; if (parent) parent.add(o); return o;
}

export function buildTerrain(THREE, planet, { segments = 110, size = 15 } = {}) {
  const geo = new THREE.PlaneGeometry(size, size, segments, segments);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position, colors = new Float32Array(pos.count * 3);
  const low = new THREE.Color(planet.ground[0]), high = new THREE.Color(planet.ground[1]);
  const acc = new THREE.Color(planet.ground[2]), tmp = new THREE.Color();
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i), z = pos.getZ(i), y = terrainHeight(planet, x, z);
    pos.setY(i, y);
    const k = clamp(0.5 + y * 0.55 + (fbm(x * 0.9, z * 0.9, planet.seed + 7) - 0.5) * 0.7, 0, 1);
    tmp.copy(low).lerp(high, k);
    if (fbm(x * 1.7 + 9, z * 1.7, planet.seed + 13) > 0.74) tmp.lerp(acc, 0.45); // accent patches
    colors.set([tmp.r, tmp.g, tmp.b], i * 3);
  }
  geo.setAttribute('color', new THREE.BufferAttribute(colors, 3));
  geo.computeVertexNormals();
  const rough = planet.surface === 'mirror' ? 0.3 : planet.surface === 'jelly' ? 0.24 : 0.55;
  const ground = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({
    vertexColors: true, roughness: rough, metalness: planet.surface === 'mirror' ? 0.32 : 0.02,
    emissive: planet.ground[0], emissiveIntensity: 0.03 }));
  ground.receiveShadow = true; ground.name = 'terrain'; ground.userData.noOutline = true;
  return ground;
}

// Animated hero surface disc on the stage: jelly wobble / mirror sheen /
// water ripples / cheese gloss — one shader, planet-driven parameters.
const SURF_VERT = `varying vec2 vUv; varying vec3 vW; uniform float uTime; uniform float uAmp;
  void main(){ vUv=uv; vec3 p=position;
    float r=length(uv-0.5)*2.0;
    p.z += sin(r*14.0-uTime*4.2)*uAmp*(1.0-r) + sin(uv.x*22.0+uTime*2.3)*uAmp*0.4;
    vec4 w=modelMatrix*vec4(p,1.0); vW=w.xyz;
    gl_Position=projectionMatrix*viewMatrix*w; }`;
const SURF_FRAG = `varying vec2 vUv; varying vec3 vW;
  uniform vec3 uColor; uniform vec3 uAccent; uniform float uTime; uniform float uAlpha; uniform float uKind;
  void main(){ float r=length(vUv-0.5)*2.0;
    float ripple=sin(r*26.0-uTime*5.0)*0.5+0.5;
    float sparkle=pow(max(0.0,sin(vUv.x*90.0+uTime*3.0)*sin(vUv.y*80.0-uTime*2.0)),6.0);
    vec3 col=mix(uColor,uAccent,ripple*0.35+sparkle*0.5);
    float holes = uKind>2.5 ? smoothstep(0.32,0.2,length(fract(vUv*5.0)-0.5)) : 0.0; // cheese holes
    col=mix(col,col*0.62,holes*0.8);
    float a=uAlpha*smoothstep(1.0,0.82,r);
    gl_FragColor=vec4(col,a); }`;
const SURFACE_KIND = { jelly: 0, mirror: 1, water: 2, cheese: 3 };
export function buildSurface(THREE, planet) {
  const uniforms = {
    uTime: { value: 0 }, uColor: { value: new THREE.Color(planet.surfaceColor) },
    uAccent: { value: new THREE.Color(planet.ground[2]) },
    uAmp: { value: planet.surface === 'jelly' ? 0.055 : planet.surface === 'water' ? 0.03 : 0.006 },
    uAlpha: { value: planet.surface === 'mirror' ? 0.3 : 0.45 },
    uKind: { value: SURFACE_KIND[planet.surface] },
  };
  const m = new THREE.Mesh(new THREE.CircleGeometry(3.35, 56),
    new THREE.ShaderMaterial({ vertexShader: SURF_VERT, fragmentShader: SURF_FRAG, uniforms,
      transparent: true, depthWrite: false }));
  m.rotation.x = -Math.PI / 2; m.position.y = 0.035; m.userData.noOutline = true; m.receiveShadow = true; m.name = 'surface';
  return { group: m, update(t) { uniforms.uTime.value = t; } };
}

// ---- instanced scatter -------------------------------------------------
function instanced(THREE, geo, mat, pts, planet, place) {
  const im = new THREE.InstancedMesh(geo, mat, pts.length);
  const d = new THREE.Object3D();
  pts.forEach((p, i) => { place(d, p, terrainHeight(planet, p.x, p.z)); d.updateMatrix(); im.setMatrixAt(i, d.matrix); });
  im.castShadow = true; im.receiveShadow = true; im.instanceMatrix.needsUpdate = true;
  return im;
}
export function buildScatter(THREE, planet, density = 1) {
  const g = new THREE.Group(); g.name = 'scatter';
  const n = (v) => Math.max(4, Math.round(v * density));
  const front = (pts) => pts.filter((p) => p.z < 1.9);
  const crystals = front(scatterPoints(planet.seed + 31, n(42)));
  g.add(instanced(THREE, new THREE.ConeGeometry(0.17, 0.95, 6),
    std(THREE, planet.scatter.crystals, 0.14, { emissive: planet.scatter.crystals, emissiveIntensity: 0.18,
      transparent: true, opacity: 0.94 }),
    crystals, planet, (d, p, y) => { d.position.set(p.x, y + 0.34 * p.scale, p.z);
      d.rotation.set(Math.sin(p.rot) * 0.34, p.rot, Math.cos(p.rot) * 0.34); d.scale.setScalar(p.scale); }));
  const rocks = front(scatterPoints(planet.seed + 47, n(34)));
  g.add(instanced(THREE, new THREE.DodecahedronGeometry(0.3, 0),
    std(THREE, planet.scatter.rocks, 0.72), rocks, planet,
    (d, p, y) => { d.position.set(p.x, y + 0.1 * p.scale, p.z); d.rotation.set(p.rot, p.rot * 2, 0);
      d.scale.set(p.scale, p.scale * 0.72, p.scale); }));
  // vegetation: two instanced parts (stem + cap/blob) so kinds read at a glance
  const veg = front(scatterPoints(planet.seed + 63, n(38), { rMin: 2.5 }));
  const capGeo = planet.scatter.vegKind === 'shardTree' ? new THREE.ConeGeometry(0.3, 1.15, 5)
    : planet.scatter.vegKind === 'cheeseWedge' ? new THREE.CylinderGeometry(0.42, 0.42, 0.24, 3)
    : new THREE.SphereGeometry(0.3, 16, 12);
  g.add(instanced(THREE, new THREE.CylinderGeometry(0.055, 0.09, 0.55, 8),
    std(THREE, planet.ground[0], 0.6), veg, planet,
    (d, p, y) => { d.position.set(p.x, y + 0.24 * p.scale, p.z); d.rotation.set(0, p.rot, Math.sin(p.rot) * 0.12);
      d.scale.setScalar(p.scale); }));
  g.add(instanced(THREE, capGeo,
    std(THREE, planet.scatter.veg, 0.34, { emissive: planet.scatter.veg, emissiveIntensity: 0.16 }),
    veg, planet, (d, p, y) => { d.position.set(p.x, y + (0.58 + (p.variant % 3) * 0.08) * p.scale, p.z);
      d.rotation.set(0, p.rot, 0); d.scale.set(p.scale * 0.78, p.scale * (planet.scatter.vegKind === 'mushroom' ? 0.5 : 0.8), p.scale * 0.78); }));
  // floating islets / shards in the mid-sky
  const floaters = [];
  scatterPoints(planet.seed + 79, 9, { rMin: 3.4, rMax: 6.4 }).forEach((p, i) => {
    const f = mesh(THREE, new THREE.DodecahedronGeometry(0.2 + (i % 4) * 0.07),
      std(THREE, i % 2 ? planet.scatter.rocks : planet.scatter.crystals, 0.4),
      p.x, 2.9 + (i % 5) * 0.42, p.z - 1.4, g);
    floaters.push({ f, y: f.position.y, ph: i * 1.7 });
  });
  return { group: g, update(t) { floaters.forEach(({ f, y, ph }) => {
    f.position.y = y + Math.sin(t * 0.85 + ph) * 0.2; f.rotation.y = t * 0.4 + ph; f.rotation.x = t * 0.24 + ph; }); } };
}

// ---- hero props (per planet) -------------------------------------------
export function buildProps(THREE, planet) {
  const g = new THREE.Group(); g.name = 'props'; const anim = [];
  const gy = (x, z) => terrainHeight(planet, x, z);
  const arch = (color) => { // teleport-gate arch behind the stage
    const a = mesh(THREE, new THREE.TorusGeometry(2.05, 0.17, 12, 44, Math.PI),
      std(THREE, color, 0.3, { emissive: color, emissiveIntensity: 0.3 }), 0, gy(0, -3.4) + 0.1, -3.4, g);
    g.add(glowSprite(THREE, color, 4.6, [0, 1.7, -3.6], 0.3)); return a;
  };
  for (const prop of planet.props) {
    if (prop === 'eyeHill') {
      const hill = new THREE.Group(); hill.position.set(-3.4, gy(-3.4, -3.2), -3.2); g.add(hill);
      mesh(THREE, new THREE.SphereGeometry(1.45, 32, 22), std(THREE, planet.ground[0], 0.3), 0, 0.2, 0, hill)
        .scale.set(1.25, 0.78, 1);
      mesh(THREE, new THREE.SphereGeometry(0.62, 28, 20), std(THREE, 0xffffff, 0.12), 0, 0.72, 0.92, hill).scale.z = 0.55;
      const iris = mesh(THREE, new THREE.SphereGeometry(0.3, 22, 16), std(THREE, 0x35c4ff, 0.1), 0, 0.72, 1.22, hill);
      iris.scale.z = 0.4;
      mesh(THREE, new THREE.SphereGeometry(0.15, 18, 12), std(THREE, 0x14082e, 0.1), 0, 0.72, 1.34, hill).scale.z = 0.35;
      anim.push((t) => { iris.position.x = Math.sin(t * 0.9) * 0.17; });
    } else if (prop === 'mirrorMonoliths') {
      const mirrorMat = new THREE.MeshPhysicalMaterial({ color: 0xdff4ff, roughness: 0.04, metalness: 1,
        clearcoat: 1, emissive: 0x2a6f8e, emissiveIntensity: 0.35 });
      [[-3.6, -2.6, 2.6, 0.5], [3.7, -2.9, 3.2, -0.45], [-4.6, -0.6, 1.8, 0.9], [4.7, -0.4, 2.1, -0.85]]
        .forEach(([x, z, h, ry]) => {
          const m = mesh(THREE, new THREE.BoxGeometry(1.05, h, 0.14), mirrorMat, x, gy(x, z) + h / 2 - 0.1, z, g);
          m.rotation.y = ry; m.rotation.z = ry * 0.08;
          mesh(THREE, new THREE.BoxGeometry(1.2, h + 0.16, 0.07), std(THREE, 0xffc91f, 0.3, { metalness: 0.7 }),
            x, gy(x, z) + h / 2 - 0.1, z - 0.06, g).rotation.y = ry;
        });
    } else if (prop === 'bubbleDomes') {
      const domeMat = new THREE.MeshPhysicalMaterial({ color: 0xbdf3ff, roughness: 0.03, transparent: true,
        opacity: 0.3, clearcoat: 1, side: THREE.DoubleSide, depthWrite: false });
      [[-3.7, -2.4, 1.25], [3.8, -2.7, 1.55], [0.4, -4.3, 1.0]].forEach(([x, z, r], i) => {
        const d = mesh(THREE, new THREE.SphereGeometry(r, 30, 20, 0, Math.PI * 2, 0, Math.PI / 2),
          domeMat, x, gy(x, z) + 0.05, z, g);
        d.castShadow = false;
        mesh(THREE, new THREE.TorusGeometry(r, 0.045, 8, 40), std(THREE, 0xffffff, 0.2, { transparent: true, opacity: 0.75 }),
          x, gy(x, z) + 0.06, z, g).rotation.x = Math.PI / 2;
        anim.push((t) => { const s = 1 + Math.sin(t * 1.6 + i * 2.1) * 0.035; d.scale.set(s, 2 - s, s); });
      });
    } else if (prop === 'cheeseHoles' || prop === 'crackerTower') {
      [[-3.8, -2.5, 1.5], [3.9, -2.8, 1.9]].forEach(([x, z, s]) => {
        const w = mesh(THREE, new THREE.CylinderGeometry(s, s, 0.55, 3),
          std(THREE, 0xffc93a, 0.5), x, gy(x, z) + 0.5, z, g);
        w.rotation.set(0.4, x, 0.15);
        for (let i = 0; i < 5; i++)
          mesh(THREE, new THREE.SphereGeometry(0.16 + (i % 3) * 0.07, 14, 10), std(THREE, 0xc47f16, 0.6),
            x + Math.sin(i * 2.4) * s * 0.45, gy(x, z) + 0.78, z + Math.cos(i * 2.4) * s * 0.3, g).scale.y = 0.4;
      });
      for (let i = 0; i < 4; i++)
        mesh(THREE, new THREE.CylinderGeometry(0.62 - i * 0.07, 0.62 - i * 0.07, 0.14, 22),
          std(THREE, 0xe0a458, 0.75), 4.6, gy(4.6, 0.4) + 0.2 + i * 0.17, 0.4, g).rotation.y = i * 0.6;
    } else if (prop.endsWith('Arch')) arch(planet.ground[2]);
    else if (prop === 'bouncePad' || prop === 'prism' || prop === 'pearl') {
      const x = 3.1, z = 1.15;
      const o = mesh(THREE, prop === 'prism' ? new THREE.OctahedronGeometry(0.55)
        : new THREE.SphereGeometry(0.48, 26, 18),
        std(THREE, planet.surfaceColor, 0.12, { emissive: planet.surfaceColor, emissiveIntensity: 0.45 }),
        x, gy(x, z) + 0.55, z, g);
      if (prop === 'bouncePad') o.scale.y = 0.42;
      g.add(glowSprite(THREE, planet.surfaceColor, 2.2, [x, gy(x, z) + 0.7, z], 0.4));
      anim.push((t) => { o.rotation.y = t * 0.8; o.position.y = gy(x, z) + 0.55 + Math.sin(t * 2.2) * 0.09; });
    }
  }
  return { group: g, update(t) { anim.forEach((f) => f(t)); } };
}

// ---- inhabitants (rubber-hose primitives, variant = colour/eyes/scale) --
export function buildInhabitant(THREE, kind, planet, variant = 0) {
  const g = new THREE.Group(); g.name = `inhabitant:${kind}`;
  const eye = (x, y, z, r = 0.09) => {
    mesh(THREE, new THREE.SphereGeometry(r * 1.7, 18, 12), std(THREE, 0xffffff, 0.12), x, y, z, g).scale.z = 0.55;
    mesh(THREE, new THREE.SphereGeometry(r, 14, 10), std(THREE, 0x14082e, 0.12), x, y, z + r * 0.85, g).scale.z = 0.45;
  };
  const limb = (x, y, len, color, r = 0.065) => {
    const piv = new THREE.Group(); piv.position.set(x, y, 0); g.add(piv);
    mesh(THREE, new THREE.CapsuleGeometry(r, len, 5, 10), std(THREE, color, 0.45), 0, -len / 2, 0, piv);
    mesh(THREE, new THREE.SphereGeometry(r * 1.8, 14, 10), std(THREE, 0xffffff, 0.4), 0, -len - r, 0, piv);
    return piv;
  };
  let armL, armR;
  if (kind === 'alien') {
    const c = [0x51e07a, 0x9be04f, 0x3ad6a0][variant % 3];
    mesh(THREE, new THREE.SphereGeometry(0.42, 28, 20), std(THREE, c, 0.4), 0, 0.78, 0, g).scale.set(1, 1.14, 0.92);
    mesh(THREE, new THREE.SphereGeometry(0.28, 22, 16), std(THREE, planet.sky[3], 0.4), 0, 0.2, 0, g);
    eye(0, 0.92, 0.36, 0.11); eye(-0.24, 1.14, 0.24, 0.07); eye(0.24, 1.14, 0.24, 0.07);
    mesh(THREE, new THREE.CapsuleGeometry(0.03, 0.34, 4, 8), std(THREE, c, 0.4), 0, 1.42, 0, g);
    mesh(THREE, new THREE.SphereGeometry(0.1, 16, 12),
      std(THREE, 0xffc91f, 0.25, { emissive: 0xffc91f, emissiveIntensity: 0.7 }), 0, 1.68, 0, g);
    armL = limb(-0.32, 0.42, 0.3, c); armR = limb(0.32, 0.42, 0.3, c);
  } else if (kind === 'jellyBlob') {
    const c = variant % 2 ? 0xffc91f : 0xff7ac0;
    const body = mesh(THREE, new THREE.SphereGeometry(0.46, 28, 20),
      std(THREE, c, 0.16, { transparent: true, opacity: 0.92, emissive: c, emissiveIntensity: 0.22 }), 0, 0.42, 0, g);
    body.scale.y = 0.86; eye(-0.16, 0.55, 0.38); eye(0.16, 0.55, 0.38);
    armL = limb(-0.42, 0.45, 0.22, c); armR = limb(0.42, 0.45, 0.22, c);
    g.userData.wobble = body;
  } else if (kind === 'mirrorTwin') { // silvery astronaut reflection, moves inverted
    const silver = new THREE.MeshPhysicalMaterial({ color: 0xeaf7ff, roughness: 0.06, metalness: 0.95,
      emissive: 0x35c4ff, emissiveIntensity: 0.22 });
    mesh(THREE, new THREE.SphereGeometry(0.44, 28, 20), silver, 0, 0.72, 0, g).scale.set(0.92, 1.08, 0.82);
    mesh(THREE, new THREE.SphereGeometry(0.36, 26, 18), silver, 0, 1.42, 0, g);
    eye(-0.13, 1.48, 0.31, 0.065); eye(0.13, 1.48, 0.31, 0.065);
    armL = limb(-0.44, 0.98, 0.4, 0xdff4ff, 0.09); armR = limb(0.44, 0.98, 0.4, 0xdff4ff, 0.09);
    mesh(THREE, new THREE.CapsuleGeometry(0.1, 0.3, 5, 10), silver, -0.18, 0.16, 0, g);
    mesh(THREE, new THREE.CapsuleGeometry(0.1, 0.3, 5, 10), silver, 0.18, 0.16, 0, g);
  } else if (kind === 'bubbleFish') {
    const shell = mesh(THREE, new THREE.SphereGeometry(0.52, 28, 20),
      new THREE.MeshPhysicalMaterial({ color: 0xbdf3ff, transparent: true, opacity: 0.32, roughness: 0.03,
        clearcoat: 1, depthWrite: false }), 0, 0.72, 0, g);
    shell.castShadow = false;
    const c = variant % 2 ? 0xff8ac2 : 0xffb03a;
    mesh(THREE, new THREE.SphereGeometry(0.3, 24, 16), std(THREE, c, 0.35), 0, 0.72, 0, g).scale.set(1.25, 0.85, 0.7);
    mesh(THREE, new THREE.ConeGeometry(0.2, 0.34, 4), std(THREE, c, 0.35), -0.48, 0.72, 0, g).rotation.z = Math.PI / 2;
    eye(0.24, 0.82, 0.17, 0.07);
    armL = limb(-0.1, 0.48, 0.18, c, 0.05); armR = limb(0.18, 0.48, 0.18, c, 0.05);
  } else { // cheeseMouse — giant mouse astronaut
    const c = 0xb9c7e8;
    mesh(THREE, new THREE.SphereGeometry(0.44, 28, 20), std(THREE, 0xf4f7ff, 0.4), 0, 0.66, 0, g).scale.set(0.95, 1.05, 0.85);
    mesh(THREE, new THREE.SphereGeometry(0.34, 26, 18), std(THREE, c, 0.55), 0, 1.34, 0, g);
    mesh(THREE, new THREE.SphereGeometry(0.17, 18, 12), std(THREE, c, 0.55), -0.3, 1.62, 0, g).scale.z = 0.45;
    mesh(THREE, new THREE.SphereGeometry(0.17, 18, 12), std(THREE, c, 0.55), 0.3, 1.62, 0, g).scale.z = 0.45;
    mesh(THREE, new THREE.SphereGeometry(0.1, 14, 10), std(THREE, 0xff8ac2, 0.5), -0.3, 1.62, 0.06, g).scale.z = 0.3;
    mesh(THREE, new THREE.SphereGeometry(0.1, 14, 10), std(THREE, 0xff8ac2, 0.5), 0.3, 1.62, 0.06, g).scale.z = 0.3;
    mesh(THREE, new THREE.ConeGeometry(0.13, 0.3, 14), std(THREE, c, 0.55), 0, 1.24, 0.36, g).rotation.x = Math.PI / 2;
    mesh(THREE, new THREE.SphereGeometry(0.055, 12, 8), std(THREE, 0xff4fa3, 0.3), 0, 1.24, 0.53, g);
    eye(-0.14, 1.44, 0.29, 0.065); eye(0.14, 1.44, 0.29, 0.065);
    const helmet = mesh(THREE, new THREE.SphereGeometry(0.46, 30, 20),
      new THREE.MeshPhysicalMaterial({ color: 0xbfe9ff, transparent: true, opacity: 0.26, roughness: 0.05, clearcoat: 1 }),
      0, 1.38, 0, g); helmet.castShadow = false;
    armL = limb(-0.44, 0.92, 0.36, 0xf4f7ff, 0.09); armR = limb(0.44, 0.92, 0.36, 0xf4f7ff, 0.09);
  }
  const phase = variant * 2.3;
  return { group: g, update(t, energy = 1) {
    const bounce = Math.abs(Math.sin(t * 2.6 + phase)) * 0.16 * energy;
    g.position.y = (g.userData.baseY || 0) + bounce;
    g.rotation.z = Math.sin(t * 2.6 + phase) * 0.07 * energy;
    if (armL) armL.rotation.z = 0.65 + Math.sin(t * 6.4 + phase) * 0.65 * energy;
    if (armR) armR.rotation.z = -0.65 - Math.cos(t * 6.4 + phase) * 0.65 * energy;
    if (g.userData.wobble) { const s = 1 + Math.sin(t * 5 + phase) * 0.09;
      g.userData.wobble.scale.set(s, 0.86 / s, s); }
  } };
}
export { lerp };
