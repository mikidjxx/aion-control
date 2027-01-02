# DisneyReplica9 — After Effects + Premiere replicati gratis dentro AION

Replica **originale** dei soli meccanismi generici utili (nessun codice, asset o
interfaccia Adobe), con Pillow/NumPy/FFmpeg già nel motore. Zero spend, niente
carta, nessun merge (in attesa approvazione Mirko, merge raggruppato).

## After Effects replicato
- Composition con layer shape/solid/adjustment/null/precomp
- Transform keyframe (position/scale/rotation/opacity) con easing
  linear/ease-in/ease-out/ease-in-out/ease-out-back/hold
- Parenting a Null camera (push-in unico), expression `wiggle` deterministica
- Precomp sfondo (cielo/vulcano/pubblico/piattaforma), track matte alpha
- Adjustment layer: color correction, micro-dettaglio+grana film, glow,
  chromatic aberration, vignette; effetti blur disponibili
- Blend screen/add (VFX), motion trail (motion blur approssimato)

## Premiere replicato
- Sequence multi-traccia, 2 clip con in/out e taglio a 1,6s
- Cross dissolve 0,32s, speed ramp/time remapping sul morso
  (0,55x → 1,5x → 0,85x), marker ruggito/taglio/morso
- Tracce audio crowd/ruggito/zap/morso con gain e fade, mix normalizzato
  con limiter morbido, nested sequence (comp dentro clip)
- Preset export 540x960 9:16 H.264 CRF19 + AAC 160k

## Proof misurata
- Video 3,0s, 540x960, 36 frame nativi 12fps, output 24fps duplicazione
  dichiarata, ffprobe verificato 72 frame, audio AAC
- Motion medio 9,778, **0 frozen**
- Prima → dopo: saturazione 0,284 → **0,681** (benchmark Mecha Cat 0,337),
  contrasto 0,115 → **0,177** (benchmark 0,155),
  dettaglio gradiente 0,0038 → **0,022** (soglia monitor 0,025, benchmark 0,0562)
- Audio **-14,3 LUFS**, peak 0,766, cue ruggito 0,95s / morso 2,28s
- Invarianti: Aion sinistra 2,6m 1 dente oro, rivale destra 4,2m scala 1,615
  solo occhio destro anatomico rosso, esattamente 1 megalodonte, niente testo

## Gate
- Gate pixel (saturazione/contrasto/frozen): **PASS**
- Gate dettaglio: **FAIL** 0,022 sotto soglia monitor 0,025
- Monitor semantico film-3D: **FAIL onesto** — la replica AE/Premiere funziona
  (compositing+montaggio veri e misurati), ma la scena proof è 2.5D con
  personaggi primitivi stilizzati: non crea sculpt/rig/acting film-3D.
  Prossimo passo: applicare comp/sequence su plate superiori (sculpt/strand,
  bake Blender, keyframe hero) invece di sagome procedurali.

## File
- `ae_premiere_replica.py` modulo motore riusabile
- `proof-ae-premiere-3s.mp4`, `prima-dopo.png`, `contact.png`
- `gate.json`, `timeline.json` (clips/audio/markers/export), `audio-mix.wav`
- Nel merge raggruppato: modulo + gate + report + timeline; proof fuori repo
