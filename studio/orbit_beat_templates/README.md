# AION ORBIT — beat template

Template episodio parametrico: un `episode.json` (schema in
`episode.schema.json`, esempio Lumache Turbo Ep.5 in `episode.example.json`)
guida la stessa formula in tre renderer:

| Renderer | File | Note |
|---|---|---|
| Godot 4 (preferito) | `godot/main.gd` + `main.tscn` + `project.godot` | set blueprint per pianeta, toon 4 toni Livello 2, profondità fg/mid/bg + fog, ombre di contatto, camera whip/push/orbit/shake/tracking, particelle teleport/coriandoli/polvere |
| three.js (web) | `threejs/beat_template.html` | equivalente web, `MeshToonMaterial` 4 bande, stesso episode.json, `?t=7` per QA frame, `?fps=` fallback |
| 2D PIL (fallback) | `../autonomy_fast_lane_25d.py` | stessi beat/QA/audio senza Godot |

Formula beat (24s, 12 shot da 2s): teleport arrival (0–4) → regola assurda
(4–8) → escalation (8–16, slow-mo→SNAP a 16–18) → twist/danza (18–20) →
cliffhanger clandestino + teleport via (20–24). Niente voci, niente testo
in scena (titolo in post), musica+SFX 140 BPM dalla fast lane.

## Uso Godot

```bash
godot --path godot --write-movie out.avi --fixed-fps 60 \
  --resolution 720x1280 -- episode=res://episode.json camlog=/abs/camlog.txt
# still QA deterministico:
godot --path godot --resolution 720x1280 -- t=7.0 shot=/abs/frame.png \
  episode=res://episode.json
```

`camlog` registra posizione camera per frame: la fast lane lo usa per
misurare camera path e numero di shot nel gate QA.

## Uso three.js

Servire la cartella del repo (importmap verso `tools/threejs`) e aprire
`threejs/beat_template.html?episode=../episode.example.json`.
`?t=7.0` congela il tempo per contact sheet; default fluido60 via rAF.

## Personaggi Livello 2

Standard "Livello 2 Medio cel shading" (vedi `../orbit_bible.json` e
`../../docs/personaggi-livello2.md`): forme tonde, occhi grandi lucidi con
iride e doppio highlight, sopracciglia arcuate, cel a 4 toni + rim,
outline pulito peso medio, costume dettagliato, acting facciale.
