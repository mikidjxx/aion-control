// AION — software online gratuiti integrati direttamente nel codice.
// Nessuna chiave, nessun account, nessuna carta: librerie open-source MIT
// caricate da CDN con versione pinnata, oppure iniettate da vendor locale
// (stesse versioni) per test/CI. Le notice MIT restano nei pacchetti.
export const SOFTWARE_ONLINE = Object.freeze([
  Object.freeze({
    id: "pixijs", name: "PixiJS", version: "8.24.0", license: "MIT",
    role: "overlay VFX 2D WebGPU/WebGL: anelli ruggito, braci, glow, particelle",
    source: "https://github.com/pixijs/pixijs",
    cdn: "https://cdn.jsdelivr.net/npm/pixi.js@8.24.0/dist/pixi.min.mjs",
    kind: "esm",
  }),
  Object.freeze({
    id: "matterjs", name: "Matter.js", version: "0.20.0", license: "MIT",
    role: "fisica corpi rigidi 2D: peso, contatti, rocce, recoil, cadute",
    source: "https://github.com/liabru/matter-js",
    cdn: "https://cdn.jsdelivr.net/npm/matter-js@0.20.0/build/matter.min.js",
    kind: "script", global: "Matter",
  }),
  Object.freeze({
    id: "tonejs", name: "Tone.js", version: "15.1.22", license: "MIT",
    role: "audio Web Audio: cue ruggito/morso/slam sincronizzati ai beat",
    source: "https://github.com/Tonejs/Tone.js",
    cdn: "https://cdn.jsdelivr.net/npm/tone@15.1.22/build/Tone.js",
    kind: "script", global: "Tone",
  }),
]);

export const ARENA = Object.freeze({
  aionHeightM: 2.6, rivalHeightM: 4.2,
  get scale() { return this.rivalHeightM / this.aionHeightM; }, // 1.615
  megalodons: 1, goldTeeth: 1, rivalRedEye: "right-anatomical",
});

// Layout puro (testabile senza browser): Aion sinistra, rivale destra,
// altezze in rapporto 1.615, margini >= 24px su 540x960.
export function arenaLayout(width = 540, height = 960) {
  const groundY = Math.round(height * 0.82);
  const aionH = Math.round(height * 0.30);
  const rivalH = Math.round(aionH * ARENA.scale);
  return Object.freeze({
    width, height, groundY,
    aion: Object.freeze({ x: Math.round(width * 0.30), y: groundY - aionH / 2, w: Math.round(aionH * 0.42), h: aionH, side: "left" }),
    rival: Object.freeze({ x: Math.round(width * 0.72), y: groundY - rivalH / 2, w: Math.round(rivalH * 0.46), h: rivalH, side: "right" }),
    rock: Object.freeze({ x: Math.round(width * 0.47), y: groundY - 26, r: 26 }),
    scale: ARENA.scale,
  });
}

// Piano cue puro: tempi in secondi dal beat, nessun audio finché Mirko
// non fa un gesto utente (policy autoplay browser).
export function cuePlan() {
  return Object.freeze([
    Object.freeze({ at: 0.90, kind: "inhale", note: "C3", dur: 0.35 }),
    Object.freeze({ at: 1.35, kind: "roar", note: "G2", dur: 0.70 }),
    Object.freeze({ at: 2.45, kind: "bite", note: "C2", dur: 0.22 }),
    Object.freeze({ at: 3.50, kind: "slam", note: "G1", dur: 0.45 }),
    Object.freeze({ at: 5.00, kind: "red-eye-zap", note: "E6", dur: 0.30 }),
  ]);
}

const scriptCache = new Map();
export function loadScriptOnce(src, globalName) {
  if (typeof document === "undefined") return Promise.reject(new Error("loadScriptOnce: serve browser"));
  if (globalThis[globalName]) return Promise.resolve(globalThis[globalName]);
  if (!scriptCache.has(src)) {
    scriptCache.set(src, new Promise((resolve, reject) => {
      const s = document.createElement("script");
      s.src = src; s.async = true; s.crossOrigin = "anonymous";
      s.onload = () => globalThis[globalName] ? resolve(globalThis[globalName]) : reject(new Error(`globale ${globalName} assente dopo ${src}`));
      s.onerror = () => reject(new Error(`caricamento fallito: ${src}`));
      document.head.appendChild(s);
    }));
  }
  return scriptCache.get(src);
}

export async function loadOnlineLibs(injected = {}) {
  const byId = Object.fromEntries(SOFTWARE_ONLINE.map((s) => [s.id, s]));
  const [pixi, matter, tone] = await Promise.all([
    injected.pixi ?? import(/* @vite-ignore */ byId.pixijs.cdn),
    injected.matter ?? loadScriptOnce(byId.matterjs.cdn, byId.matterjs.global),
    injected.tone ?? loadScriptOnce(byId.tonejs.cdn, byId.tonejs.global),
  ]);
  return { pixi, matter, tone };
}

