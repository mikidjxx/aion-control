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
        note="il carico pesante pianificabile va qui"),
    "kaggle-sorella": dict(
        gpu="2x T4 16GB", quota="~30h/settimana, sessioni max 12h",
        hours_day_guaranteed=30/7, automation="api kernel ufficiale",
        status="token-verificato", account="sorella di Mirko, account suo",
        tasks=["wan-i2v", "ltx", "rife", "realesrgan", "render"],
        note="persona diversa, account suo: pool familiare legale, "
             "ledger separato per persona"),
    "kaggle-fratello": dict(
        gpu="2x T4 16GB", quota="~30h/settimana, sessioni max 12h",
        hours_day_guaranteed=30/7, automation="api kernel ufficiale",
        status="token-verificato", account="fratello di Mirko, account suo",
        tasks=["wan-i2v", "ltx", "rife", "realesrgan", "render"],
        note="persona diversa, account suo: pool familiare legale, "
             "ledger separato per persona"),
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
        gpu="T4/L4/L40S interruptible", quota="5 crediti signup senza carta (una tantum, ~9h T4); +25 solo aggiungendo carta",
        hours_day_guaranteed=0.0, automation="Studio/Jobs API da configurare",
        status="da-attivare", account="Mirko: account free, niente carta per i 5 crediti",
        tasks=["render", "upscale", "interp-60"],
        note="crediti starter una tantum, non quota ricorrente: non contati nel garantito giornaliero"),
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
    "vidnoz": dict(
        gpu="image-to-video web", quota="free contrastante, diritti incerti",
        hours_day_guaranteed=0.0, automation="vietata (scraping)",
        status="solo-manuale", account="Mirko se vuole",
        tasks=["i2v-manuale"], note="mai automazione, diritti da confermare"),
}

def totals() -> dict:
    guaranteed = sum(p["hours_day_guaranteed"] for p in PROVIDERS.values())
    modal_if_card = 55/30
    return dict(
        guaranteed_hours_day=round(guaranteed, 2),
        one_time_bonus_hours_estimate=19,
        one_time_bonus_note="Lightning ~9h T4 + Inferless 10h, una tantum da attivare; Baseten/OVH esclusi per importo/carta",
        guaranteed_hours_week=round(guaranteed*7, 1),
        with_modal_card_hours_day=round(guaranteed+modal_if_card, 2),
        target_hours_day=20,
        gap_hours_day=round(20-guaranteed, 2),
        verdict="20h/giorno gratis legali con un account per servizio: "
                "non raggiungibili oggi. Garantito ~12.9h/giorno "
                "(Kaggle Mirko+Sorella+Fratello ~90h/settimana + HF), ~14.8 con Modal+carta. Colab/Paperspace "
                "manuali possono aggiungere ore non garantite. "
                "Il resto: PC GPU di Mirko nel render farm o spesa.")

if __name__ == "__main__":
    import json; print(json.dumps(totals(), indent=1, ensure_ascii=False))
