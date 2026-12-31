# envfx — ambienti / luci / effetti / stile / movimento / DINAMISMO

Integrato in main 2026-12-31 su ok di Mirko ("integra tutto").
THREE iniettato, zero dipendenze; ogni effetto e' funzione pura del
tempo assoluto `t` (scrub-safe, re-render identico).

Moduli: `core` (RNG/noise/terrain/registro pianeti), `sky`,
`terrain` (jelly/mirror/water/cheese), `effects` (teleport,
particelle, trail, shockwave, speed lines, meteo), `lights`
(6 rig + colour script), `style` (toon/outline/grading/palette/
composition QA), `motion` (easing, gait, IK, spring chain,
camera rigs), `index` (`buildPlanetScene`).

Pianeti: Gelatina (Ep.1), Specchio (Ep.2), Bolle (Ep.6),
Formaggio (Ep.9).

## DINAMISMO (quality gate nominato da Mirko)
Camera: whipPan, pushIn, orbit, tracking, shake, crane, handheld;
`speedRamp` (slow-mo -> scatto), `beatCutTimes` (tagli sul beat),
`dynamismQA` (motion energy, frozen %, jerk, cut rate: frozen alto
o energia piatta = short respinto). Caos fisico/particelle/scie/
shockwave in effects + pymunk/Godot (vedi
docs/tool-catalogo-reparti.md).

Uso:
```js
import { buildPlanetScene } from './envfx/index.mjs';
const env = buildPlanetScene(THREE, scene, renderer, 'specchio',
  { toon: true, outlines: true, grade: 'mirrorIce' });
env.frameAt(camera, t, 'whipPan');
```
Test: `node --test studio/orbit3d/envfx/envfx.test.mjs` (9/9).
Proof: `node studio/orbit3d/envfx/render-proof.mjs`.
