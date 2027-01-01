# Video gratis: LTX-2.5, Google Flow, Google Vids, agenti, Ovi

Verifica 2027-01-02 su fonti ufficiali e schema live dello Space.
Modulo: `studio/video_free_batch_25d.py` (guard + pacchetti manuali).

## Batch 3

1. **LTX-2.5 ufficiale ZeroGPU** (`Lightricks/LTX-2.5`, endpoint `/run`
   verificato live: prompt, image_path, height 1472, width 832,
   duration 1-5s default 2, decoder conv, auto_len). Quota free
   300s/giorno condivisa; Space xlarge = 2x, default prenota ~78s
   GPU = ~156s quota: **1 hero shot/giorno**, non due. Licenza
   LTX-2.x Community: commerciale gratis con ricavi < $10M/anno.
   Nessun watermark visibile dichiarato (verificare output).
   Tentativo anonimo 2027-01-02: "ZeroGPU quota exceeded".
   **Blocco attivazione**: token HF di Mirko esiste e whoami=200, ma
   il connettore `custom.huggingface` registra solo `huggingface.co`
   e lo Space Wan; serve reconnect sicuro aggiungendo host
   `lightricks-ltx-2-5.hf.space` (header X-HF-Authorization).
   Guard: mai `auto_len` (prenota 15s), solo keyframe promossa,
   quota residua >= costo, ricavi < $10M.
2. **Google Flow manuale + Google Vids manuale**: Flow 50
   crediti/giorno = 5 clip Veo 3.1 Lite 8s 720p (10 crediti/clip),
   refresh dalla prima generazione, no rollover, picco 15-18 Roma
   free bloccabile, SynthID invisibile, watermark visibile e
   diritti commerciali da verificare. Vids: 25 clip entro
   2027-01-31 (pool prudente totale, poi 4/mese), 3-15s 720/1080p,
   EEA niente upload/edit AI propri video, contraddizione
   help/blog: fidarsi di vids.new. **Nessuna API gratuita**: mai
   scraping/automazione UI; AION prepara pacchetti
   (`pacchetto_flow`/`pacchetto_vids`), Mirko genera e importa.
3. **Agenti + Ovi**: LangGraph MIT e Google ADK Apache-2.0 come
   orchestrazione interna; Dify Community e' Apache-2.0
   **modificata** (multi-tenant/branding) e n8n Sustainable Use:
   solo interno, mai hosted/rivendita. Solo API ufficiali.
   Ovi 1.1 Apache-2.0 video+audio 10s: GPU propria 32GB (24GB
   fp8), VM senza GPU non lo esegue, nessun download ora.

## Esclusi
HunyuanVideo (licenza esclude UE), LTX Studio free (solo personale),
Runway free (una tantum+watermark), Vidu/Kling free (watermark,
commerciale paid), Kaggle (non commerciale, solo test interni).

## Fonti
- Space/schema live: https://lightricks-ltx-2-5.hf.space/gradio_api/info
- Flow crediti: https://support.google.com/flow/answer/16526234?co=GENIE.Platform%3DAndroid
- Ricerca Mirko 2027-01-02 (LTX/Flow/Vids/agenti/Ovi) + verifica
  licenze Dify/n8n/LangGraph/ADK e Ovi Apache-2.0/24-32GB.
