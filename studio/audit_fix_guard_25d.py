"""Correzioni critiche audit AION: ledger quote unico fail-closed, guard
commerciale unico, coda pubblicazione manuale, statistiche oneste, H24
onesto, voci inglesi di default.

Modulo originale autonomo: nessun import dal resto del motore, nessuna rete,
nessuna spesa. I router esistenti devono passare da `filtra_candidati` e
`LedgerQuote.riserva` prima di qualunque chiamata esterna.
"""
from __future__ import annotations

import json
import os
import threading
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

# ---------------------------------------------------------------- guard

VIETATI_SEMPRE = {"quandela", "oracle", "anyscale", "modal"}
SOLO_NON_COMMERCIALE = {"kaggle", "kaggle-fratello", "kaggle-sorella",
                        "nextu", "next-u", "videoo"}
DIRITTI_NON_CONFERMATI = {"clod", "agnes", "lightning", "bytez"}
MANUALI = {"flow", "google-flow", "vids", "google-vids", "base44",
           "openart", "vidnoz", "colab"}
# Nodi noti con uso commerciale consentito (gratis, diritti chiari).
COMMERCIALI_NOTI = {
    "locale", "local", "vm", "pc", "godot", "blender", "ffmpeg",
    "hf-zerogpu", "zerogpu", "ltx", "wan", "z-image", "zimage", "qwen-image",
    "gemini", "gemini-sorella", "gemini-fratello", "groq", "openrouter",
    "vaaya", "cloudflare-workers-ai", "tesser", "qbraid-sim-free",
    "github-actions", "cloudflare-workers", "kokoro", "piper",
}


def _norm(nome: str) -> str:
    return str(nome).strip().lower().replace("_", "-").replace(" ", "-")


def canonico(nodo: str) -> str:
    """Nome nodo router -> nome canonico guard (alias/prefissi noti).

    Cablaggio audit: i router usano id come hf-zerogpu-wan, kaggle-cpu,
    modal-starter, gemini-free, interno-vm. Senza mappa il fail-closed
    bloccherebbe anche i nodi buoni; con mappa blocca solo vietati,
    non commerciali, manuali automatici e sconosciuti veri.
    """
    n = _norm(nodo)
    for pref, can in (("kaggle", "kaggle"), ("modal", "modal"),
                      ("oracle", "oracle"), ("anyscale", "anyscale"),
                      ("quandela", "quandela"), ("clod", "clod"),
                      ("agnes", "agnes"), ("lightning", "lightning"),
                      ("bytez", "bytez"), ("groq", "groq"),
                      ("openrouter", "openrouter"), ("vaaya", "vaaya"),
                      ("tesser", "tesser"), ("qbraid", "qbraid-sim-free"),
                      ("kokoro", "kokoro"), ("piper", "piper"),
                      ("next-u", "next-u"), ("nextu", "next-u"),
                      ("videoo", "videoo"), ("base44", "base44"),
                      ("openart", "openart"), ("vidnoz", "vidnoz"),
                      ("colab", "colab")):
        if n == pref or n.startswith(pref + "-"):
            return can
    if "gemini-sorella" in n:
        return "gemini-sorella"
    if "gemini-fratello" in n:
        return "gemini-fratello"
    if n.startswith("gemini"):
        return "gemini"
    if ("zerogpu" in n or n in ("hf-flux", "z-image-turbo",
                                "qwen-image-2512", "wan-zerogpu")):
        return "hf-zerogpu"
    if n in ("cf-workers-ai",) or n.startswith("cloudflare-workers-ai"):
        return "cloudflare-workers-ai"
    if n.startswith("cloudflare"):
        return "cloudflare-workers"
    if "google-flow" in n or n == "flow":
        return "flow"
    if "google-vids" in n or n == "vids":
        return "vids"
    if (n.startswith(("interno", "internal", "locale", "local", "vm", "pc"))
            or n.endswith(("-interno", "-locale", "-cpu"))
            or n in ("onnxruntime-cpu", "openvino-cpu", "ncnn-vulkan",
                     "sherpa-onnx", "llama-cpp-locale", "classico-annealing",
                     "scheduler-h24-esatto", "programmi-interni",
                     "devenv-interno", "godot", "blender", "ffmpeg",
                     "github-actions")):
        return "locale" if n != "github-actions" else n
    return n


