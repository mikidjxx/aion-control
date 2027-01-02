# Agente 4 ciclo 2 — errori corretti (2027-01-02)

## 1. Proof rotti q06 / quality6 rigenerati
- Prima: entrambi 262.192 byte, `moov atom not found`, non riproducibili (duplicati identici).
- Ora: `aion-q06-body-acting-physics-8s.mp4` e copia consolidata `aion-quality6-fisica-movimento-8s.mp4`,
  540×960, 30 fps, 240 frame, 8,0 s, H.264 faststart, verificati ffprobe.
- Beat: idle respiro → anticipazione crouch (squashY 0,86) → salto stretch 1,14 apice −235 px →
  atterraggio squash 0,80 con anelli impatto e polvere → recupero overshoot → vittoria pugno/confetti.
- Fisica: squash-stretch 0,80–1,14, follow-through criniera/cravatta/coda con lag, ombra contatto
  che scala con l'altezza del salto, ginocchia/piedi a terra in crouch e landing, 1 dente oro, zero testo.
- Metriche: motion mean absdiff 2,466, max 11,223, frame congelati 0%.
- File: contact `aion-q06-body-acting-contact.png`, metriche `aion-q06-body-acting-metriche.json`,
  sorgente `aion-agente4-ciclo2.py`.

## 2. Drift rivale due occhi rossi corretto in q01
- Regola: occhio sinistro anatomico mancante (cicatrice), solo destro rosso.
  Fronte camera = rosso a sinistra schermo, cicatrice a destra schermo.
- Corretti pannelli FRONTE (285,882) e SCALA (634,1460): rosso spento/desaturato sull'occhio
  mancante, cicatrice rafforzata. ECU era già corretta, non toccata.
- `aion-q01-identity-lock-proof.png` sostituito con la versione corretta
  (copia `aion-q01-identity-lock-proof-corretto.png`, prima/dopo `aion-q01-occhio-rivale-prima-dopo.png`).

## 3. Spec shape-key Blender da curve q02
- `aion-q02-shapekey-spec-blender.json` + `.md`: 10 keyframe (frame 60 fps) con valori normalizzati
  brow_angry_V / brow_raise / brow_down / eyelid_angry / blink / jaw_giant / roar_open /
  grin_gold_tooth / mane_flare / squash / muscle_bulge, eye-look e head tilt/bob per i bone,
  blink separato, interpolazione BEZIER auto-clamped, snippet Blender di keyframing.
- Esistenti nel rig q09 v001: blink, grin_gold_tooth, jaw_giant, muscle_bulge, roar_open, squash.
- Da creare: brow_angry_V_L/R, brow_raise_L/R, brow_down_L/R, eyelid_angry_L/R, mane_flare.
- Dizzy spirale = texture/rotazione occhio, non morph.

## Da mettere nel merge raggruppato
- Script `aion-agente4-ciclo2.py` (pipeline q06 + fix q01 + spec shape-key) nel motore,
  proof q06/contact/metriche come regressione acting corporeo, sheet q01 corretta come identity lock,
  spec shape-key JSON/MD come contratto rig Blender. Nessun push/merge fatto da Agente 4.

## Gap onesto film-3D
- Acting corpo e faccia restano FK 2D dipinta Level 2 cel: niente skinning, muscoli, IK piedi vero,
  shell fur o SSS. Il salto è leggibilità/timing/fisica cartoon, non qualità film-3D.
- Spec shape-key pronta ma q09 v001 ha 1 sola primitiva con morph, 0 canali weights animati e
  skinning assente: va applicata sul .blend sorgente con skinning vero, riverificando i nomi v002.
