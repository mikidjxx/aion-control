"""Orchestratore GPU gratuiti AION: routing legale, quota, fallback interno.

Survey (verificato 2027-01-01, riverificare prima dell'uso):
- HF ZeroGPU: quota giornaliera ~2 min anonimo / ~5 min account free,
  coda condivisa; Space Wan/LTX/ToonCrafter/RIFE/RealESRGAN come nodi
  key-shot brevi. Automazione solo via API coda Gradio entro quota/termini,
  niente multi-account/circonvenzione.
- Kaggle: T4 x2 16GB, ~30h GPU/settimana, sessioni max 12h, verifica
  telefono; API kernel ufficiale per i propri notebook (automazione legale
  con token personale in secret). Il carico pesante pianificabile va qui.
- Colab free: GPU non garantita, limiti non pubblicati; termini vietano
  remote-control/worker distribuiti sul free: SOLO notebook manuale.
- Vidnoz: Gen image-to-video e Flex/avatar sono prodotti diversi; report
  contrastanti su free/watermark/diritti commerciali (alcuni: 1 free/giorno
  senza login/watermark 5-8s su Gen standalone; pricing Flex: free 720p
  watermark+crediti, commerciale solo pagato). API separata a crediti
  pagati/trial. Scraping/automazione web = rischio termini: SOLO pacchetto
  manuale opzionale, mai automazione, diritti da confermare sui termini
  ufficiali prima di pubblicare.
- Interno CPU AION: sempre disponibile, fallback finale di ogni job.

Nessuna creazione account, nessuna spesa, nessun secret in chat/repo:
token solo da env/secret (HF_TOKEN, KAGGLE_USERNAME/KAGGLE_KEY).
"""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field

try:
    from audit_fix_guard_25d import autorizza_chiamata, filtra_candidati, LedgerQuote
except Exception:  # pragma: no cover
    from studio.audit_fix_guard_25d import (  # type: ignore
        autorizza_chiamata, filtra_candidati, LedgerQuote)

