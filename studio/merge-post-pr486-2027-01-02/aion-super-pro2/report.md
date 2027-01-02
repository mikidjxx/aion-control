# SuperPro2 — super agente pro aiuta gli altri agenti verso l'obiettivo

Obiettivo: livello animazione **55,1/100 → 100 FILM-3D** (benchmark Mecha Cat) → 120 assurdo automatizzato.

## Cosa fa (aiuta, non duplica)
- **Bussola obiettivo**: gap-to-goal per asse ordinato per percorso critico (gap × peso 64 strati, regola Mirko). Percorso critico ora: **forme_sculpt (45) → acting (52) → ambienti (48)**.
- **Trio pro per task**: mentore helper sull'asse debole + esecutore + QA Monitor con gate proxy al 5% del costo (FAIL scoperto presto, asse debole nominato, retry solo segmento bocciato max 3 poi escalation Mirko).
- **Brief compatto** con invarianti arena una volta sola (Aion sinistra 2,6m 1 dente oro via ciano; rivale destra 4,2m scala 1,615 solo occhio destro rosso; arena Ø42m 1 megalodonte; niente testo; audio −14 LUFS; frozen 0).
- **Dedup fingerprint**: il duplicato diventa helper extra, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 pesante/onda, RAM ≤5.200 MB con riserva chat, merge raggruppati con approvazione Mirko.

## Proof misurata (modello dichiarato VM 4 vCPU/7,8 GiB, non agenti veri)
Backlog 73 task campi reali (8 duplicati, 5 trappole): pianificate **60**, duplicati→helper **8**, vietate bloccate **5/5**, onde **30**, RAM max onda **3.400 MB** (naive 70.400), speedup modello **3,81×** (baseline tutto-insieme con thrash swap, da rimisurare su coda reale), piano deterministico (hash identico doppia pianificazione). **Gate PASS.**

## Gap onesto
Supporto/processo pro: ordina il percorso critico e soccorre i deboli, non crea sculpt/acting. Monitor film-3D resta **FAIL** finché forme/acting <85; pixel PASS in post non basta.

## Prossimo / merge
Agganciare `pianifica()` + `brief_pro()` alla coda dell'agente indipendente AION Core / `#gestione`, aggiornare ASSI a ogni score Monitor (barra crescita). Nel merge raggruppato con approvazione Mirko: modulo + proof + gate + report, PNG/JSON fuori repo. Zero spend, nessun sotto-agente, nessun merge eseguito.
