# Agente 4 — mani per picchi acting v003

Pose mani dettagliate per gli 8 picchi beat-sheet (0.77→11.58s), Aion e rivale, mano L/R asimmetriche: 32 mani, per dito curl MCP/PIP/DIP in gradi, pollice opposizione/curl, polso pitch/yaw/roll, spread, claw_extend, palm_cup, contatto dichiarato, anticipazione −6f / settle +8f BEZIER 60fps.

Picchi: 1 open_curious+half_claw vs knuckle_press · 2 claw_guard vs fist · 3 claw_rake+pull_fist vs recoil_open+ground_grip (morso 3.668s) · 4 brace_press+balance_open vs dizzy_limp · 5 fist+roar_claw_open vs claw_guard (ruggito 6.76s) · 6 claw_guard+fist vs lava_grip+slam_prep_fist (occhio rosso 8.44s) · 7 recoil_open vs shield_open (breach) · 8 wave_open+victory_fist vs defeated_press+dizzy_limp.

**Errore trovato nei v003 reali (parse GLB):** skin con soli `handL/handR`, 4 mesh `finger*` per mano, nessun bone pollice/segmento dito; Aion ha 8 nodi claw, rivale 0. Le pose q03 a 5 dita non sono eseguibili dito-per-dito sui v003 attuali. Eseguibile ora: rotazione polso handL/handR + claw Aion. Da aggiungere nel .blend: 30 bone dito (thumb/index/middle/ring/pinky .01–.03 x2 mani), shape key knuckle_bulge/palm_cup/thenar_bulge/claw_extend/finger_web_stretch, marker contatto + grip IK.

**Gate identità 14/14 PASS:** 32 mani, tempi identici beat-sheet, MCP≤105/PIP≤115/DIP≤85, curl dito ≤290 (sotto max articolare 305), pollice/polso/spread entro limiti, asimmetria L/R, handL/handR presenti, errore v003 dichiarato, 1 dente oro ogni picco, occhio sx rivale rosso sempre 0, contatto dichiarato.

File: `aion-agente4-mani-picchi-v003.json` (spec completa + snippet Blender), `aion-agente4-mani-picchi-v003-contact.png` (8 picchi senza testo), `aion-agente4-mani-picchi-v003.py`.

Merge raggruppato: JSON come contratto mani rig + script + contact. Nessun push/merge da Agente 4.

Gap onesto: spec verificata sui GLB e contact schematico dai valori, non render. Skinning dita, collisione mesh-mesh e acting film-3D restano da dimostrare su frame renderizzati col gate px Agente 2.
