# MotoreMigliore4 — AION Engine Governor

## Diagnosi (misurata, non opinione)
VM reale: 4 vCPU, 7,8 GiB RAM, nessuna GPU. Al momento della proof:
load 14–32, RAM disponibile ~1,4 GB, swap in uso. Il motore non è lento
per mancanza di tool (ne ha decine): è lento per **contesa** — decine di
agenti/render in parallelo si rubano CPU e RAM, rischiano OOM (già successo:
subdivision killata 4 volte, /tmp pieno, workspace ENOSPC) e bloccano la chat.

## Soluzione: governor dentro il motore
Modulo originale `engine_governor.py`, zero dipendenze, zero spend:
1. **Admission control** — un job parte solo se rientra nel budget
   CPU 3,2 core / RAM 5.200 MB. Riserva permanente 0,8 core + 2,6 GB
   per sistema/chat: la chat resta reattiva sempre.
2. **Max 1 job pesante** (render/sculpt ≥900 MB o ≥2 core) alla volta;
   i leggeri (gate, report, tool) scorrono intorno senza contesa.
3. **Dedup/cache per hash contenuto** — lavoro già fatto non si rifà.
4. **Degrado adattivo dichiarato** — job oltre budget (es. hero 6,5 GB)
   passa a piano mezza risoluzione invece di OOM/kill.
5. **Sensore live /proc** — load + RAM libera → concorrenza consigliata.
   Ora dice: SATURA, fermare i pesanti, solo leggeri.
6. **Priorità con aging** — niente starvation.

## Proof (stesso backlog 61 job, simulazione a eventi discreti)
Modello naive trasparente: processor sharing sui 4 core + fattore thrash
0,35 quando la RAM richiesta supera la fisica (swap). Duplicati rifatti.
- Tempo totale: 2.900,8s → **1.067,5s (speedup 2,72×)**
- Picco RAM richiesta: 51.626 MB → **3.717 MB** (budget 5.200)
- Job a rischio OOM/kill: 17 → **0**
- Duplicati rifatti: 6 → **0** (6 cache hit)
- Degradati dichiarati: 1 (hero enorme, mezza risoluzione)
- Completati: 61/61 entrambi; gate PASS 6/6

## Gap onesto
È una simulazione calibrata sulla VM reale, non un render: il governor
moltiplica il volume producibile e protegge chat/RAM, ma non crea
sculpt/acting film-3D. Monitor semantico resta FAIL finché le mesh sono
primitive. Prossimo passo: agganciare il governor all'agente indipendente
AION Core (coda reale) e alla sezione `#gestione`, così ogni agente chiede
il permesso al governor prima di partire. Merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG fuori repo.
