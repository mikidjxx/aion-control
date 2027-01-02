"""Copertura H24 AION: audit quote/reset + scheduler pacing + watchdog fallback.

Principio onesto: nessuna quota GPU gratuita copre 24h di video premium.
H24 si copre a strati: ogni capacita' ha (1) nodo gratuito con quota,
(2) riserva con reset a fuso diverso, (3) fallback locale zero-quota
sempre disponibile quando VM/runner sono accesi. Lo scheduler spalma
le quote su blocchi da 6h (pacing) invece di bruciarle al mattino e
programma gli hero shot GPU subito dopo il reset ZeroGPU.
Zero spese, niente carta, Kaggle mai commerciale, voci inglesi.
"""
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

ROME = ZoneInfo("Europe/Rome")

# Reset giornalieri noti (ora locale del provider -> convertita a runtime).
# HF ZeroGPU e Flow: rolling 24h dal primo uso, gestiti a parte.
RESETS = {
    "gemini-famiglia": ("America/Los_Angeles", 0),   # ~09:00 Roma inverno
    "clod": ("UTC", 0),                              # 01:00 Roma inverno
    "groq": ("UTC", 0),
    "openrouter": ("UTC", 0),
    "qbraid": ("UTC", 0),
    "vaaya": ("Asia/Kolkata", 0),                    # 19:30 Roma inverno
    "cloudflare-workers-ai": ("UTC", 0),
}

# Capacita' -> strati in ordine. quota = tetto prudente AION/giorno.
# locale=True: zero quota, sempre disponibile (VM/runner accesi).
LAYERS = {
    "cervello": [
        {"nodo": "gemini-famiglia", "quota": 1050, "unita": "req"},
        {"nodo": "groq", "quota": 90, "unita": "req"},
        {"nodo": "clod", "quota": 45, "unita": "req"},
        {"nodo": "vaaya", "quota": 180_000, "unita": "token"},
        {"nodo": "openrouter", "quota": 40, "unita": "req"},
        {"nodo": "template-direttore-locale", "quota": None, "locale": True},
    ],
    "immagini": [
        {"nodo": "clod-immagini", "quota": 4, "unita": "immagini"},
        {"nodo": "hf-zerogpu-zimage", "quota": 60, "unita": "s-gpu"},
        {"nodo": "hf-zerogpu-qwen", "quota": 120, "unita": "s-gpu"},
        {"nodo": "procedurale-locale", "quota": None, "locale": True},
    ],
    "video": [
        {"nodo": "hf-zerogpu-ltx-hero", "quota": 156, "unita": "s-gpu"},
        {"nodo": "hf-zerogpu-wan", "quota": 75, "unita": "s-gpu"},
        {"nodo": "flow-manuale", "quota": 5, "unita": "clip", "manuale": True},
        {"nodo": "godot-procedurale-locale", "quota": None, "locale": True},
    ],
    "audio": [
        {"nodo": "vaaya-tts-en", "quota": 4500, "unita": "caratteri"},
        {"nodo": "groq-whisper-tts", "quota": 90, "unita": "req"},
        {"nodo": "kokoro-piper-locale", "quota": None, "locale": True},
    ],
    "cpu": [
        {"nodo": "vm-locale", "quota": None, "locale": True, "primario": True},
        {"nodo": "tesser", "quota": 600, "unita": "min-awake", "finito": True},
        {"nodo": "cloudflare-watchdog", "quota": 100_000, "unita": "req"},
    ],
    "gpu": [
        {"nodo": "hf-zerogpu", "quota": 300, "unita": "s-gpu"},
        {"nodo": "onnx-cpu-locale", "quota": None, "locale": True},
    ],
}

# Finestre da evitare/programmare (ora Roma).
FLOW_PEAK_ROME = (15, 18)  # senza abbonamento puo' non generare


