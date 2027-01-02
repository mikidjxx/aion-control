# SupportoAvanzato5 — supporto avanzato tutte le task

Gate **PASS** 9/9, zero spend, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta gli altri agenti, non li duplica)
- **Triage unico**: dedup per fingerprint, regole dure fail-closed (niente carta, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile).
- **Helper sull'asse debole** con consiglio concreto per campo (dettaglio/acting/forme/shader/ambienti/camera/vfx/suoni/colori/movimenti/sito/tool/gpu/librerie), costo task soccorsa -25%, mai redo intero.
- **Proxy-gate presto**: deboli con 3 tentativi fermati al 5% del costo con escalation a Mirko, invece di scoprire il FAIL a render finito.
- **Priorita' 64 strati** (dettaglio 14, acting 12, forme 10, shader 8, movimenti 8, ambienti 5, suoni 4, colori 3) valore/minuto.
- **Onde anti-contesa**: max 1 pesante, max 4 task, RAM <= 5200MB, riserva chat.
- **Checkpoint/resume** con hash: se la chat si blocca si riparte dall'onda completata senza rifare lavoro.
- **Brief compatti** con invarianti arena una volta sola; merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, backlog 71 task campi reali)
- Tempo backlog 4314.6 -> 1478.9 min (speedup modello **2.92x**)
- RAM picco 15700 -> 5150 MB (entro budget, niente OOM)
- Duplicati rimossi 8, vietate bloccate 5, soccorse da helper 41, fermate al proxy 1
- Brief contesto -86.6%, approvazioni Mirko 71 -> 12
- Piano deterministico (hash 11131afe1298fc00), checkpoint/resume verificato (47 task restanti dopo 3 onde)

## Gap onesto
Simulazione calibrata VM 4vCPU/7.8GiB, non misura su agenti veri; supporto/pipeline, non crea sculpt/acting — monitor film-3D resta FAIL finche' le plate sono mesh primitive. Prossimo: agganciare `pianifica()` alla coda dell'agente indipendente AION Core e sezione #gestione, misurare su backlog reale, merge raggruppato con approvazione Mirko (modulo+proof+gate+report, PNG/JSON fuori repo).