def guard_commerciale(nodo: str, uso: str = "commerciale",
                      automatico: bool = True,
                      diritti_confermati: bool = False) -> dict:
    """Fail-closed: nodo sconosciuto = bloccato, mai 'ok' per default."""
    n = canonico(nodo)
    uso = _norm(uso)
    if n in VIETATI_SEMPRE:
        return {"ok": False, "motivo": f"{n}: vietato sempre"}
    if automatico and n in MANUALI:
        return {"ok": False, "motivo": f"{n}: solo manuale, mai automatico"}
    if uso == "commerciale":
        if n in SOLO_NON_COMMERCIALE:
            return {"ok": False, "motivo": f"{n}: solo test interno non commerciale"}
        if n in DIRITTI_NON_CONFERMATI and not diritti_confermati:
            return {"ok": False, "motivo": f"{n}: diritti commerciali non confermati"}
        if n in MANUALI and not automatico:
            return {"ok": True, "motivo": "manuale consentito"}
        if n in DIRITTI_NON_CONFERMATI and diritti_confermati:
            return {"ok": True, "motivo": "diritti confermati esplicitamente"}
        if n not in COMMERCIALI_NOTI:
            return {"ok": False, "motivo": f"{n}: nodo non classificato (fail-closed)"}
    elif uso in ("test-interno", "test", "interno"):
        if n not in COMMERCIALI_NOTI | SOLO_NON_COMMERCIALE | DIRITTI_NON_CONFERMATI:
            return {"ok": False, "motivo": f"{n}: nodo non classificato (fail-closed)"}
    else:
        return {"ok": False, "motivo": f"uso sconosciuto: {uso}"}
    return {"ok": True, "motivo": "ok"}


def filtra_candidati(candidati, uso="commerciale", automatico=True,
                     diritti_confermati=False):
    """Unico punto di passaggio per gpu/image/cpu/brain router."""
    ammessi, scartati = [], []
    for c in candidati:
        nome = c["nome"] if isinstance(c, dict) else str(c)
        g = guard_commerciale(nome, uso=uso, automatico=automatico,
                              diritti_confermati=diritti_confermati)
        (ammessi if g["ok"] else scartati).append(
            c if g["ok"] else {"nome": nome, "motivo": g["motivo"]})
    return {"ammessi": ammessi, "scartati": scartati}

# ---------------------------------------------------------------- ledger

# Pool condivisi: UN tetto per risorsa reale, non uno per router.
# ZeroGPU: 300s/giorno condivisi tra LTX/Wan/Z-Image/Qwen (non 636 sommati).
POOL = {
    "zerogpu": {"tetto": 300.0, "unita": "secondi", "reset": "rolling-24h"},
    "groq": {"tetto": 90.0, "unita": "richieste", "reset": "utc"},
    "openrouter": {"tetto": 47.0, "unita": "richieste", "reset": "utc"},
    "clod-immagini": {"tetto": 5.0, "unita": "immagini", "reset": "utc"},
    "gemini": {"tetto": 400.0, "unita": "richieste", "reset": "pacific"},
    "gemini-sorella": {"tetto": 400.0, "unita": "richieste", "reset": "pacific"},
    "gemini-fratello": {"tetto": 400.0, "unita": "richieste", "reset": "pacific"},
    "vaaya-token": {"tetto": 200000.0, "unita": "token", "reset": "ist"},
    # Tesser: credito finito $5, NON si rigenera ogni giorno.
    "tesser-credito": {"tetto": 500.0, "unita": "centesimi", "reset": "mai"},
    # Cloudflare Workers AI: cap sotto i 10.000 Neurons gratis/giorno.
    "cloudflare-neurons": {"tetto": 9000.0, "unita": "neurons", "reset": "utc"},
}
ALIAS_POOL = {"ltx": "zerogpu", "wan": "zerogpu", "z-image": "zerogpu",
              "zimage": "zerogpu", "qwen-image": "zerogpu",
              "hf-zerogpu": "zerogpu", "cloudflare-workers-ai": "cloudflare-neurons"}


