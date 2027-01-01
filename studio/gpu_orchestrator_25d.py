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
    "colab-free": dict(
        kind="manual-only", tasks=["keyshot-i2v", "render"],
        quota="GPU non garantita, limiti non pubblicati, max ~12h",
        auth="account Google tuo", automation="VIETATA dai termini free",
        reliability=0.4, license="modelli scelti da noi",
        privacy="notebook tuo",
        setup=["solo manuale: apri il notebook pacchetto e premi Run"]),
    "hf-image-gen": dict(
        kind="external-gpu", tasks=["image-gen", "image-edit"],
        quota="ZeroGPU condivisa ~2min/giorno anon, ~5min free token",
        auth="opzionale HF_TOKEN env", automation="api-coda",
        reliability=0.6,
        license="FLUX.1 schnell/Z-Image/Qwen-Image/FLUX.2-klein-4B Apache-2.0",
        privacy="prompt/keyframe AION propri",
        setup=["(opzionale) account HF free + token Read in secret"]),
    "pollinations-classic": dict(
        kind="external-api", tasks=["image-gen"],
        quota="1 img/45s per IP, ~768px, logo",
        auth="nessuna", automation="http pacing 46s",
        reliability=0.5, license="termini Pollinations",
        privacy="prompt pubblici/cache", setup=[]),
    "ace-step": dict(
        kind="external-gpu", tasks=["music"],
        quota="ZeroGPU condivisa o Kaggle",
        auth="opzionale HF_TOKEN", automation="api-coda/kernel",
        reliability=0.55, license="Apache-2.0/MIT",
        privacy="prompt AION", setup=[]),
    "kokoro-tts": dict(
        kind="internal", tasks=["tts"],
        quota="CPU locale illimitata", auth="nessuna",
        automation="piena locale", reliability=0.9,
        license="Apache-2.0", privacy="locale", setup=[]),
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
    "keyshot-i2v": ["hf-zerogpu-wan", "kaggle", "hf-zerogpu-ltx",
                    "hf-zerogpu-tooncrafter", "vidnoz-gen-manual",
                    "colab-free", "internal-cpu"],
    "interp-60": ["internal-cpu", "hf-zerogpu-rife", "kaggle"],
    "upscale": ["internal-cpu", "hf-zerogpu-realesrgan", "kaggle"],
    "matte": ["internal-cpu", "kaggle"],
    "foley": ["internal-cpu", "hf-zerogpu-ltx"],
    "storyboard": ["internal-cpu"],
    "image-gen": ["hf-image-gen", "pollinations-classic", "kaggle"],
    "image-edit": ["hf-image-gen", "kaggle"],
    "music": ["ace-step", "kaggle", "internal-cpu"],
    "tts": ["kokoro-tts", "internal-cpu", "kaggle"],
    "montage": ["internal-cpu"],
    "render": ["internal-cpu", "kaggle", "colab-free"],
}
# budget giornaliero locale prudente per provider (job/giorno)
DAILY_BUDGET = {"hf-zerogpu-wan": 1, "hf-zerogpu-ltx": 1,
                "hf-zerogpu-tooncrafter": 1, "hf-zerogpu-rife": 2,
                "hf-zerogpu-realesrgan": 2, "kaggle": 4,
                "colab-free": 1, "vidnoz-gen-manual": 1,
                "internal-cpu": 9999, "hf-image-gen": 6,
                "pollinations-classic": 20, "ace-step": 2,
                "kokoro-tts": 9999}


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

    def __init__(self, ledger=None, configured=None):
        self.ledger = ledger or QuotaLedger()
        # provider con setup completato da Mirko (secret presenti)
        self.configured = configured or {"internal-cpu", "hf-zerogpu-wan",
                                        "hf-image-gen",
                                        "pollinations-classic",
                                        "kokoro-tts", "ace-step"}
        if os.environ.get("HF_TOKEN"):
            self.configured |= {p for p in PROVIDERS
                                if p.startswith("hf-")}
        if os.environ.get("KAGGLE_KEY"):
            self.configured.add("kaggle")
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
        for name in PREFERENCE[job.task]:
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
