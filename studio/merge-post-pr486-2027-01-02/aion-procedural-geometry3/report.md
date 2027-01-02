# ProceduralGeometry3 — geometria procedurale avanzata in AION

Modulo originale (`procedural_geometry3.py`, stdlib + numpy, nessun codice
copiato da Houdini/Geometry Nodes): heightfield arena Ø42 m con profilo
radiale piattaforma r13 / fossato r13–17 / orlo tribune + fbm, rocce da
icosfera suddivisa displaced, 84 colonne basaltiche esagonali, tube
Catmull-Rom per 5 fiumi di lava + anello oro, 60 cristalli emissivi,
scatter Poisson-disk deterministico (46 rocce, 60 cristalli), pubblico
mostruoso 170 octaedri instanziati su 3 gradinate, 3 vulcani displaced
con cratere lava, torce con fiamma conica. LOD parametrico, export OBJ,
ricetta seed rigenerabile.

## Misure (gate.json)
- Hero: 34.156 tris / 18.157 vertici; LOD1: 16.808 tris (−50,8%).
- Deterministico: hash identico a doppia build (`ecee630049f9dbcb`).
- Watertight verificati: roccia, colonna, cristallo, tube (tappi inclusi).
- Ricetta seed 191 byte rigenera OBJ da 1.083.107 byte (×5.671).
- Invarianti: arena Ø42 m, Aion sinistra 2,6 m 1 dente oro cravatta oro,
  rivale destra 4,2 m scala 1,615 solo occhio anatomico destro rosso,
  esattamente 1 megalodonte (pinna nel fossato), niente testo in scena.
- Video proof 2,0 s 540×960: 24 frame nativi 12 fps, output 24 fps per
  duplicazione dichiarata, push-in via crop zoom su plate cache dichiarata,
  motion media 3,139, frozen 0, audio synth loudnorm (misurato −15,6 LUFS).
- Pixel dopo: saturazione 0,570 (benchmark Mecha Cat 0,337 PASS),
  dettaglio 0,0079 (soglia monitor 0,025 / benchmark 0,0562 FAIL),
  contrasto 0,130 (0,14 / 0,155 FAIL). Prima: 0,434 / 0,0020 / 0,091.

## Gate
- Geometria: **PASS**. Pixel: **FAIL** (dettaglio/contrasto).
- Monitor film-3D: **FAIL** onesto — geometria procedurale vera e
  rigenerabile, ma render painter CPU flat-shaded e personaggi stilizzati
  2.5D piccoli: niente sculpt/skinning/strand, pubblico a rombi,
  piattaforma a celle visibili.

## Errori corretti iterando
- Render 24 frame pieni in timeout su VM contesa → plate cache + overlay
  animati (pinna, braci, personaggi) + push-in crop dichiarato.
- Vulcano a trapezio piatto → tappo cratere lava; pubblico sul lato
  sbagliato (angolo π) → gradinate posteriori (−π/2); rivale croppato a
  destra → camera/ancore ri-centrate; checker piattaforma ammorbidito
  con colore fbm a macchie.

## Prossimo passo
Importare `arena-procedurale.obj` (o rigenerare da `ricetta.json`) in
Godot/Blender con materiali PBR, personaggi GLB sculpt/strand in scena,
scatter come GPU instancing sul PC di Mirko; dettaglio in scena
(normal/bump bake sul heightfield), non in post.

## Merge raggruppato (con approvazione Mirko)
`procedural_geometry3.py` + `proof.py` + `gate.json` + `ricetta.json` +
`report.md`; OBJ/PNG/MP4 fuori repo.
