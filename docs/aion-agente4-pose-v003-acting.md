# Agente 4 ciclo 3 — curve acting applicate a pose v003

Verificato sui GLB v003 reali (parse header): Aion morph `blink, grin_gold_tooth, jaw_giant, muscle_bulge, roar_open, squash`, bone `browL/browR/jaw/eyeL/eyeR`, nodi `mane*`/`claw*`, anim `giant_bite/golden_roar/idle/super_strength_lift/victory`. Rivale morph `blink_red_eye, dizzy, rage, roar_open, squash`, nodi `left_eye_missing_socket/right_eye_red/crest*/furspike*`.

Per gli 8 picchi beat-sheet (0.77→11.58s): pesi morph esistenti + fallback bone/node per shape key ancora mancanti (brow ±28°, jaw 35°, eye yaw 25°, mane scale 1+0.35·flare; rivale brow_ridge, crest scale, emissive occhio destro 0.2+2.8·red, socket sinistro fisso emissive 0) + pose mani q03 per shot (open/claw/press/fist) con bone dito e limiti.

Errore trovato e corretto: curl fist q03 312–324° superava limiti articolari MCP105+PIP115+DIP85=305° → clamp a 305° dichiarato in JSON (`curl_originale_q03` conservato).

Gate identità 15/15 PASS: morph/bone/nodi presenti in v003, 1 dente oro ogni picco, occhio sinistro rivale rosso sempre 0, jaw=1 shot3, roar+mane max shot5, emissive max shot6, blink mai sui picchi, curl entro limiti, tempi identici beat-sheet.

File: `aion-agente4-pose-v003-acting.json` (spec+snippet Blender), `aion-agente4-pose-v003-picchi-contact.png` (8 picchi senza testo), `aion-agente4-pose-v003-acting.py`.

Merge raggruppato: JSON come contratto pose rig + script + contact. Nessun push/merge da Agente 4.

Gap onesto: spec verificata sui GLB, proof schematico dai valori — non render. Shape key brow/mane veri e skinning vanno applicati nel .blend sorgente e riverificati su frame renderizzati col gate px Agente 2; finché non succede, acting film-3D non dimostrato.
