# SuperPro12 — super agente pro che aiuta gli altri agenti verso l'obiettivo

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Obiettivo
Livello animazione **55,1/100** → **70 cartoon 3D credibile** (prossimo) →
85 vicino benchmark → **100 FILM-3D Mecha Cat** → 120 assurdo automatizzato.
Assi Monitor: forme 45, ambienti 48, acting 52, suoni/VFX 55, movimenti 58,
shader 62, colori 74. I blocchi veri: forme, ambienti, acting.

## Cosa fa (aiuta, non duplica)
- **Help-pack per asse debole**: aiuto concreto già provato in AION (sculpt/strand
  mai subdivision mergiate=OOM, shapekey+margini ≥24px, 1/Z vera, −14 LUFS,
  loader 32 materiali, LUT 64 strati, GPUReplace+ZeroGPU/Flow niente carta,
  tasti sito con feedback) + invarianti arena + soglie Mecha Cat + budget.
- **Priorità 64 strati** (regola Mirko, somma 64): forme/acting 12, dettaglio 10,
  shader/movimenti 8, ambienti 6, camera 4, suoni-VFX/colori 2 — gli assi deboli
  pesati di più partono prima.
- **Dedup fingerprint**: il duplicato diventa cache, mai rifatto.
- **Regole dure fail-closed**: carta/spesa, YouTube diretto, EverX, MiniMax/Hunyuan
  UE, Kaggle pubblicabile bloccate prima dello spawn.
- **Onde anti-contesa**: max 1 job pesante, max 4 task, RAM ≤5.200 MB con riserva
  chat, dipendenze rispettate, retry solo segmento bocciato max 3 poi escalation Mirko.
- Merge raggruppati ~5 task = 1 approvazione Mirko.

## Proof (modello dichiarato VM 4 vCPU/7,8 GiB, non misura su agenti veri)
75 task campi reali → **66 pianificate in 27 onde**, 4 duplicati rimossi,
**5/5 vietate bloccate**, help-pack 66/66, RAM max onda 5.200 MB (naive 99.600 MB
richiesti = OOM), tempo modello 7.403 → 1.735 min (**speedup modello 4,27×**,
baseline tutto-insieme con thrash, gonfiato e da rimisurare su coda reale),
piano deterministico (hash identico a rerun). **Gate PASS.**

## Gap onesto
Supporto/processo: ordina, soccorre e decongestiona gli altri agenti, non crea
sculpt/acting. Monitor film-3D resta **FAIL** finché forme/acting <85; pixel PASS
in post non basta. Prossimo: agganciare `pianifica()`/`help_pack()` alla coda
dell'agente indipendente AION Core e sezione `#gestione`, misurare su backlog reale.

Nel merge raggruppato con approvazione Mirko: `super_pro12.py + proof.py +
gate.json + report.md`; PNG/piano fuori repo.
