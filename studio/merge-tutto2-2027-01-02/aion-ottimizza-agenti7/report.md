# OttimizzaAgenti7 — ottimizzazione degli altri agenti, aiutandoli

Modulo di supporto originale, zero dipendenze, deterministico. Non sostituisce
gli agenti: li aiuta dove sono deboli e toglie sprechi/contesa.

## Come aiuta
1. **Aiuto mirato per asse debole**: agente con score sotto soglia monitor
   (0,040) accoppiato allo specialista forte su quell'asse, con brief concreto
   da applicare prima del render pieno (dettaglio→DettagliGrafica2,
   acting→Qualità2, forme→Grafica3D1/DisneyReplica3, ecc.).
2. **Dedup per hash contenuto** + cache risultati: lavoro già fatto non si rifà.
3. **Scheduling anti-contesa**: max 1 job pesante (render/sculpt) alla volta,
   leggeri su 4 lane — niente OOM, chat reattiva.
4. **Regole dure in codice**: niente carta, niente YouTube diretto, EverX
   evitato — task vietate bloccate prima di partire.
5. **Merge raggruppati**: approvazioni Mirko raggruppate (~5 task = 1).

## Proof misurata (backlog 18 task campi reali AION, modello contesa dichiarato)
- Pianificate 15/18: 1 duplicato rimosso, 2 vietate bloccate
- **11 aiuti mirati assegnati** con brief per agente
- Tempo backlog 1020,6 → 274,5 min (**speedup 3,72×**, modello processor-sharing)
- Picco RAM 18.500 → 2.800 MB (sotto budget VM 5.200 MB, OOM evitato)
- Agenti deboli 12 → 9 dopo aiuto (score atteso modellato ×1,8, da verificare
  sul gate reale di ogni agente — non è una misura di qualità)
- Approvazioni Mirko 18 → 3 gruppi merge
- Deterministico: doppia pianificazione identica. **Gate PASS.**

## Gap onesto
È ottimizzazione di processo/aiuto, non qualità visiva: monitor film-3D resta
FAIL finché sculpt/acting non salgono. Score atteso dopo aiuto è un modello,
va confermato dal gate monitor di ogni agente aiutato. Tempo speedup da
rimisurare su backlog reale con governor agganciato ad AION Core.
Prossimo: agganciare `ottimizza()` alla coda dell'agente indipendente e alla
sezione `#gestione`; nel merge raggruppato con approvazione Mirko: modulo +
proof + gate + report, PNG fuori repo. Zero spend, niente carta.