def chiave_reset(tipo: str, ora: datetime) -> str:
    if tipo == "mai":
        return "finito"
    if tipo == "rolling-24h":
        return "rolling"
    tz = {"utc": timezone.utc, "pacific": ZoneInfo("America/Los_Angeles"),
          "ist": ZoneInfo("Asia/Kolkata")}[tipo]
    return ora.astimezone(tz).date().isoformat()


class LedgerQuote:
    """Ledger unico, fail-closed, con lock e riserva prima della chiamata.

    - file corrotto/ilegibile -> nessuna quota (fail-closed), mai reset a pieno
    - quantita <= 0 rifiutata (niente ricarica quota con negativi)
    - riserva() registra PRIMA della chiamata esterna: un retry Wan che
      brucia quota risulta gia contato
    - pool condivisi: LTX+Wan+Z-Image attingono agli stessi 300s
    """

    def __init__(self, percorso: str | None = None):
        self.percorso = percorso
        self._lock = threading.Lock()
        self._stato: dict = {}
        self._corrotto = False
        if percorso and os.path.exists(percorso):
            try:
                with open(percorso, encoding="utf-8") as f:
                    dati = json.load(f)
                if not isinstance(dati, dict):
                    raise ValueError("stato non dict")
                self._stato = dati
            except Exception:
                self._corrotto = True
                self._stato = {}

    def _salva(self):
        if not self.percorso:
            return
        tmp = self.percorso + ".tmp"
        with open(tmp, "w", encoding="utf-8") as f:
            json.dump(self._stato, f)
        os.replace(tmp, self.percorso)

    def pool_di(self, nodo: str) -> str | None:
        grezzo = _norm(nodo)
        if grezzo in POOL:  # nome pool diretto (tesser-credito, ...)
            return grezzo
        n = canonico(nodo)
        return ALIAS_POOL.get(n, n if n in POOL else None)

    def usato(self, pool: str, ora: datetime | None = None) -> float:
        ora = ora or datetime.now(timezone.utc)
        chiave = chiave_reset(POOL[pool]["reset"], ora)
        return float(self._stato.get(pool, {}).get(chiave, 0.0))

    def residuo(self, nodo_o_pool: str, ora: datetime | None = None) -> float:
        if self._corrotto:
            return 0.0
        pool = self.pool_di(nodo_o_pool)
        if pool is None:
            return 0.0  # sconosciuto = nessuna quota (fail-closed)
        return max(0.0, POOL[pool]["tetto"] - self.usato(pool, ora))

    def riserva(self, nodo_o_pool: str, quantita: float,
                ora: datetime | None = None) -> dict:
        ora = ora or datetime.now(timezone.utc)
        if quantita is None or float(quantita) <= 0:
            return {"ok": False, "motivo": "quantita deve essere > 0"}
        pool = self.pool_di(nodo_o_pool)
        if pool is None:
            return {"ok": False, "motivo": "pool sconosciuto (fail-closed)"}
        with self._lock:
            if self._corrotto:
                return {"ok": False, "motivo": "ledger corrotto (fail-closed)"}
            if self.residuo(pool, ora) < float(quantita):
                return {"ok": False, "motivo": f"quota {pool} insufficiente",
                        "residuo": self.residuo(pool, ora)}
            chiave = chiave_reset(POOL[pool]["reset"], ora)
            self._stato.setdefault(pool, {})[chiave] = \
                self.usato(pool, ora) + float(quantita)
            self._salva()
            return {"ok": True, "pool": pool, "residuo": self.residuo(pool, ora)}

# ------------------------------------------------- coda / pubblicazione

@dataclass
class VoceCoda:
    id: str
    piattaforma: str
    stato: str = "pronto-manuale"  # mai "pubblicato" automatico
    tentativi: int = 0


def prossima_voce(coda: list[VoceCoda]) -> VoceCoda | None:
    """Anti-starvation: Instagram (solo manuale) non blocca mai la coda."""
    for v in coda:
        if v.stato == "pronto-manuale" and _norm(v.piattaforma) != "instagram":
            return v
    for v in coda:
        if v.stato == "pronto-manuale":
            return v
    return None


class RegistroManuale:
    """Pubblicazione sempre manuale di Mirko; idempotente anti-doppio."""

    def __init__(self):
        self._fatti: set[str] = set()

    def segna_caricato_a_mano(self, video_id: str, piattaforma: str) -> dict:
        chiave = f"{video_id}:{_norm(piattaforma)}"
        if chiave in self._fatti:
            return {"ok": False, "motivo": "gia segnato: nessuna doppia pubblicazione"}
        self._fatti.add(chiave)
        return {"ok": True, "stato": "caricato-a-mano", "chiave": chiave}

