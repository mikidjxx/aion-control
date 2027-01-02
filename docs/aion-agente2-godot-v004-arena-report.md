# Agente 2 — Driving Godot v004: arena leggibile, camera interna, personaggi ancorati

Export vero Godot 4.8 (llvmpipe, xvfb), 3 pass sincronizzati beauty/id/depth,
540×960, 12fps, 17 frame, 1,42s, shot 3 morso (picco frame 10). Aion/rivale
v003 riggati (`giant_bite`/`idle`), arena + megalodonte v004, ombre di
contatto ancorate ai piedi. Login in coda non toccati, zero spend, nessun merge.

## Errore principale trovato e corretto
L'arena v004 veniva **scalata 0,23333 una seconda volta** in scena, ma quella
scala è già nei nodi del GLB: risultava Ø9,8m, quasi invisibile, personaggi
galleggianti nel vuoto. Ora scala 1 = **Ø42m centrata sull'origine**:
piattaforma con anello oro, fossato e tribune leggibili in quadro.

## Altri errori corretti iterando sul gate
- Camera a r12,3 dentro la geometria della tribuna (beauty viola occluso) →
  camera **interna r11,4→10,5** (<13), y2,7, push-in unico, fuori dalla tribuna.
- Ombra contatto Aion occlusa dall'anello piattaforma nei primi frame
  (0px id4) → disco raggio 1,15 a y0,44, presente in tutti i 17 frame.
- Megalodonte nel fossato a (-4,3→-3,6, -3,6→-3,3), unico, presente ogni frame.

## Gate pixel su id-map: 8/8 PASS, exit 0
- Arena id6: **44,0% minimo del frame** (46,1% al picco), prima ~1%.
- Asse Aion sinistra / rivale destra ogni frame; margini picco ≥14px.
- Ombre contatto id4/id5 presenti ogni frame e sotto i piedi (cy ombra > cy personaggio).
- Altezze apparenti picco Aion 310px / rivale 382px (Aion in foreground nel morso; mondo 2,6/4,2 = 1,615).
- Motion mean diff 10,51, min 4,53, 0 frame congelati. ffprobe 3/3 validi.

## File
- `aion-agente2-godot-v004-arena-{beauty,id,depth}.mp4`
- `aion-agente2-godot-v004-arena-contact.png` (beauty sopra, id sotto, senza testo)
- `aion-agente2-godot-v004-arena-gate.json` + `-gate.py` riproducibile
- Progetto: `aion-agente2-godot-v004-arena/` (main.gd)

## Nel merge raggruppato (ogni ~5 task, non mergiato da me)
Progetto Godot v004 + gate/report come driving di riferimento con arena a
scala vera; correzione scala da riportare in ogni scena che importa l'arena v004.

## Gap onesto
Arena ora leggibile e personaggi ancorati, ma non ancora cartoon film-3D:
mesh primitive-composed, Aion v003 troppo ciano (correzione nei v004 statici
senza rig), tribune scure senza pubblico, cielo vuoto nel terzo alto,
megalodonte tagliato al bordo sinistro, depth per-oggetto assegnata.
Prossimo: rig sui v004 corretti, pubblico/lava leggibili, acting facciale,
hero Wan/LTX quando Mirko riprende i login in coda.