PROVIDERS = {
    "internal-cpu": dict(
        kind="internal", tasks=["keyshot-i2v", "interp-60", "upscale",
                                "matte", "foley", "storyboard", "render"],
        quota="illimitata (VM CPU)", auth="nessuna", automation="piena",
        reliability=1.0, license="originale AION", privacy="locale",
        setup=[]),
    "hf-zerogpu-wan": dict(
        kind="external-gpu", tasks=["keyshot-i2v"],
        quota="ZeroGPU ~2min/giorno anon, ~5min free; 1 key-shot guard",
        auth="opzionale HF_TOKEN env (alza quota)", automation="api-coda",
        reliability=0.55, license="Wan2.2 Apache-2.0",
        privacy="keyframe AION propri su Space pubblico",
        setup=["(opzionale) account HF free tuo",
               "token Read in secret/env HF_TOKEN, mai in chat"]),
    "hf-zerogpu-ltx": dict(
        kind="external-gpu", tasks=["keyshot-i2v", "foley"],
        quota="ZeroGPU condivisa, clip 1-5s", auth="opzionale HF_TOKEN",
        automation="pacchetto+manuale", reliability=0.5,
        license="LTX-2.x Community (<10M$ ricavo)",
        privacy="solo asset AION propri",
        setup=["come hf-zerogpu-wan"]),
    "hf-zerogpu-tooncrafter": dict(
        kind="external-gpu", tasks=["keyshot-i2v"],
        quota="ZeroGPU condivisa", auth="opzionale HF_TOKEN",
        automation="pacchetto+manuale", reliability=0.45,
        license="verificare card (ricerca)", privacy="solo asset AION",
        setup=["come hf-zerogpu-wan"]),
    "hf-zerogpu-rife": dict(
        kind="external-gpu", tasks=["interp-60"], quota="ZeroGPU condivisa",
        auth="opzionale HF_TOKEN", automation="pacchetto+manuale",
        reliability=0.6, license="MIT (RIFE)", privacy="clip AION brevi",
        setup=["come hf-zerogpu-wan"]),
    "hf-zerogpu-realesrgan": dict(
        kind="external-gpu", tasks=["upscale"], quota="ZeroGPU condivisa",
        auth="opzionale HF_TOKEN", automation="pacchetto+manuale",
        reliability=0.6, license="BSD-3 (Real-ESRGAN)",
        privacy="clip AION brevi", setup=["come hf-zerogpu-wan"]),
    "kaggle": dict(
        kind="external-gpu",
        tasks=["keyshot-i2v", "interp-60", "upscale", "matte", "render"],
        quota="T4 x2, ~30h GPU/settimana, sessioni max 12h",
        auth="account tuo + verifica telefono + API token in secret",
        automation="api-kernel-ufficiale", reliability=0.85,
        license="modelli Apache/MIT scelti da noi (Wan/RIFE/RealESRGAN)",
        privacy="dataset/notebook privati tuoi",
        setup=["crea account Kaggle tuo e verifica il telefono",
               "Settings > API > Create New Token (kaggle.json)",
               "metti KAGGLE_USERNAME/KAGGLE_KEY nei secret, mai in chat",
               "il motore pusha kernel privati e scarica gli output"]),
    "lightning-ai": dict(
        kind="external-gpu", tasks=["render", "upscale", "interp-60"],
        quota="5 crediti signup senza carta una tantum (~9h T4); +25 con carta (non usati)",
        auth="account free tuo + token in secret", automation="studio/jobs",
        reliability=0.6, license="modelli Apache/MIT scelti da noi",
        privacy="workspace tuo",
        setup=["crea account Lightning AI free (niente carta)",
               "verifica i 5 crediti starter in console",
               "token API in secret, mai in chat"]),
    "saturn-cloud": dict(
        kind="external-gpu", tasks=["render", "upscale"],
        quota="Hosted Free $0, ore GPU da verificare in console",
        auth="account free tuo", automation="jobs/notebook da verificare",
        reliability=0.5, license="modelli Apache/MIT scelti da noi",
        privacy="workspace tuo",
        setup=["crea account Saturn Cloud Hosted Free",
               "controlla ore GPU incluse in console e riferisci il numero"]),
    "inferless": dict(
        kind="external-gpu", tasks=["render", "upscale", "interp-60"],
        quota="10h free una tantum senza carta (riverificare, joining Baseten)",
        auth="account free tuo + API key in secret", automation="api serverless",
        reliability=0.55, license="modelli Apache/MIT scelti da noi",
        privacy="endpoint tuo, solo asset AION",
        setup=["crea account Inferless free", "API key in secret, mai in chat"]),
    "modal-starter": dict(
        kind="external-gpu", tasks=["keyshot-i2v", "render", "upscale", "interp-60"],
        quota="$30 crediti/mese ~55h T4/mese, carta obbligatoria",
        auth="account tuo + carta + token in secret", automation="api piena",
        reliability=0.9, license="modelli Apache/MIT scelti da noi",
        privacy="workspace tuo",
        setup=["SOLO se scegli tu la carta: account Modal Starter",
               "budget cap $30 e token in secret, mai in chat"]),
    "groq-free": dict(
        kind="external-inference", tasks=["storyboard", "metadata", "caption", "qa", "prompt", "transcribe", "tts"],
        quota="chat 10/min 100/giorno; Whisper/TTS 10/min 100/giorno, non video GPU",
        auth="account free tuo + API key in secret", automation="api",
        reliability=0.8, license="modelli aperti, termini Groq",
        privacy="solo prompt/caption AION, niente dati privati",
        setup=["crea account Groq free", "API key in secret, mai in chat"]),
    "openrouter-free": dict(
        kind="external-inference",
        tasks=["storyboard", "metadata", "caption", "qa", "prompt"],
        quota="solo :free $0: 20/min, 50/giorno senza crediti (AION cap 47)",
        auth="account free tuo + API key in secret, niente crediti comprati",
        automation="api max_price=0 allow_fallbacks=false",
        reliability=0.7, license="modelli :free, termini OpenRouter/provider",
        privacy="solo prompt/caption AION, niente dati privati",
        setup=["crea account OpenRouter free, niente carta",
               "Keys > crea API key, NON comprare crediti",
               "API key in secret, mai in chat"]),
    "colab-free": dict(
        kind="manual-only", tasks=["keyshot-i2v", "render"],
        quota="GPU non garantita, limiti non pubblicati, max ~12h",
        auth="account Google tuo", automation="VIETATA dai termini free",
        reliability=0.4, license="modelli scelti da noi",
        privacy="notebook tuo",
        setup=["solo manuale: apri il notebook pacchetto e premi Run"]),
    "vidnoz-gen-manual": dict(
        kind="manual-only", tasks=["keyshot-i2v"],
        quota="report contrastanti: Gen standalone ~1 free/giorno 5-8s "
              "senza watermark (da confermare); Flex free 720p watermark",
        auth="eventuale account tuo", automation="VIETATA (scraping=rischio)",
        reliability=0.35,
        license="diritti commerciali free CONTRASTANTI nei report: "
                "confermare termini ufficiali prima di pubblicare",
        privacy="SaaS terzo: solo keyframe AION, niente dati privati",
        setup=["solo manuale opzionale dal pacchetto key-shot",
               "API Vidnoz separata a crediti pagati: non usata (zero spese)"]),
}

