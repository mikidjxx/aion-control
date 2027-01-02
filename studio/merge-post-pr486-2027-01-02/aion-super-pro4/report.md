# SuperPro4 — super agente pro che aiuta gli altri agenti

Gate **PASS** 12/12,
zero spend, niente carta, nessun merge, nessun sotto-agente.

## Ruolo
Coach degli altri agenti verso l'obiettivo: livello animazione
**55.1/100** -> 70 cartoon 3D credibile -> 100 FILM-3D Mecha Cat ->
120 assurdo automatizzato. Non produce un'altra proof scollegata: aiuta chi
lavora sull'asse debole prima/durante/dopo.

- **Prima**: help-pack compatto (helper mirato + consiglio concreto +
  invarianti arena + soglie benchmark Mecha Cat + avviso fallimento reale
  pertinente), dedup fingerprint (duplicato = cache, mai rifatto), regole
  dure fail-closed (carta/spesa, YouTube diretto in pausa, EverX evitato,
  MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile), proxy-gate al 5%
  del costo: il debole si scopre presto, non a render finito.
- **Durante**: onde anti-contesa max 1 pesante, RAM <= 5200 MB con
  riserva chat, priorita' 64 strati (dettaglio 14, acting 12, forme 10,
  shader 8, movimenti 8, ambienti 5, suoni 4, colori 3).
- **Dopo**: rescue/retry solo segmento bocciato max 3 poi escalation Mirko,
  consegna standard prima/dopo+gate+report+script, merge raggruppati
  ~5 task = 1 approvazione.

## Proof (modello dichiarato calibrato VM 4 vCPU / 7,8 GiB)
Backlog 83 task campi reali AION (70 valide + 8 duplicati + 5 vietate):
pianificate 70, duplicati cache
8, vietate bloccate 5,
onde 25, RAM max onda 5,200 MB contro
135,100 MB richiesti naive (thrash/OOM), tempo modello
3,271 -> 1,095 min (speedup 2.99x, baseline
tutto-insieme con thrash swap, da rimisurare su coda reale), brief
-78.4%, approvazioni Mirko 14 gruppi,
piano deterministico (hash `c900483703311035`).

Assi Monitor: forme/sculpt 45, ambienti 48, acting 52, suoni/VFX 55,
movimenti 58, shader 62, colori 74 — le spinte vanno li', non sul post.

## Gap onesto
Supporto/coach di processo: libera CPU/RAM/contesto e soccorre i deboli,
ma non crea sculpt/acting; monitor film-3D resta FAIL finche' forme/acting
< 85 e lo speedup e' da modello, non da agenti veri misurati. Prossimo:
agganciare `pianifica()`/`help_pack()` alla coda dell'agente indipendente
AION Core e alla sezione `#gestione`, misurare su backlog reale, nel merge
raggruppato con approvazione Mirko: modulo + proof + gate + report,
PNG/JSON fuori repo.
