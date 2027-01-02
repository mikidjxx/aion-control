# Particelle2 — tecnologie particelle dentro AION

Motore particellare originale CPU (`particelle2.py`, numpy/PIL/FFmpeg, zero
GPU, zero spend, nessun codice/asset proprietario): meccanismi generici dei
sistemi VFX moderni (Niagara, Houdini POP, Unity VFX Graph) ricostruiti da
zero per AION.

## Tecnologie integrate
- **Pool SoA a capacità fissa** con compattazione dei morti: niente
  allocazioni per frame, deterministico con seed.
- **Emettitori**: continui con rate + accumulatore frazionario (braci dalle
  crepe lava, fumo laterale, aura oro), burst ad anello (shockwave ruggito/
  impatto) e a cono (scintille, fontana lava).
- **Fisica per tipo**: gravità, buoyancy (le braci salgono), drag
  esponenziale, vento, turbolenza curl-like analitica, vortice tangenziale
  per l'aura attorno ad Aion, substep di integrazione.
- **Collisione pavimento arena** con rimbalzo e attrito per scintille/lava.
- **Curve di vita**: dimensione (fumo cresce, scintille calano), alpha
  entra/esce dolce, rampa colore blackbody bianco→giallo→arancio→rosso.
- **Profondità z** con scala/alpha per strato (parallasse), sprite morbidi
  precalcolati, **streak di moto** sulle scintille veloci, **scie** con
  decadimento del framebuffer additivo, fumo in blending normale.
- **Protezione volti**: alpha ridotta nelle zone viso, l'acting resta leggibile.
- Audio synth originale (thump impatti, whoosh ruggito, crepitio braci)
  normalizzato loudnorm −14 LUFS.

## Proof
Base arena SaltoQualita1 (18 frame, pingpong dichiarato), 36 frame nativi
12 fps, 540×960, 3,0 s, audio −14,45 LUFS misurati. Beat: ruggito
anello+scintille, impatto scintille sul rivale, fontana lava, secondo
impatto. Particelle vive medie 1.532 (max 1.997), spawn totali 3.831;
simulazione ~12 ms/frame, rendering sprite CPU ~0,9 s/frame su VM contesa
(da vettorizzare/GPU per il volume). Gate pixel **PASS** (stessa scala
monitor): dettaglio 0,0244 → **0,0288** (soglia 0,025, benchmark Mecha Cat
0,0562), saturazione 0,387 (benchmark 0,337), contrasto 0,161 (0,155),
motion 18,3, frozen 0, flash 0. Dettagli in `gate.json`.

## Gap onesto
Monitor film-3D resta **FAIL**: particelle 2.5D compositate su base a mesh
primitive, niente soft-particle con depth buffer né collisione con i corpi
3D. Prossimo passo: stesso modello dati (tipi/forze/curve) portato in
Godot GPUParticles3D / compute WebGPU sul PC di Mirko e su sculpt/strand
veri, con profondità reale per occlusione e soft fade. Nel merge raggruppato
con approvazione Mirko: `particelle2.py` + `proof.py` + `gate.json` +
`report.md`, proof/frame fuori repo.
