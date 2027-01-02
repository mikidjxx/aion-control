# ToolMuseLevel5 — strumenti livello Muse dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale sola stdlib.

## Idea
Muse non è un tool singolo: è cervello che pianifica + memoria + routing strumenti +
esecuzione sandbox + file/artefatti + percezione web/visione + media + connettori +
sicurezza/scheduling. Qui quel sistema è un **registro di 20 strumenti in 7 famiglie**
con livello target Muse, livello AION ora, costo CPU/RAM, dipendenze e aiuto mirato,
più **planner a onde** (dedup hash, regole dure fail-closed, max 1 pesante/onda,
RAM ≤5.200 MB) agganciabile alla coda AION Core / `#gestione`.

## Misure (gate PASS 9/9)
- Copertura strumenti: **69,1%** (AION 62,6 / Muse 90,5)
- Famiglie: esecuzione 73/91, connettori 72/88, sicurezza 69/90, cervello 62/93,
  memoria 62/91, media 58/90, percezione 49/90
- Gap più grandi: browser-task 53, sculpt-acting 51, webgpu-pc 47, router-tool 40, ricerca-web 40
- Proof planner: 61 task → 16 pianificate, 40 duplicati rimossi, 5 vietate bloccate
  (carta, YouTube diretto, EverX, MiniMax, Kaggle pubblicabile), 6 onde, piano deterministico

## Gap onesto
Registro/planner/gate dentro AION: ordina, misura e instrada gli strumenti, ma non crea
sculpt/acting né browser live. Barra animazione resta 55,1/100, monitor film-3D FAIL
finché forme/acting <85. Prossimi strumenti da spingere: sculpt/strand in scena,
runner WebGPU misurato sul PC di Mirko, router per asse debole, ricerca web con fonti.

## Merge raggruppato (con approvazione Mirko)
`tool_muse_level5.py + proof.py + gate.json + report.md`; PNG/piano fuori repo.
