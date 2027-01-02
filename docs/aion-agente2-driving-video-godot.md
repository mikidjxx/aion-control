# Agente 2 ciclo 3 — Driving video spec Godot 8 shot per Wan Animate/restyle

Base: montaggio 8 shot/12s + spec strati v3 (camera shot2/shot4 corrette) + checklist accettazione.
Master 720×1280 24fps, arena scala import 0.233, asse Aion sx / rivale dx, camera sud.
Driving export derivato 576×1024 16fps (22–26 frame/clip), mai upscale spacciato per nativo.

## Regola chiave corretta
Wan Animate anima **1 protagonista per clip**: shot 3/5 = Aion, shot 6 = rivale.
Two-shot 1/2/8 = restyle/controllo (depth+maschere) o 2 pass mascherati, mai 2 animate insieme
(duplicazioni, scala 1.0, occhi rossi doppi). Shot 4/7 pubblico/megalodonte = motore solo,
quota Wan non sprecata dove il deterministico vince.

## Camera definitiva (un movimento per clip)
| # | Tempo | Focale | Movimento unico | Modo Wan |
|---|---|---|---|---|
| 1 | 0.0–1.4 | 18mm | dolly-in, cutaway tribuna sud dichiarato | restyle-controllo |
| 2 | 1.4–2.8 | 20mm | truck-right 1.2m, camera (-0.6,-12.8,3.4)→(0.6,-12.8,3.4) | restyle-controllo |
| 3 | 2.8–4.2 | 65mm | push-in 8% morso | animate Aion |
| 4 | 4.2–5.8 | 35mm | pan-right pinna 15.9°, camera ferma (0,-11,2.6) | motore solo |
| 5 | 5.8–7.4 | 50mm | push-in 10% ruggito | animate Aion |
| 6 | 7.4–9.0 | 50mm | arco 12° sud occhio rosso | animate rivale |
| 7 | 9.0–10.6 | 35mm | pan-right tracking breach, camera ferma | motore solo |
| 8 | 10.6–12.0 | 20mm | dolly-out vittoria, cutaway dichiarato | restyle-controllo |

Coordinate complete start/end + target in JSON, Blender Z-up e Godot Y-up (x,z,-y; camera sud Godot z>0).
Pan = camera ferma/target si muove; dolly/truck/push/arco = target fermo. Verificato dal gate.

## Export Godot per shot (stesso timing, frame-accurate)
- beauty 720×1280 24fps + driving 576×1024 16fps
- id-map stencil/object-id + maschere binarie per istanza: Aion=1, rivale=2, megalodonte/pinna=3,
  pubblico=4, foreground=5 (screen-space, occlusione ≤0.18, mai su volti), piattaforma=6
- depth PNG16 normalizzata near=bianco/far=nero (near/far per shot in JSON) + EXR lineare se disponibile;
  depth per controllo restyle/DOF, non per inventare geometria
- box object-index JSON da maschere (mai annotati a mano), reference keyframe 720×1280 start/end
- vincoli prompt in ogni clip: 1 dente oro, cravatta gazzelle, rivale occhio sinistro mancante e solo
  destro rosso, esattamente 1 megalodonte, niente testo/extra, scala 1.615, anatomia stabile
- QA: contact sheet ogni 2s, rigenerare solo segmento bocciato, gate QA hero prima di spendere quota

## Gate eseguito
`python3 aion-agente2-driving-video-godot.py` → **13/13 PASS, exit 0**: tempi contigui, un movimento/clip,
pan camera ferma, non-pan target fermo, camera interna r≤16 shot2–7, cutaway shot1/8, animate singolo,
megalodonte=1 in scena, id maschere unici, depth near<far, frame 16fps, conversione Godot.

## File
- Spec machine-readable: `aion-agente2-driving-video-godot.json`
- Storyboard beauty|maschere|depth senza testo: `aion-agente2-driving-video-storyboard.png`
- Script+gate riproducibile: `aion-agente2-driving-video-godot.py`, report `aion-agente2-driving-video-gate-report.json`

## Nel merge raggruppato
Spec JSON/MD/script/gate come contratto driving Godot→Wan; nessun merge/push da Agente 2.

## Gap onesto
Spec e storyboard schematico, **non** driving video renderizzato: manca export Godot vero con
id-map/depth/box misurati e test Wan su 1 clip (quota/login rinviati da Mirko, non bruciati).
Finché mesh/rig non salgono, il restyle eredita i limiti del driving. Zero spend, niente YouTube.
