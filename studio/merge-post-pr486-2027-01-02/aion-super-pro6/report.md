# SuperPro6 — super agente pro che aiuta gli altri agenti

Obiettivo: livello animazione **55,1/100 → 100 FILM-3D** (benchmark Mecha Cat),
120 assurdo automatizzato. Monitor film-3D resta **FAIL** finché forme/acting < 85.

## Come aiuta (prima / durante / dopo)
- **Prima**: help-pack compatto (invarianti arena una volta + delta mirato),
  helper nominato per asse debole con consiglio concreto (dettaglio→DettagliGrafica2+filtri64,
  acting→Qualità2+camera vicina, forme→sculpt/strand mai subdivision mergiate=OOM,
  GPU→GPUReplace+ZeroGPU/Flow niente carta, sito→FixCreaVideo+gate click),
  dedup per fingerprint (il duplicato diventa helper, mai lavoro rifatto),
  regole dure fail-closed (carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan UE,
  Kaggle pubblicabile), gate proxy presto.
- **Durante**: onde anti-contesa max 1 job pesante, budget RAM 5.200 MB con
  riserva chat, priorità 64 strati (dettaglio 14, acting 12, forme 10, shader 8,
  movimenti 8, ambienti 5, suoni 4, colori 3), checkpoint con hash.
- **Dopo**: retry solo segmento bocciato max 3 poi escalation a Mirko,
  consegna standard prima/dopo+gate+report+script, merge raggruppati ~5 task.

## Proof misurata (modello dichiarato VM 4 vCPU/7,8 GiB, non render)
Backlog 42 task campi reali AION + 6 duplicati + 5 trappole + 1 debole oltre tentativi:
- Pianificate **30**, duplicati→helper **6**, vietate bloccate **5/5**, escalation Mirko **1**,
  soccorse da helper **5**
- Onde **12**, max pesanti/onda **1**, RAM max onda **5.150 MB** (naive 59.000 MB, OOM evitato)
- Tempo modello 1.629,2 → **730,2 min (speedup 2,23×)**, pacchetti merge **6**
- Piano deterministico (hash identico a rerun), **gate PASS**

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona gli altri agenti, non crea
sculpt/acting; speedup da modello calibrato, da rimisurare agganciando
`pianifica()`/`help_pack()` alla coda dell'agente indipendente AION Core e
sezione `#gestione`. Nel merge raggruppato con approvazione Mirko:
modulo + proof + gate + report, PNG/piano fuori repo. Zero spend, niente carta,
nessun sotto-agente, nessun merge diretto.
