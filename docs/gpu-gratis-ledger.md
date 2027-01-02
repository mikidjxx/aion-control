# GPU gratis: ledger e obiettivo 20h/giorno (2027-01-01)

Obiettivo di Mirko: 20 ore GPU gratuite al giorno aggregate, qualità
sempre aggiornata. Verdetto onesto: **con un account per servizio,
niente multi-account, niente circonvenzione, niente spesa, 20h/giorno
non sono raggiungibili oggi.**

## Conti reali

- **Hugging Face ZeroGPU** — attivo e verificato (account aion2026a,
  token in credential sicura Muse, mai in chat/repo): 5 min/giorno
  condivisi tra Space. Misurato: 1 clip Wan 3s costa 75s di quota,
  quindi circa 4 clip/giorno. Reset 24h dal primo uso.
- **Kaggle Mirko** — token verificato 2027-01-01: 2x T4 16GB, circa
  30h/settimana (4,3h/giorno medi), sessioni max 12h, API kernel.
- **Kaggle Sorella** — token verificato separatamente 2027-01-01:
  altre circa 30h/settimana sul suo account, ledger per persona.
  Pool familiare legale: ognuno usa solo il proprio account/quota.
- **Kaggle Fratello** — token verificato separatamente 2027-01-01:
  altre circa 30h/settimana sul suo account, ledger per persona.
- **Pool Kaggle familiare: circa 90h/settimana, 12,9h/giorno medi.**
- **Garantito automatizzabile con HF: circa 12,9h/giorno, 90,6h/settimana.**
- Username noti: Mirko aionstudio, fratello asdfsojhf, sorella hunterzhk.
  Aggiornamento 2027-01-02: account Mirko (aionstudio) SBLOCCATO e
  verificato su 2x T4; fratello/sorella kernel accettati ma internet
  disabilitato (verifica telefono probabile per download modelli).
  Job Mirko completati: verify + segmenti Wan dino 01,02,04,05,06,07,09
  (circa 1,6h sessione GPU stimate su ~30h/settimana).
- **Dino v3 (Kaggle) = TEST INTERNO NON COMMERCIALE**: il video
  aion-corsa-vulcano-dino-v3-wan (17,8s) usa segmenti Wan generati su
  Kaggle, quindi NON pubblicabile su canali commerciali/monetizzati
  AION per i termini Kaggle. Serve solo come prova interna di qualita;
  la versione pubblicabile va rigenerata su HF ZeroGPU/Lightning/PC GPU.
- **LoRA criceto smoke (Kaggle)**: kernel aionstudio/aion-lora-criceto-smoke
  prima in coda poi stato ERROR (verificato 2027-01-02 via API, failureMessage vuoto): nessun output LoRA prodotto, da riprovare con log;
  anche l'output LoRA resta test interno non commerciale finche allenato
  su Kaggle.
- **Modal Starter** — 30$ crediti/mese, circa 55h T4/mese (1,8h/giorno),
  ma carta richiesta anche per il free tier: solo se Mirko sceglie.
  Con Modal: circa 14,8h/giorno.
- **Colab free** — T4 non garantita, quota non pubblicata, termini
  vietano worker automatici: solo notebook manuale, ore non contabili.
- **Paperspace Gradient free** — M4000 8GB, quota non pubblicata, coda:
  render leggeri manuali, ore non contabili.
- **Lightning AI** — correzione ricerca 2027-01-01: 5 crediti starter
  senza carta una tantum (~9h T4 a $0,55/h), +25 solo aggiungendo carta.
  Bonus una tantum, non quota ricorrente: non contato nel garantito.
- **SageMaker Studio Lab** — chiuso a nuovi account da lug 2026.
- **Vidnoz** — solo manuale, diritti free incerti, mai automazione.

## Gli altri servizi (immagini/audio/finishing)

- Immagini pro su ZeroGPU con lo stesso token HF: FLUX.1 schnell,
  Z-Image Turbo, Qwen-Image (Apache-2.0), quota condivisa con Wan:
  pianificare le giornate (immagini o video, non tutto insieme).
- Pollinations Classic: bozze gratis 1/45s con logo, mai finali.
- Audio: Kokoro TTS CPU e Piper italiano già interni illimitati;
  ACE-Step musica e Qwen3-TTS su ZeroGPU/Kaggle entro quota.
- RIFE (interp 60fps) e Real-ESRGAN (upscale) su ZeroGPU/Kaggle;
  fallback CPU interno sempre attivo.

## Come chiudere il gap verso 20h/giorno

1. Username Kaggle di Mirko, Sorella e Fratello per lanciare i kernel preparati.
2. Usare ogni giorno la quota HF per i key-shot più importanti.
3. Colab/Paperspace manuali quando Mirko ha tempo: ore bonus incerte.
4. Il salto vero resta il PC di Mirko con GPU nel render farm:
   lì le 20h/giorno diventano reali senza costi cloud.
5. Modal con carta solo se Mirko decide esplicitamente.

Codice: `studio/free_gpu_ledger_25d.py`, test
`tests/test_free_gpu_ledger.py`.


## Altre GPU gratuite valutate (2027-01-01)

