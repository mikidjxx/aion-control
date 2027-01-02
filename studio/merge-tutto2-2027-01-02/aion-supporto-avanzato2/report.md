# SupportoAvanzato2 — supporto avanzato a tutte le task

Gate **PASS**, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa (prima / durante / dopo ogni task)
- **Prima**: triage su 16 campi con playbook di soccorso, dedup per hash
  (il duplicato diventa helper), blocco regole dure fail-closed, help-pack compatto
  con invarianti AION + benchmark Mecha Cat, gate proxy al 5% del costo.
- **Durante**: admission control max 1 pesante + 3 leggeri, budget RAM 5200 MB
  con riserva chat, rescue mirato sull'asse debole (+18 qualita attesa, costo 15%,
  mai redo intero), retry solo segmento bocciato max 3 poi escalation a Mirko.
- **Dopo**: consegna standard prima/dopo+gate+report+script, merge raggruppati
  ~5 task = 1 approvazione, barra crescita aggiornata dagli score reali.

## Proof (backlog 77 task campi reali + 8 duplicati + 5 trappole, modello dichiarato VM 4 vCPU/7,8 GiB)
- Makespan 1045.1 -> **444.3 min** (speedup modello **2.35x**)
- Picco RAM 14409 -> **5025 MB** (budget 5200, OOM evitato)
- Duplicati rimossi 8, vietate bloccate 5/5
  (carta, YouTube diretto, EverX, MiniMax, Hunyuan), rescue asse debole 19,
  escalation 0, completate 64
- Brief agenti 323400 -> 47670 caratteri (**-85.3%**)
- Approvazioni Mirko 77 -> **13 pacchetti merge**
- Barra livello animazione: **55.1/100** (prossimo 70 cartoon 3D, 100 film-3D, 120 assurdo)
- Piano deterministico verificato (doppia pianificazione identica)

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona tutte le task, ma **non crea
sculpt/acting** — monitor film-3D resta FAIL finche forme/acting < 85. Speedup da
modello calibrato, da rimisurare agganciando `pianifica()`+`help_pack()` alla coda
dell'agente indipendente AION Core / sezione `#gestione`, nel merge raggruppato
con approvazione Mirko (modulo+proof+gate+report, PNG/JSON fuori repo).
