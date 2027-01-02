# OttimizzaAgenti6 — ottimizzazione degli altri agenti

Agente di supporto: non crea contenuti, aiuta gli agenti AION esistenti.
Zero spend, nessuna carta, nessun merge (merge raggruppato con approvazione Mirko).

## Meccanismi
- Dedup per hash contenuto + cache risultati gia' fatti: lavoro fatto non si rifa'.
- Admission control: max 1 job pesante alla volta, budget RAM 5.200 MB con
  riserva per sistema/chat (chat reattiva), leggeri intorno ai pesanti.
- Aiuto asse debole: gate FAIL -> task helper mirata (dettaglio/acting/forme/
  shader/suoni/colori/movimenti/ambienti) e rigenerazione solo del segmento
  bocciato (CPU/4), mai redo intero.
- Priorita' 64 strati, dettaglio/acting/forme pesati di piu'.
- Regole dure in codice: niente carta, niente YouTube diretto, EverX evitato,
  MiniMax/Hunyuan UE vietati, Kaggle non pubblicabile.
- Degrado adattivo dichiarato: proxy mezza risoluzione invece di OOM.
- Merge raggruppati ~5 task = 1 approvazione Mirko. Piano deterministico (hash).

## Proof misurata (simulazione calibrata VM 4 vCPU/7,8 GiB, modello dichiarato)
Backlog 66 task campi reali + duplicati + trappole regole:
- Pianificate 58, duplicati rimossi 3, bloccate regole 3, cache hit 2
- Aiuti mirati asse debole: 15
- CPU 813 -> 518 min (-36,3%)
- Wall modellato naive (tutti in parallelo, processor sharing + thrash)
  2.520 -> 544 min, speedup 4,63x (modello, da rimisurare su coda reale)
- RAM picco 27.300 -> 3.500 MB; job rischio OOM 21 -> 0
- Gate PASS 7/7, piano deterministico

## Gap onesto
E' ottimizzazione/gestione: libera CPU/RAM e aiuta chi e' bocciato, ma non
crea sculpt/acting; monitor semantico film-3D resta FAIL finche' le plate
sono mesh primitive. Prossimo: agganciare a coda engine-live e agente
indipendente AION Core, helper reali assegnati per campo.
