// Proof reale: importa le stesse versioni pinnate da vendor locale
// (~/workspace/aion-software-online-vendor, fuori repo) ed esercita le API.
import { writeFileSync } from "node:fs";
import { SOFTWARE_ONLINE, arenaLayout, cuePlan, createPhysicsWorld } from "./software_online.mjs";

const vendor = new URL("../../aion-software-online-vendor/node_modules/", import.meta.url);
const Matter = (await import(new URL("matter-js/build/matter.js", vendor))).default;
const PIXI = await import(new URL("pixi.js/lib/index.mjs", vendor));
const Tone = await import(new URL("tone/build/esm/index.js", vendor));

const checks = [];
const check = (name, ok, detail) => checks.push({ name, ok: !!ok, detail });

check("3 software online", SOFTWARE_ONLINE.length === 3, SOFTWARE_ONLINE.map((s) => `${s.name}@${s.version}`).join(", "));
check("licenze MIT", SOFTWARE_ONLINE.every((s) => s.license === "MIT"), "PixiJS/Matter.js/Tone.js MIT, uso commerciale con notice");
check("CDN pinnate, niente latest", SOFTWARE_ONLINE.every((s) => s.cdn.includes(`@${s.version}/`) && !s.cdn.includes("latest")), SOFTWARE_ONLINE.map((s) => s.cdn).join(" | "));

const layout = arenaLayout(540, 960);
check("scala 1.615", Math.abs(layout.scale - 4.2 / 2.6) < 1e-9, layout.scale.toFixed(4));
check("Aion sinistra rivale destra", layout.aion.x < layout.rival.x, `${layout.aion.x} < ${layout.rival.x}`);
check("margini >=24px", layout.aion.x - layout.aion.w / 2 >= 24 && 540 - (layout.rival.x + layout.rival.w / 2) >= 24,
  `sx ${(layout.aion.x - layout.aion.w / 2).toFixed(1)} dx ${(540 - layout.rival.x - layout.rival.w / 2).toFixed(1)}`);

// Fisica vera Matter: roccia cade, corpi restano finiti e ai lati giusti.
const world = createPhysicsWorld(Matter, layout);
const before = world.snapshot();
let snap = before;
for (let i = 0; i < 240; i++) snap = world.step(1000 / 60);
const rockFall = snap.rock.y - before.rock.y;
check("Matter roccia cade >80px", rockFall > 80, `caduta ${rockFall.toFixed(1)}px, y finale ${snap.rock.y}`);
check("Matter corpi finiti", [snap.aion, snap.rival, snap.rock].every((b) => Number.isFinite(b.x + b.y + b.angle)), JSON.stringify(snap));
check("Matter asse preservato", snap.aion.x < snap.rival.x, `${snap.aion.x} < ${snap.rival.x}`);
world.impulse("rock", 0.02, -0.05);
for (let i = 0; i < 30; i++) snap = world.step(1000 / 60);
check("Matter impulso muove roccia", Math.abs(snap.rock.x - layout.rock.x) > 1 || snap.rock.speed > 0.1, JSON.stringify(snap.rock));
world.destroy();

// Pixi vero (geometria, senza canvas): anello ruggito + braci + container.
const g = new PIXI.Graphics();
g.ellipse(0, 0, 120, 74).stroke({ width: 5, color: 0xffc933, alpha: 0.9 });
for (let i = 0; i < 90; i++) g.circle((i * 67) % 540 - 270, (i * 131) % 960 - 480, 2.5).fill({ color: 0xff7a1a, alpha: 0.75 });
const bounds = g.getBounds();
const stage = new PIXI.Container();
stage.addChild(g);
check("Pixi Graphics bounds reali", bounds.width > 200 && bounds.height > 120, `${bounds.width.toFixed(1)}x${bounds.height.toFixed(1)}`);
check("Pixi Application/Container/BlurFilter", !!(PIXI.Application && PIXI.Container && PIXI.BlurFilter), "classi presenti nella build 8.24.0");

// Tone vero (conversione frequenze; audio solo dopo gesto utente).
const a4 = Tone.Frequency("A4").toFrequency();
const plan = cuePlan();
check("Tone Frequency A4=440", Math.abs(a4 - 440) < 1e-6, `${a4} Hz`);
check("Tone synth presenti", !!(Tone.MembraneSynth && Tone.NoiseSynth && Tone.MetalSynth && Tone.Limiter), "Membrane/Noise/Metal/Limiter");
check("cue plan monotono", plan.every((c, i) => i === 0 || c.at > plan[i - 1].at), plan.map((c) => `${c.kind}@${c.at}`).join(", "));

const gate = {
  pass: checks.every((c) => c.ok),
  checks,
  software: SOFTWARE_ONLINE,
  layout, before, after: snap, rockFallPx: +rockFall.toFixed(2),
  pixiBounds: { width: +bounds.width.toFixed(2), height: +bounds.height.toFixed(2) },
  toneA4Hz: a4,
  note: "Proof Node su API reali vendor; overlay Pixi canvas e audio Tone vanno verificati in browser Mirko/PC (WebGL/WebGPU + gesto utente).",
};
writeFileSync(new URL("./gate.json", import.meta.url), JSON.stringify(gate, null, 2) + "\n");
console.log(JSON.stringify({ pass: gate.pass, checks: checks.map((c) => `${c.ok ? "PASS" : "FAIL"} ${c.name}: ${c.detail}`) }, null, 2));
if (!gate.pass) process.exit(1);
