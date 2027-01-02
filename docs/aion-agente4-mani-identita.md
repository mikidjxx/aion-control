# Agente 4 — Mani/artigli e identità (2027-01-02)

## Audit q03 / q13 / q10
- q03 originale valido (720×1280, 60 fps, 360 frame, 0 penetrazioni modello) ma mano verde
  generica con annotazioni testo nel proof: identità Aion assente, grip gap 2px.
- Dataset q13 dichiarato 49 curated: audit q10 conferma solo **30 clean / 7 repair / 12 exclude**.
  Drift sistematico rivale due occhi rossi (9/24 esclusi), Aion pinna dorsale (3 esclusi),
  cravatta gazzelle assente nei crop (chevron oro), caption che dichiaravano tratti non visibili,
  `.pyc` nello zip, contact sheet senza `24_hand.jpg`, nessun hold-out.

## Errori corretti
- **Dataset pulito v2** `aion-identity-dataset-v2-clean.zip`: solo 30 clean con caption
  visible-only corrette, split train/val (Aion 13+4, rivale 9+4, hold-out mai in training),
  manifest con hash/pesi, zero `.pyc`, exclude e repair fuori. Guard q10 rieseguito: 8/8 PASS.
  Regole identità nel manifest/guard: Aion 1 dente oro e cravatta dichiarata solo se visibile,
  rivale occhio sinistro mancante/cicatrice e solo destro rosso, niente mirror, niente vicini.
  Nota: 1 megalodonte è regola di scena arena, non del dataset personaggi (0 nel dataset).
- **Proof mani v2** `aion-q03-mani-artigli-v2-6s.mp4`: 540×960, 30 fps, 180 frame, 6,0 s,
  decode ffprobe OK, **zero testo in scena**. Identità Aion: pelle turchese, polsino oro,
  manica smoking. Pose open/point/fist/grip/claw/press con micro-movimento continuo,
  frame congelati **0%**, velocità punte media 212 px/s, max 2.209 px/s.
  Grip migliorata: wrap esplicito sulla barra, 4 contatti polpastrello + pollice in opposizione,
  gap progettato 3px, prossimali dietro e distali davanti, penetrazioni modello 0.
  Prima versione v2 bocciata da me: hold congelati 57,5% e grip illeggibile, corretta e riverificata.
- **Spec mani Blender** `aion-q03-mani-spec-blender.json`: 16 bone/mano + helper artigli,
  limiti articolari, pose library normalizzata, shape key da creare, grip IK e gate QA.

## Da mettere nel merge raggruppato
- Script `aion-agente4-mani-identita.py`, proof/contact/metriche q03 v2 come regressione mani,
  dataset v2 clean + manifest come unico dataset identità allenabile, spec mani Blender come
  contratto rig. Il vecchio zip q13 va marcato superato, non allenare su quello.
  Nessun push/merge fatto da Agente 4.

## Gap onesto film-3D
- Mani ancora FK 2D dipinta Level 2: niente skinning, tendini, volume, nocche scolpite o
  collisione mesh-mesh; anti-clipping è vincolo geometrico + ordine di disegno.
- Dataset pulito ma sottile: 22 train totali, crop piccoli (mediana ~230px lato corto),
  2 sheet sorgente per personaggio, sfondo studio scuro quasi costante, mancano ECU nativi
  dente oro e cravatta gazzelle veri e turnaround frontale pulito del rivale.
  Non allenare LoRA pubblicabile finché non arrivano quei crop e GPU commercial-allowed.