# preferenza per task: prima il legale automatizzabile affidabile
PREFERENCE = {
    "keyshot-i2v": ["hf-zerogpu-wan", "kaggle", "modal-starter", "hf-zerogpu-ltx",
                    "hf-zerogpu-tooncrafter", "vidnoz-gen-manual",
                    "colab-free", "internal-cpu"],
    "interp-60": ["internal-cpu", "hf-zerogpu-rife", "kaggle", "lightning-ai", "inferless", "modal-starter"],
    "upscale": ["internal-cpu", "hf-zerogpu-realesrgan", "kaggle", "lightning-ai", "inferless", "saturn-cloud", "modal-starter"],
    "matte": ["internal-cpu", "kaggle"],
    "foley": ["internal-cpu", "hf-zerogpu-ltx"],
    "storyboard": ["groq-free", "openrouter-free", "internal-cpu"],
    "metadata": ["groq-free", "openrouter-free", "internal-cpu"],
    "caption": ["groq-free", "openrouter-free", "internal-cpu"],
    "qa": ["openrouter-free", "groq-free", "internal-cpu"],
    "prompt": ["groq-free", "openrouter-free", "internal-cpu"],
    "transcribe": ["groq-free", "internal-cpu"],
    "tts": ["groq-free", "internal-cpu"],
    "render": ["internal-cpu", "kaggle", "lightning-ai", "saturn-cloud", "inferless", "modal-starter", "colab-free"],
}
# budget giornaliero locale prudente per provider (job/giorno)
DAILY_BUDGET = {"hf-zerogpu-wan": 1, "hf-zerogpu-ltx": 1,
                "hf-zerogpu-tooncrafter": 1, "hf-zerogpu-rife": 2,
                "hf-zerogpu-realesrgan": 2, "kaggle": 4,
                "colab-free": 1, "vidnoz-gen-manual": 1, "lightning-ai": 2,
                "saturn-cloud": 1, "inferless": 2, "modal-starter": 4, "groq-free": 90, "openrouter-free": 47,
                "internal-cpu": 9999}


@dataclass
class Job:
    task: str
    payload: dict = field(default_factory=dict)
    priority: int = 5
    status: str = "queued"          # queued|routed|done|failed|manual
    provider: str = ""
    attempts: list = field(default_factory=list)


class QuotaLedger:
    def __init__(self, path=None):
        self.path = path or os.path.expanduser(
            "~/workspace/aion-gpu-quota-ledger.json")
        self.data = {}
        if os.path.exists(self.path):
            try:
                self.data = json.load(open(self.path))
            except Exception:
                self.data = {}

    def _today(self):
        return time.strftime("%Y-%m-%d")

    def used(self, provider):
        return self.data.get(self._today(), {}).get(provider, 0)

    def remaining(self, provider):
        return DAILY_BUDGET.get(provider, 0) - self.used(provider)

    def spend(self, provider):
        day = self.data.setdefault(self._today(), {})
        day[provider] = day.get(provider, 0) + 1
        with open(self.path, "w") as f:
            json.dump(self.data, f, indent=2)


