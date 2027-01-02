# Supporto20-9 — finire prima e meglio

Modulo originale sola stdlib che supporta le attività AION sul percorso
critico: i moduli separati (fisica, IK, PBR, texture, shader, particelle,
fog, SSR, post) non alzano la barra finché non sono fusi in una animazione
esempio unica con gate. Perciò la fusione parte prima, poi i colli di
bottiglia (forme 45, ambienti 48, acting 52) con priorità pesata 64 strati.

Meccanismi: help-pack per asse debole con helper nominato e consiglio
concreto, invarianti arena e soglie Mecha Cat in ogni pack, dedup per
fingerprint (duplicato = cache), regole dure fail-closed (niente
carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE
vietati, Kaggle mai pubblicabile), onde anti-contesa max 1 pesante e RAM
≤5.200 MB con riserva chat, retry solo segmento bocciato max 3 poi
escalation Mirko, merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, non render)
Backlog 79 task campi reali + duplicati + trappole: pianificate 66,
duplicati cache 8, vietate bloccate 5/5, onde 42, RAM max onda
5.200 MB (naive 205.800 MB richiesti = thrash/OOM), tempo modello
3.664 → 1.723 min (speedup 2,13×, da rimisurare su coda reale),
brief −87,7%, 14 gruppi merge, piano deterministico, fusione prima.
Gate PASS.

## Gap onesto
Supporto/pipeline: ordina, aiuta e decongestiona gli agenti, non crea
sculpt/acting. Livello animazione resta 55,1/100, monitor film-3D FAIL
finché forme/acting <85; la barra sale solo quando la proof fusa passa
il gate reale. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e sezione `#gestione`, misurare su
backlog reale. Nel merge raggruppato con approvazione Mirko:
modulo+proof+gate+report, PNG/piano fuori repo. Zero spend, niente carta.
