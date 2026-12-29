# Il laboratorio su Modal

Dal 28 dicembre 2026 (sì di Master) AION fa da solo voci, scene 2.5D e montaggio su Modal, solo con processori. I video non si fanno mai su GitHub Actions, che pubblica soltanto il programma (`.github/workflows/modal-studio.yml`).

## Come funziona

1. Ogni minuto `modalTick` (`src/modal-studio.mjs`) guarda se c'è una scena 2.5D in attesa o un episodio nella fase `render`.
2. Manda un ordine firmato a `integrations/modal/studio_service.py`. La chiave della firma si ricava da `MODAL_TOKEN_SECRET` allo stesso modo sul Worker e nella pubblicazione: nessuna chiave in più. L'ordine vale 5 minuti e una volta sola.
3. Il lavoro usa `studio/workshop.py` con un lasciapassare che scade da solo, e alla fine dice quanto è durato.

Una scena 2.5D si lascia con `workshop.py scene25d EPISODIO sNN CARTELLA`: la cartella contiene `sNN.json` (per `puppet_25d.py`) o `sNN.rig.json`, con i suoi PNG, al massimo 12 MB compressa. La clip torna tra quelle dell'episodio e `workshop.py edit` la usa al posto del disegno. Se la cartella contiene `job.json` è una prova di `render.py`: torna l'anteprima.

## Nessuna spesa

- L'account non ha un metodo di pagamento. Non va aggiunto: sopra il credito Modal addebiterebbe.
- Nessuna GPU: Modal le dà solo con un metodo di pagamento.
- Un lavoro alla volta, 4 core e 8 GB, 30 minuti al massimo, nessun tentativo automatico.
- Prima di partire si prenota il costo massimo (circa 0,13 dollari). A lavoro finito resta il costo misurato; se il lavoro non risponde resta tutta la prenotazione.
- AION si ferma a 15 dollari al mese, metà del credito gratuito di 30. Il conto è in `studio_modal_runs`.
- Per spegnere tutto: `AION_MODAL=false` nel Worker, oppure la pausa dello studio.

La porta su internet è un contenitore minimo, in una sola copia: anche se qualcuno la chiamasse senza sosta per un mese costerebbe circa 6 dollari, dentro l'altra metà del credito.

