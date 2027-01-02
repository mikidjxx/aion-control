# Design-7: dove vanno le integrazioni recenti

Mirko (2027-01-02): lo zip `AION_Control_Design_7_Schermate` è il modello di
**grafica e funzionalità** del sito; le cose integrate di recente le
aggiungiamo noi dentro quel modello. **Quandela è fuori** (rimosso PR #443,
non ricompare). Dati pronti per il rendering: `studio/design7_integrazioni_25d.py`.

## Modello visivo da rispettare (dalle 7 schermate)

- Sfondo dark navy quasi nero, card arrotondate leggermente più chiare,
  accento viola (selezione sidebar, progress, pill "in esecuzione"),
  CTA primaria gialla con testo scuro, pill stato: verde = pronto/verificato,
  viola = in corso, ambra = da verificare, grigio = in attesa.
- Sidebar: logo AION CONTROL / AION STUDIO; STUDIO (Inizia qui, Crea video,
  Motore live, Importa, Pubblica, Libreria); CRESCITA (Canali e statistiche);
  Altri strumenti (Disegna, Registro, **Cervelli e GPU**, Chat Raptor, Musica,
  Voce); utente in basso. Top bar con breadcrumb e badge "Zero spese extra".
- Stati sempre veri: niente badge LIVE o percentuali finte; se una quota è
  esaurita o un servizio è da attivare, la card lo dice.

## Mappa integrazioni → schermate

### Altri strumenti → Cervelli e GPU (casa principale, nuova pagina nel modello)
Card raggruppate per categoria, ognuna con stato/quota/guard/azione:
- **Cervelli**: Gemini famiglia (attivo), Groq (attivo), OpenRouter free
  (attivo), CLoD immagini+cervello (attivo), Vaaya voce EN+Whisper (attivo),
  Perplexity Computer (manuale, solo ricerca interna).
- **GPU/video**: LTX-2.5 ZeroGPU (da attivare: reconnect HF; circa 1 hero
  shot/giorno), Wan 2.2 ZeroGPU (attivo, quota condivisa), Kaggle famiglia
  (quarantena non commerciale, solo test), Lightning (wallet 0, bloccato),
  Tesser VM CPU (attivo).
- **Programmi/dev/agenti**: darktable/Tiled/Shotcut-MLT/LDtk (attivi),
  JupyterLite/devcontainer/Nix/Podman (attivi, WebContainers quarantena),
  LangGraph/ADK interni (Dify/n8n solo interni, mai hosted).
- **Quantum**: qBraid simulatore free (attivo-verificato, costo 0),
  Open Quantum (da attivare, tier pubblico non riservato),
  Pasqal/EuroHPC (manuali), IQM/Qollab (quarantena ricerca/test).
  Nota onesta in pagina: il quantum non accelera il render.

### 02 Crea video
Opzioni motore accanto alla descrizione: keyframe CLoD/Gemini QA,
hero shot LTX-2.5 (se quota), pacchetti manuali Google Flow (5 clip/giorno)
e Google Vids (25 clip entro 31 gen 2027) con prompt/metadata EN pronti.
Voci default inglese (Vaaya/Kokoro).

### 03 Motore live
Pannello "Runner e risorse" esteso con la risorsa realmente usata dal job
(ZeroGPU LTX/Wan, VM, runner locale) e quota residua vera; fasi con QA
Gemini e gate benchmark; niente percentuali inventate.

### 05 Pubblica
Pacchetti manuali Flow/Vids e metadata EN già previsti dal cockpit;
computerini YouTube/TikTok/Instagram con stati veri (IN ATTESA / MANUALE /
PUBBLICATO). Caricamento sempre manuale di Mirko.

### 01 / 04 / 06 / 07
Nessuna card integrazioni: Inizia qui mostra solo stato operativo sintetico
(runner/motore/canali), Importa/Libreria/Canali restano come da design.

## Coordinamento merge
- Base: main dopo PR #443 (Quandela rimosso). Il merge LTX/Flow/Vids e il
  redesign Design-7 toccano router e `public/index.html`: applicare questo
  registro dati sopra il risultato del redesign, in un unico merge con test
  `test_design7_integrazioni_25d.py` + test esistenti, verifica live sito.
- Non reintrodurre: Quandela, Oracle, Anyscale, Xpectrum, Hunyuan/MiniMax.
