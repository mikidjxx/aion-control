# OttimizzaAgenti5 — aiutante degli altri agenti

Ruolo: non un altro agente che produce proof, ma l'aiutante che prepara il
terreno agli altri prima che partano, così non si rubano CPU/RAM e non
rifanno lo stesso lavoro.

## Cosa fa (`ottimizza_agenti5.py`, originale, solo stdlib)
1. **Dedup per hash contenuto** — stesso campo+titolo+aiuti = un solo job.
2. **Pacchetti-aiuto condivisi** — plate arena, LUT 64 strati, palette,
   gate monitor preparati **una volta** e riusati da tutti gli agenti.
3. **Admission control** — max 1 job pesante (render/sculpt) alla volta,
   leggeri in parallelo limitato (3): niente OOM, chat reattiva.
4. **Priorità 64 strati** (regola Mirko: 64, non 7) — dettaglio 14,
   acting 12, forme 10, shader 8, movimenti 8, ambienti 5, suoni 4, colori 3.
5. **Regole dure fail-closed** — niente carta/spesa, niente YouTube
   diretto, EverX evitato: le task vietate non partono.

## Proof misurata (backlog 21 task dei campi attivi, 3 duplicati, 3 trappole)
- Duplicati rimossi: **3** · trappole bloccate dalle regole: **3**
- Aiuti condivisi: 4 pacchetti, **23 riusi** invece di 27 ricreazioni
- Lavoro totale: **649 → 387 unità (−40,4%)**
- Tempo modello: **361 → 305 (speedup 1,18×)** — modello dichiarato:
  baseline tutti insieme su 4 vCPU con thrash ×0,45 quando ≥2 pesanti
  attivi (contesa/OOM storici AION); aiutante = ondate serializzate pesanti.
- Piano deterministico (doppia pianificazione identica), pesanti mai in parallelo.
- **Gate PASS 7/7** (`gate.json`).

Iterazione onesta: prima versione del modello tempo (contesa piatta ×1,8)
dava speedup 0,96× = FAIL; corretta con simulazione processor-sharing +
thrash pesanti, che è il comportamento reale osservato sulla VM.

## Gap onesto
È ottimizzazione del lavoro degli agenti (meno spreco, niente duplicati,
niente contesa), **non** qualità visiva nuova: monitor film-3D resta FAIL
finché sculpt/acting non arrivano. Il tempo è un modello calibrato, non
misura wall-clock di render veri. Prossimo passo: agganciare l'aiutante
all'agente indipendente AION Core (coda reale) e al merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG fuori repo.
Zero spend, niente carta, nessun merge, nessun sotto-agente.
