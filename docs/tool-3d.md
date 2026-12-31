# Tool 3D — potenziamento AION ORBIT (2026-12-31)

Richiesta di Mirko: "devi aggiungere altri tool 3D, devi aggiungere più
cose per farli meglio". Regole: zero spesa, portable in
`~/workspace/tools/`, guardia RAM (VM 4 core / 7.8GB), niente tool
dichiarati pronti se non girano davvero.

## Gira davvero qui (misurato)

| Tool | Versione / dove | Uso nel motore | Misura |
|---|---|---|---|
| three.js + puppeteer-core + chrome-headless-shell | three 0.170, `tools/threejs/`, shell 159 `tools/browsers/` | **3D vero animato**: astronauta riggato a gerarchia (arti a tubo, guanti, casco vetro), alieno, robot, pianeta gelatina con ripple sui vertici a ogni atterraggio, particelle teleport a spirale, anelli, stelle/nebulose, rocce fluttuanti, ombre morbide PCF, camera push-in/orbita/shake. Scena: `studio/orbit3d/scene.html`, cattura frame deterministica `render_frames.mjs` | WebGL 2.0 SwiftShader; frame 540×960 ~0,67s singolo worker, 3 worker paralleli su range |
| Blender | 4.2.9 portable `tools/blender-4.2.9/` | Cycles CPU hero still/asset; Eevee/Workbench/Grease Pencil **bloccati** (manca `libEGL.so.1`, apt senza sorgenti, testato anche `blender-softwaregl`) | still pianeta 512px ≈38s |
| FFmpeg | sistema | encode 720×1280, loudnorm, finishing | — |
| OpenCV headless | `tools/pydeps/` | QA movimento/jerk | — |

Note oneste:
- Il Chrome di sistema (`/opt/meta-chromium/chrome`) **non** è usabile da
  puppeteer: "Hatch WebGL domain policy is required". Serve
  chrome-headless-shell portable (scaricato gratuito, ~150MB).
- SwiftShader è rendering software: niente GPU vera. 540×960 a 24fps con
  3 worker è il compromesso misurato; upscale lanczos a 720×1280 in encode.
- I personaggi sono costruiti da primitive three.js (capsule/sfere) con
  gerarchia di ossa: 3D vero con luce/ombre/volume, ma non modelli
  scolpiti né blendshape facciali.

## Inventario altri tool 3D (test reali 2026-12-31)

Scoperta chiave: Xvfb + Mesa **llvmpipe** presenti (OpenGL 4.5 GLX):
diversi tool renderizzano sotto `xvfb-run`. Mancano `libEGL.so.1`,
`libOSMesa` e ICD Vulkan.

| Tool | Esito reale | Misura | Ruolo |
|---|---|---|---|
| **Godot 4.8** | ✅ renderizza sotto Xvfb/llvmpipe (`gl_compatibility`), Movie Maker `--write-movie --fixed-fps` OK; `--headless` = dummy, non usarlo per frame | 392MB RSS; 30 frame 640×360 in 4,75s | motore realtime principale futuro: fisica/animazione/frame deterministici |
| **trimesh 5.2.6 + manifold3d** | ✅ boolean CSG, GLB/OBJ/STL, raycast (usare `--no-deps`: numpy 2.6 rompe scipy sistema) | 82MB RSS, test 0,64s | preparazione asset, QA mesh |
| **Babylon.js 9.40** | ✅ WebGL2 SwiftShader, ma warm-up shader ~90 frame, più pesante di three.js | 242MB RSS | alternativa web, three.js resta preferito |
| **pyrender 0.1.45** | ✅ sotto Xvfb/GLX; backend egl/osmesa bloccati | 262MB RSS, render 0,64s | QA rapida mesh, depth/mask |
| **Mitsuba 3.10** | ✅ path tracing CPU `llvm_ad_rgb` | 144MB RSS, 320×180 16spp 0,61s | still hero/poster, alternativa leggera a Cycles |
| Open3D-cpu | ❌ import bloccato `libEGL.so.1` (rimosso) | — | — |
| LuxCore pyluxcore | ❌ hang >90s preprocessing luci (rimosso) | — | coperto da Mitsuba/Cycles |
| Material Maker 1.8 | ❌ segfault: manca Vulkan `VK_KHR_surface` (rimosso) | — | texture procedurali bloccate senza lavapipe |
| ArmorPaint | ⛔ build pronte a pagamento, sorgente build pesante GUI | — | fuori zero-spend |
| MakeHuman | ⛔ ~251MB GUI, umani realistici poco utili qui | — | basso valore |
| UPBGE / Armory3D | ⛔ Eevee/libEGL o SDK pesante, ridondanti con Godot | — | sconsigliati |

Installazioni rimaste in `~/workspace/tools/`: `godot/`, `trimesh-deps/`,
`mitsuba-deps/`, `pyrender-deps/`, `babylon/`, `test3d/` (script test).
Possibile sblocco futuro: estrarre .deb Mesa (libegl/lavapipe) in tools
con `LD_LIBRARY_PATH` potrebbe sbloccare Eevee/Open3D/Material Maker.
Stato vivo: `studio/tool3d_25d.py --status` + rack software.

## Pipeline ibrida

1. **Shot eroe 3D** three.js (personaggi/pianeta/FX) — default ORBIT.
2. **Asset hero Blender Cycles** (pianeti/oggetti) come plate/sprite.
3. **Cel 2D a strati** esistente per gag piatte e compositing.
4. Export mesh GLB/OBJ (trimesh) per scambiare asset tra tool.

Prova: Ep.1 Pianeta Gelatina rifatto in 3D vero
(`aion-orbit-ep1-3d-vero.mp4`, 18s, 720×1280, 24fps, niente voci,
musica+SFX sintetizzati sincronizzati, loudnorm).
