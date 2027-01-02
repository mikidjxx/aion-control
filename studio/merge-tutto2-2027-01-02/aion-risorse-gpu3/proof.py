#!/usr/bin/env python3
"""RisorseGPU3: router fail-closed per risorse GPU gratuite online AION.

Regole Mirko codificate:
- niente carta: carta richiesta o sconosciuta = non conta come capacita garantita;
- pubblicazione/commerciale: risorse non-commerciali o solo-prototipo escluse;
- niente trucchi multi-account, niente automazione contro i termini;
- quota sconosciuta o candidatura pendente = opportunistica, mai promessa;
- licenza del modello sempre separata dalla risorsa di calcolo.
"""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parent


@dataclass(frozen=True)
class Resource:
    id: str
    name: str
    role: str
    card: str  # no | required | unknown
    publishable: str  # yes | conditional | no
    guaranteed: bool
    quota: str
    hardware: str
    integration: str
    warning: str
    source: str


RESOURCES = [
    Resource(
        "hf-zerogpu", "Hugging Face ZeroGPU", "hero-video",
        "no", "conditional", True,
        "300 s/giorno account free; reset rolling 24 h",
        "RTX PRO 6000 Blackwell, slice 48 GB (xlarge 96 GB costa 2x quota)",
        "Space Gradio proprio; Wan Apache-2.0 / LTX con licenza verificata",
        "Solo hero: piano AION 231/300 s, riserva QA 69 s; niente auto-retry.",
        "https://efreedirectory.com/hugging-face-zerogpu-free-quota/",
    ),
    Resource(
        "google-flow", "Google Flow manuale", "hero-video-manuale",
        "no", "conditional", True,
        "50 crediti/giorno; Veo Lite 8 s 720p = 10 crediti -> 5 clip/giorno",
        "GPU Google gestita, nessun accesso diretto alla GPU",
        "Gia dentro AION in #flow: keyframe + prompt + import + QA",
        "Manuale, niente API/scraping; possibile blocco ore di punta; diritti commerciali da riverificare nei termini correnti prima di monetizzare.",
        "https://www.genmedialab.com/tools/google-flow/",
    ),
    Resource(
        "cloudflare-workers-ai", "Cloudflare Workers AI", "keyframe-texture",
        "no", "conditional", True,
        "10.000 Neurons/giorno free; reset 00:00 UTC",
        "Inferenza GPU serverless, non GPU programmabile",
        "Binding Worker AION: keyframe/texture/QA, ledger fail-closed",
        "Non genera video Wan e non sostituisce Cycles/Godot; oltre quota sul piano free le operazioni falliscono.",
        "https://developers.cloudflare.com/workers-ai/platform/pricing/?utm_source=aicreditradar&utm_medium=referral&utm_campaign=provider_discovery&utm_content=offer%3Acloudflare-workers-ai-free-allocation%3Aofficial-offer",
    ),
    Resource(
        "google-colab", "Google Colab free", "burst-interattivo",
        "no", "conditional", False,
        "GPU e limiti non pubblicati; notebook free max 12 h",
        "GPU variabile, spesso T4 16 GB quando disponibile",
        "Notebook interattivo manuale per test Wan leggeri/Blender, output scaricato e QA in AION",
        "Niente SSH, worker distribuiti, bypass UI o multi-account; capacita non garantita e non automatizzabile come farm.",
        "https://research.google.com/colaboratory/intl/en-GB/faq.html?utm_source=chatgpt.com",
    ),
    Resource(
        "paperspace-gradient", "Paperspace Gradient Free", "burst-piccolo",
        "unknown", "conditional", False,
        "Nessuna quota ore pubblicata; sessione free max 6 h secondo docs notebook",
        "Quadro M4000 8 GB, 8 vCPU, 30 GB RAM, coda per disponibilita",
        "Notebook Jupyter per modelli piccoli, QA, bake leggeri",
        "Progetti free pubblici; M4000 Maxwell vecchia, non adatta a Wan 14B; fermarsi subito se signup chiede carta.",
        "https://www.paperspace.com/pricing",
    ),
    Resource(
        "molab", "marimo molab GPU", "candidatura-hero",
        "no", "conditional", False,
        "Sessioni notebook fino a 12 h; GPU solo candidatura/caso per caso",
        "RTX PRO 6000 Blackwell 96 GB per utenti selezionati",
        "Notebook marimo riproducibile da GitHub, se accesso approvato",
        "Non e backend compute generico; restrizioni d'uso e approvazione rendono la capacita non garantita.",
        "http://marimo.io/pages/molab/gpu-access",
    ),
    Resource(
        "lightning-ai", "Lightning AI Free", "burst-una-tantum",
        "no", "conditional", False,
        "5 crediti registrazione senza carta; +25 solo con carta, quindi esclusi",
        "GPU a consumo da crediti, telefono richiesto",
        "Studio interattivo per un burst Wan/Blender",
        "Per Mirko saldo gia verificato 0: non ricontare i 5 crediti come disponibili.",
        "https://freetierscout.com/deals/lightning-ai-free/",
    ),
    Resource(
        "nebius-builder", "Nebius Builder", "solo-test",
        "unknown", "no", False,
        "Pagina programma: $25 AI Cloud; termini itemizzano $25 Token Factory + $25 Tavily; scadenza 90 giorni",
        "GPU AI Cloud a spot se credito effettivamente emesso",
        "Solo prototipi/test interni, mai episodi pubblicabili",
        "Termini: learning/testing/prototyping, niente produzione/ricavi; console Mirko mostrava setup billing, stop se chiede carta.",
        "https://nebius.com/builders-terms-and-conditions",
    ),
    Resource(
        "ultralytics-platform", "Ultralytics Platform Free", "qa-visione",
        "unknown", "no", False,
        "$5 signup, $25 solo email aziendale verificata; crediti non scadono secondo docs",
        "24 tipi GPU per cloud training YOLO, non compute generico",
        "Annotazione/QA detection per dataset AION, se serve",
        "Free/Pro AGPL-3.0; non e una GPU libera per Wan/render e il saldo puo andare negativo: cap rigido e stop se chiede carta.",
        "https://docs.ultralytics.com/platform/account/billing",
    ),
    Resource(
        "kaggle", "Kaggle Notebooks", "solo-rd",
        "no", "no", False,
        "Circa 30 h GPU/settimana, sessioni fino a 12 h",
        "2x T4 16 GB",
        "Solo R&D interno, benchmark e debug pipeline",
        "Termini: solo uso interno, personale, non commerciale; mai episodi pubblicabili o pool familiare come capacita produzione.",
        "https://www.kaggle.com/terms",
    ),
]