// Mondo fisico Matter: corpi Aion/rivale/roccia su suolo, step deterministico.
export function createPhysicsWorld(Matter, layout = arenaLayout()) {
  const engine = Matter.Engine.create();
  engine.gravity.y = 1;
  const ground = Matter.Bodies.rectangle(layout.width / 2, layout.groundY + 20, layout.width * 2, 40, { isStatic: true, label: "ground" });
  const aion = Matter.Bodies.rectangle(layout.aion.x, layout.aion.y, layout.aion.w, layout.aion.h, { label: "aion", restitution: 0.05, friction: 0.8 });
  const rival = Matter.Bodies.rectangle(layout.rival.x, layout.rival.y, layout.rival.w, layout.rival.h, { label: "rival", restitution: 0.05, friction: 0.9 });
  const rock = Matter.Bodies.circle(layout.rock.x, layout.rock.y - 120, layout.rock.r, { label: "lava-rock", restitution: 0.35, friction: 0.6 });
  Matter.Composite.add(engine.world, [ground, aion, rival, rock]);
  return {
    engine, bodies: { ground, aion, rival, rock },
    step(dtMs = 1000 / 60) { Matter.Engine.update(engine, dtMs); return this.snapshot(); },
    impulse(label, x, y) { const b = this.bodies[label]; if (b) Matter.Body.applyForce(b, b.position, { x, y }); },
    snapshot() {
      const p = (b) => ({ x: +b.position.x.toFixed(2), y: +b.position.y.toFixed(2), angle: +b.angle.toFixed(4), speed: +b.speed.toFixed(3) });
      return { aion: p(aion), rival: p(rival), rock: p(rock) };
    },
    destroy() { Matter.Composite.clear(engine.world, false); Matter.Engine.clear(engine); },
  };
}

// Overlay Pixi: anelli oro ruggito + braci + marker corpi sincronizzati
// alla fisica Matter. Solo browser (serve canvas WebGL/WebGPU).
export async function createPixiOverlay(PIXI, container, layout = arenaLayout()) {
  const app = new PIXI.Application();
  await app.init({ width: layout.width, height: layout.height, backgroundAlpha: 0, antialias: true });
  container.appendChild(app.canvas);
  const rings = new PIXI.Graphics();
  const embers = new PIXI.Graphics();
  const markers = new PIXI.Graphics();
  app.stage.addChild(rings, embers, markers);
  const seeds = Array.from({ length: 90 }, (_, i) => ({ x: (i * 67) % layout.width, y: (i * 131) % layout.height, s: 0.4 + (i % 7) * 0.13 }));
  let t = 0;
  const draw = (snap) => {
    rings.clear(); embers.clear(); markers.clear();
    for (let i = 0; i < 3; i++) {
      const r = 30 + ((t * 90 + i * 46) % 138);
      rings.ellipse(layout.aion.x + 40, layout.aion.y - layout.aion.h * 0.32, r, r * 0.62)
        .stroke({ width: 5, color: 0xffc933, alpha: Math.max(0, 0.85 - r / 170) });
    }
    for (const e of seeds) {
      const y = layout.height - ((layout.height - e.y + t * 55 * e.s) % layout.height);
      embers.circle(e.x + Math.sin(t * 2 + e.y) * 6, y, 1.6 + e.s * 1.8).fill({ color: 0xff7a1a, alpha: 0.75 });
    }
    if (snap) {
      markers.roundRect(snap.aion.x - layout.aion.w / 2, snap.aion.y - layout.aion.h / 2, layout.aion.w, layout.aion.h, 18)
        .stroke({ width: 3, color: 0xffc933, alpha: 0.9 });
      markers.roundRect(snap.rival.x - layout.rival.w / 2, snap.rival.y - layout.rival.h / 2, layout.rival.w, layout.rival.h, 22)
        .stroke({ width: 3, color: 0xff2a2a, alpha: 0.9 });
      markers.circle(snap.rock.x, snap.rock.y, layout.rock.r).fill({ color: 0xff5a00, alpha: 0.85 });
    }
  };
  let lastSnap = null;
  app.ticker.add((ticker) => { t += ticker.deltaMS / 1000; draw(lastSnap); });
  return {
    app,
    sync(snap) { lastSnap = snap; draw(snap); },
    destroy() { app.destroy(true, { children: true }); },
  };
}

// Cue Tone: da chiamare SOLO dentro gesto utente (click/tap Mirko).
export async function playCues(Tone, plan = cuePlan()) {
  await Tone.start();
  const limiter = new Tone.Limiter(-1).toDestination();
  const roar = new Tone.MembraneSynth({ octaves: 6 }).connect(limiter);
  const bite = new Tone.NoiseSynth({ noise: { type: "white" } }).connect(limiter);
  const zap = new Tone.MetalSynth().connect(limiter);
  const now = Tone.now() + 0.05;
  for (const cue of plan) {
    const at = now + cue.at;
    if (cue.kind === "bite") bite.triggerAttackRelease(cue.dur, at, 0.8);
    else if (cue.kind === "red-eye-zap") zap.triggerAttackRelease(cue.note, cue.dur, at, 0.35);
    else roar.triggerAttackRelease(cue.note, cue.dur, at, cue.kind === "roar" ? 0.95 : 0.6);
  }
  return { startedAt: now, cues: plan.length };
}

// Stack completo per la pagina AION: fisica + overlay + audio su richiesta.
export async function createAionOnlineStack({ container, width = 540, height = 960, libs } = {}) {
  const { pixi, matter, tone } = await loadOnlineLibs(libs ?? {});
  const layout = arenaLayout(width, height);
  const physics = createPhysicsWorld(matter, layout);
  const overlay = container ? await createPixiOverlay(pixi, container, layout) : null;
  let raf = 0, last = performance.now();
  const loop = (now) => {
    const dt = Math.min(33, now - last); last = now;
    const snap = physics.step(dt);
    overlay?.sync(snap);
    raf = requestAnimationFrame(loop);
  };
  return {
    layout, physics, overlay,
    start() { cancelAnimationFrame(raf); last = performance.now(); raf = requestAnimationFrame(loop); },
    stop() { cancelAnimationFrame(raf); },
    playCues: () => playCues(tone),
    destroy() { this.stop(); overlay?.destroy(); physics.destroy(); },
  };
}
