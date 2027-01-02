# OttimizzaAgenti3 — ottimizzazione degli altri agenti

Zero spend, nessun merge, nessun sotto-agente. Aiutante degli agenti di
campo: non li sostituisce, impedisce che sprechino CPU/RAM e li soccorre
sull'asse debole prima del lavoro pieno.

## Scansione reale leggera
- Artefatti `aion-*` top-level in your_files: **1505**
- Per campo: {"altro": 724, "rendering": 220, "grafica3d": 220, "vfx": 116, "acting": 60, "applicazioni3d": 60, "camera": 46, "librerie": 31, "audio": 15, "sito": 13}
- Gruppi stem duplicati potenziali: **177**
  (esempi: {"aion-3d": 3, "aion-agente1-c2": 2, "aion-agente1-c2-glb": 2, "aion-agente1-c3": 2, "aion-agente1-c3-shot6": 4, "aion-agente1-c3-shot6-occhio-rosso": 2, "aion-agente1-c3-shot6-v005-3dvero": 2, "aion-agente1-corto-arena-5s": 4})

## Proof simulata (backlog 142 task, campi reali, modello dichiarato)
- Naive senza governo (10 in parallelo FIFO): 1303.2 min, picco RAM
  17937 MB, tick a rischio OOM 5171.
- Ottimizzato: 634.3 min (**speedup 2.05x**),
  picco RAM 5134 MB, OOM 0.
- Duplicati diventati cache-hit: 18; vietate
  bloccate dalle regole: 4; deboli fermate al
  proxy: 12; soccorse da helper:
  26.
- Impatto accettato 618.9 contro impatto buono
  naive 559.9 (il naive completa anche i deboli
  sprecando il budget; l'ottimizzato soccorre i recuperabili).
- Piano deterministico, hash `6c31727de97a0d34` identico a rerun.
- Gate: **PASS** {"speedup": 2.05, "speedup_ge_1_5": true, "ram_entro_budget": true, "oom_zero": true, "duplicati_rimossi": true, "vietate_bloccate": true, "deboli_fermate_o_soccorse": true, "deterministico": true, "impatto_accettato": 618.9, "impatto_buono_naive": 559.9, "PASS": true}

## Meccanismi di aiuto
1. Dedup per hash contenuto + cache: lavoro gia' fatto non si rifa'.
2. Gate proxy fail-fast: debole non recuperabile fermata al 5% del costo
   con asse debole da nominare, non a render finito.
3. Helper pool (10 ottimizzatori): template/cache condivisi e revisione
   mirata alzano qualita' attesa e tagliano durata dei recuperabili.
4. Admission control: budget 3,2/4 core e 5200 MB RAM, max 1 job
   pesante, riserva permanente per chat reattiva.
5. Priorita' impatto/costo con bonus ai colli di bottiglia
   grafica3d/acting/dettagli; regole dure in codice (niente carta,
   niente YouTube diretto, EverX evitato, merge con approvazione Mirko).

## Gap onesto
Simulazione a eventi discreti calibrata VM (4 vCPU, 7,8 GiB, zero GPU),
non un render: moltiplica il volume producibile e protegge chat/RAM, ma
non crea sculpt/acting film-3D; monitor semantico resta FAIL finche' le
plate sono mesh primitive. Prossimo passo: agganciare `prepara()` alla
coda dell'agente indipendente AION Core e alla sezione `#gestione`, con
helper assegnati per campo; merge raggruppato con approvazione Mirko
(modulo + proof + gate + report, PNG fuori repo).
