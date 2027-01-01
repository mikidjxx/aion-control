# Router / quota / guard commerciale — audit post PR #440 + Batch 3

Base audit: `main` 59ae426 (PR #440 Quantum). Zero spese, niente carta,
Oracle/Anyscale evitati, Kaggle fuori dal commerciale, voci inglesi default.

## Buchi trovati su main (prima)
1. Guard commerciale solo-Kaggle: CLoD/Agnes/Lightning/Bytez (diritti output
   da confermare) e bozze Pollinations con logo passavano nel default
   commerciale appena la quota HF finiva.
2. Quote in unità solo testo (`costo_minuti=0`): nessun tetto locale per
   CLoD 5 immagini/giorno, Gemini 400 req, Vaaya 200k token / 5k caratteri,
   Tesser minuti-awake, qBraid job. Reset senza fuso (Vaaya IST).
3. Groq e OpenRouter attivi-verificati ma mai scelti (stato stale nel
   ledger/router). Cervello spendeva Gemini prima delle riserve testuali,
   erodendo la quota QA. Tesser ($5 finiti) scelto prima della VM locale.
   Lingua TTS non enforced dal router.

## Batch 3 (dopo) — 3 aggiunte
1. **Guard commerciale esplicito** (`commerciale` per nodo): `vietato`
   (Kaggle, bozze, Next U, Videoo) mai pubblicabile; `da-confermare`
   (CLoD, Agnes, Lightning zero-crediti, Bytez, Vaaya/Groq TTS, Xpectrum,
   Open Quantum) solo con `diritti_confermati=True` dopo verifica
   terms/dashboard. Provider Oracle/Anyscale/Modal/carta: mai instradati,
   nemmeno in test-interno.
2. **Quote unità con riserva e fuso reset**: CLoD 4/5 immagini, 45/50 req;
   Gemini famiglia 350 req ciascuno, pool condiviso cervello+QA per id;
   Vaaya 180k/200k token e 4.500/5.000 caratteri (reset Asia/Kolkata);
   Groq 90 req; OpenRouter 40; Tesser 600 minuti-awake; qBraid 90/100 job.
   Registro atomico, compatibile col vecchio formato minuti.
3. **Routing che preserva quota**: `qualita="risparmio"` (default) usa
   CF/Groq/CLoD/Vaaya/OpenRouter prima di Gemini, riservato alla QA;
   `qualita="massima"` Gemini per primo. `cpu="locale"` (default) non
   brucia Tesser, `cpu="remota"` esplicito per la CPU attiva. Voci
   `lingua="en"` default, italiano solo interno esplicito. Nuove capacità
   `programmi-locali` (darktable/Tiled/Shotcut-MLT) e `devenv-locale`
   (JupyterLite/devcontainer/Godot/Blender) a zero quota cloud.
   qBraid simulatore attivo-verificato live (crediti 0, usage billing OFF,
   job Bell costo 0; QPU/paid bloccati) con tetto 90 job/giorno.

## Stato integrato
CLoD attivo (immagini+cervello, video da verificare), Vaaya attivo
(cervello+TTS EN+Whisper), Gemini famiglia Mirko/sorella/fratello attivi,
Tesser CPU attivo-verificato, Lightning collegato wallet 0 = bloccato
(mai auto-selezionato), offerte Xpectrum/Next U non auto-selezionate,
programmi e devenv locali zero-quota.

## Gap onesti
- Diritti commerciali CLoD/Agnes/Lightning/Bytez/Vaaya-TTS da confermare
  nei terms/dashboard prima di pubblicare output: il guard li blocca.
- Quote reali Gemini/Groq/OpenRouter per progetto non pubblicate: tetti
  AION prudenti, da ritarare sui residui reali in dashboard.
- Il router decide, non esegue: l'esecuzione resta ai moduli nodo/connector.