# ------------------------------------------------------- statistiche/H24

def normalizza_statistiche(grezze: dict | None) -> dict:
    """Shape unica e onesta: assente = None (—), mai numero inventato."""
    g = grezze or {}
    def num(*chiavi):
        for k in chiavi:
            v = g.get(k)
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                return v
        return None
    return {"visualizzazioni": num("views", "visualizzazioni"),
            "mi_piace": num("likes", "mi_piace"),
            "iscritti": num("subscribers", "iscritti"),
            "video": num("videos", "video"),
            "fonte": g.get("fonte") or "non letta"}


def copertura_h24(runner_acceso: bool, quota_premium_ore: float) -> dict:
    """H24 onesto: Flow manuale non e uno strato; runner spento = scoperto."""
    premium = max(0.0, min(24.0, float(quota_premium_ore)))
    locale = 24.0 if runner_acceso else 0.0
    coperto = max(premium, locale)
    return {"ore_premium": premium, "ore_locale": locale,
            "ore_coperte": coperto, "ore_scoperte": 24.0 - coperto,
            "manuale_contato": False,
            "nota": "premium solo finche dura la quota; locale solo a runner acceso"}

# ---------------------------------------------------------------- voci

def lingua_voce(richiesta: str | None = None) -> str:
    """Default inglese; italiano solo se chiesto esplicitamente."""
    if richiesta and _norm(richiesta) in ("it", "ita", "italiano", "italian"):
        return "it"
    return "en"


def ci_manifest(moduli_test: list[str]) -> dict:
    """CI deve eseguire TUTTI i test, non un sottoinsieme."""
    return {"comando_python": "python -m unittest discover -s studio -p 'test_*.py'",
            "comando_node": "node --test",
            "test_python_noti": len(moduli_test),
            "regola": "nessun test escluso; fail = merge bloccato"}


def stato() -> dict:
    return {"guard": "fail-closed", "ledger": "pool condivisi fail-closed",
            "pubblicazione": "manuale Mirko, idempotente",
            "instagram": "manuale, non blocca la coda",
            "h24": "onesto, manuale non contato", "voci_default": "en",
            "zero_spesa": True}


# ------------------------------------------------- cablaggio router/sito

LOCALI = {"locale", "local", "vm", "pc", "godot", "blender", "ffmpeg",
          "kokoro", "piper", "github-actions", "cloudflare-workers"}


def autorizza_chiamata(nodo: str, uso: str = "commerciale",
                       quantita: float | None = None,
                       ledger: "LedgerQuote | None" = None,
                       automatico: bool = True,
                       diritti_confermati: bool = False) -> dict:
    """Gate unico PRIMA di ogni chiamata esterna dei router.

    1) guard commerciale fail-closed sul nome canonico;
    2) se il nodo attinge a un pool quota, riserva nel ledger unico
       PRIMA della chiamata (retry/fallimenti risultano gia' contati).
    Nodi locali senza pool: nessuna riserva. Nodo esterno senza pool
    noto e quantita dichiarata: bloccato (quota non tracciata).
    """
    g = guard_commerciale(nodo, uso=uso, automatico=automatico,
                          diritti_confermati=diritti_confermati)
    if not g["ok"]:
        return {"ok": False, "motivo": g["motivo"], "nodo": nodo}
    can = canonico(nodo)
    if can in LOCALI or quantita is None:
        return {"ok": True, "motivo": "ok", "nodo": nodo, "canonico": can,
                "riserva": None}
    ledger = ledger if ledger is not None else LedgerQuote()
    if ledger.pool_di(can) is None:
        return {"ok": False, "nodo": nodo,
                "motivo": f"{can}: pool quota sconosciuto (fail-closed)"}
    r = ledger.riserva(can, quantita)
    if not r["ok"]:
        return {"ok": False, "nodo": nodo, "motivo": r["motivo"],
                "residuo": r.get("residuo")}
    return {"ok": True, "motivo": "ok", "nodo": nodo, "canonico": can,
            "riserva": r}