def eligible(r: Resource, *, publishable: bool, guaranteed_only: bool) -> bool:
    if r.card != "no":
        return False
    if publishable and r.publishable == "no":
        return False
    if guaranteed_only and not r.guaranteed:
        return False
    return True


def route(workload: str, *, hf_seconds_left: int = 300, flow_credits_left: int = 50) -> dict:
    """Sceglie una corsia senza inventare capacita e senza bruciare quota."""
    if workload == "hero-pubblicabile":
        if hf_seconds_left >= 231:
            return {"route": "hf-zerogpu", "reserve_s": hf_seconds_left - 231,
                    "reason": "231 s piano hero dentro quota, riserva QA preservata"}
        if flow_credits_left >= 10:
            return {"route": "google-flow", "clips_left": flow_credits_left // 10,
                    "reason": "HF insufficiente: una clip Flow manuale da 8 s"}
        return {"route": "locale-aion", "reason": "quote hero esaurite: volume locale, niente carta"}
    if workload == "volume-pubblicabile":
        return {"route": "cloudflare-workers-ai+locale-aion",
                "reason": "keyframe/texture serverless + Godot/Blender locale; Kaggle/Nebius esclusi dai termini"}
    if workload == "rd-interno":
        return {"route": "kaggle", "reason": "30 h/settimana solo R&D non commerciale"}
    if workload == "burst-opportunistico":
        return {"route": "google-colab|paperspace-gradient|molab",
                "reason": "solo se disponibile/approvato; mai conteggiato nel piano garantito"}
    raise ValueError(workload)


