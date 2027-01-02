# OttimizzaAgenti9 — aiutante degli altri agenti

Modulo originale stdlib (`ottimizza_agenti9.py`) che aiuta gli altri agenti
invece di fare un altro render: contesto condiviso una volta + delta mirato,
memoria dei fallimenti reali (15 avvisi, media 2,0 pertinenti per agente),
dedup fingerprint, blocco regole dure, proxy-first sui pesanti deboli,
cache asset condivisi, ammissione max 1 pesante + 3 leggeri entro budget
RAM 5.200 MB, merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, backlog 74 task campi reali)
- Tempo totale 927,5 → 450,1 min (**speedup 2,06×**, thrash naive con tetto)
- Lavoro CPU 1.484 → 701,8 min (**−52,7%**: duplicati, proxy, cache)
- Picco RAM richiesto 84.000 → 3.300 MB (entro budget, niente OOM)
- Contesto agenti 192.400 → 16.910 caratteri (**−91,2%**)
- Duplicati rimossi 10, regole dure bloccate 4/4, proxy ferma 3 deboli,
  cache asset 32 hit, approvazioni 74 → 12 gruppi, piano deterministico.
- Gate **PASS** 8/8 (`gate.json`).

## Gap onesto
Simulazione calibrata su costi stimati, non misura su agenti veri in
produzione: i risparmi reali dipendono da quanto backlog è duplicato/
condivisibile. Non crea sculpt/acting: libera CPU/RAM/contesto perché gli
altri agenti spendano il budget su qualità visibile. Monitor film-3D resta
FAIL finché le plate sono mesh primitive.

## Prossimo passo
Agganciare a AION Core/agente indipendente: ogni task nasce con contesto
mirato + avvisi pertinenti, dedup e ammissione prima dello spawn; nel merge
raggruppato con approvazione Mirko: modulo + proof + gate + report.
