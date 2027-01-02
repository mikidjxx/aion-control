# SuperPro5 — super agente pro aiuta gli altri agenti verso l'obiettivo

Obiettivo Mirko: livello animazione **100 FILM-3D** (120 assurdo automatizzato), ora **55,1/100**.
Modulo originale stdlib pura, zero spend, nessun merge, nessun sotto-agente.

## Come aiuta (pro, non duplicato)
- **Collo di bottiglia prima**: priorità = asse più debole × peso64 / costo. Forme 45, ambienti 48, acting 52 partono prima di colori 74.
- **Help-pack per task**: helper nominato + consiglio concreto già provato in AION (sculpt/strand mai subdivision mergiate=OOM, 1/Z vera, shapekey+bocca/denti margini≥24px, VFX in scena audio −14 LUFS, GPUReplace+ZeroGPU 231/300+Flow niente carta, tasti crea-video feedback immediato), soglie, invarianti arena, budget.
- **Dedup hash** (duplicato = cache), **regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 pesante, RAM ≤5.200 MB con riserva chat, retry solo segmento bocciato max 3 poi escalation Mirko.
- **Merge raggruppati** ~5 task = 1 approvazione.

## Proof misurata (modello dichiarato)
Backlog 71 task (60 valide + 6 duplicati + 5 vietate): pianificate 60, duplicati rimossi 6, vietate bloccate 5/5, help-pack 60/60, 29 onde, RAM max onda 5.115 MB, tempo modello 6.798 → 1.539 min (speedup modello 4,42×, baseline tutto-insieme con thrash, gonfiato, da rimisurare su coda reale), piano deterministico.
Proiezione livello con helper applicati: 55,1 → **69,4** (forme 45→60, ambienti 48→63, acting 52→67) — modello, da confermare sul gate reale di ogni agente aiutato.

## Gap onesto
Supporto pro/pipeline: ordina per collo di bottiglia e aiuta chi è debole, non crea sculpt/acting. Monitor film-3D resta FAIL finché forme/acting <85. Prossimo: agganciare `pianifica()`/`aiuta()` ad AION Core indipendente e `#gestione`, misurare su backlog reale, merge raggruppato con approvazione Mirko (modulo+proof+gate+report, PNG fuori repo).
