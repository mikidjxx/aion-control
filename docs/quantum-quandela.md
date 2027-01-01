# Quantum batch 2 — Quandela e quarantene

Onesto: **QPU non accelera render/video/immagini**. Solo ottimizzazione
combinatoria interna contro baseline classica.

## 1. Quandela Cloud Explorer — da attivare, priorità commerciale
- 600 s QPU/mese (10 min) + 200 crediti job/shot
  (1 credito/job + 0,000001/shot), no carta, simulators free.
- Commerciale **interno** consentito; vietati rivendita, servizio a
  terzi e training AI concorrente senza autorizzazione scritta.
- Limiti: priorità bassa, 1 job in attesa, max 300 s/job, fair use,
  no SLA, offerta modificabile. Riporto quota mensile non dichiarato;
  crediti acquistati scadono 12 mesi (mai acquistarli: zero-spese).
- Hardware ufficiale: Belenos 12 fotoni/24 modi disponibile;
  Ascella 6/12 e Canopus 24/48 early 2027. Ricerca Mirko segnalava
  Ascella manutenzione/Belenos irraggiungibile: **ricontrollare stato
  live prima di ogni job**, guard blocca se non disponibile.
- Attivazione: account https://cloud.quandela.com/ → pricing Explorer
  → Administration Console → Connection Token con diritti sulle
  piattaforme sim:/qpu: scelte → incolla token solo nel link sicuro
  Muse (Bearer, host api.cloud.quandela.com), mai in chat.
- Fonti: https://www.quandela.com/products-and-services/cloud/ ·
  https://cloud.quandela.com/pricing/ ·
  https://perceval.quandela.net/docs/v1.3/notebooks/Remote_Computation_Tutorial.html

## 2. IQM Starter + Qollab — quarantena manuale
- IQM Resonance Starter: fino a 30 crediti/mese secondo disponibilità,
  no carta, API token; licenza ricerca/test/valutazione/feedback.
  Guard blocca scopo commerciale/pubblicazione.
  https://iqm.tech/blog/new-on-iqm-resonance-iqm-emerald-almost-3x-qubits-for-the-same-reliable-quality/
- Qollab: guida 100 crediti/30 giorni per IonQ Forte contraddetta da
  docs Grant Program (revisione manuale, scadenza 3 mesi, pubblicazione
  MIT/open 1 anno, fino a $20k crediti). Guard richiede saldo reale
  verificato in account + accettazione MIT; mai automatico.
  https://www.qollab.xyz

## 3. Alice & Bob + Strangeworks — esclusi/manuali
- Felis Cloud: Boson 4 1h/mese + emulatori 1h/mese, poi $5000/h QPU;
  solo Google Cloud Marketplace (carta) e Boson 4 offline manutenzione.
  Escluso zero-spese.
  https://felis.alice-bob.com/docs/felis_cloud/about_felis_cloud/ ·
  https://felis.alice-bob.com/docs/felis_cloud/hardware_availability_schedule/
- Strangeworks Backstage Pass: candidatura, quota non fissa; manuale.

## Router da applicare nel merge coordinato
`quantum-optimizer`: classico-annealing → quandela-explorer
(da-attivare) → open-quantum-public (da-attivare) → eurohpc (manuale).
IQM/Qollab solo ricerca/test manuali; Alice&Bob mai.
Card sito: Quandela Explorer 600s/mese da attivare; IQM/Qollab
quarantena; Alice&Bob escluso carta/offline.
