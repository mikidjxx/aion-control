"""Ledger quote GPU gratuite legali AION (verificato 2027-01-01).

Obiettivo Mirko: 20h GPU gratis/giorno aggregate. Onesta: con un solo
account per servizio, niente multi-account/circonvenzione/spesa, il
garantito automatizzabile e' molto sotto. Numeri da fonti pubbliche
2026-12/2027-01, riverificare prima dell'uso.
"""
from __future__ import annotations

# hours_day_guaranteed: solo quote pubblicate e automatizzabili legalmente
PROVIDERS = {
    "hf-zerogpu": dict(
        gpu="RTX PRO 6000 Blackwell 48GB slice", quota="5 min/giorno free",
        hours_day_guaranteed=5/60, automation="api-coda Gradio + token HF",
        status="attivo-verificato", account="fatto (aion2026a)",
        tasks=["wan-i2v", "flux-image", "zimage", "qwen-image",
               "ace-step-music", "rife", "realesrgan"],
        note="quota condivisa tra Space; 1 Wan 3s costa 75s di quota; "
             "reset 24h dal primo uso"),
    "kaggle": dict(
        gpu="2x T4 16GB", quota="~30h/settimana, sessioni max 12h",
        hours_day_guaranteed=30/7, automation="api kernel ufficiale",
        status="token-verificato", account="Mirko, account suo",
        tasks=["wan-i2v", "ltx", "rife", "realesrgan", "ace-step-music", "render"],
        uso_commerciale="VIETATO dai termini Kaggle: solo uso interno, personale, non commerciale (kaggle.com/terms, verificato 2027-01-02)",
        note="GUARD COMMERCIALE: output Kaggle NON pubblicabile su canali monetizzati/commerciali AION; solo test, ricerca, prove interne non commerciali. Per pubblicazione: Lightning/HF ZeroGPU/PC GPU"),
    "kaggle-sorella": dict(
        gpu="2x T4 16GB", quota="~30h/settimana, sessioni max 12h",
        hours_day_guaranteed=30/7, automation="api kernel ufficiale",
        status="token-verificato", account="sorella di Mirko, account suo",
        tasks=["wan-i2v", "ltx", "rife", "realesrgan", "render"],
        uso_commerciale="VIETATO dai termini Kaggle: solo interno/personale/non commerciale",
        note="persona diversa, account suo, ledger separato; GUARD: niente output per pubblicazione commerciale AION, solo test interni"),
    "kaggle-fratello": dict(
        gpu="2x T4 16GB", quota="~30h/settimana, sessioni max 12h",
        hours_day_guaranteed=30/7, automation="api kernel ufficiale",
        status="token-verificato", account="fratello di Mirko, account suo",
        tasks=["wan-i2v", "ltx", "rife", "realesrgan", "render"],
        uso_commerciale="VIETATO dai termini Kaggle: solo interno/personale/non commerciale",
        note="persona diversa, account suo, ledger separato; GUARD: niente output per pubblicazione commerciale AION, solo test interni"),
    "colab-free": dict(
        gpu="T4 quando disponibile", quota="non pubblicata, non garantita",
        hours_day_guaranteed=0.0, automation="solo manuale (termini)",
        status="manuale", account="Google di Mirko",
        tasks=["notebook-manuale"], note="mai worker automatici sul free"),
    "paperspace-gradient": dict(
        gpu="Quadro M4000 8GB", quota="non pubblicata, coda, sessioni 6h",
        hours_day_guaranteed=0.0, automation="notebook manuale/API da verificare",
        status="da-valutare", account="Mirko: account free",
        tasks=["render-leggero", "upscale"],
        note="GPU vecchia: Wan/LTX pesanti non ci stanno bene"),
    "lightning-ai": dict(
        gpu="T4/L4 a pagamento", quota="CPU Studio free; GPU solo con crediti starter/paygo",
        hours_day_guaranteed=0.0, automation="-", status="vedi-lightning-ai-starter",
        account="-", tasks=[], note="dettaglio in lightning-ai-starter"),
    "modal-starter": dict(
        gpu="T4..H100", quota="$30 crediti/mese ~55h T4/mese",
        hours_day_guaranteed=0.0, automation="api piena",
        status="solo-se-Mirko-sceglie-carta",
        account="carta richiesta anche per free tier",
        tasks=["wan-i2v", "ltx", "render"],
        note="conteggiato a parte: carta = scelta esplicita Mirko"),
    "sagemaker-studio-lab": dict(
        gpu="-", quota="4h/giorno ma chiuso a nuovi account 2026-07",
        hours_day_guaranteed=0.0, automation="-", status="chiuso",
        account="-", tasks=[], note=""),
    "lightning-ai-starter": dict(
        gpu="T4 16GB $0,55/h, L4 24GB $0,79/h, L40S/A100/H200 (prezzi ufficiali lightning.ai/pricing, verificati 2027-01-02)",
        quota="VERIFICATO LIVE 2027-01-02: piano Free, wallet 0,00 crediti, nessuna carta (dashboard Mirko); crediti starter 5 NON concessi (offerta rimossa dic 2026); 1 Studio CPU free restart 4h; Model API 15 req/min 120k tok/min ma a pagamento per token su crediti",
        hours_day_guaranteed=0.0, automation="SDK Python/TS/Go + CLI Jobs/Studios/SSH, chiave service account lit_sa_ (LIGHTNING_API_KEY)",
        status="collegato-zero-crediti", account="Mirko aionstudio: service account collegato vault, piano Free, wallet 0,00, niente carta; auto-reload da tenere OFF",
        tasks=["wan-i2v", "ltx", "flux-image", "lora-train", "render", "upscale", "interp-60"],
        uso_commerciale="termini: licenza per scopi aziendali interni, nessun divieto non-commerciale esplicito come Kaggle; output commerciale da confermare in dashboard/terms prima di pubblicare",
        note="GUARD ZERO-SPESE: wallet 0 = job GPU e Model API BLOCCATI finche crediti free verificati > costo stimato; mai carta/top-up/auto-reload; platform API richiede exchange OIDC client_secret nel body, non possibile via surrogate Bearer: billing via dashboard"),
    "saturn-cloud": dict(
        gpu="GPU Jupyter (modello non dichiarato)", quota="Hosted Free $0; ore GPU/mese non pubblicate in modo coerente (vecchie pagine 10h GPU/mese)",
        hours_day_guaranteed=0.0, automation="Jobs/notebook da verificare dopo signup",
        status="da-attivare-verificare", account="Mirko: account free, carta non dichiarata",
        tasks=["render", "upscale"],
        note="se confermati 10h/mese = +0,33h/giorno; finche' non verificato in console conta 0"),
    "inferless": dict(
        gpu="T4 condivisa/dedicata, A10, A100", quota="10h credito free una tantum, niente carta (joining Baseten: riverificare)",
        hours_day_guaranteed=0.0, automation="api serverless",
        status="da-attivare", account="Mirko: account free",
        tasks=["upscale", "interp-60", "render"],
        note="una tantum: bonus, non ricorrente"),
    "baseten": dict(
        gpu="GPU dedicate serverless", quota="crediti starter nuovi workspace, importo non pubblicato (~$30 in fonti 2026)",
        hours_day_guaranteed=0.0, automation="api serverless",
        status="da-attivare-verificare", account="Mirko: account free",
        tasks=["render", "upscale"],
        note="una tantum e importo incerto: conta 0 nel garantito"),
    "ovhcloud-trial": dict(
        gpu="AI Notebook/Training GPU", quota="200 crediti 1 mese, esempio ufficiale 35h notebook GPU",
        hours_day_guaranteed=0.0, automation="api Public Cloud",
        status="solo-se-Mirko-sceglie-carta", account="carta obbligatoria, poi fatturazione automatica",
        tasks=["render", "wan-i2v"],
        note="EU, una tantum; attivare solo quando pronti a usarlo in 30 giorni e cancellare risorse"),
    "groq-free": dict(
        gpu="inference LPU (non GPU video)", quota="chat 10/min 100/giorno 8k tok/min 200k/giorno; Whisper 10/min 100/giorno; TTS 10/min 100/giorno",
        hours_day_guaranteed=0.0, automation="api",
        status="integrato-cervello (chiave da collegare se assente)", account="Mirko: account free, niente carta per free plan",
        tasks=["storyboard", "metadata", "caption", "qa", "prompt", "tts", "whisper"],
        note="rafforza cervello/audio del motore, zero ore video GPU"),
    "openrouter-free": dict(
        gpu="inference modelli :free (non GPU video)",
        quota="solo :free $0: 20/min, 50/giorno senza crediti; 1000/giorno solo dopo $10 crediti (non usato)",
        hours_day_guaranteed=0.0, automation="api con max_price=0, niente fallback pagati",
        status="collegato-verificato-live (test :free costo $0, 2027-01-01)",
        account="Mirko: account free collegato, niente carta",
        tasks=["storyboard", "metadata", "caption", "qa", "prompt"],
        note="non full gratis illimitato: 50 richieste/giorno free; cervello, zero ore video GPU"),
    "beam": dict(
        gpu="RTX4090..H100 serverless", quota="nessun free credit attuale (rimosso 2026-09)",
        hours_day_guaranteed=0.0, automation="api", status="niente-free",
        account="-", tasks=[], note="Developer pagato: escluso zero-spese"),
    "cerebrium": dict(
        gpu="serverless GPU", quota="Hobby $0 piano ma compute fatturato, nessun credito signup",
        hours_day_guaranteed=0.0, automation="api", status="niente-free",
        account="-", tasks=[], note="free+compute non e' GPU gratis"),
    "runpod-vast-salad": dict(
        gpu="marketplace/serverless", quota="niente free self-serve; bonus solo deposito/startup application",
        hours_day_guaranteed=0.0, automation="api", status="niente-free-self-serve",
        account="-", tasks=[], note="RunPod/Salad startup credit solo application azienda; Vast match su spesa"),
    "thunder-brev": dict(
        gpu="istanze GPU", quota="nessun free tier/trial pubblico",
        hours_day_guaranteed=0.0, automation="api/cli", status="niente-free",
        account="-", tasks=[], note="Thunder $20 solo studenti USA; Brev crediti prepagati carta"),
    "replicate-fal": dict(
        gpu="model API video/immagini", quota="Replicate free run limitati modelli selezionati; fal nessun free via API",
        hours_day_guaranteed=0.0, automation="api", status="bonus-incerto",
        account="Mirko se vuole", tasks=["image-draft"],
        note="non contabili come ore GPU garantite"),
    "together-cerebras": dict(
        gpu="inference LLM", quota="Together nessun trial (acquisto minimo); Cerebras $5 trial solo con carta",
        hours_day_guaranteed=0.0, automation="api", status="esclusi",
        account="-", tasks=[], note="Groq copre inference free senza carta"),
    "intel-tiber": dict(
        gpu="Gaudi/Max GPU non-CUDA", quota="notebook free/applicazione crediti, ore non pubblicate",
        hours_day_guaranteed=0.0, automation="manuale/applicazione",
        status="da-valutare", account="Mirko: account free",
        tasks=["render-sperimentale"], note="stack oneAPI/XPU: Wan CUDA non diretto"),
    "pollinations": dict(
        gpu="immagini", quota="Classic free 1 req/45s con logo",
        hours_day_guaranteed=0.0, automation="api",
        status="attivo-bozze", account="nessuno",
        tasks=["image-draft"], note="bozze, non finali"),
    "kokoro-piper-cpu": dict(
        gpu="CPU interna", quota="illimitata VM",
        hours_day_guaranteed=0.0, automation="piena", status="attivo",
        account="-", tasks=["tts-it", "tts-en"],
        note="Kokoro Apache + Piper IT gia' nel motore"),
    # --- Batch 3 (2027-01-01): 3 nodi nuovi, vedi gpu_batch3_25d.py ---
    "agnes-free": dict(
        gpu="API image/video Agnes (GPU loro)", quota="free/default: video 1 RPM effettivo, immagine 1K 20 RPM / 2K 10 RPM, testo 20 RPM; quota giornaliera free non pubblicata (4.000 img/g e 500s video/g sono Token Plan pagato)",
        hours_day_guaranteed=0.0, automation="api OpenAI-compatibile apihub.agnes-ai.com/v1, async video",
        status="da-attivare", account="Mirko: account free, niente carta/Token Plan",
        tasks=["image-benchmark", "video-i2v", "cervello"],
        note="terms: Agnes non rivendica proprieta output, account personale, etichette IA mai rimosse; tetto prudente AION 24 video/giorno; prezzo $0 da riverificare in console"),
    "amd-developer-cloud": dict(
        gpu="AMD Instinct MI300X 192GB (ROCm)", quota="$100 crediti introduttivi su domanda ~50h, scadenza 30 giorni dall'attivazione",
        hours_day_guaranteed=0.0, automation="VM/Jupyter ROCm dopo approvazione",
        status="da-attivare-domanda", account="Mirko: AMD AI Developer Program, mai carta",
        tasks=["render", "upscale", "interp-60"],
        note="una tantum e su approvazione: non contato nel garantito; attivare solo a workload pronto, istanza spenta brucia credito finche non distrutta"),
    "bytez-free": dict(
        gpu="serverless NVIDIA open <=7B", quota="$1 crediti ogni 4 settimane, 1 concorrente, billing None; 7B $0,000072/s = ~3,86h inferenza/4 settimane",
        hours_day_guaranteed=0.0, automation="api OpenAI-compatibile",
        status="da-attivare-verificare", account="Mirko: account free, auto-reload OFF, mai carta",
        tasks=["qa-multimodale", "cervello"],
        note="piccolo ma ricorrente; termini commerciali da confermare in console prima di pubblicare output"),
    "vidnoz": dict(
        gpu="image-to-video web", quota="free contrastante, diritti incerti",
        hours_day_guaranteed=0.0, automation="vietata (scraping)",
        status="solo-manuale", account="Mirko se vuole",
        tasks=["i2v-manuale"], note="mai automazione, diritti da confermare"),
}

