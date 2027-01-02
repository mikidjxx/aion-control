# SupportoAvanzato1 — supporto avanzato a tutte le task

Gate **PASS 9/9**, zero spend, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta gli altri agenti, non li duplica)
- **Prima**: brief compatto per task con invarianti arena/benchmark, asse debole
  nominato e helper mirato concreto (dettaglio→DettagliGrafica2+filtri64,
  acting→Qualità2+camera vicina, forme→sculpt/strand mai subdivision mergiate,
  gpu→GPUReplace+ZeroGPU/Flow niente carta, crea-video→tasti con feedback...).
- **Durante**: dedup per hash, regole dure fail-closed (carta/spesa, YouTube
  diretto, EverX, MiniMax/Hunyuan, Kaggle pubblicabile), admission control
  max 1 pesante/onda, budget RAM 5.200 MB, riserva chat.
- **Dopo**: retry solo segmento bocciato max 3 poi escalation Mirko, consegna
  standard prima/dopo+gate+report+script, merge raggruppati ~5 task.
- Priorità **64 strati** (regola Mirko): dettaglio 14, acting 12, forme 10,
  shader 8, movimenti 8, ambienti 5, suoni 4, colori 3 = 64.

## Proof (modello dichiarato, non render)
Backlog 58 task campi reali (48 + 6 duplicati + 4 trappole):
pianificate 48, duplicati rimossi 6, bloccate regole 4, onde 17,
max pesanti/onda 1, picco RAM onda 4.200 MB entro budget,
tempo modello naive 1.896 → onde 985 min (**speedup 1,93×**),
contesto agenti **−82,4%**, approvazioni Mirko 10 gruppi,
helper copertura 48/48, piano deterministico hash `11b93742e627b0fc`.

## Gap onesto
Supporto/processo: libera CPU/RAM/contesto e aiuta chi è bocciato sull'asse
debole, ma non crea sculpt/acting. Livello animazione resta 55,1/100
(barra crescita), monitor film-3D FAIL finché forme/acting < 85.
Speedup da modello calibrato VM, da rimisurare su backlog reale.

## Prossimo
Agganciare `pianifica()` + `brief_compatto()` alla coda dell'agente
indipendente AION Core / sezione `#gestione`; nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/JSON fuori repo.
