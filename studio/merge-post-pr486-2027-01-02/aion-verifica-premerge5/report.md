# VerificaPreMerge5 — audit pre-merge AION

Audit deterministico su 225 cartelle agente in `workspace/your_files/aion-*`.

- Complete 4/4 (gate+report+script+prima/dopo): **137 (60.9%)**
- Incomplete: **88** — senza gate 60, senza report 78, senza script 50, senza prima/dopo 66
- JSON invalidi: **0**; file con potenziali segreti: **0** (pattern chiave privata/token, valori mai stampati)
- Recenti ultime 2h: 189; gruppi stem grandi: 7
- Disco libero 92.3%; load VM 22.47 su 4 vCPU (contesa: test pesanti non affidabili ora, max 1 job pesante)
- Hash piano stabile: `29653d4a027f1c7b` (snapshot istantaneo: hash cambia tra run perche agenti live aggiungono cartelle, verificato in doppia esecuzione)

## Verdetto
**Merge bloccato per le incomplete**: nel prossimo merge raggruppato entrano solo le 137 complete (file leggeri, binari/vendor fuori repo) oppure le incomplete vanno escluse esplicitamente/completate. Nessun blocker segreti/JSON. Approvazione Mirko sempre richiesta: nessun agente puo autorizzare al posto suo senza sua delega esplicita registrata; regole dure niente carta/spesa, YouTube diretto in pausa, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle mai pubblicabile.

Gap onesto: audit di completezza/sicurezza, non qualita visiva; livello animazione 55,1/100, monitor film-3D FAIL finche forme/acting <85. Click reali sito dietro login non verificati qui.
