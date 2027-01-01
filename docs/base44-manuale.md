# Base44 in AION: satellite manuale, mai nucleo

Ricerca 2027-01-01 su pricing, docs e termini Base44 (Wix).

## Fatti free
- 25 message credits/mese (max 5/giorno), 100 integration credits,
  fino a 5 app, app **pubbliche**, niente dominio custom, niente
  modifica codice.
- Export ZIP e sync GitHub solo da Builder ($40/mese annuale): sul free
  il codice non esce. Anche esportato, backend/database/login restano
  Base44 (niente self-hosting).
- Termini: codice/app generati sono dell'utente, uso commerciale ok,
  ma Base44 ha licenza perpetua su dati/output per gestire e migliorare
  il servizio, training incluso (escluso solo Enterprise).

## Verdetto
Non sostituisce sito/motore AION (Cloudflare + repo nostro, gratis e
sotto controllo). Uso genuino: **app satellite pubbliche fan** create a
mano da Mirko — votazione prossimo pianeta, idee gag, guida episodi —
con pacchetto prompt generato da `studio/base44_manual_25d.py`.
Risultati rientrano via CSV validato (niente email/dati personali).

## Regole dure
Niente account creati da AION, niente spese, niente scraping o
automazione del builder, niente segreti/token/dati privati nelle app
Base44, niente pagamenti o login AION lì dentro. Nodo registrato in
`free_ai_router_25d` come `app-satellite` manuale: il router non lo
sceglie mai in automatico, fallback sempre il nostro sito.
