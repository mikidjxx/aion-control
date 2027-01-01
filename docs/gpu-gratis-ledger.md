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
- Mancano solo gli username Kaggle (non segreti) di Mirko, Sorella e
  Fratello per slug kernel/dataset.
- **Modal Starter** — 30$ crediti/mese, circa 55h T4/mese (1,8h/giorno),
  ma carta richiesta anche per il free tier: solo se Mirko sceglie.
  Con Modal: circa 14,8h/giorno.
- **Colab free** — T4 non garantita, quota non pubblicata, termini
  vietano worker automatici: solo notebook manuale, ore non contabili.
- **Paperspace Gradient free** — M4000 8GB, quota non pubblicata, coda:
  render leggeri manuali, ore non contabili.
- **Lightning AI** — piano free senza GPU (solo CPU Studio, dic 2026).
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
