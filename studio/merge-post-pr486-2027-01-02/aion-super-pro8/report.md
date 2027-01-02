# SuperPro8 — navigatore obiettivo per gli altri agenti

Zero spend, niente carta, nessun merge, nessun sotto-agente.

## Cosa fa (aiuta gli altri agenti, non duplica)
Ogni task dichiara asse + guadagno atteso sulla barra animazione
(55,1 ora, 100 FILM-3D benchmark Mecha Cat, 120 assurdo automatizzato).
SuperPro8 ordina il backlog per **valore obiettivo = guadagno pesato
per asse / minuti CPU**, con bonus ai colli di bottiglia (forme 45,
ambienti 48, acting 52 valgono più di colori 74 a pari guadagno).
Pesi assi somma 64 (regola Mirko).

- Duplicati (fingerprint) → cache/helper, mai rifatti.
- Vietate bloccate fail-closed: carta/spesa, YouTube diretto, EverX,
  MiniMax/Hunyuan UE, Kaggle pubblicabile.
- Task a valore obiettivo quasi nullo **rinviate**: il post cosmetico
  lungo che non muove la barra non brucia budget agli altri agenti.
- Help-pack per asse debole: helper nominato, consiglio concreto,
  invarianti arena, soglie benchmark, retry solo segmento bocciato
  max 3 poi escalation Mirko.
- Onde anti-contesa: max 1 job pesante, RAM ≤5.200 MB con riserva
  chat, dipendenze rispettate. Merge raggruppati ~5 task.

## Proof (modello dichiarato VM 4 vCPU / 7,8 GiB)
Backlog 79 task campi reali + 8 duplicati + 5 trappole + 6 cosmetiche:
55 pianificate, 8 duplicati cache, 5 bloccate, 11 rinviate basso
valore (le 6 cosmetiche + 5 legittime lunghe a basso guadagno —
prima iterazione gate FAIL corretta dichiarando il taglio reale),
20 onde, max 1 pesante/onda, RAM max onda 4.800 MB contro 77.000 MB
richiesti naive, speedup modello 3,84× (baseline tutto-insieme con
thrash swap, da rimisurare su coda reale), piano deterministico.
Livello proiettato 55,1 → 67,6 **se** i guadagni dichiarati dagli
agenti si realizzano (rendimenti decrescenti per asse applicati);
è una proiezione di pianificazione, non qualità misurata.

Gate: **PASS** 8/8 (`gate.json`).

## Gap onesto
Supporto/pianificazione: ordina, taglia lo spreco e aiuta chi è
debole, ma non crea sculpt/acting. Monitor film-3D resta FAIL finché
forme/acting < 85; la proiezione vale solo con gate reale PASS di
ogni agente aiutato. Prossimo: agganciare `pianifica()`/`help_pack()`
alla coda dell'agente indipendente AION Core e sezione `#gestione`,
guadagni dichiarati sostituiti dagli score Monitor reali a consegna.
Nel merge raggruppato con approvazione Mirko: modulo + proof + gate +
report, PNG/piano fuori repo.
