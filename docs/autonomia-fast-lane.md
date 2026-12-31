# Autonomia fast lane — da una descrizione a un episodio ORBIT finito

Lane "fast episode" del motore autonomo: una frase in italiano entra, un
pacchetto episodio pronto per la coda publish esce. Zero spesa (solo tool
locali), niente voci in ORBIT, YouTube escluso, pubblicazione mai
automatica (approvazione umana + label AI + tap).

## Uso

```bash
# un episodio (preset fluido60, renderer auto: Godot se presente, else 2D)
python3 studio/autonomy_fast_lane_25d.py \
  --describe "astronauta teleportato sul pianeta Lumache Turbo, gara contro una lumaca con casco" \
  --out ~/workspace/your_files

# coda JSONL con resume e budget carburante
python3 studio/autonomy_fast_lane_25d.py --queue queue.jsonl \
  --max-episodes 3 --fuel-minutes 60 --out DIR

# solo piano + episode.json, niente render
python3 studio/autonomy_fast_lane_25d.py --describe "..." --plan-only
```

Opzioni: `--renderer auto|godot|2d`, `--fps 60|30|24`, `--force` (ignora
resume), `--compare-fps` (misura jerk/peso a 24/30/60 dal master),
`--work DIR` (stato/render intermedi).

## Pipeline

1. **Describe→plan**: parser keyword italiano sulla bible di serie
   (`studio/orbit_bible.json`): pianeta, regola assurda, abitanti, palette,
   hook caption, clandestino. Descrizione senza pianeta riconosciuto →
   prossimo pianeta `planned` della stagione (mai ripetere un `done`).
2. **Storyboard/beat**: formula ORBIT in 12 shot da 2s (arrival → regola
   assurda → escalation → twist → cliffhanger), `episode.json` validato
   contro `studio/orbit_beat_templates/episode.schema.json`.
3. **Animation/effects/lights**: beat template Godot (preferito) o three.js
   o fallback 2D PIL. Set blueprint per pianeta (per Lumache Turbo: pista
   con corsie/cordolo a scacchi/arco traguardo/bandierine/coni/gomme/
   tribuna), profondità reale fg/mid/bg, fog per prospettiva atmosferica,
   ombre di contatto, particelle teleport/coriandoli/polvere, speed lines.
   Personaggi standard **Livello 2 Medio cel shading**
   (`docs/personaggi-livello2.md`): forme tonde, occhi grandi lucidi,
   4 toni cel + rim, outline puliti, acting facciale.
4. **Audio**: musica + SFX sintetizzati a 140 BPM sincronizzati sui beat,
   niente voci/eco, loudnorm −14 LUFS in mux.
5. **Edit/camera**: whip/push/orbit/shake/tracking da shot list,
   transizioni whip con FOV punch, titolo overlay in post (niente testo
   in scena).
6. **QA gate VIDEO BELLO E DINAMICO**: misurato sul file finale (gray
   90×160, metodo Ep3/Ep4): frozen <1%, low-motion <5%, motion energy
   media ≥10, ≥10 shot, camera sempre in movimento. Se fallisce,
   **auto-rigenerazione con boost** (1.0 → 1.35 → 1.7 in 2D) finché passa
   o finisce il fuel.
7. **Thumbnail/caption/manifest**: thumb con titolo, caption EN + variante
   IT con hashtag preset e AI disclosure, manifest JSON completo (piano,
   episode.json, QA per tentativo, renderer, fps) e riga in
   `publish_queue.jsonl` con stato `ready_not_published`.

## Preset fluido60

Default di serie per gli short ORBIT: **720×1280 a 60 fps nativi**
(Godot `--write-movie --fixed-fps 60`, three.js via rAF). Misure sulla
prova Ep.5 Pianeta Lumache Turbo (24s, Godot llvmpipe, gate PASS al primo
tentativo, frozen 0%, motion 11.65/frame a 60fps ≙ 20.40 a 24fps derivati,
in linea con Ep.4 20.30):

| fps | frame | jerk medio | frame-diff medio | peso video |
|---|---|---|---|---|
| 24 | 576 | 5.54 | 20.40 | 22.6 MB |
| 30 | 720 | 2.40 | 17.98 | 25.5 MB |
| **60 nativo** | 1440 | **1.27** | 11.63 | 34.8 MB (39.1 MB finale con audio) |

Render Godot 60 nativo: 414s per 24s di episodio (~240 ms/frame dopo
ottimizzazione: niente MSAA/shadow-map, ombre di contatto blob; prima era
~1026 ms/frame). Costo pratico per la fast lane con fuel budget; il jerk
si dimezza circa a ogni raddoppio di fps.

Fallback documentati, in ordine:

1. **30 fps + minterpolate ottico** (`ffmpeg minterpolate=mci/aobmc`):
   usato in automatico dalla lane 2D (nativo max 30) e consigliato se il
   render Godot 60 supera il fuel budget.
2. **24 fps**: emergenza/anteprime rapide, dinamismo ancora gate-checked.

## Coda, resume, fuel

- Queue JSONL: una `{"description": "..."}` per riga.
- Resume: `state.json` per episodio nella work dir; episodi già fatti
  vengono saltati (stesso fps), `--force` per rifare.
- Fuel: `--fuel-minutes` + `--max-episodes`; il budget viene controllato
  tra episodi e tra tentativi di rigenerazione.
- Binario Godot cercato in: `$AION_GODOT`, PATH (`godot`/`godot4`),
  `~/workspace/tools/godot/Godot*_linux.x86_64`. Senza Godot la lane
  degrada al fallback 2D dichiarandolo nel manifest.

## Limiti onesti

- Parser a keyword, non LLM: gag davvero nuove richiedono un nuovo
  `critter_kind`/set nel template (la struttura è pronta: bible + schema).
- Il renderer procedurale approssima lo standard Livello 2 dipinto, non lo
  eguaglia in finitura pittorica.
- Publish resta umano per scelta/sicurezza piattaforme.