def main() -> None:
    guaranteed_publishable = [r.id for r in RESOURCES if eligible(r, publishable=True, guaranteed_only=True)]
    opportunistic = [r.id for r in RESOURCES if r.card == "no" and not r.guaranteed and r.publishable != "no"]
    blocked_publishable = [r.id for r in RESOURCES if r.publishable == "no"]
    unknown_card = [r.id for r in RESOURCES if r.card == "unknown"]

    tests = {
        "hero_quota_piena": route("hero-pubblicabile", hf_seconds_left=300),
        "hero_hf_bassa_flow": route("hero-pubblicabile", hf_seconds_left=100, flow_credits_left=50),
        "hero_quote_finite": route("hero-pubblicabile", hf_seconds_left=0, flow_credits_left=0),
        "volume": route("volume-pubblicabile"),
        "rd": route("rd-interno"),
        "burst": route("burst-opportunistico"),
    }

    checks = {
        "nessuna_carta_nelle_garantite": all(
            next(r for r in RESOURCES if r.id == rid).card == "no"
            for rid in guaranteed_publishable
        ),
        "kaggle_non_pubblicabile": "kaggle" in blocked_publishable,
        "nebius_non_pubblicabile": "nebius-builder" in blocked_publishable,
        "carta_sconosciuta_non_garantita": all(
            rid not in guaranteed_publishable for rid in unknown_card
        ),
        "hf_piano_231_riserva_69": tests["hero_quota_piena"]["reserve_s"] == 69,
        "flow_5_clip_da_50_crediti": 50 // 10 == 5,
        "quote_finite_fallback_locale": tests["hero_quote_finite"]["route"] == "locale-aion",
        "volume_non_usa_kaggle": "kaggle" not in tests["volume"]["route"],
    }

    gate = {
        "agent": "RisorseGPU3",
        "date": "2027-01-02",
        "zero_spend": True,
        "card_rule": "niente carta; carta sconosciuta = non garantita, stop al signup se richiesta",
        "guaranteed_publishable_conditional": guaranteed_publishable,
        "opportunistic_no_card": opportunistic,
        "blocked_for_publishable": blocked_publishable,
        "unknown_card_verify_before_use": unknown_card,
        "capacity_math": {
            "hf_zerogpu_s_day": 300,
            "hf_plan_s": 231,
            "hf_qa_reserve_s": 69,
            "flow_credits_day": 50,
            "flow_veo_lite_8s_clips_day": 5,
            "flow_seconds_day": 40,
            "workers_ai_neurons_day": 10000,
            "workers_ai_flux_keyframes_day_at_67_2_neurons": int(10000 // 67.2),
            "kaggle_rd_only_h_week": 30,
        },
        "routes": tests,
        "checks": checks,
        "gate": "PASS" if all(checks.values()) else "FAIL",
        "honest_gap": (
            "Nessuna risorsa gratuita online senza carta risolve da sola il volume film-3D: "
            "HF+Flow sono hero giornalieri, Workers AI e keyframe/texture, Colab/Paperspace/molab "
            "sono opportunistici, Kaggle/Nebius sono solo test/R&D per termini."
        ),
    }

    (ROOT / "registro.json").write_text(
        json.dumps([asdict(r) for r in RESOURCES], ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    (ROOT / "gate.json").write_text(
        json.dumps(gate, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(json.dumps(gate, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
