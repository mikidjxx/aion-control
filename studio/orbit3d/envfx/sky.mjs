// Sky: nebula shader dome + star field + distant ringed planets + glow sprites.
import { mulberry32 } from './core.mjs';

export function glowTexture(THREE, inner = 'rgba(255,255,255,1)') {
  const c = document.createElement('canvas'); c.width = c.height = 128;
  const x = c.getContext('2d');
  const g = x.createRadialGradient(64, 64, 2, 64, 64, 64);
  g.addColorStop(0, inner); g.addColorStop(0.35, inner.replace(/[\d.]+\)$/, '0.45)'));
  g.addColorStop(1, 'rgba(0,0,0,0)');
  x.fillStyle = g; x.fillRect(0, 0, 128, 128);
  return new THREE.CanvasTexture(c);
}
const css = (hex, a = 1) => `rgba(${(hex >> 16) & 255},${(hex >> 8) & 255},${hex & 255},${a})`;
export function glowSprite(THREE, color, scale, pos, opacity = 0.4) {
  const s = new THREE.Sprite(new THREE.SpriteMaterial({
    map: glowTexture(THREE, css(color)), transparent: true, opacity,
    depthWrite: false, blending: THREE.AdditiveBlending }));
  s.scale.set(scale, scale, 1); s.position.set(...pos); s.name = 'glow';
  return s;
}

const SKY_VERT = `varying vec3 vDir; void main(){ vDir=normalize(position);
  gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0); }`;
const SKY_FRAG = `
  varying vec3 vDir; uniform vec3 uZen; uniform vec3 uHor; uniform vec3 uNebA; uniform vec3 uNebB;
  uniform float uTime; uniform float uSeed;
  float hash(vec3 p){ return fract(sin(dot(p,vec3(127.1,311.7,74.7)))*43758.5453); }
  float noise(vec3 p){ vec3 i=floor(p),f=fract(p); f=f*f*(3.0-2.0*f);
    return mix(mix(mix(hash(i),hash(i+vec3(1,0,0)),f.x),mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
               mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z); }
  void main(){
    float h = clamp(vDir.y*0.5+0.5, 0.0, 1.0);
    vec3 col = mix(uHor, uZen, pow(h, 0.72));
    float n1 = noise(vDir*3.1 + uSeed); float n2 = noise(vDir*6.7 - uSeed + uTime*0.008);
    float neb = smoothstep(0.42, 0.86, n1*0.68 + n2*0.42) * smoothstep(-0.12, 0.42, vDir.y);
    col += uNebA * neb * 0.55;
    col += uNebB * smoothstep(0.55, 0.95, n2) * neb * 0.7;
    vec3 cell = floor(vDir*220.0);
    float star = step(0.9975, hash(cell)) * (0.55 + 0.45*sin(uTime*2.0 + hash(cell+7.0)*40.0));
    col += vec3(star) * smoothstep(-0.05, 0.3, vDir.y);
    gl_FragColor = vec4(col, 1.0);
  }`;

export function buildSky(THREE, planet) {
  const group = new THREE.Group(); group.name = 'sky';
  const uniforms = {
    uZen: { value: new THREE.Color(planet.sky[0]) }, uHor: { value: new THREE.Color(planet.sky[1]) },
    uNebA: { value: new THREE.Color(planet.sky[2]) }, uNebB: { value: new THREE.Color(planet.sky[3]) },
    uTime: { value: 0 }, uSeed: { value: (planet.seed % 97) / 10 },
  };
  const dome = new THREE.Mesh(new THREE.SphereGeometry(42, 32, 20),
    new THREE.ShaderMaterial({ vertexShader: SKY_VERT, fragmentShader: SKY_FRAG, uniforms,
      side: THREE.BackSide, depthWrite: false, fog: false }));
  group.add(dome);

  // deterministic star points (brighter foreground layer over shader stars)
  const rnd = mulberry32(planet.seed ^ 0x51ab), N = 650, pos = new Float32Array(N * 3);
  for (let i = 0; i < N; i++) {
    const a = rnd() * Math.PI * 2, e = -0.16 + rnd() * 1.32, R = 34 + rnd() * 5;
    pos.set([Math.cos(a) * Math.cos(e) * R, Math.sin(e) * R, Math.sin(a) * Math.cos(e) * R - 4], i * 3);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.BufferAttribute(pos, 3));
  group.add(new THREE.Points(g, new THREE.PointsMaterial({ color: 0xffffff, size: 0.13, fog: false,
    transparent: true, opacity: 0.9, depthWrite: false })));

  group.add(glowSprite(THREE, planet.sky[2], 19, [-8, 8, -18], 0.34));
  group.add(glowSprite(THREE, planet.sky[3], 16, [9, 10, -19], 0.3));

  // distant planets, one ringed — palette echoes the hero planet
  const M = (c, r = 0.6) => new THREE.MeshStandardMaterial({ color: c, roughness: r, fog: false });
  const p1 = new THREE.Mesh(new THREE.SphereGeometry(1.55, 28, 20), M(planet.sky[3]));
  p1.position.set(-7.2, 7.0, -15); group.add(p1);
  const ring = new THREE.Mesh(new THREE.TorusGeometry(2.3, 0.17, 10, 56), M(planet.ground[2], 0.4));
  ring.position.copy(p1.position); ring.rotation.set(1.25, 0, 0.42); group.add(ring);
  const p2 = new THREE.Mesh(new THREE.SphereGeometry(0.95, 24, 18), M(planet.sky[2]));
  p2.position.set(7.4, 8.8, -16); group.add(p2);
  const moon = new THREE.Mesh(new THREE.SphereGeometry(0.42, 20, 14), M(0xe8ecff, 0.8));
  moon.position.set(4.6, 10.6, -17); group.add(moon);

  return { group, update(t) { uniforms.uTime.value = t; p1.rotation.y = t * 0.05; ring.rotation.z = 0.42 + t * 0.02; } };
}
