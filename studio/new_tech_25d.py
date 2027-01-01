"""Nuove tecnologie gratuite AION (batch 2027-01-01): registro onesto.

Batch 3 aggiunte:
1. Nodi GPU/AI no-carta nuovi: OVHcloud AI Endpoints anonimo UE (2 req/min),
   AI Horde immagini asincrone, Kilo Gateway SOLO quarantena non-sensibile.
   Nessun nuovo GPU ricorrente produzione: gap dichiarato.
2. Glitch morto (hosting chiuso 2025-07-08): alternative satellite
   Cloudflare Workers/Pages primario, GitHub mirror, HF/Render manuali;
   Replit/Val Town/Deno Deploy evitati.
3. Meccanismi agenti originali (LangGraph/CrewAI/smolagents/MCP/A2A):
   grafo episodio con checkpoint/fork, Flow fuori Crew dentro, guardrail
   bloccanti, MCP stateless+Tasks, Agent Cards A2A. Niente framework
   intero, niente LiteLLM (supply-chain), niente tracing esterno.

Zero spese, niente carta, niente account creati da qui, niente rete:
questo modulo registra decisioni e contratti, l'esecuzione resta ai nodi.
"""
from __future__ import annotations

NODI_NUOVI = [
    dict(id="ovh-anonimo-ue", tipo="cervello-ue", stato="da-verificare",
         quota="2 req/min per IP/modello, anonimo, ospitato UE",
         carta=False, produzione="fallback basso-rate",
         nota="metadata/QA/script; chiavi autenticate richiedono progetto "
              "con pagamento: non usarle; allowlist modelli che ritirano"),
    dict(id="ai-horde", tipo="immagine-asincrona", stato="da-attivare",
         quota="coda volontaria, anonimo priorita' minima, kudos se registrato",
         carta=False, produzione="solo modelli licenza pulita",
         nota="background/varianti non urgenti; condizione give-back se "
              "servizio a pagamento; niente SLA"),
    dict(id="kilo-quarantena", tipo="cervello-overflow", stato="quarantena",
         quota="free ~200 req/h IP, lista ruota", carta=False,
         produzione="MAI publishable senza revisione",
         nota="prompt free possono essere loggati/usati per training, "
              "diritti commerciali incerti: solo materiale non sensibile"),
    dict(id="glitch", tipo="hosting", stato="morto",
         quota="hosting chiuso 2025-07-08, export chiuso fine 2025",
         carta=False, produzione="vietato",
         nota="alternative: Cloudflare primario, GitHub mirror, "
              "HF Spaces/Render manuali; Replit/ValTown/Deno evitati"),
]

AGENTI = dict(
    grafo_episodio="checkpoint dopo ogni fase, resume/fork su QA fail, "
                   "interrupt solo pubblicazione/azioni distruttive, "
                   "nodi idempotenti",
    flow_crew="Flow deterministico decide ordine/retry; Crew tipizzata "
              "Director/Storyboard/Layout/Animator/QA/Publisher con "
              "output JSON-schema; max 2 protagonisti attivi in schema",
    guardrail="bloccanti PRIMA dell'esecuzione: input (niente personaggi "
              "extra/testo), tool (publish/delete/credenziali approva), "
              "output (dynamism gate, contact-sheet, fps/durata)",
    mcp="server MCP stateless spec 2026-07-28: tool annotati readOnly/"
        "destructive, render come Tasks con polling, scelte Mirko come "
        "input_required; niente Roots/Sampling/Logging deprecati",
    a2a="Agent Cards Director/Storyboard/Render/QA/Publisher, task "
        "submitted->working->input-required->completed, artefatti "
        "keyframe/contact/mp4; runner PC e worker Kaggle/HF come agenti",
    vietati=["AutoGen archiviato", "Flowise EOL", "LiteLLM supply-chain",
             "tracing LangSmith/OpenAI esterno", "sandbox a pagamento",
             "Mastra ee/ produzione", "n8n/Dify come nucleo"],
)

MODELLI_PACK = dict(
    video=["Wan2.2 Apache", "LTX-2.5 community <$10M", "Kandinsky6 Lite MIT"],
    immagine=["FLUX.2 klein 4B Apache", "Z-Image-Turbo Apache",
              "Qwen-Image-2512 Apache"],
    tre_d=["TRELLIS.2 MIT", "TripoSG MIT", "TripoSR MIT"],
    post=["SAM2 Apache", "BiRefNet MIT", "DepthAnythingV2 Small Apache",
          "Real-ESRGAN BSD", "RIFE MIT"],
    esclusi_ue=["HunyuanVideo", "FramePack pesi Hunyuan", "MiniMax H3",
                "Vidu S3", "Hunyuan3D"],
)


def stato() -> dict:
    return dict(nodi=NODI_NUOVI, agenti=AGENTI, modelli=MODELLI_PACK,
                gap="nessun GPU gratuito ricorrente no-carta chiude il "
                    "render video episodio: Kaggle/HF restano il pool, "
                    "salto vero PC GPU Mirko",
                regola="batch 3 con prima/dopo; zero spese/carta; "
                       "nodi da-attivare/quarantena mai scelti in automatico")
