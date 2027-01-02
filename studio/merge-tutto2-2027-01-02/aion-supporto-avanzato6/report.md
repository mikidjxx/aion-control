# SupportoAvanzato6 — supporto avanzato a tutte le task AION

Zero spend, nessun merge, nessun sotto-agente. Modulo originale solo
stdlib (`supporto_avanzato6.py`) che aiuta gli agenti esistenti invece
di aggiungere un'altra proof scollegata.

## Cosa fa

- **Playbook di soccorso per asse debole** (14 campi: dettaglio, acting,
  forme, shader, movimenti, ambienti, suoni, colori, VFX, sito, tool,
  GPU, librerie, camera) con l'aiuto concreto gia' provato in AION.
- **Memoria fallimenti reali** iniettata solo se pertinente: subdivision
  OOM, doppia scala arena, occhio rivale, ciano Aion, ENOSPC, contesa
  VM, tasto Pubblica senza feedback, quota ZeroGPU.
- **Dedup fingerprint**: il duplicato diventa helper, non lavoro rifatto.
- **Regole dure fail-closed**: niente carta/spesa, niente YouTube
  diretto, EverX evitato, MiniMax/Hunyuan UE vietati, Kaggle solo interno.
- **Admission control**: max 1 job pesante + 3 leggeri, budget RAM
  5.200 MB con riserva chat, simulazione work-conserving 3,2 core utili.
- **Checkpoint/resume + retry solo segmento bocciato**, max 3 tentativi
  poi escalation a Mirko.
- **Brief compatto** con invarianti arena e soglie benchmark Mecha Cat,
  merge raggruppati ~5 task = 1 approvazione, consegna standard
  prima/dopo + gate + report + script.

## Proof (modello dichiarato, VM 4 vCPU / 7,8 GiB)

Backlog 83 task campi reali (70 valide, 8 duplicati, 5 vietate):

- Tempo backlog 1.970,8 → 499,8 min, **speedup modello 3,94x**
  (baseline tutto-insieme con thrash swap efficienza 0,35; prima
  iterazione a onde seriali dava 0,88x FAIL, corretta con simulazione
  work-conserving — speedup da rimisurare su coda reale).
- Picco RAM richiesta 88.550 → **5.200 MB** (entro budget, OOM evitato;
  17 task a rischio OOM nella baseline).
- Duplicati rimossi 8/8, vietate bloccate 5/5, aiuti playbook 70/70.
- Approvazioni Mirko 83 → 14 gruppi merge.
- Brief agli agenti −87,3% caratteri, stesse invarianti/regole.
- Piano deterministico (hash identico a rerun). **Gate PASS.**

## Gap onesto

Supporto/pipeline: ordina, soccorre e decongestiona gli agenti, non
crea sculpt/acting. Monitor film-3D resta FAIL finche' forme/acting
< 85. Prossimo passo: agganciare `pianifica()` e `brief_supporto()`
alla coda dell'agente indipendente AION Core e alla sezione
`#gestione`, misurare su backlog vero, nel merge raggruppato con
approvazione Mirko (modulo + proof + gate + report, PNG/JSON fuori repo).