def next_reset(node: str, now: datetime) -> datetime | None:
    """Prossimo reset giornaliero del nodo, in ora Roma. None se rolling/locale."""
    if node not in RESETS:
        return None
    tz_name, hour = RESETS[node]
    tz = ZoneInfo(tz_name)
    local = now.astimezone(tz)
    cand = local.replace(hour=hour, minute=0, second=0, microsecond=0)
    if cand <= local:
        cand += timedelta(days=1)
    return cand.astimezone(ROME)


def pacing_cap(quota: float, now: datetime) -> float:
    """Tetto cumulato consentito a quest'ora: quota spalmata su 24h
    con riserva del 15% per le ultime 3 ore (mai bruciare tutto presto)."""
    frac = (now.hour + now.minute / 60) / 24
    return quota * min(1.0, frac / 0.85) if frac < 0.85 else quota


@dataclass
class Coverage:
    capacita: str
    nodo_attivo: str
    degradato: bool          # True se siamo sul fallback locale
    prossimo_reset: str | None
    note: list = field(default_factory=list)


def coverage(now: datetime, used: dict) -> list[Coverage]:
    """Per ogni capacita': primo strato con quota residua e pacing ok,
    altrimenti fallback locale. H24 = mai nessuna capacita' scoperta."""
    out = []
    for cap, layers in LAYERS.items():
        chosen, notes = None, []
        for layer in layers:
            if layer.get("locale"):
                chosen = layer
                break
            quota, spent = layer["quota"], used.get(layer["nodo"], 0)
            if spent >= quota:
                notes.append(f"{layer['nodo']}: quota finita")
                continue
            if spent >= pacing_cap(quota, now) and cap != "video":
                notes.append(f"{layer['nodo']}: pacing, riserva per dopo")
                continue
            chosen = layer
            break
        reset = next_reset(chosen["nodo"].replace("-immagini","").replace("-tts-en",""), now) if chosen else None
        out.append(Coverage(cap, chosen["nodo"], bool(chosen.get("locale")) and not chosen.get("primario"),
                            reset.strftime("%H:%M Roma") if reset else None, notes))
    return out


def watchdog(now: datetime, used: dict, runner_online: bool) -> dict:
    """Azioni dello scheduler/watchdog a quest'ora. Mai spesa, mai fake."""
    cov = coverage(now, used)
    actions = []
    if not runner_online:
        actions.append("runner spento: job leggeri al cloud SVG, pesanti in coda con avviso")
    for c in cov:
        if c.degradato:
            actions.append(f"{c.capacita}: fallback locale attivo ({c.nodo_attivo}), "
                           f"reset {c.prossimo_reset or 'rolling 24h'}")
    if FLOW_PEAK_ROME[0] <= now.hour < FLOW_PEAK_ROME[1]:
        actions.append("Flow: fascia 15-18 Roma, rimanda pacchetti manuali a dopo le 18")
    return {"ora_roma": now.strftime("%H:%M"), "copertura": [vars(c) for c in cov],
            "azioni": actions, "h24_coperto": all(c.nodo_attivo for c in cov)}


def simulate_day(demand_per_hour: dict) -> dict:
    """Simula 24h di domanda costante con pacing: ore coperte per capacita'.
    Con fallback locale la copertura funzionale e' 24/24; riporta anche
    quante ore restano sul nodo premium prima del degrado."""
    premium_hours, covered = {}, {}
    for cap, layers in LAYERS.items():
        used, prem, cov_h = {}, 0, 0
        for h in range(24):
            now = datetime(2027, 1, 2, h, tzinfo=ROME)
            c = [x for x in coverage(now, used) if x.capacita == cap][0]
            cov_h += 1  # fallback locale sempre presente
            if not c.degradato:
                prem += 1
                used[c.nodo_attivo] = used.get(c.nodo_attivo, 0) + demand_per_hour.get(cap, 0)
        premium_hours[cap], covered[cap] = prem, cov_h
    return {"ore_coperte": covered, "ore_premium": premium_hours}
