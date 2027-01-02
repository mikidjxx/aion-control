# SuperPro3 — super agente pro aiuta gli altri agenti

Zero spend, niente carta, nessun merge, nessun sotto-agente. Modulo originale sola stdlib.

## Ruolo
Non un'altra proof scollegata: aiuta gli altri agenti a raggiungere l'obiettivo
**film-3D 100** (livello ora **55,1/100**, assurdo automatizzato 120, barra crescita).
- **Help pack per asse debole** con helper nominato e consiglio concreto già provato in AION:
  forme 45→Sculpt/Strand, ambienti 48→RenderProsp, acting 52→Qualita2,
  suoni/VFX 55→EffettiSpeciali, movimenti 58→GruppoA, shader 62→GraficaSup2, colori 74→DettagliGrafica2.
- **Priorità 64 strati** (regola Mirko): forme 14, acting 12, ambienti 10, shader 8,
  movimenti 8, suoni/VFX 7, colori 5 = 64; valore = gap asse × peso / costo.
- **Dedup fingerprint**: il duplicato diventa helper, mai lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, YouTube diretto in pausa, EverX evitato,
  MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
- **Onde anti-contesa**: max 1 job pesante, RAM ≤5.200 MB con riserva chat.
- **Rescue**: proxy gate al 5% del costo, retry solo segmento bocciato max 3, poi escalation Mirko.
- Merge raggruppati ~5 task = 1 approvazione.

## Proof (modello dichiarato, VM 4 vCPU / 7,8 GiB)
Backlog 83 task campi reali (70 valide + 8 duplicati + 5 vietate):
pianificate 70, duplicati rimossi 8, vietate bloccate 5/5, help pack 70/70,
onde 29, max pesanti/onda 1, RAM max onda 5.180/5.200 MB (naive 131.690 MB richiesti),
brief −87,1%, approvazioni merge 14, piano deterministico, **gate PASS 8/8**.
Speedup modello 6,15×: baseline tutto-insieme con thrash swap, gonfiato,
da rimisurare su coda reale agganciando `pianifica()`/`help_pack()` ad AION Core / `#gestione`.

## Gap onesto
Supporto/pipeline: ordina, soccorre e decongestiona gli altri agenti, non crea sculpt/acting.
Monitor film-3D resta **FAIL** finché forme/acting <85. Nel merge raggruppato con
approvazione Mirko: modulo + proof + gate + report, PNG/JSON fuori repo.
