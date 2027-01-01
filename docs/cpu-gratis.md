# CPU gratuite AION — ricerca 2027-01-01

Batch 3 integrazioni, prima/dopo nel pannello Pubblica e in
`studio/free_cpu_router_25d.py`:

1. **Kaggle CPU** — 4 core, 30 GB RAM, sessioni fino a 12 ore. Account
   familiari propri già collegati; sblocco account nuovi in attesa. Uso:
   encode, QA, render CPU batch.
2. **GitHub Actions** — standard runner gratuiti su repo pubblico, job max
   6 ore. Solo produzione/test/deploy/pubblicazione del progetto AION:
   vietati mining, serverless generico e compute unrelated. Cap prudente
   AION: job legati a commit/PR, non render farm.
3. **Cloudflare Workers Free** — 100.000 richieste/giorno, 10 ms CPU per
   richiesta, 128 MB. Orchestrazione/coda/metadata, mai encode.

## Altri valutati

- **Oracle Always Free ARM**: 2 OCPU Ampere A1, 12 GB, 1.500 OCPU-h e
  9.000 GB-h/mese, home region, idle reclaim dopo 7 giorni. Miglior runner
  CPU sempre acceso, ma signup con carta di verifica: scelta esplicita Mirko.
- **Hugging Face Spaces CPU Basic**: 2 vCPU/16 GB hardware free, ma creare
  Space Gradio/Docker compute richiede PRO: escluso zero-spese.
- **Google Cloud**: e2-micro always-free solo regioni US, Cloud Run
  180.000 vCPU-s/mese, billing/carta richiesti.
- **AWS/Azure**: Lambda/Functions 400.000 GB-s/mese always-free, crediti
  signup a scadenza, carta richiesta.
- **Render/Railway/Fly**: Render 0,1 CPU/512 MB sleep, Railway credito circa
  $1/mese, Fly trial $1/7 giorni: troppo deboli per encode.
- **Deno/Vercel**: Deno Deploy in chiusura annunciata; Vercel Hobby solo
  personale non commerciale: esclusi per pipeline AION.

Fonti verificate 2027-01-01: documentazione Cloudflare Workers limits,
termini GitHub Actions, pagine free tier Oracle/Google/AWS/Azure,
documentazione Kaggle/Hugging Face e pricing Render/Railway/Fly/Deno/Vercel.
Riverificare quote prima di attivazioni con carta.
