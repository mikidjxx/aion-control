# VerificaPreMerge1 — verifica tutto prima del merge

Gate verificatore: **PASS** (audit completo e deterministico, hash pronte `c224ed5f02bd7161`).
Zero spend, niente carta, nessun merge eseguito: verdetto per approvazione Mirko.

## Misure reali su your_files
- Cartelle agente auditate: **225**
- Complete 4/4 (gate+report+script+prima/dopo): **141 (62.7%)** → pronte per pacchetti merge
- Bloccate incomplete: **84** — mancanze più frequenti: {'report': 74, 'prima-dopo': 65, 'gate': 59, 'script': 47}
- Segreti evidenti in testi <300KB: **0** []
- File vuoti: **1** · binari >5MB da tenere fuori repo: **9**
- Gruppi stem duplicati potenziali: **32**
- Pacchetti merge raggruppati da ~5: **29** approvazioni Mirko invece di 141

## Regola pre-merge applicata
1. Consegna senza gate/report/script/prima-dopo = **bloccata**, torna all'agente col motivo nominato.
2. Gate JSON invalido = bloccata. Segreto evidente = bloccata e segnalata.
3. Binari pesanti/vendor fuori repo, solo moduli leggeri+gate+report nel merge.
4. Regole dure: niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.
5. Merge raggruppati ~5 task, sempre con approvazione Mirko.

## Gap onesto
Verifica di completezza/sicurezza, non qualità visiva: livello animazione 55,1/100,
monitor film-3D FAIL finché forme/acting <85. Gate PASS dichiarato dagli agenti non
ri-eseguito qui (VM contesa): al merge vanno ri-lanciati test Python/JSON/JS sullo snapshot.
Prossimo: agganciare a AION Core/`#gestione`, bloccare automaticamente le incomplete.
