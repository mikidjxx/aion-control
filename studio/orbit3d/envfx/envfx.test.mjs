// Pure-logic tests: node --test studio/orbit3d/envfx/envfx.test.mjs
import { test } from 'node:test';
import assert from 'node:assert/strict';
import { PLANETS, EFFECTS, LIGHT_RIGS, mulberry32, scatterPoints, terrainHeight, planetById } from './core.mjs';
import { RIGS, COLOR_SCRIPTS, sampleColorScript, blendRigs } from './lights.mjs';
import { GRADE_PRESETS, PLANET_GRADE, paletteHarmony, contrastRatio, compositionQA, THUMB_PRESETS } from './style.mjs';
import { EASINGS, timingChart, actionCurve, gaitCycle, solveIK2Bone, SpringChain, CAMERA_RIGS, squashStretch, speedRamp, beatCutTimes, dynamismQA } from './motion.mjs';
import { EFFECT_BUILDERS } from './effects.mjs';

test('planet library: Gelatina + Specchio + 2 more, fully specified', () => {
  assert.ok(Object.keys(PLANETS).length >= 4);
  for (const id of ['gelatina', 'specchio', 'bolle', 'formaggio']) {
    const p = planetById(id);
    assert.equal(p.sky.length, 4); assert.equal(p.ground.length, 3);
    assert.ok(p.props.length >= 3); assert.ok(p.inhabitants.length >= 3);
    assert.ok(LIGHT_RIGS.includes(p.lightRig)); assert.ok(PLANET_GRADE[id] in GRADE_PRESETS);
  }
  assert.throws(() => planetById('nope'), /unknown planet/);
});

test('deterministic RNG + scatter + terrain', () => {
  const a = mulberry32(99), b = mulberry32(99);
  assert.deepEqual([a(), a(), a()], [b(), b(), b()]);
  const p = PLANETS.specchio;
  assert.deepEqual(scatterPoints(p.seed, 20), scatterPoints(p.seed, 20));
  assert.notDeepEqual(scatterPoints(p.seed, 20), scatterPoints(p.seed + 1, 20));
  assert.equal(terrainHeight(p, 0.4, 0.2), terrainHeight(p, 0.4, 0.2));
  assert.ok(Math.abs(terrainHeight(p, 0, 0)) < 0.05, 'stage stays flat for actors');
  assert.ok(terrainHeight(p, 7.4, 0) < -1, 'planet cap falls away at rim');
});

test('effects + rigs catalogues are complete', () => {
  for (const name of EFFECTS) assert.equal(typeof EFFECT_BUILDERS[name], 'function', name);
  for (const name of LIGHT_RIGS) assert.ok(RIGS[name].key && RIGS[name].rim, name);
});

test('colour scripts lerp rigs over time', () => {
  const start = sampleColorScript('dayNight', 0), mid = sampleColorScript('dayNight', 11);
  assert.equal(start.key[0], RIGS.mirrorNoon.key[0]);
  assert.notEqual(mid.key[0], start.key[0]);
  assert.ok(mid.exposure > 0.9 && mid.exposure < 1.2);
  assert.equal(blendRigs(RIGS.night, RIGS.mirrorNoon, 0).exposure, RIGS.night.exposure);
  assert.ok(Object.keys(COLOR_SCRIPTS).length >= 2);
});

test('grading, palette harmony, composition QA, thumbnails', () => {
  for (const g of Object.values(GRADE_PRESETS)) assert.ok(g.sat > 0 && g.gamma > 0);
  const h = paletteHarmony(PLANETS.gelatina);
  assert.ok(h.accentOnGround > 1); assert.equal(h.triadic.length, 2);
  assert.ok(contrastRatio(0xffffff, 0x000000) > 20);
  const good = compositionQA([{ x: 1 / 3, y: 1 / 3, label: 'astro' }, { x: 2 / 3, y: 2 / 3, label: 'alien' }]);
  assert.equal(good.score, 100);
  const bad = compositionQA([{ x: 0.99, y: 0.02, label: 'astro' }]);
  assert.ok(bad.score < 80 && bad.issues.length >= 1);
  assert.equal(THUMB_PRESETS.vertical.w, 720);
});

