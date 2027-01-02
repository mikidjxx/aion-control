# ToolMuseLevel4 — strumenti livello Muse dentro AION

Zero spend, niente carta, nessun merge, nessun sotto-agente. Codice originale stdlib.

## Cosa è stato inserito (12 strumenti)
1. **ToolRegistry** — 12 tool reali AION (sculpt, strand, acting, shader, dettagli64,
   vfx, audio, camera, gpu_replace, hero_zerogpu, fix_sito, librerie) con schema
   input/output, costo e RAM.
2. **PlannerDAG** — piano a onde con dipendenze/costi.
3. **ToolRouter** — instradamento con validazione schema fail-closed.
4. **Memoria** episodica+semantica con recall per campo (es. subdivision=OOM).
5. **ContextCompactor** — brief compatto: invarianti una volta + delta + helper.
6. **EvaluatorGate** — gate proxy presto + soglie benchmark Mecha Cat.
7. **RetryMirato** — solo segmento bocciato, max 3, poi escalation Mirko.
8. **GuardRegole** — niente carta/spesa, YouTube diretto pausa, EverX evitato,
   MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
9. **DedupCache** fingerprint contenuto.
10. **AdmissionControl** max 1 pesante, RAM ≤5.200 MB, riserva chat.
11. **Checkpoint** serializzabile con hash, resume senza redo.
12. **TraceMerge** traccia + pacchetti merge raggruppati ~5 task.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
73 task campi reali → pianificate 60, duplicati cache 6, bloccate regole 5/5,
schema fail 1, proxy+escalation 1, retry segmento 2, onde 21, pacchetti merge 12,
brief −91,1%, speedup modello 4,49× (baseline tutto-insieme con thrash, gonfiato:
da rimisurare su coda reale), RAM naive 82.300 MB → budget 5.200 MB,
piano deterministico. Gate PASS 8/8.

## Gap onesto
Sono gli strumenti agentici livello Muse (pianifica/usa tool/ricorda/valuta/
riprova), non un LLM dentro AION e non qualità visiva: livello animazione
55,1/100, monitor film-3D FAIL finché forme/acting <85. Prossimo: agganciare
`pianifica()`+`brief_compatto()` ad AION Core indipendente e sezione
`#gestione`, tool reali come esecutori dei nodi, nel merge raggruppato con
approvazione Mirko (modulo+proof+gate+report, PNG/JSON fuori repo).
