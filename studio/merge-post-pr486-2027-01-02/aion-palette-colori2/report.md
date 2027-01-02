# PaletteColori2 — palette colori complete dentro AION

Mirko ha chiesto altre palette di colori "così che abbiamo tutto": sistema
originale `palette_colori2.py` (stdlib+numpy), zero spend, niente carta,
nessun merge, nessun sotto-agente.

## Sistema
- **24 palette curate** × 8 ruoli fissi di scena (cielo_alto, cielo_basso,
  fondo, piattaforma, acqua, accento, luce, ombra): arena-notte/lava,
  aurora, tramonto-oro, tempesta, giorno-turchese, deserto, ghiaccio,
  foresta, città-neon, caramella, oceano, vulcano, luna, sahara, giungla,
  corallo, viola-oro, rosso-rage, verde-acido, rosa, bronzo, blu-elettrico,
  arcobaleno.
- **240 varianti armoniche** generate (analoga/complementare/triadica/split/
  tetradica/monocroma, rotazione tinta fondo/accento): **264 palette totali**.
- **Identità personaggi fissa, mai ricolorata**: Aion squalo grigio-blu (via
  ciano), criniera/cravatta oro, smoking nero, 1 dente oro; rivale pelo
  scuro, petto tan, solo occhio destro anatomico rosso, sinistro cicatrice.
- Validazione automatica per palette (acqua≠accento, luce chiara, ombra
  scura, gradiente cielo, piattaforma distinta): **24/24 valide** (2 corrette
  iterando: tempesta-viola e bronzo-antico piattaforma troppo vicina al fondo).
- Export `palette.json` + `palette.css` (variabili `--aion-<palette>-<ruolo>`)
  per sito/motore; `lerp_palette()` per morph colore tra scene/beat.

## Proof e gate misurato
Scena arena vulcano (Aion sx, rivale dx scala ~1,615, fossato turchese,
esattamente 1 megalodonte, pubblico, braci, niente testo) ricolorata da
palette; prima = stessa scena desaturata piatta, dopo = 6 palette a griglia;
video 2,0s 540×960, 48 frame nativi 24fps, morph arena→aurora→tramonto→neon,
audio loudnorm −14 LUFS, ffprobe verificato.

| metrica | prima | dopo | soglia monitor | benchmark Mecha Cat |
|---|---|---|---|---|
| saturazione | 0,000 | **0,726** | 0,30 | 0,337 |
| dettaglio | 0,0086 | **0,0278** | 0,025 | 0,0562 |
| contrasto | 0,162 | **0,206** | 0,14 | 0,155 |

Gate pixel **PASS**, motion 6,12, frozen 0. Iterazioni oneste: dettaglio
0,0218→0,0231→0,0278 aggiungendo dettaglio strutturato in scena
(piastrelle basalto, pelo, ciocche, scintillio acqua, texture roccia).

## Gap onesto
Monitor film-3D resta **FAIL**: palette applicate a proof stilizzata 2.5D con
personaggi primitivi, niente sculpt/skinning/strand; saturazione 0,726 è
sopra benchmark (palette neon/aurora da dosare per shot verso ~0,34–0,45);
dettaglio metà benchmark pieno. Livello animazione resta 55,1/100.
Prossimo: palette come color script per episodio/shot in Godot/Blender su
GLB sculpt, LUT 64 strati dal ruolo, dosaggio saturazione dal gate Monitor.

## Merge raggruppato (approvazione Mirko)
Dentro repo: `palette_colori2.py`, `proof.py`, `gate.json`, `palette.json`,
`palette.css`, `report.md`. Fuori repo: PNG/MP4 proof.
