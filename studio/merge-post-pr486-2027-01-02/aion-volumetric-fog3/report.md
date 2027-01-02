# VolumetricFog3 — volumetric fog froxel dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Tecnica (originale, CPU numpy)
- Griglia **froxel 45×80×24 = 86.400 voxel frustum**: densità + luce
  in-scatter a bassa risoluzione 3D, integrazione front-to-back con
  transmittanza Beer-Lambert, upsample bilineare sul frame pieno.
- **Height fog esponenziale**: densa verso suolo/fossato, rada in alto.
- **Densità fbm animata** (value noise 4 ottave, deriva vento, shift per slice).
- **In-scattering 3 sorgenti arena**: luna blu, lava arancio dal basso con
  pulso, torce laterali calde; ambiente viola; fase HG approssimata.
- **Occlusione depth**: la fog dietro i soggetti non li lava; davanti li
  avvolge parzialmente. Depth proxy dichiarata (luminanza+verticale),
  da sostituire con depth vera Godot/Blender.
- Riferimenti solo ruolo/licenza: Godot volumetric fog MIT, Blender
  volumetrics GPL esterno, OpenVDB MPL-2.0. Nessun codice copiato.

## Proof misurata
Plate arena v009, 24 frame nativi 360×640 @12fps, push-in lento dichiarato,
output 540×960 24fps upscale+duplicazione dichiarati, 2,0s ffprobe,
audio vento+thump loudnorm −14 LUFS.
- Saturazione 0,4221 → **0,385** (benchmark Mecha Cat 0,337 PASS)
- Dettaglio 0,0153 → 0,0135 (soglia monitor 0,025 / benchmark 0,0562 FAIL,
  la fog ammorbidisce per natura)
- Contrasto 0,1496 → 0,1362 (soglia 0,14 FAIL di poco, benchmark 0,155)
- Transmittanza media 0,759, copertura fog 24,1%, motion 2,73, frozen 0
- Iterazione onesta: v1 densità doppia lavava i personaggi in rosa
  (copertura 38,7%), corretta dimezzando densità/glow lava e rafforzando
  occlusione depth.

## Gap onesto
Monitor film-3D **FAIL**: fog vera e misurata ma su plate mesh primitive
con depth proxy; non crea sculpt/acting/strand. Prossimo: froxel su depth
reale Godot/Blender + shadow map per shaft occlusi dai personaggi,
temporal reprojection anti-flicker nel runner WebGPU PC.
Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/MP4 fuori repo.
