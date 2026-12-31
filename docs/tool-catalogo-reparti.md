# Catalogo tool per reparti — mega-espansione (2026-12-31)

Integrato su richiesta di Mirko ("Ok procedi nei clone e integra tutto").
23 tool nuovi installati portable in `~/workspace/tools/dept-deps`
(zero spesa, pip `--target --no-deps`), test reali **24/24 PASS**
(evidenze in `~/workspace/tools/dept-tests/`). Stato vivo e onesto:
`python3 studio/tool3d_25d.py --status` (sezione `dept`); registro
macchina: `studio/tools_catalog.json`. Presente su disco != pronto:
`ready` solo se il pacchetto esiste davvero in dept-deps.
YouTube non toccato.

---
Base: main `2230009` (PR #397). RAM at start 7.8Gi total / ~1.5Gi available, 4 cores, disk 146G free.
New installs: `~/workspace/tools/dept-deps` (228MB total, pip `--target --no-deps`, system numpy 1.26.4 / Pillow 10.2 / scipy 1.11 reused).
Tests: `~/workspace/tools/dept-tests/test_all.py` + `results.json` + artifacts (428K). **24/24 PASS** after adding small missing deps; peak RSS of whole suite 210MB (colour-science is the hog: import ~1.6–3.4s, RSS 41→191MB).
Use: `PYTHONPATH=~/workspace/tools/dept-deps:~/workspace/tools/pydeps python3 …`

Install groups (time / size delta): tiny-pure 12 pkgs 15s/+11MB · wheels-physics-mesh 5 pkgs 10s/+20MB ·
audio-image-colour 5 pkgs 22s/+153MB (colour-science alone 98MB datasets, skimage 32MB, pedalboard ~23MB) ·
opencolorio 5s/+21MB · missing small deps 12s/+23MB · mypy-extensions 2s/+0MB.

## Already running (from coordinator context, NOT re-run here to save RAM)
three.js WebGL headless (r170, puppeteer-core), Godot 4.8 (Xvfb+llvmpipe), trimesh 5.2.6+manifold3d,
Babylon @babylonjs/core 9.40, pyrender 0.1.45, Mitsuba (218MB deps), Blender 4.2.9 Cycles (Eevee blocked libEGL),
OpenCV headless 4.14, ffmpeg 9.1, Pencil2D. Too heavy/broken: OpenToonz, Krita, Natron, Manim, Synfig.
On disk: blender 1.3G, browsers 282M, godot 197M, pencil2d 211M, babylon 100M, threejs 76M, pyrender-deps 294M, pydeps 233M, trimesh-deps 11M.

## New, tested PASS (evidence in dept-tests/results.json)
| Department | Tool (version) | Tiny real test evidence |
|---|---|---|
| Modeling/sculpting | meshio 5.3.5 + fast-simplification 0.2.0 | displaced sphere PLY roundtrip 812v/1568f → decimated 250v/470f, 0.24s |
| Rigging/animation | pygltflib 1.16.5 | glTF skin joints [0,1] hips→spine roundtrip (morph targets = blendshape container) |
| Rigging/animation, movement timing | easing-functions 1.0.4 | BackEaseOut overshoot 1.375@.5, Bounce/Elastic/Quad curves |
| Materials/textures procedural | opensimplex 0.4.5.1, perlin-noise 1.14 | 128×128 texture PNG range[-0.83,0.82]; perlin samples |
| Lighting/HDRI colour | colour-science 0.4.7 (98MB, heavy import), colorspacious 1.1.2 (light alt) | sRGB→Lab [77.5,18.6,75.6], D65 xy, complementary palette; colorspacious same Lab in 0.01s — prefer it day-to-day |
| Particles/fluids/cloth/physics | pymunk 7.4.0 (5MB) | 3-seg pin-joint ragdoll falls to floor in 2s sim; pinned cloth grid corner settles (145,153) top pinned (100,200) |
| Volumetrics/fog | opensimplex noise3 + numpy (own) | 64×64 fog-density slice mean -0.079 (raymarch in three/Godot shader next) |
| Post-processing | scikit-image 0.26.0 (32MB) | SSIM 0.880, histogram match, 4 cel bands + sobel outline 512px |
| Compositing | blendmodes 2025 | SCREEN blend px (138,108,91) |
| Audio/SFX/music | pretty_midi 0.2.11 + mido 1.3.3 | 4-note jingle.mid 81B, synth 42997 samples |
| Audio/SFX/music | soundfile 0.14.0 + pedalboard 0.9.26 | decay-tone WAV → Chorus+Reverb+Gain+Limiter WAV peak 1.0 |
| QA/vision | scikit-image + OpenCV 4.14 (existing) | SSIM above; Farneback optical flow, cubic upscale+sharpen+NLM denoise PNG |
| Asset generation | svgwrite 1.4.3 | poster.svg 470B |
| Environment generation | shapely 2.2.0 + opensimplex heightmap | crater polygon area 93.0, eroded safe area 59.4 |
| Camera | transforms3d 0.4.2 | 24-frame dolly-in/orbit/shake rig positions+quats |
| Editing/finishing | ffmpeg-python 0.2.0, pysubs2 1.9.1 | lavfi→hue→mp4 4534B; SRT subtitle written |

## Graphic/aesthetic (Mirko addition A)
- **Grading/LUT/OCIO**: opencolorio 2.6.0 PASS (builtin config, sRGB→ACEScg [0.761,0.468,0.081], 25 spaces, 0.08s);
  own warm `.cube` LUT generated (17³) + ffmpeg `lut3d`+`vignette`+`noise` → graded_grain.mp4 51KB PASS. ffmpeg also has haldclut/loudnorm/sidechaincompress.
- **Palette harmony**: colour-science complementary + colorspacious Lab (above).
- **Toon/cel + outline**: skimage cel quantization+sobel PASS; three r170 already ships MeshToonMaterial, OutlinePass,
  UnrealBloomPass, LUTPass, EffectComposer, MMDToonShader, FilmPass, GlitchPass, GTAO/SSAO, BokehPass — Node import verified
  (classes load; WebGL render already proven by coordinator). Godot toon = spatial shader, no addon downloaded (unvetted).
- **Procedural materials/decals**: opensimplex/perlin textures; three DecalGeometry + Parametric/RoundedBox/TextGeometry present in examples/jsm.
- **Typography/thumbnail/poster**: Pillow + 1875 system fonts (Noto/DejaVu) → thumbnail_pillow.png; svgwrite poster; three TextGeometry.
- **Style/reference matching**: skimage match_histograms (mean 0.200→0.293 vs ref 0.340).
- **Cleanup/upscale/sharpen**: OpenCV cubic+unsharp+NLM PASS. Real-ESRGAN: **deferred** — needs torch (wheel max 547MB + CUDA deps), basicsr/gfpgan; RAM/disk not worth it vs OpenCV for cartoon frames.
- **Grain/vignette/glow**: numpy+Pillow grain/vignette/glow PNG PASS; ffmpeg noise/vignette PASS; bloom via UnrealBloomPass.
- **Composition QA**: skimage SSIM + OpenCV flow/edges; rule-of-thirds scoring = own code next.

## Movement (Mirko addition B)
- **Mocap/retargeting**: bvh 0.3 PASS (Hips/Spine, 3 frames parsed); three SkeletonUtils exports clone/retarget/retargetClip (Node-verified).
  Free data (CMU BVH, AMASS) = license-check before use, nothing downloaded.
- **Procedural gait**: numpy foot trajectory (x range ±1, lift 0.30) PASS (own code).
- **IK/FK**: ikpy 5.1.1 PASS (target [1.2,0.8,0] reached exactly); three CCDIKSolver present; Godot SkeletonIK3D built-in (context).
- **Ragdoll/soft body**: pymunk ragdoll+cloth PASS (above). pybullet deferred (wheel 103MB, import RAM unknown; Godot physics + pymunk cover 2.5D).
- **Cloth/hair approx**: pymunk damped-spring grid PASS; hair = chain of springs same code.
- **Facial blendshapes**: numpy morph interpolation @0.7 PASS; pygltflib morph-target container.
- **Camera rigs**: transforms3d dolly/orbit/shake PASS.
- **Easing/timing, anticipation/overshoot**: easing-functions Back/Bounce/Elastic PASS; gag squash-Y sequence [1,.85,.7,1.25,1.1,1] (own).
- **Optical-flow inbetweening**: OpenCV Farneback PASS; ffmpeg minterpolate filter present.
- **Motion blur**: ffmpeg tblend average → motionblur.mp4 PASS; three AfterimagePass present.
- **Gag choreography**: easing + squash + pymunk ragdoll combo = wire next.

## Deferred / rejected (PyPI wheel sizes checked, not installed)
pybullet 3.2.7 (103MB) defer · pymeshlab 2025.7 (107MB) defer, meshio+fast-simplification cover ·
open3d 0.20 (401MB) reject · torch 2.16 (547MB+) reject → Real-ESRGAN/rembg/mediapipe deferred
(rembg wheel tiny but needs onnxruntime+model download; mediapipe 34MB+opencv-contrib) ·
moviepy 2.2.1 (58MB wheel) defer, ffmpeg-python covers · pyopenvdb sdist-only (build) reject ·
sox not installed, pedalboard covers FX · Material Maker / Godot & Blender third-party addons: GUI/unvetted, none downloaded;
use built-ins (Godot AnimationTree/physics/shaders, Blender Cycles nodes) + three examples/jsm (physics: Ammo/Jolt/Rapier wrappers present, engines not installed).

## Wire next (priority)
1. three.js: MeshToonMaterial+OutlinePass+UnrealBloomPass+LUTPass (warm_grade.cube) in ORBIT renderer; DecalGeometry for suit patches.
2. pymunk ragdoll/gag physics → keyframe export for 2.5D engine; ikpy/CCDIK for astronaut limbs; easing-functions timing charts in director.
3. opensimplex texture/heightmap/fog generator module; shapely set-layout safe-zones.
4. Audio: pretty_midi jingles + pedalboard SFX chain + ffmpeg loudnorm finishing preset; pysubs2 captions.
5. QA gate: skimage SSIM + OpenCV flow vs reference frames; colorspacious palette check (avoid colour-science import in hot path).
6. OCIO ACEScg pipeline only if Blender/three colour mismatch appears; ffmpeg lut3d is the cheap path.

## DINAMISMO — quality gate nominato (Mirko, 2026-12-31)

"Deve esserci pure dinamismo": ogni short deve superare il gate
dinamismo prima della pubblicazione. Capacita' first-class:

- **Camera dinamica**: whip pan, push-in, orbit, tracking laterale,
  shake d'impatto, speed ramp (slow-mo -> scatto). Rig in
  `studio/orbit3d/envfx/motion.mjs` (CAMERA_RIGS + whipPan/tracking/
  speedRamp/beatCut) e transforms3d per previsualizzazione.
- **Caos fisico**: pymunk ragdoll/cloth, rimbalzi, detriti; Godot
  physics per le scene 3D.
- **Particelle/scie/onde d'urto**: three.js Points/trail, shockwave
  ring, speed lines; envfx effects.
- **Beat-cutting/pacing**: tagli sul beat (pretty_midi/mido per la
  griglia musicale, ffmpeg per il montaggio), easing-functions per
  anticipazione/overshoot.
- **Metriche QA dinamismo** (misurate, non a occhio): motion energy
  (frame-diff medio), movimento camera (delta posizione/angolo),
  cut rate (tagli/minuto), jerk (derivata dell'accelerazione, OpenCV
  optical flow), frozen % (frame quasi identici: deve restare bassa).
  Strumenti: OpenCV Farneback, scikit-image SSIM/frame-diff, ffmpeg
  signalstats. Gate: frozen % alta o motion energy piatta = short
  respinto e rigenerato, come per gli altri QA.
