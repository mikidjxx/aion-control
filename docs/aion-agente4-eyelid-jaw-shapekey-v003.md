# Agente 4 — eyelid/blink e jaw shape key v003

Verificato sui GLB v003: Aion nodi `eyeL/eyeR/jaw/gold_tooth`, morph `blink/jaw_giant/roar_open/grin_gold_tooth`; rivale `left_eye_missing_socket/right_eye_red/scar_left_eye_a/b/jaw`. Nessun nodo eyelid separato: eyelid va scolpita su mesh testa/eye surround nel .blend sorgente, bulbi e dente oro esclusi.

Da creare: Aion `eyelid_angry_L/R`, `eyelid_wide_L/R`; rivale solo `eyelid_angry_R`, `eyelid_wide_R`, `jaw_open`. Vietati rivale `eyelid_L/blink_L/eye_red_L`: socket sinistro cicatrice chiusa fissa.

Valori: eyelid_angry=0.45*brow_angry (max 0.45), eyelid_wide=0.35*brow_raise; jaw Aion 38deg/mento -0.18m a jaw_giant=1, roar 32deg, jaw rivale 28deg/-0.22m. Blink profilo 8 frame a 60fps (chiudi 3, tenuta 1, apri 4), correttivo lid=max(angry,blink).

Errore corretto: blink beat-sheet Aion 0.7/4.9s e rivale 11.2s erano a 0.07-0.10s dai picchi; spostati a Aion [1.35, 3.0, 5.85, 10.55] e rivale R [1.65, 4.15, 7.55, 10.9], sempre >=0.30s dai picchi e blink=0 su ogni picco.

Test 8 picchi: jaw Aion=1 shot3 morso e shot5 ruggito, roar solo shot5, eyelid angry max shot3/5/6, rosso rivale solo R picco shot6, L sempre 0, 1 dente oro ogni picco, grin=1 shot8. Gate identità **14/14 PASS**. Contact 8 picchi senza testo.

File: JSON spec+picchi+snippet Blender, script riproducibile, contact PNG. Merge raggruppato: contratto shape-key rig. Nessun push/merge da Agente 4.

Gap onesto: spec e test valori, non sculpt/skinning eseguito; shape key veri nel .blend sorgente e riverifica su frame renderizzati gate px Agente 2. Zero spend.
