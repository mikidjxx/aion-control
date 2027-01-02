# AION — Render massimo Ambito B: VM + PC Mirko + cloud gratis (2027-01-02)

## Stato misurato
- VM: 4 vCPU, 7,8 GiB RAM, nessuna GPU, load ~10,8 al controllo, ~1,3 GiB disponibili. Blender 4.2.9 Cycles CPU, Godot 4.8 su llvmpipe (software), ffmpeg 9.1 libx264.
- Motore 2.5D PIL/numpy vGPU: 12,07 fps standard 720×1280, draft metà risoluzione 17,73 fps, premium supersampling 2,11 fps (benchmark appaiato 2026-12-31).
- Proof VFX 720×1280 24 fps, 192 frame: wall 96,8 s ≈ 0,5 s/frame (2.5D, secondo render; il primo 509 s sotto load ~36).
- Cycles CPU arena toon (log reale): ~15–19 s per sample, frame 3 sample >55 s; frame Agente 1 a 8 sample + OpenImageDenoise 720×1280 stimato 60–180 s sotto carico attuale. Animazione 10 s a 24 fps = 240 frame → 4–12 ore. NON è una via animazione in VM: solo still hero/keyframe.
- Godot 3D llvmpipe: stimato 1–3 s/frame a 720×1280 (da misurare a VM scarica); 10 s a 30 fps = 300 frame → 2,5–15 min. Via previs/volume, non finale film.

## Errori noti: corretti e verificati
- Camera shot 2 interna: (0,-13.8,3.2), 24 mm, sensore verticale. Gate px PASS: Aion misurati 253 px vs 238 attesi (+6,3%), rivale 397 vs 384 (+3,4%), tolleranza 15%. Niente più frame occluso da tribuna sud.
- Regola arena scala 0,233 (bbox 180×180 → Ø42 m) resta obbligatoria in ogni import; box soggetti esportati per shot e gate px prima di promuovere qualsiasi frame.

## Soluzione consigliata: tre livelli, ognuno fa ciò che sa fare
1. **VM (sempre accesa, gratis):** regia/blocking Godot previs, pattern/layout a strati, acting 2.5D, VFX sprite, QA gate, finishing ffmpeg (grade, loudness -14 LUFS, encode), cache segmenti 1 s con rigenerazione solo del segmento bocciato (risparmio misurato 58,3% vs re-render intero).
2. **PC Windows di Mirko (il vero salto):** render finale realtime. Due vie, entrambe zero installazioni pesanti:
   - Pagina runner servita da aion-control: three.js/Babylon **WebGPU** + **WebCodecs** (encode H.264 hardware) in Chrome/Edge. La VM manda manifest scena/shot, il PC renderizza e ricarica MP4/frame. Con qualsiasi GPU discreta o iGPU moderna: 720×1280 a 60 fps realtime è realistico → 10 s in ~10–30 s invece di ore.
   - Godot 4.8 Forward+ / Blender **Eevee** sul PC per gli shot 3D veri (Eevee/Workbench in VM headless llvmpipe sono lenti e fragili: vietati come via principale). Cycles GPU solo se NVIDIA (OptiX) o AMD recente (HIP), per still hero.
   - Serve sapere modello GPU del PC per tarare i profili.
3. **Cloud gratis (solo hero):** Flow manuale quotidiano + ZeroGPU LTX/Wan 231/300 s al reset per ruggito/morso; mai volume, solo segmenti chiave bocciati dalla QA locale.

## Ottimizzazioni concrete (guadagno atteso)
- Render 540×960 + upscale dichiarato a 720×1280: pixel 56% → ~1,8× più veloce ovunque.
- Nativo 24/30 fps + interpolazione dichiarata (RIFE su PC/cloud, minterpolate in VM: 6,17 s per 1 s a 360×640, da usare solo su segmenti hero).
- Pose tenute: acting a 12 fps pose-to-pose + camera/VFX a 60 fps = metà frame personaggi, più leggibilità.
- Layer cache: plate arena statica renderizzata una volta, personaggi su alpha, pubblico sprite, strati pattern con offset parallasse; si ri-renderizza solo ciò che si muove.
- Arena LOD già pronta: 101 → 7 draw call, 11.076/7.874/6.944 tris.
- Cycles still: adaptive sampling, denoiser OIDN, light path toon (bounce minimi, clamp), persistent data/BVH riusata tra frame; tile rendering solo per RAM/still grandi, sul totale CPU non accelera.
- Capture JPG q85 invece di PNG in Godot: ~57× più veloce, 3–4× meno disco.

## Profili qualità
| Profilo | Dove | Res/fps | Uso |
|---|---|---|---|
| Draft | VM | 360×640, 24 | timing/blocking, ~18 fps disegno |
| Preview | VM | 540×960, 30 | QA acting/VFX, upscale dichiarato |
| Final volume | PC WebGPU/Eevee | 720×1280, 60 realtime | episodio intero |
| Hero still | VM Cycles 8–32 sample+OIDN o PC GPU | 720×1280 | keyframe/poster |
| Hero clip | Flow / LTX / Wan | nativo dichiarato | 1–2 segmenti chiave |

## Passi
1. Mirko dice modello GPU del PC (o apriamo la pagina benchmark WebGPU che lo misura da sola).
2. Costruire pagina runner su aion-control: riceve manifest shot, renderizza WebGPU, encode WebCodecs, ricarica risultato; benchmark 10 s arena shot 2 con gate px.
3. Preset export Godot/Eevee PC con stessa spec camera/scala 0,233.
4. VM resta regia/QA/finishing; cloud solo hero.

## Gap onesto film-3D
Il PC sblocca velocità e materiali/luci realtime veri, ma la qualità film resta limitata da mesh primitive senza texture vere, rig senza skinning completo e acting senza shape key applicate. Render massimo ≠ automaticamente film-3D: servono texture v003 ovunque, rig vero e hero cloud sui primi piani. Zero spend, nessun render pesante lanciato per questa ricerca.
