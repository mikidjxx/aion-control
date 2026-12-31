# Tool di animazione e software — inventario onesto (2026-12-31)

Richiesta di Mirko: aggiungere **tool** (non un topo) al motore AION, con
priorità ai tool di **animazione**. Regole: zero spesa, portable in
`~/workspace/tools/`, guardia RAM (VM 7.8GB, liberi ~0.7–1.6GB), niente
tool dichiarati pronti se non girano davvero.

## Gira davvero qui (misurato)

| Tool | Versione / dove | Uso nel motore | Misura |
|---|---|---|---|
| FFmpeg | 9.1 sistema | finishing curves/eq/unsharp/vignette, loudnorm, minterpolate opzionale, encode | finishing Ep.1 remake (vedi report) |
| Blender | 4.2.9 portable `tools/blender-4.2.9/` | Cycles CPU: pianeta gelatina hero Ep.1 (`studio/orbit_planet_blender.py`) | still 512px, 32 samples+denoise ≈38s |
| OpenCV headless | 4.14 `tools/pydeps/` | QA jerk/frame-diff/optical-flow, inbetween flow | QA Ep.1 vecchio vs remake |
| Pencil2D | 0.7.2 AppImage estratta `tools/pencil2d/` (sha256 verificato) | frame-by-frame, export CLI via `xvfb-run -a` (Qt senza plugin offscreen) | `--help`/export CLI ok in <1s |
| Pillow+numpy | sistema | cel a strati, compositing, squash&stretch | frame Ep.1 ≈0.15s |
| Piper | `tools/piper-venv/` | TTS offline (NON usato in ORBIT: niente voci) | rilevato da disco |

Concetti dei tool di animazione implementati nel motore
(`studio/animation_tools_25d.py`, usati nel remake Ep.1): **xsheet**
(beat/pose/espressioni/hold on-twos, stile OpenToonz/Pencil2D), **tween
con easing** (stile Synfig/Rive), **ossa con IK a due segmenti**
(Synfig/Blender rig: braccio che preme il pulsante teleport),
**squash&stretch dalla velocità**, **inbetween optical-flow** OpenCV
(chiavi 15fps → intermedi flow, opzione `--flow-inbetween`), export
keyframe JSON **stile Lottie**.

## Contratto soltanto (non gira qui, detto chiaro)

| Tool | Perché no | Bridge pronto |
|---|---|---|
| Synfig | AppImage 1.5.3 scaricata ma **non eseguibile**: manca `libfuse.so.2`, immagine non estraibile (rimossa) | generatore `.sif` XML (`synfig_sif_bounce`) |
| OpenToonz | pesante GUI, niente apt candidate qui | contratto `tcomposer` + xsheet interno |
| Krita (animazione) | ~300MB GUI | contratto export `.kra` |
| Natron | compositing nodi pesante | contratto `NatronRenderer` |
| Blender Grease Pencil | render GP vuole contesto grafico, manca `libEGL.so.1` (come Eevee/Workbench) | script generato (`blender_grease_pencil_script`) |
| Manim | dipendenze cairo/pango | contratto CLI |
| Inkscape/GIMP/Kdenlive/Shotcut/Audacity/ImageMagick | assenti, apt senza candidati | contratti in `software_studio_25d.py` |

Installazione futura sicura: solo portable in `~/workspace/tools/<tool>/`
(AppImage estratta con `--appimage-extract` se serve FUSE assente),
mai apt/sudo da qui, un tool alla volta a RAM libera. La detection
(`studio/software_studio_25d.py --tools-status`) trova da sola i portable
su disco e instrada le fasi storyboard/layout/sfondo/animazione/
compositing/montaggio/audio/voce/export/**QA** con fallback procedurale
dichiarato. Il rack è visibile nel monitor live `#engine-live`
(pannello "Tool di animazione e software") quando il runner riporta
`software_rack`.

## AION ORBIT Ep.1 remake

`studio/orbit_ep1_remake_25d.py`: stesso episodio (Pianeta Gelatina,
niente voci, musica+SFX), rifatto con i tool sopra: personaggio più
grande, rimbalzi con parabola fisica + squash ai contatti + ripple
gelatina, camera push-in/shake, parallasse 3 strati, pianeta Blender,
occhio twist centrato con hold on-twos, occhiolino finale.
Caption inglese e metriche nel report JSON accanto al video.
