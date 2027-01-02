# Ciclo 1 — 5 agenti arena (2027-01-02)

Merge raggruppato ogni ~5 task (regola Mirko): qui entrano solo script/spec/QA/
documentazione utili al motore. Video proof e GLB pesanti restano fuori dal repo
in `workspace/your_files/`. Zero spend, niente YouTube direct, niente segreti.

## Cosa entra
- `studio/arena_cycle1_25d.py` — specifiche importabili: geometria arena,
  audit GLB v002, scala arena, transizioni VFX, beat acting facciale, gate shot list.
- `studio/arena_camera_shotlist.json` — shot list metrica 12s/8 shot (Agente 2).
- `studio/test_arena_cycle1_25d.py` — test gate/scala/prospettiva/transizioni/acting.
- `studio/qa_ciclo1/*.json` — metriche GLB, QA transizioni, metriche acting, audit QA.

## Agente 1 — Rendering/GLB (audit verificato)
- GLB v002 reali: Aion 24.552 tris/17 giunti/8 morph/5 anim; rivale 22.856/16/5/5;
  megalodonte 8.652/7/3/3; arena LOD 11.076/7.874/6.944 tris.
- Skinning morbido presente in v002 (assente v001). Rapporto altezze 1,60 vs target 1,62.
- Errori: arena bbox 180x180 vs Ø42 m dichiarato → scala scena 0,233 obbligatoria;
  0 texture in tutti i GLB (solo PBR piatti), arena senza UV; draw call alte (105/94).
- Loudness sorgente finishing −15,79 LUFS → +1,79 dB lineari per −14 LUFS.
- Proof rotti: q04/q08/render10-01 video 48 byte, q15 finishing 0 byte, q05 1,96s/24fps.

## Agente 2 — Camera/continuità
- Shot list 12s/8 shot: establishing → scale two-shot → morso → reaction
  pubblico/fossato pinna → ruggito → occhio rosso → breach megalodonte → pullback vittoria.
- Arena Ø42 m, piattaforma r13 m, fossato r13–17 m, Aion 2,6 m sempre sinistra,
  rivale 4,2 m sempre destra, esattamente 1 megalodonte, un movimento camera per shot,
  niente testo in immagine. Gate 8/8; scala a pari distanza 1,615x.
- Gap: storyboard schematico 2.5D, fissa geometria/camera, non è render film-3D.

## Agente 3 — VFX/transizioni
- 6 transizioni x1s: iris ruggito dorato, bite-chomp cut, zoom occhio rosso,
  wipe lava/acqua con pinna, dissolve braci, gate arena.
- Proof 540x960 nativo 30fps 6,0s, frame congelati 0%, flash ≤3/s, niente testo.
- Gap: plate silhouette piatte PIL — timing/maschere/ancore pronte da riapplicare
  sui render Blender/Godot, non qualità film-3D.

## Agente 4 — Qualità/acting/QA
- q02 facial acting proof 720x1280 60fps 8s zero testo: neutro → anticipazione →
  determinato (brow V 30°) → ruggito dorato (mascella 144px, flare 1,16) → dizzy → vittoria.
  Follow-through criniera/cravatta, squash-stretch 0,96–1,05.
- Rotti trovati: q06/quality6 fisica moov not found, q11 color script 48 byte,
  q02 preesistente con errori H264 sostituito dal proof 60fps.
- Drift noto q01: rivale fronte con due occhi rossi (regola: solo destro rosso).
- Gap: acting FK 2D dipinta Level 2, non shape key 3D; prossimo passo curve su rig Blender.

## Agente 5 — Logo/Buffer
- Logo vero canale YouTube/TikTok recuperato: lanterna/capsula giallo-arancio luminosa
  con triangolo play scuro su violetto, testo "aionstudio" (file fuori repo:
  `workspace/your_files/aion-studio-logo-youtube-tiktok.jpg`). Il logo mascotte
  squalo-leone NON è il logo canale: non presentarlo come tale.
- Buffer MCP collegato via OAuth (connettore locale Muse, credenziali fuori repo):
  canali TikTok aionstudio2026 e YouTube AionStudio presenti, limite piano
  3 canali/10 programmati; Instagram @aionstudio2027 ancora da autorizzare dentro Buffer
  (1 slot libero). Niente pubblicato senza ok Mirko.

## Gap onesto complessivo
Ciclo 1 fissa specifiche, gate e audit reali; non è ancora il salto film-3D:
mesh primitive-composed senza texture, acting 2D, transizioni su plate piatte.
Prossimo ciclo: scala arena + texture + primo frame Godot v002, acting corpo q06
rigenerato, transizioni su plate reali, Instagram in Buffer.
