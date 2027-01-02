# Correzioni critiche audit AION

Ordine fissato dall'audit (bilanciamento 80/100), modulo
`studio/audit_fix_guard_25d.py`:

1. **Ledger quote unico fail-closed, pool condivisi** — ZeroGPU un solo
   tetto 300s/giorno condiviso LTX/Wan/Z-Image/Qwen (prima i tetti
   sommati arrivavano a 636s); Groq/OpenRouter/CLoD un contatore solo;
   Tesser credito finito $5 che non si rigenera; Gemini reset Pacifico
   non UTC; Cloudflare Workers AI cap 9.000 Neurons/giorno sotto la
   soglia gratis; file corrotto = quota zero; quantita negative
   rifiutate; riserva registrata prima della chiamata (retry Wan
   contato); lock sul ledger.
2. **Guard commerciale unico fail-closed** — nodo non classificato
   bloccato (prima passava "ok"); Kaggle solo test interno; Modal,
   Oracle, Anyscale, Quandela mai; diritti non confermati (CLoD,
   Agnes, Lightning, Bytez) fuori dal commerciale; manuali (Flow,
   Vids, Base44, OpenArt, Vidnoz, Colab) mai auto-selezionati.
   `filtra_candidati` e il punto unico per gpu/image/cpu/brain router.
3. **Coda e pubblicazione manuale vera** — Instagram solo manuale e
   non blocca la coda (anti-starvation); upload sempre manuale di
   Mirko; "caricato a mano" idempotente, niente doppia pubblicazione.
4. **Statistiche shape unica onesta** — assente = `None` (—), mai
   numeri inventati o snapshot hardcoded presentati come live.
5. **H24 onesto** — Flow manuale non conta come strato; runner spento
   = ore scoperte dichiarate; premium solo finche dura la quota.
6. **Voci inglesi di default** — italiano solo su richiesta esplicita.
7. **CI tutti i test** — `unittest discover` su `studio/test_*.py` +
   `node --test`, nessun sottoinsieme.

Gap onesto: il cablaggio dentro i router esistenti
(`gpu_orchestrator`, `image_node_router`, `free_cpu_router`, sito)
richiede modificare quei file; il nucleo correttivo e pronto e provato,
i router devono chiamare `filtra_candidati` + `LedgerQuote.riserva`
prima di ogni chiamata esterna. Cio che richiede approvazioni speciali
si salta, come chiesto da Mirko.
