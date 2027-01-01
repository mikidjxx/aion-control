# AION ORBIT Ep.6 — Pianeta Gravità Pazza

Hook: "Gravity keeps changing its mind… and so does the floor. 🌀🚀"
Regola: la gravità cambia direzione ogni pochi secondi. Clandestino:
mini-roccia in orbita attorno allo zaino. Criceto cameo in evidenza
(casco-bolla, saluto finale in primo piano). Niente voci, niente testo
in scena, max 2 protagonisti attivi, una camera move per shot.

## Salto ambiente rispetto a Ep.5

Ep.5 remake: cielo piatto viola, colline blob, pista a strisce.
Ep.6 (`studio/environment_rich_25d.py`, riusabile per ogni pianeta):

- **5 piani con parallasse reale**: cielo/nebulosa, pianeta con anelli
  + luna, isole lontane, isole di mezzo, piano azione, foreground
  scuro sfocato che incornicia.
- **Prospettiva atmosferica**: piani lontani velati verso il colore
  del cielo e leggermente sfocati.
- **Materiali definiti**: roccia sfaccettata a 3 toni cel con crepe,
  cristalli arancioni a 2 faccette, piattaforme metalliche con
  rivetti e luci pratiche ciano, muschio luminoso sui bordi.
- **Luce**: raggi volumetrici diagonali, rim light, ombre di contatto
  orientate secondo la gravità corrente, vignetta + grana.
- **Fisica coerente ai flip**: 40 oggetti fluttuanti (rocce, cristalli,
  bulloni) pre-simulati con la stessa gravità dei personaggi:
  cadono su pavimento/soffitto/pareti, derivano in zero-g, rimbalzano.

## Beat (21s, 60fps, 720×1280)

| t | beat | camera |
|---|---|---|
| 0–3 | arrivo teleport, atterraggio squash, criceto saluta | push + spirale |
| 3–6.2 | flip SU: caduta al soffitto, corsa a testa in giù | dutch + shake avviso |
| 6.2–9.4 | flip SINISTRA: corsa sulla parete di cristallo | tracking laterale |
| 9.4–13 | zero-g: nuota, gira, oggetti in deriva | push lento |
| 13–16.8 | escalation pinball: 4 flip rapidi, squash a ogni landing | punch zoom |
| 16.8–19.2 | twist: surf orbitale attorno al nucleo, criceto opposto | orbit |
| 19.2–21 | mini-roccia orbita lo zaino, pulsante, teleport via | push finale |

## Libreria asset

Retrieve-first: astronauta, criceto, env/gravita, gag gravità-inversa
dalla libreria Livello 2 (476 record). Crescita: +9 record Ep.6
(env/gravita-pazza-ricco e layer, prop/roccia-orbitante,
prop/cristallo-gravita, prop/piattaforma-metallica, char/criceto-bolla,
gag-beat/flip-gravita) → 485 record.

## Pubblicazione

Coda `ready_not_published`, YouTube escluso, nessuna pubblicazione
automatica: approvazione umana + label AI sulla piattaforma.
