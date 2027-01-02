# Completamento26-30 — completamento e ottimizzazione qualità ≥64

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa

Modulo originale sola stdlib (`completamento26_30.py`) che aiuta a finire
prima e meglio verso il target di Mirko **qualità almeno 64**:

- **Piano qualità ancorato alla barra ufficiale 55,1/100**: guadagni asse
  ordinati per valore (peso × guadagno / costo), colli di bottiglia prima.
- **Audit reale di completamento** sulle cartelle agente `aion-*`:
  completezza 4/4 (gate + report + script + prima/dopo), quasi-complete
  (manca 1 solo pezzo) chiuse per prime perché economiche.
- **Onde anti-contesa**: max 1 job pesante/onda, RAM ≤5.200 MB, max 4 task.
- **Dedup fingerprint**: duplicato = cache, mai rifatto.
- **Regole dure fail-closed**: carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- Merge raggruppati ~5 task, sempre con approvazione Mirko.

## Proof misurata

- Livello ufficiale **55,1/100** → proiezione piano **67,26/100**.
- Il target **64 viene superato già al terzo passo** (64,06):
  forme 45→63 (+3,60), ambienti 48→64 (+2,56), acting 52→66 (+2,80);
  poi suoni/VFX 55→67, movimenti 58→66, shader 62→68, colori 74→76.
- Audit reale al momento della proof: **259 cartelle agente,
  146 complete (56,4%), 113 incomplete, 34 quasi-complete** (manca 1 pezzo).
- Piano: 27 task pianificate in 9 onde, 1 duplicato in cache,
  7/7 trappole regole dure bloccate, 6 gruppi merge, deterministico
  (hash piano in `piano.json`).
- Gate PASS 7/7 (`gate.json`), prima/dopo in `prima-dopo.png`.

## Gap onesto

È completamento/ottimizzazione di processo: **non crea sculpt/acting** e
non alza da solo il livello. La proiezione 67,26 vale solo se i guadagni
asse vengono realizzati in scena e misurati dal gate Monitor su una proof
unica fusa; finché forme/acting restano <85 il monitor film-3D resta FAIL
e il livello ufficiale resta 55,1/100. I numeri cartelle cambiano mentre
altri agenti consegnano: audit da rieseguire subito prima del merge.

Prossimo: agganciare `piano_qualita()`/`pianifica()` alla coda dell'agente
indipendente AION Core e alla sezione `#gestione`, eseguendo in ordine
forme → ambienti → acting fino alla proof fusa che certifica ≥64.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/piano fuori repo.