test('easing / timing charts / anticipation-overshoot', () => {
  for (const [name, f] of Object.entries(EASINGS)) {
    assert.ok(Math.abs(f(0)) < 0.3, `${name} starts near 0`);
    assert.ok(Math.abs(f(1) - 1) < 1e-6, `${name} ends at 1`);
  }
  assert.ok(EASINGS.easeOutBack(0.8) > 1, 'overshoot exceeds target');
  assert.ok(EASINGS.easeInBack(0.3) < 0, 'anticipation goes negative');
  const chart = timingChart('easeOutCubic', 12);
  assert.equal(chart.points.length, 13);
  assert.ok(chart.spacing[0] > chart.spacing[11], 'slow-out spacing shrinks');
  assert.ok(actionCurve('jump', 0.12) < 0, 'wind-up before jump');
  assert.ok(actionCurve('jump', 0.78) > 1, 'overshoot at landing pose');
  assert.ok(Math.abs(actionCurve('jump', 1) - 1) < 0.05, 'settles on target');
  const sq = squashStretch(3); assert.ok(sq.sy > 1 && sq.sx < 1, 'stretch thins');
});

test('camera rigs, gait, IK, spring chain', () => {
  for (const [name, rig] of Object.entries(CAMERA_RIGS)) {
    const pose = rig(2.5, [0, 1.7, 0], { at: 2.4 });
    assert.equal(pose.pos.length, 3, name); assert.ok(pose.pos.every(Number.isFinite), name);
  }
  const g0 = gaitCycle(0, { style: 'run' }), g1 = gaitCycle(0.25, { style: 'run' });
  assert.ok(Math.abs(g0.legL) < 1e-9 && g1.legL > 0.9, 'legs swing in phase');
  assert.ok(gaitCycle(0.1, { style: 'bounce' }).bobY > gaitCycle(0.1, { style: 'walk' }).bobY);
  const ik = solveIK2Bone(0.7, 0.5, 0.6, 0.55, 1);
  assert.ok(ik.reachable);
  assert.ok(Math.hypot(ik.tip[0] - 0.7, ik.tip[1] - 0.5) < 1e-6, 'IK tip reaches target');
  assert.equal(solveIK2Bone(3, 0, 0.6, 0.55).reachable, false);
  const chain = new SpringChain(5);
  let angles;
  for (let i = 0; i < 90; i++) angles = chain.update(1 / 60, Math.sin(i / 9) * 0.5, 1.6, 0.4);
  assert.equal(angles.length, 5); assert.ok(angles.every(Number.isFinite));
  assert.ok(Math.abs(angles[4]) > 0.01, 'tip lags behind anchor (secondary motion)');
});

test('dinamismo: whipPan/tracking rigs move the camera', () => {
  const a = CAMERA_RIGS.whipPan(0), b = CAMERA_RIGS.whipPan(0.45);
  assert.ok(Math.abs(a.pos[0] - b.pos[0]) > 5, 'whip pan swings wide');
  const c = CAMERA_RIGS.tracking(0), d = CAMERA_RIGS.tracking(4);
  assert.notDeepEqual(c.pos, d.pos);
});

test('dinamismo: speedRamp, beatCutTimes, dynamismQA gate', () => {
  assert.ok(speedRamp(1) < 0.5, 'slow-mo segment compresses time');
  assert.ok(speedRamp(1.6) > speedRamp(1) + 1, 'scatto segment expands');
  assert.equal(beatCutTimes(120, 2).length, 4);
  const lively = dynamismQA(Array.from({length: 90}, (_, i) => 0.03 + 0.02 * Math.sin(i)),
    { duration: 15, cutTimes: beatCutTimes(120, 15, { subdivision: 0.5 }) });
  assert.equal(lively.pass, true); assert.ok(lively.cutRatePerMin > 0);
  const frozen = dynamismQA(new Array(90).fill(0.0001), { duration: 15 });
  assert.equal(frozen.pass, false); assert.equal(frozen.frozenPct, 100);
});
