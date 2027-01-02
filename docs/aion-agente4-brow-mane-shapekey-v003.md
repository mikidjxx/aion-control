# Agente 4 — shape key brow/mane Blender per v003

Verificato sui GLB v003 reali: Aion nodi `browL/browR`, 23 nodi `mane0_*/mane1_*`, morph esistenti `blink, grin_gold_tooth, jaw_giant, muscle_bulge, roar_open, squash`; rivale nodo unico `brow_ridge`, 23 nodi `crest*/furspike*`, socket `left_eye_missing_socket`, occhio `right_eye_red`.

Shape key da creare (slider 0..1, BEZIER auto-clamped): Aion `brow_angry_V_L/R`, `brow_raise_L/R`, `mane_flare`; rivale stesse brow con maschera segno X su `brow_ridge` + `crest_fur_flare`. Deformazioni max e snippet Blender eseguibile nel JSON: brow interno −45mm/inward 25mm con falloff inner^1.5, raise +40mm, mane scala radiale ciuffo 1.35 + arretramento 50mm.

Test valori sugli 8 picchi beat-sheet: mane=1 shot5 ruggito, brow angry=1 shot3 morso e shot5, crest=1 shot6, occhio destro rosso=1 shot6, sinistro sempre 0, 1 dente oro ogni picco. Correttivo dichiarato shot6: angry .75 + raise .8 → down effettivo 0.36, V non azzerata.

Gate identità **16/16 PASS**. Contact 8 picchi senza testo.

File: `aion-agente4-brow-mane-shapekey-v003.json`, `aion-agente4-brow-mane-picchi-contact.png`, `aion-agente4-brow-mane-shapekey-v003.py`.

Merge raggruppato: JSON+script+contact come contratto shape-key rig. Nessun push/merge da Agente 4.

Gap onesto: Spec e snippet verificati contro nomi/nodi GLB v003, non eseguiti in Blender in questa task CPU-leggera: shape key veri e skinning vanno creati nel .blend sorgente e riverificati su frame renderizzati (gate px Agente 2).
