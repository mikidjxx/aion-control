# Standard personaggi — Livello 2 "Medio cel shading"

Scelto da Mirko il 2026-12-31 dai 4 modelli di carota vivente. Riferimento:
model sheet carota (forme tonde, occhi enormi lucidi, sorriso aperto con
lingua, lentiggini, guanti bianchi con polsino, sneakers dettagliate,
foglie-capelli con venature, viste frontale/laterale/retro + espressioni).

Tutto il cast segue questo standard: astronauta, alieno verde, Robotino,
AION, criceto, papera, cavernicolo, gorilla, racers e la carota vivente
(nuovo membro del cast, modello di riferimento). La specifica macchina è in
`studio/orbit_bible.json` → `character_standard` + `cast`.

## Model library spec

- **Proporzioni**: testa/corpo ≈ 1:2.2, silhouette tonde e leggibili a
  dimensione thumbnail, arti corti rubber-hose, mani/guanti grandi.
- **Occhi**: grandi ed espressivi — sclera ampia, iride grande
  (marrone/colorata), doppio highlight, sopracciglia arcuate spesse,
  blink periodico, sguardo direzionale che recita.
- **Cel shading 4 toni esatti**: core shadow / ombra / base / highlight,
  più rim rosa e specular band. Niente gradienti morbidi sui personaggi.
  Godot: shader toon a 4 bande in `orbit_beat_templates/godot/main.gd`.
  three.js: `MeshToonMaterial` con gradient map a 4 valori.
  2D: bande base/ombra/core/highlight disegnate per forma.
- **Outline**: pulito e continuo, peso medio, viola-blu scuro (mai nero
  puro). Godot inverted hull 0.022, three.js scala 1.045×, 2D 3–4 px.
- **Superfici definite**: materiale leggibile (metallo, stoffa, gelatina,
  specchio, formaggio, asfalto, guscio) con pattern procedurale e
  specular/roughness coerenti; ombre di contatto che ancorano al suolo.
- **Dettaglio costume**: polsini, cintura con fibbia, pannello petto,
  bombole zaino, punta sneaker, telecomando al polso con pulsante rosso.
- **Acting**: espressioni grandi (stupore a O, sorriso con lingua,
  sopracciglia), guance e lentiggini, squash&stretch,
  anticipazione/overshoot, una azione leggibile per beat.
- **Palette**: satura e armonica col color script del pianeta; esposizione
  controllata perché pelle e materiali non si slavino.

## QA consistenza

Per ogni episodio: contact sheet ogni 2s + confronto frame vs reference
(occhi grandi, 4 toni, outline, proporzioni, dettaglio costume). Gli
scarti rispetto al riferimento 2D dipinto vanno dichiarati onestamente nel
manifest: il renderer procedurale approssima lo standard, non lo eguaglia
ancora in finitura pittorica.
