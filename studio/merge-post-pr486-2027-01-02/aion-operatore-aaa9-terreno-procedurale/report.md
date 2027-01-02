# OperatoreAAA9 — Terreno procedurale AAA in AION

Mirko ha chiesto 10 operatori per integrare le repo AAA degli screenshot
(Jolt, Terrain3D, Effekseer, Voxel Tools, Recast + texture, animazioni,
modelli 3D, **terreno procedurale**, motore personalizzato).
Questo operatore copre il **terreno procedurale**: distinto da Terrain3D
(plugin Godot, AAA2), qui il terreno nasce dentro il motore AION, senza
dipendenze, e si esporta verso Godot/Blender/WebGPU.

## Integrato (modulo originale `terreno_procedurale_aaa.py`, numpy/Pillow)

- **Heightfield fBm ridged** deterministica (seed 2027010209) con profilo
  radiale canonico arena: piattaforma r13 m quasi piatta, fossato r13–17 m,
  anello esterno a creste, vulcano di fondo con cratere. 81×81 vertici,
  12.800 triangoli hero, estensione 64 m (arena Ø42 m dentro).
- **Erosione termica** 60 iterazioni, piattaforma protetta: sedimento
  mosso 19.975,7 m³, pendenza max 2,985 → 1,851.
- **Splatmap** altezza/pendenza/umidità/crepe, 6 materiali con somma 100%:
  basalto 78,66%, cenere 16,85%, acqua turchese 2,79%, oro 0,90%,
  vegetazione aliena 0,47%, lava 0,34%.
- **Scatter deterministico** 260 istanze (rocce/cristalli/colonne) filtrate
  per pendenza e zona: mai in piattaforma o fossato.
- **Chunk LOD** misurati: stride1 12.800 tris err 0 m; stride2 3.200 tris
  err max 2,27 m; stride4 800 tris err max 2,76 m.
- **Export** `terreno-aaa.obj` + `ricetta.json` (191 byte di ricetta
  rigenerano il terreno, hash heightfield `2190a0136450f6a3`).
- **Render** prospettico painter con fog di profondità, lava emissiva
  pulsante, fiumi lava, anelli oro piattaforma, micro-dettaglio in scena
  proiettato sulla heightfield, plate-cache per i frame video.

## Gate misurato

- Prima (heightfield grezza, shading piatto): saturazione 0,3546 /
  dettaglio 0,0025 / contrasto 0,1545.
- Dopo: **saturazione 0,5201 / dettaglio 0,0273 / contrasto 0,1512** —
  sopra soglie monitor (0,30 / 0,025 / 0,14): **gate pixel PASS**.
  Benchmark Mecha Cat 0,337 / 0,0562 / 0,155: dettaglio al 49%.
- Video 2,0 s 540×960, 24 frame nativi 12 fps → 24 fps duplicazione
  dichiarata, frozen 0, motion 0,328, audio **−14,0 LUFS misurati**.
- Deterministico: doppia generazione, hash identico.
- Invarianti: Aion sx 2,6 m 1 dente oro cravatta oro, rivale dx 4,2 m
  scala 1,615 solo occhio destro anatomico rosso, esattamente
  1 megalodonte, niente testo in scena.
- Iterazioni oneste: v1 dettaglio 0,0031 FAIL con colonne giganti in
  primo piano (scatter vicino camera) corretta; v2 dettaglio 0,0137 /
  contrasto 0,126 FAIL corretta con dettaglio in scena e toni;
  un run ucciso da timeout VM contesa, risolto con plate-cache.

## Gap onesto

Monitor film-3D resta **FAIL**: proof ambiente stilizzata, personaggi
sagome semplici (il terreno è il soggetto, non l'acting), micro-dettaglio
a tratti che a tratti legge come confetti, niente sculpt/strand/PBR veri
in scena, LOD errore alto sulle creste (serve skirt/morph tra chunk).
Prossimo: OBJ + splatmap in Godot/Blender con materiali PBR AAA e
personaggi GLB sculpt davanti, chunk streaming con geomorphing.

Zero spend, niente carta, nessun merge. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report + ricetta;
PNG/MP4/OBJ fuori repo (rigenerabili dal seed).
