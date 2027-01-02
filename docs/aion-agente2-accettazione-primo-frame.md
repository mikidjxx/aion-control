# Agente 2 — Accettazione primo frame a strati + grammatica montaggio 8 shot

Base: `aion-agente2-spec-strati-v3.md/.json` (7 strati far→near: cielo, vulcano, tribune,
pubblico, fossato/megalodonte, piattaforma, foreground bordi screen-space).

## Checklist accettazione primo frame Godot/Blender (tutti obbligatori, exit gate 0)
Export per shot, mai solo contact sheet:
- [ ] Frame singolo **720×1280 nativo** (upscale dichiarato = bocciato come prova px) + 7 strati alpha separati + depth pass.
- [ ] **Box object-index** (Blender Cryptomatte/Object Index, Godot object-id/stencil):
      `{"aion":[x0,y0,x1,y1],"rivale":[...],"megalodonte|megalodonte_pinna":[...]}` da maschere, non annotati a mano.
- [ ] Soggetti richiesti interi, **margine ≥24px** dai bordi (shot2 v3: rivale margine dx 57px).
- [ ] **Scala pari-Z rivale/Aion = 1.615 ±15%** (shot in piedi 1/2; shot8 rivale seduto/dizzy escluso, h<1.615 atteso).
      Shot2 v3 misurato da proiezione: 1.562 ✓.
- [ ] **Occlusione foreground ≤0.18** del frame, mai su volti; foreground screen-space ancorato angoli bassi, mai in mondo y=-15.
- [ ] **Esattamente 1 megalodonte in scena** (visibile shot 1/2/4/7/8, fuori quadro 3/5/6 ma mai 0 o 2 nel fossato).
- [ ] **Asse**: centro box Aion < centro box rivale in ogni shot; camera lato sud, shot2–7 interna r≤16,
      shot1/8 esterni solo con cutaway tribuna sud dichiarato; arena scala **0.233** a ogni import.
- [ ] **Nessun testo** in scena, nessun duplicato soggetti/arena, rivale solo occhio destro rosso (sinistro mancante).
- [ ] Offset strati **relativi al soggetto** dalla tabella v3 (truck/arco parallasse, pan relativo 0, dolly scala Z),
      compositing alpha-over far→near, DOF da depth, grade unico; niente warp su plate piatta.
- [ ] Gate: `python3 aion-agente2-accettazione-montaggio.py` → exit 0; e
      `python3 aion-agente2-camera-gate.py --manifest <manifest frame>` → exit 0 (soglia FG qui più severa: 0.18).

## Grammatica montaggio 12s / 8 shot (un movimento camera per shot)
| # | Tempo | Shot | Movimento | Eyeline Aion→rivale | Raccordo in ingresso |
|---|---|---|---|---|---|
| 1 | 0.0–1.4 | EWS establishing 18mm | dolly-in | 13.1° / rivale 193.1° | apertura, pinna fossato |
| 2 | 1.4–2.8 | WS scale two-shot 20mm | truck-right | 13.1° | match asse+eyeline |
| 3 | 2.8–4.2 | MS morso 65mm | push-in 8% | 32.5° (vicino) | match on action sx→dx |
| 4 | 4.2–5.8 | MS pubblico+fossato 35mm | pan-right pinna | — reaction | reaction cut, stessa direzione dx |
| 5 | 5.8–7.4 | MS ruggito 50mm | push-in 10% | 20° verso dx | eyeline match, energia dx |
| 6 | 7.4–9.0 | MS occhio rosso 50mm | arco 12° sud | rivale guarda sx 193.1° | shot/reverse-shot, asse tenuto |
| 7 | 9.0–10.6 | WS breach 35mm | pan-right tracking | sguardi su breach | match direzione sx→dx |
| 8 | 10.6–12.0 | EWS vittoria 20mm | dolly-out | 0°/180° | pullback speculare a shot1 |

Regole raccordo verificate dal gate: eyeline sempre opposte (diff. da 180° = 0°), direzione camera
mai invertita in x senza reverse dichiarato (unica inversione energia: 5→6 reverse su occhio rosso),
eventi sfalsati **morso 3 → ruggito 5 → occhio 6** mai simultanei, FG 0.08–0.18 per shot.

## Gate eseguito
`aion-agente2-accettazione-montaggio.py`: **55/55 PASS, exit 0** (asse, scala shot1 1.629 / shot2 1.562,
margini, FG≤0.18, megalodonte=1, eyeline, 7 raccordi, nessun testo). Corretto durante il gate:
shot8 scala 1.115 non è errore — rivale seduto/dizzy, regola resa esplicita.
Gate esistente su manifest v3: **2/2 PASS, exit 0**.

## File
- Storyboard 8 pannelli senza testo (frecce verdi = movimento camera, tratteggio = eyeline): `aion-agente2-montaggio-storyboard.png`
- Grammatica machine-readable (shot, box attesi, raccordi): `aion-agente2-montaggio-8shot.json`
- Script gate+storyboard riproducibile: `aion-agente2-accettazione-montaggio.py`
- Report gate: `aion-agente2-accettazione-gate-report.json`

## Nel merge raggruppato
Checklist + grammatica JSON + script gate nella libreria arena; il primo frame render vero va accettato
solo con box object-index misurati contro questa checklist.

## Gap onesto
Storyboard schematico silhouette e box attesi da proiezione spec v3, **non** render: finché Godot/Blender
non esporta frame a strati con box object-index reali, scala/occlusione restano attese da verificare,
e la qualità resta lontana dal film-3D (mesh/texture/rig). Zero spend, niente YouTube, nessun sotto-agente.
