# AION Supporto Avanzato 4

Supporto avanzato a tutte le task (17 campi: grafica, acting, shader, ambienti,
movimenti, suoni, colori, VFX, camera, GPU, sito, tool, librerie, anime,
Disney, gestione), stdlib pura, zero spend, nessun merge, nessun sotto-agente.

## Meccanismi
- Help pack compatto per task: helper mirato asse debole, invarianti arena,
  soglie benchmark Mecha Cat, budget, rescue, output unico, regole dure.
- Rescue: checkpoint, proxy gate al 12% costo, scope ridotto, retry solo
  segmento bocciato max 3, escalation Mirko.
- Onde anti-contesa max 1 pesante, budget RAM 5200 MB, riserva chat.
- Dedup hash, regole dure fail-closed (carta, YouTube diretto, EverX,
  MiniMax/Hunyuan, Kaggle pubblicabile, spesa).
- Priorità 64 strati: forme/acting 12, dettaglio 10, shader/movimenti 8,
  ambienti 6, camera 4, VFX 2, suoni/colori 1.
- Barra crescita integrata: livello animazione 55,1/100 film-3D (120 assurdo),
  agenti al lavoro proxy 37.
- Merge raggruppati ~5 task con approvazione Mirko.

## Proof (modello dichiarato)
80 task → 68 pianificate, 8 duplicati rimossi, 4 vietate bloccate, 26 onde,
RAM max onda 5117 MB entro budget, OOM 0, speedup modello 7,07× (naive tutto
insieme con thrash: gonfiato, da rimisurare su backlog reale), brief −82,1%,
piano deterministico, gate PASS.

## Gap onesto
Supporto processo/aiuto: libera CPU/RAM/contesto e soccorre i deboli, non crea
sculpt/acting. Monitor film-3D resta FAIL finché forme/acting <85.
Prossimo: agganciare `supporta()`/`help_pack()` ad AION Core indipendente e
coda engine-live, helper assegnati prima di ogni spawn.

Merge raggruppato con approvazione Mirko: modulo+proof+gate+report+piano,
PNG fuori repo.
