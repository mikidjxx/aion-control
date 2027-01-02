# Supporto20-3 — finire prima e meglio

Gate PASS, zero spend, niente carta, nessun merge, nessun sotto-agente.

## Problema
Mirko ha aggiunto molti agenti e moduli (fisica, IK, PBR, texture, shader,
particelle, fog, SSR, post), ma barra e animazione esempio erano le stesse:
moduli separati non alzano il livello finche' non sono fusi in una proof unica.
In piu' VM contesa (load ~21 su 4 vCPU): iniziare tutto insieme rallenta tutto.

## Soluzione (modulo originale sola stdlib)
- **Percorso critico prima**: fusione proof unica in testa, poi colli di
  bottiglia forme 45, ambienti 48, acting 52 (priorita' 64 strati Mirko).
- **WIP limit pull**: max 4 attivita' per onda, max 1 job pesante, RAM
  <=5.200 MB con riserva chat: si finisce invece di iniziare tutto.
- **Finire meglio**: help-pack per asse debole con aiuto concreto, invarianti
  arena, soglie Mecha Cat, definition-of-done (prima/dopo+gate+report+script),
  gate proxy al 5% del costo, retry solo segmento bocciato max 3 poi escalation.
- **Dedup fingerprint**: duplicato = cache/helper, mai rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa,
  EverX evitato, MiniMax/Hunyuan vietati UE, Kaggle mai pubblicabile.
- Merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB, non agenti veri)
Backlog 84 task campi reali + 8 duplicati + 6 trappole:
pianificate 70 in 29 onde, duplicati cache 8, vietate bloccate 6/6,
help-pack 70/70, RAM max onda 5.200 MB (naive 130.000 MB richiesti = OOM),
pesanti max/onda 1, tempo modello 9.321 -> 1.621 min (speedup modello 5,75x,
baseline tutto-insieme con thrash, gonfiato, da rimisurare su coda reale),
approvazioni Mirko 84 -> 14 pacchetti, piano deterministico. Gate PASS.

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona le attivita', non crea
sculpt/acting. Livello resta 55,1/100, monitor film-3D FAIL finche'
forme/acting < 85. Prossimo: agganciare `pianifica()`/`help_pack()` alla
coda dell'agente indipendente AION Core e sezione `#gestione`, con la
fusione proof unica come prima attivita' tirata. Nel merge raggruppato con
approvazione Mirko: modulo+proof+gate+report, PNG/piano fuori repo.
