# Operatore AAA8 — modelli 3D AAA in AION

Integrazione originale (stdlib+numpy+Pillow, nessun codice/asset copiato; glTF Khronos, Godot MIT, Blender GPL solo esterno): parser GLB vero, audit dei 4 modelli v004, budget AAA e catena LOD vertex-clustering misurata, render painter della mesh reale Aion prima LOD3 piatto / dopo mesh piena shade PBR-toon.

## Misure
- Aion v004: 16.550 vertici, 24.552 tris, 10 mesh/materiali, bbox 2,302×3,0×1,633 m, skin/animazioni 0 nel file statico.
- Rivale: 15.195 vertici, 22.856 tris, 9 mesh/materiali. Arena: 5.672 vertici, 11.004 tris, bbox 180×49,218×180 (scala 0,23333 obbligatoria in scena). Megalodonte: 10.695 vertici, 8.652 tris.
- LOD Aion: LOD1 10.918 tris (-55,5%, errore bbox 0,0103 m), LOD2 5.208 (-78,8%, 0,0132 m), LOD3 1.708 (-93,0%, 0,0744 m).
- Pixel prima: saturazione 0,5822, dettaglio 0,0009, contrasto 0,1096. Dopo: 0,6359 / 0,0041 / 0,1199. Benchmark Mecha Cat 0,337 / 0,0562 / 0,155.
- Proof video 1,33 s, 8 frame nativi yaw pingpong dichiarato, motion 1,296, frozen 0. Primo run 24 frame in timeout VM contesa: ridotto onestamente a 8 frame.

## Gate
- Gate modelli/LOD: PASS.
- Gate pixel: FAIL (dettaglio e contrasto sotto soglia).
- Monitor film-3D: FAIL. La mesh reale è ancora primitive-composed (criniera a coni visibile nel prima/dopo), niente skin/animazioni nel GLB statico, niente sculpt topologia pulita/strand. Audit e LOD non sono salto qualità.

## Prossimo
Sculpt topologia pulita + retopo, skin/rig nel GLB hero, materiali PBR/texture 512 su UV reali, LOD esportati in Godot/Blender e gate su frame arena con acting. Merge raggruppato con approvazione Mirko: modulo+finalize+gate+registro+report, PNG/MP4 fuori repo. Zero spend, niente carta.
