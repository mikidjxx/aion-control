# SuperPro7 — super agente pro che aiuta gli altri agenti verso l'obiettivo

**Gate PASS 12/12, zero spend, niente carta, nessun merge, nessun sotto-agente.**

## Angolo specifico: Mission Ladder
Diverso dagli ottimizzatori generici: non ordina solo le task, scompone l'obiettivo
di Mirko in traguardi misurabili e aiuta ogni agente a far salire la barra.

- Barra crescita: livello ora **55,1/100** → prossimo traguardo **70 cartoon 3D
  credibile** → 85 vicino benchmark → **100 FILM-3D Mecha Cat** → 120 assurdo automatizzato.
- Gap per asse verso 70 (peso 64 strati, regola Mirko): forme 45→70 (manca 25,
  helper Grafica3D1+DisneyReplica3), ambienti 48→70, acting 52→70
  (helper Qualita2+Agente4), suoni/VFX 55→70, movimenti 58→70, motore 60→70,
  shader 62→70, colori 74 già sopra traguardo (budget non sprecato lì).
- Priorità = contributo alla barra/minuto + bonus percorso critico (chi sblocca
  altri vale di più): prima gli assi deboli e pesanti, non le task facili.
- Help pack consegnato a ogni agente prima che parta: helper nominato, azione
  concreta già provata in AION, invarianti arena, soglie Mecha Cat, rescue
  (retry solo segmento bocciato, max 3 tentativi poi escalation Mirko),
  consegna standard prima/dopo+gate+report+script.
- Proxy-gate presto: deboli cronici fermati al 5% del costo, non a render finito.
- Dedup fingerprint (duplicato = cache, mai rifatto), regole dure fail-closed
  (carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile).
- Onde anti-contesa: max 1 job pesante, max 4 task, RAM ≤5.200 MB con riserva chat.

## Proof misurata (modello dichiarato, backlog realistico campi AION)
80 task (64 valide + 8 duplicati + 5 trappole regole + 3 deboli cronici):
pianificate 64, duplicati cache 8, bloccate regole 5/5, fermate proxy 3,
16 onde, max pesanti/onda 1, RAM max onda 5.190 MB entro budget,
tempo modello 3.518 min seriali → 905,5 min piano a onde (parallelismo
limitato anti-contesa, da rimisurare su coda reale), help pack 64/64,
piano deterministico (hash identico a rerun), livello da assi 54,6 coerente
con barra 55,1.

## File
- `super_pro7.py` modulo motore (solo stdlib)
- `proof.py`, `gate.json`, `piano.json`, `prima-dopo.png`

## Gap onesto
Aiuta, ordina e sblocca gli altri agenti verso l'obiettivo: non crea
sculpt/acting. Monitor film-3D resta FAIL finché forme/acting < 85; il tempo
è modello dichiarato, non misura su agenti veri. Prossimo: agganciare
`pianifica()`/`help_pack()` alla coda dell'agente indipendente AION Core e
alla sezione `#gestione`, aggiornare gli score assi a ogni nuovo Monitor.
Nel merge raggruppato con approvazione Mirko: modulo+proof+gate+report,
PNG/piano fuori repo.
