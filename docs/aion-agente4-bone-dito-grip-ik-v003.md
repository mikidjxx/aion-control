# Agente 4 — 30 bone dito + grip IK Blender v003

Template per personaggio: **30 bone** (thumb/index/middle/ring/pinky .01–.03 × mani L/R), parent `handL/handR → .01 → .02 → .03`, asse curl X locale, Limit Rotation MCP≤105°/PIP≤115°/DIP≤85°, spread ±24° su .01, pollice opposizione ≤70°. Lunghezze in frazioni mano: Aion mano 0,38 m (2,6 m), rivale 0,62 m (4,2 m), rapporto coerente 1,63≈1,615. Helper non contati: claw_tip, CTRL-grip, MCH-contact, CTRL-curl master.

**Stato v003 verificato (parse GLB):** Aion/rivale hanno `handL/handR` + 4 mesh `finger*`/mano, **0 bone dito/pollice** (Aion 8 nodi claw, rivale 0). I 30 bone vanno aggiunti e skinnati nel .blend sorgente; snippet Blender eseguibile nel JSON.

**Grip IK:** IK su .03 chain_count=3, iterations 32, stretch 0, influence 0 FK → 1 hold (ramp 4f), target su superficie prop + clearance 4 mm, raggio wrap r_prop+r_dito+clearance, prossimali dietro/distali davanti, pollice opposizione ultimo. Test numerico 2-bone+DIP follow: contatti **5/5** entrambi, penetrazione **0**, PIP/DIP entro limiti (dettagli JSON). Preset open/claw/grip/fist/press/point con curl totale ≤290° — fist q03 312–324° corretto entro limite articolare 305°.

**Gate identità 14/14 PASS:** 30 bone, chain, limiti, preset, handL/R presenti, errore v003 dichiarato, grip 5/5 penetrazione 0, pollice ≤70°, scala mani, 1 dente oro Aion, rivale solo occhio destro rosso, niente mirror rivale, contact senza testo.

File: `aion-agente4-bone-dito-grip-ik-v003.json`, `-contact.png`, `.py`.

Merge raggruppato: JSON come contratto rig mani + script + contact. Nessun push/merge da Agente 4.

Gap onesto: spec + test IK numerico 2D e contact schematico, non skinning/collisione mesh-mesh eseguiti in Blender. Da applicare nel .blend e riverificare su frame renderizzati col gate px Agente 2; acting film-3D non ancora dimostrato. CPU leggera, zero spend.
