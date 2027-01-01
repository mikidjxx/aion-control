# Arena remake: rig Blender, PBR Godot, riflessi, pelliccia shell

Integrazioni (2027-01-01, richiesta Mirko "procedi con tutte queste integrazioni"):

- **Cast arena con rig Blender** (`studio/arena_rig_blender.py`): armature con
  ossa root/spine/head/braccia/avambracci/gambe per mostro e robot, pilota
  criceto; pose come rotazioni osso, **interpolazione pose** tra key pose
  (render intermedi 25/50/75%); sprite trasparenti Cycles in
  `~/workspace/aion-arena-rig-library/` con manifest. Il campione
  (`arena_sample.py`) usa gli sprite rig con fallback onesto al cast dipinto.
- **Pelliccia shell**: strati silhouette alpha-fade in Blender sul mostro +
  `fur_shell()` 2.5D nel compositing (4 shell scalate, blur crescente).
- **Citta' Godot PBR** (`studio/godot_arena_city/main.gd`): materiali
  metallic/roughness/specular, clearcoat, bump procedurale NoiseTexture,
  **riflessi planari** con geometria specchiata sotto la piazza
  semi-trasparente lucida, ponti ad arco, cascate, isole fluttuanti,
  veicoli-anello con scie, banner. 90 frame 720x1280 deterministici.
- **Pattern/layout espanso**: tema `citta-alba`, motivi bridge/waterfall/
  vehicle-ring/fur-shell/reflection/sunglasses/chest-core/claw, layout
  arena-remake/city-bridge/reflection-plaza, transizioni fur-burst/
  reflection-flip/rig-morph. Ricette 49.722 -> 59.020 (+19%).
- **Campione**: Arena Citta' remake 20s 720x1280 60fps, niente voci,
  criceto pilota protagonista del reveal, riflessi piazza rafforzati,
  veicoli/ponti/cascate pattern, gate dinamismo >747/s.

Gap onesto vs benchmark film: rig da primitive composte (non anatomia
scolpita/skinning completo), riflessi planari approssimati da geometria
specchiata (non ray tracing), pelliccia shell non strand. Prossimi:
skinning con pesi, cast in scena Godot, materiali PBR con texture dipinte.
