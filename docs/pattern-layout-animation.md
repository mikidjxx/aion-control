# Pattern/Layout Animation System

Insight Mirko (2027-01-01): «vanno fatti molti più disegni insieme per ogni
cosa e più pattern anche per i paesaggi, anche per renderli in movimento
così si cambiano i layout solamente».

## Principio

Il motore non inventa ogni frame da zero. Possiede una biblioteca di
disegni e pattern riusabili e anima **cambiando i layout**: swap di
pattern, offset, parallasse, frame di ciclo, timing on-ones/on-twos/
on-threes, varianti smear/impact, varianti colore/luce/stagione.

## Catalogo (`studio/pattern_layout_25d.py`)

- **14.880 ricette disegno/layout** con id unici e tag cercabili:
  - 1.152 disegni personaggio (6 cast × 6 cicli × 8 frame × 4 espressioni,
    cast dipinto Livello 2+);
  - 432 parti separate (mani con dita, bocche, occhi, piedi, orecchie,
    code, caschi, zaini × 6 varianti × 6 personaggi) da sovrapporre;
  - 11.200 pattern paesaggio (10 temi × 28 motivi × 5 strati sky/far/mid/
    ground/fg × 4 varianti × 2 luci): spicchi, buchi, cristalli, denti,
    gelatina, specchi, calzini, isole gravità, archi, montagne, nuvole,
    stelle, bolle, cracker, uva, fonduta, ruote, corone, bandiere,
    scintille, anelli, smear, impact, topi, briciole, porte-buchi, lune,
    onde;
  - 896 oggetti/effetti, 720 layout scena completi (tema × layout ×
    camera), 480 transizioni.
- Ogni ricetta produce davvero il disegno (`draw_motif`, `draw_part`,
  painted cast): non sono nomi vuoti. `export_library()` materializza un
  sottoinsieme in PNG con hash (642 PNG esportati in
  `~/workspace/aion-pattern-library`, fuori dal repo per non gonfiare git).
- Tile paesaggio **seamless** veri: motivi disegnati anche wrappati ai
  bordi, `seamless_score` 0.0 sul tile buchi formaggio.
- **Retrieve-first**: `search("formaggio wedge ground")` trova i pattern
  giusti in memoria prima di generare qualsiasi cosa nuova.
- Crescita continua: nuovi temi/motivi/varianti entrano nel catalogo e
  restano riusabili da ogni episodio; la libreria asset memoria è cresciuta
  a 513 record.

## Layout composer

`Layer(sprite, x, y, scale, rot, alpha, parallax, cycle, timing, phase,
flip)` + `compose(base, layers, t, camera_x, camera_y)`:

- cicli walk/run/bounce/wave/dance/surf con trasformazioni fisiche
  (dx/dy/rotazione/squash/fase);
- timing animazione on-ones (60 disegni/s), on-twos (30/s), on-threes;
- parallasse per strato, layout variants deterministiche per scena.

## Prova: Ep.9 Pianeta Formaggio

`studio/orbit_ep9_formaggio.py`: cielo, montagne-spicchio, archi/porte,
terreno a buchi, primo piano sfocato sono strisce pattern che scorrono a
velocità diverse per beat; oggetti e topi astronauti cambiano layout ogni
mezzo secondo; protagonisti dal cast dipinto con cicli e timing twos.
720×1280 nativo, 60 fps, niente voci, criceto incoronato re dai topi.

## Onestà

Le 14.880 voci sono ricette deterministiche generabili su richiesta, non
14.880 PNG già su disco: i PNG materializzati sono 642. I disegni restano
procedurali dipinti 2.5D Livello 2+, non 3D da film: il salto è quantità,
ricombinazione, ricchezza paesaggio e velocità di produzione, non
anatomia nuova.
