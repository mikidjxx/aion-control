# GPU gratis batch 3 — 3 nodi nuovi (2027-01-01)

Prima: Kaggle familiare ~90h/settimana, HF ZeroGPU 5 min/giorno,
Cloudflare Workers AI 10.000 Neurons/giorno, OVH anonimo 2 req/min,
AI Horde volontari. Garantito ~12,94 h/giorno, gap 7,06 verso 20.

## Dopo: +3 nodi (tutti da attivare, niente carta/spesa)

1. **Agnes AI free/default** — image+video API
   (`apihub.agnes-ai.com/v1`, async video). Quote ufficiali:
   testo 20 RPM effettivi, immagine 1K 20 / 2K 10 / 3K-4K 1 RPM,
   video 1 RPM effettivo. Quota giornaliera free **non pubblicata**
   (4.000 immagini/giorno e 500s video/giorno sono Token Plan a
   pagamento: mai contati). Tetto prudente AION: 24 video/giorno,
   60s tra invii. Terms: Agnes non rivendica la proprietà
   dell'output, account personale non condivisibile, etichette IA
   mai rimosse, niente aggiramento limiti (chiavi stesso tipo =
   stesso pool). Attivazione Mirko: account free, key solo link
   sicuro, verifica $0 in console, mai Token Plan.
2. **AMD Instinct Developer Cloud** — $100 crediti introduttivi
   su domanda, ~50 ore MI300X (192GB, ROCm non CUDA), scadenza
   30 giorni dall'attivazione. Attivare solo a workload pronto:
   istanza anche spenta brucia credito finché non distrutta.
   Se la console chiede carta: stop, nodo resta spento.
3. **Bytez Free** — $1 crediti ogni 4 settimane, modelli open
   ≤7B su GPU serverless NVIDIA, 1 richiesta concorrente,
   billing None; 7B a $0,000072/s ≈ 3,86h inferenza/4 settimane.
   Auto-reload sempre OFF, mai carta; termini commerciali da
   confermare in console prima di pubblicare output.

## Onestà sul totale

Garantito ricorrente **invariato: 12,94 h/giorno, gap 7,06**.
Agnes/Bytez non pubblicano ore garantite e AMD è una tantum su
approvazione: contarli nel garantito sarebbe gonfiare i numeri.
Il guadagno vero: segmenti image/video Agnes fuori quota Kaggle/HF
+ un burst MI300X da ~50h per batch pesanti.

## Scartati con motivo (termini)

Scigantic (T4 2×60min/giorno ma compute solo scientifico/analisi
dati), Databricks Free (non commerciale), marimo molab (GPU solo
accademici/caso per caso, no sandbox generica), NVIDIA NIM
(solo prototipazione, fino a 40 RPM), GitHub Models (ritirato
2026-07-30), Mistral API free (rimossa nov 2026), Vercel AI
Gateway (metodo di pagamento richiesto), Zhipu/SiliconFlow
(real-name Cina, commerciale free incerto). Oracle/Anyscale
evitati per scelta di Mirko.

Fonti ufficiali: wiki.agnes-ai.cn/en/docs/tokenplan,
app.agnes-ai.com/terms, developer.amd.com/cloud-credit,
docs.bytez.com/model-api/docs/billing. Voci inglesi di default.
Codice: `studio/gpu_batch3_25d.py`, ledger e router aggiornati.

## Aggiornamento merge coordinato (2027-01-02)

Nodi Agnes/AMD/Bytez gia nel router/ledger/sito (PR #438); questo merge
aggiunge modulo `studio/gpu_batch3_25d.py` + test + questa doc su main
corrente. Kaggle Mirko sbloccato e verificato 2x T4: dino v3 da segmenti
Kaggle marcato TEST INTERNO NON COMMERCIALE (non pubblicabile); LoRA
criceto smoke su Kaggle: queued poi ERROR senza output, stesso guard.