def totals() -> dict:
    guaranteed = sum(p["hours_day_guaranteed"] for p in PROVIDERS.values())
    # Guard commerciale 2027-01-02: Kaggle vieta uso commerciale nei
    # termini, quindi le sue ore NON contano per episodi pubblicabili.
    commerciale = sum(p["hours_day_guaranteed"] for k, p in PROVIDERS.items()
                      if not k.startswith("kaggle"))
    modal_if_card = 55/30
    return dict(
        guaranteed_hours_day=round(guaranteed, 2),
        one_time_bonus_hours_estimate=19,
        batch3_one_time_hours_estimate=50,
        batch3_note="AMD ~50h MI300X una tantum su domanda (30g scadenza); Agnes/Bytez ricorrenti ma senza ore garantite pubblicate: garantito invariato",
        one_time_bonus_note="Lightning ~9h T4 + Inferless 10h, una tantum da attivare; Baseten/OVH esclusi per importo/carta",
        guaranteed_hours_week=round(guaranteed*7, 1),
        with_modal_card_hours_day=round(guaranteed+modal_if_card, 2),
        target_hours_day=20,
        gap_hours_day=round(20-guaranteed, 2),
        guaranteed_commercial_hours_day=round(commerciale, 2),
        kaggle_guard="Kaggle ~12,86h/giorno SOLO test interni non commerciali (termini kaggle.com/terms); escluso dal garantito commerciale",
        verdict="20h/giorno gratis legali: non raggiungibili. "
                "Garantito totale ~12.9h/giorno ma quasi tutto Kaggle "
                "NON commerciale; garantito commerciale ricorrente solo "
                "HF ZeroGPU ~0,08h/giorno + Lightning crediti una tantum "
                "da attivare. Salto vero: PC GPU Mirko o spesa scelta.")

if __name__ == "__main__":
    import json; print(json.dumps(totals(), indent=1, ensure_ascii=False))
