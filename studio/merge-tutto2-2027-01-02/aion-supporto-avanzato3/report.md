# SupportoAvanzato3 — supporto avanzato tutte le task

Gate **PASS**, zero spend, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta gli altri agenti, non li duplica)
- **Prima**: help-pack per asse debole (helper + consiglio concreto + invarianti arena + budget),
  dedup hash (duplicato = cache, mai rifatto), blocco regole dure (carta, YouTube diretto,
  EverX, MiniMax/Hunyuan UE, Kaggle pubblicabile), gate proxy al 5% del costo.
- **Durante**: onde anti-contesa max 1 pesante, RAM entro 5200 MB, riserva chat;
  checkpoint a ogni beat: resume dal checkpoint, mai redo intero.
- **Dopo**: rescue solo segmento bocciato con helper + scope ridotto, max 3 tentativi poi
  escalation Mirko; merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, VM 4 vCPU/7,8 GiB)
- Backlog 72 task campi reali: pianificate 53,
  duplicati cache 8, bloccate regole 6,
  fermate proxy 5, soccorse rescue 6.
- Tempo modello 1825 -> 609 min (**speedup 3.00x**);
  RAM picco 19900 -> 5100 MB; approvazioni 72 -> 11.
- Piano deterministico hash `64de973616039d67`.

## Gap onesto
Simulazione calibrata, non misura su agenti veri; ottimizza/aiuta il lavoro, non crea
sculpt/acting: monitor film-3D resta FAIL finche le plate sono mesh primitive.
Prossimo: agganciare `supporta()`/`help_pack()` alla coda AION Core + sezione #gestione,
misurare su backlog reale, merge raggruppato con approvazione Mirko
(modulo + proof + gate + report, PNG/JSON fuori repo).
