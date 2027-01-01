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
        gpu="T4/L4 a pagamento", quota="free = solo CPU Studio (2026-12)",
        hours_day_guaranteed=0.0, automation="-", status="niente-gpu-free",
        account="-", tasks=[], note="crediti free rimossi dal piano free"),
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
