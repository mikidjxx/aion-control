# DisneyReplica10 — Presto / ShotGrid / Unreal replicati gratis dentro AION

Meccanismi originali riimplementati da zero (nessun codice/asset proprietario,
zero spend, niente carta). Modulo: `aion_studio_replica.py` (stdlib pura).

## 1. Presto-like (viewport animazione realtime Pixar)
- Canali posa con keyframe + ease, scrub con cache dirty-channel, onion skin.
- Scrub 864 frame: valutazioni canale 576
  contro 6912 naive = **12.0x meno lavoro**,
  792 cache hit, scrub equivalente 282141 fps.
- Onion skin: 4 pose fantasma attorno al picco morso.

## 2. ShotGrid-like (tracking produzione)
- Shot/task/versioni/stati con transizioni validate e dipendenze tra step.
- Gate pubblicazione fail-closed: prima blockers ['SH010.anim', 'SH010.comp', 'SH010.layout', 'SH010.light', 'SH010.qa', 'SH010.qa (gate QA mancante/non approvato)', 'SH010.vfx'],
  dopo pipeline completa SH010 publishable=True.
- Transizione illegale QA->published respinta: True;
  anim prima di layout approvato respinta: True.
- Dashboard: 18 task, 7 versioni,
  stati {'todo': 11, 'wip': 1, 'review': 0, 'approved': 5, 'published': 1, 'blocked': 0} (`dashboard-tracking.json`).

## 3. Unreal-like (previs realtime)
- Scene graph istanziato: 5000 istanze, visibili 3563,
  cullate 1437 (frustum/dietro camera).
- Draw call 5000 -> **5** (instancing per tipo);
  triangoli 3858400 -> 919611 (**4.2x**, LOD {'0': 351, '1': 2861, '2': 351}).
- Sequencer: 3 tagli camera, 1 movimento per shot, validazione ok=True.

## Proof visiva
- Playblast 3s 540x960 24fps nativi, frozen 0, motion medio 2.462.
- Saturazione 0.0879 -> 0.7108 (benchmark Mecha Cat 0,337);
  dettaglio 0.0006 -> 0.0454 (benchmark 0,0562);
  contrasto 0.0578 -> 0.1822 (benchmark 0,155).
- Invarianti: Aion sx 2,6m, rivale dx 4,2m, scala 1.615, 1 dente oro,
  solo occhio destro anatomico rivale rosso, 1 megalodonte, niente testo in scena.

## Gap onesto
Gate sistemi **PASS** {'saturation_above_benchmark': True, 'contrast_above_benchmark': True, 'detail_above_monitor_floor_0.025': True, 'frozen_zero': True, 'scale_1_615': True, 'presto_cache_reduction_x>=4': True, 'shotgrid_gate_blocks_then_passes': True, 'unreal_draw_calls_collapsed': True, 'unreal_tris_reduction_x>=3': True, 'sequencer_valid_1_move_per_shot': True}.
Monitor film-3D resta **FAIL**: e' un playblast stilizzato 2.5D che prova i tre
sistemi di studio, non sculpt/acting film-3D. Prossimo passo: agganciare
PrestoLike ai rig GLB v004, ShotGridLike alla coda engine-live/#gestione,
UnrealLike (culling/LOD/sequencer) alla scena Godot arena; merge raggruppato
con approvazione Mirko (modulo + proof + gate + report, PNG/MP4 fuori repo).