| Servizio | Free vero | Carta | Automazione | Verdetto AION |
|---|---|---|---|---|
| Lightning AI | 5 crediti signup una tantum ~9h T4 | no per i 5, sì per +25 | Studio/Jobs, token secret | **attivare** |
| Saturn Cloud | Hosted Free $0 GPU Jupyter, ore incoerenti nelle pagine | non dichiarata | Jobs da verificare | **attivare e verificare ore** |
| Inferless | 10h una tantum | no | API serverless | **attivare** (joining Baseten) |
| Baseten | crediti starter importo non pubblicato | dopo crediti sì | API | verificare in console |
| Modal | $30/mese ricorrenti ~55h T4/mese | **sì, obbligatoria** | API piena | solo scelta esplicita Mirko |
| OVHcloud EU | 200 crediti 1 mese, esempio 35h notebook GPU | **sì + fatturazione auto** | API Public Cloud | solo quando pronti, poi cancellare |
| Paperspace | M4000 8GB free, quota non pubblicata, coda | account | notebook | bonus manuale leggero |
| Colab | T4 non garantita, quota non pubblicata | no | **vietata sul free** | solo manuale |
| Groq | inference/Whisper/TTS rate-limited | no free plan | API | **attivare** cervello/audio |
| Beam | free credit rimosso 2026-09 | piano pagato | API | escluso |
| Cerebrium | piano $0 ma compute fatturato | sì per compute | API | escluso: non gratis |
| RunPod/Vast/Salad | niente free self-serve; startup/deposito | sì/application | API | esclusi zero-spese |
| Thunder/Brev | nessun free tier pubblico | sì | API/CLI | esclusi |
| Replicate/fal | free run limitati / nessun free API | dopo trial sì | API | bonus incerto |
| Together/Cerebras | nessun trial / $5 solo con carta | sì | API | esclusi, Groq copre |
| Intel Tiber | notebook/applicazione, ore non pubblicate, non-CUDA | no | manuale | sperimentale |

**Totale aggiornato**: garantito ricorrente automatizzabile resta
**12,94h/giorno** (90,6h/settimana), gap **7,06h/giorno** verso 20.
Bonus una tantum da attivare: **~19h** (Lightning ~9h + Inferless 10h),
più Baseten/Saturn da verificare in console. Con Modal+carta:
14,77h/giorno. Nessuna opzione legale senza carta/spesa chiude oggi
il gap ricorrente; il salto resta PC GPU di Mirko nel render farm.

### Attivazioni che deve fare Mirko (mai token in chat)
1. **Lightning AI**: account free, niente carta, verifica 5 crediti,
   token API nel link sicuro che AION prepara.
2. **Saturn Cloud**: account Hosted Free, riferisci ore GPU in console.
3. **Inferless**: account free, API key nel link sicuro.
4. **Groq**: account free, API key nel link sicuro.
5. Modal/OVH solo se Mirko sceglie esplicitamente la carta.

Fonti principali: lightning.ai/pricing, paperspace.com/pricing,
research.google.com/colaboratory/faq.html, saturncloud.io,
ricerche datate dic 2026 su Modal/Beam/Cerebrium/RunPod/Vast/Salad/
Thunder/Brev/Replicate/fal/Together/Groq/Cerebras/OVH/Baseten/Inferless
(verificate 2027-01-01, riverificare prima dell'uso).

## Batch 3 (2027-01-01): Agnes + AMD + Bytez

Garantito invariato
12,94 h/giorno (gap 7,06): Agnes/Bytez senza ore garantite
pubblicate, AMD ~50h MI300X una tantum su domanda.

## Correzione commerciale + Lightning priorità (2027-01-02)

Ricerca Mirko/Perplexity verificata su fonti ufficiali:

1. **Kaggle NON commerciale**: termini ufficiali kaggle.com/terms —
   uso solo "interno, personale, non commerciale". Guard nel motore:
   `instrada(..., uso="commerciale")` (default) esclude tutti i nodi
   Kaggle; Kaggle resta solo test/prove interne. Totale onesto:
   garantito 12,94h/giorno, ma **commerciale ricorrente solo
   0,08h/giorno** (HF ZeroGPU). Le ~90h/settimana Kaggle non
   contano per episodi pubblicabili/monetizzati.
2. **Lightning AI priorità GPU commerciale**: pricing ufficiale
   lightning.ai/pricing — Free $0, no carta, 1 Studio CPU free
   (restart 4h), fino a 2 GPU concorrenti, T4 $0,55/h L4 $0,79/h.
   Crediti starter 5 senza carta (~9h T4), +25 solo con carta
   (vietato zero-spese); pagine ufficiali incoerenti su 30/40/80h:
   vale solo il wallet. Verifica telefono anti-abuso. SDK/CLI
   Jobs/Studios/SSH, chiave service account `lit_sa_`.
   Termini: licenza per scopi aziendali interni, nessun divieto
   non-commerciale esplicito; output commerciale da confermare
   prima di pubblicare. Auto-reload OFF, spend cap = crediti free.
3. **HF ZeroGPU resta** key-shot giornaliero commerciale-compatibile
   (licenze modelli da rispettare), 5 min/giorno.

Attivazione Lightning Mirko: account free su lightning.ai/pricing →
verifica telefono → niente carta → controlla wallet crediti →
Organization settings → Service accounts → Add (nome AION, ruolo
minimo, teamspace) → chiave `lit_sa_` nel link sicuro AION, mai chat.

## Lightning collegato, wallet zero (2027-01-02)

Service account AION collegato nel vault (chiave mai rivelata).
Dashboard Mirko: organizzazione aionstudio, piano Free, totale
crediti org **0,00**, nessuna carta. I 5 crediti starter senza
carta non sono stati concessi: offerta rimossa dal piano Free a
dicembre 2026, resta 1 Studio CPU free con restart 4h.

Verifiche API: catalogo Model API su
`platform.lightning.ai/api/v1/models` HTTP 200, 7 modelli tutti a
pagamento per token; chat HTTP 403 maintenance. Limiti Free Model
API 15 req/min e 120.000 tok/min, ma addebito su crediti: con
wallet zero il guard AION blocca job GPU e Model API. Mai carta,
top-up o auto-reload. Platform API/billing richiede exchange OIDC
con client_secret nel body, non eseguibile col surrogate Bearer:
wallet si verifica in dashboard.