class Orchestrator:
    """Coda job + routing per capacita'/quota/affidabilita' + fallback."""

    def __init__(self, ledger=None, configured=None, uso="commerciale",
                 audit_ledger=None):
        self.ledger = ledger or QuotaLedger()
        self.uso = uso
        # Ledger quote unico audit: pool ZeroGPU condiviso 300s, riserva
        # prima della chiamata esterna (in memoria se non passato).
        self.audit_ledger = audit_ledger or LedgerQuote()
        # provider con setup completato da Mirko (secret presenti)
        self.configured = configured or {"internal-cpu", "hf-zerogpu-wan"}
        if os.environ.get("HF_TOKEN"):
            self.configured |= {p for p in PROVIDERS
                                if p.startswith("hf-zerogpu")}
        if os.environ.get("KAGGLE_KEY"):
            self.configured.add("kaggle")
        for env, name in [("LIGHTNING_TOKEN", "lightning-ai"),
                          ("SATURN_TOKEN", "saturn-cloud"),
                          ("INFERLESS_API_KEY", "inferless"),
                          ("MODAL_TOKEN_ID", "modal-starter"),
                          ("GROQ_API_KEY", "groq-free")]:
            if os.environ.get(env):
                self.configured.add(name)
        self.queue: list[Job] = []

    def submit(self, task, payload=None, priority=5):
        if task not in PREFERENCE:
            raise ValueError(f"task sconosciuto: {task}")
        job = Job(task, payload or {}, priority)
        self.queue.append(job)
        self.queue.sort(key=lambda j: j.priority)
        return job

    def route(self, job):
        """Catena provider per il job: capacita', setup, quota, fallback."""
        chain = []
        # Guard audit unico: Kaggle solo test-interno, Modal/Oracle/
        # Anyscale/Quandela mai, sconosciuti bloccati (fail-closed).
        candidati = filtra_candidati(PREFERENCE[job.task], uso=self.uso,
                                     automatico=False)["ammessi"]
        for name in candidati:
            info = PROVIDERS[name]
            if job.task not in info["tasks"]:
                continue
            if name not in self.configured and info["kind"] != "manual-only":
                continue
            if self.ledger.remaining(name) <= 0 and name != "internal-cpu":
                continue
            chain.append(name)
        if "internal-cpu" not in chain:
            chain.append("internal-cpu")
        return chain

    def run_next(self, executors):
        """Esegue il job in testa provando la catena; manual = pacchetto."""
        if not self.queue:
            return None
        job = self.queue.pop(0)
        for name in self.route(job):
            info = PROVIDERS[name]
            if info["kind"] == "manual-only":
                job.attempts.append(dict(provider=name, result="manual"))
                continue
            fn = executors.get(name)
            if fn is None:
                job.attempts.append(dict(provider=name, result="no-executor"))
                continue
            # Gate audit PRIMA della chiamata esterna: guard + riserva
            # pool condiviso (ZeroGPU: Wan 75s, LTX 156s, altri 45s).
            costo = {"hf-zerogpu-wan": 75, "hf-zerogpu-ltx": 156}.get(
                name, 45 if name.startswith("hf-zerogpu") else None)
            gate = autorizza_chiamata(name, uso=self.uso, quantita=costo,
                                      ledger=self.audit_ledger)
            if not gate["ok"]:
                job.attempts.append(dict(provider=name,
                                         result=f"guard: {gate['motivo']}"[:160]))
                continue
            try:
                result = fn(job)
                self.ledger.spend(name)
                job.status, job.provider = "done", name
                job.attempts.append(dict(provider=name, result="ok"))
                return dict(job=job, result=result)
            except Exception as exc:
                job.attempts.append(dict(provider=name,
                                         result=f"fail: {exc}"[:160]))
                continue
        job.status = "manual" if any(a["result"] == "manual"
                                     for a in job.attempts) else "failed"
        return dict(job=job, result=None)

    def setup_checklist(self):
        out = {}
        for name, info in PROVIDERS.items():
            if info["setup"] and name not in self.configured:
                out[name] = info["setup"]
        return out

    def survey(self):
        return {name: dict(kind=i["kind"], tasks=i["tasks"],
                           quota=i["quota"], auth=i["auth"],
                           automation=i["automation"],
                           reliability=i["reliability"],
                           license=i["license"], privacy=i["privacy"],
                           configured=name in self.configured,
                           remaining_today=self.ledger.remaining(name))
                for name, i in PROVIDERS.items()}


def qa():
    orch = Orchestrator(ledger=QuotaLedger("/tmp/gpu-ledger-qa.json"))
    job = orch.submit("keyshot-i2v", {"shot": 2})
    return dict(ok=True, providers=sorted(PROVIDERS),
                route_keyshot=orch.route(job),
                rules=["zero spese/account creati da noi",
                       "niente circonvenzione/multi-account/scraping",
                       "secret solo env/vault, mai chat/repo",
                       "fallback interno CPU sempre ultimo"])
