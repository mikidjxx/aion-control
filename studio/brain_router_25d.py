"""Cervello gratuito AION: Groq + OpenRouter, fallback interno.

Verificato 2027-01-01. Nessuno dei due e' "full gratis illimitato":
- Groq Free: modelli chat principali 10 req/min, 100/giorno,
  8.000 token/min, 200.000/giorno; Whisper 10/min, 100/giorno,
  1.800 audio-sec/ora, 7.200/giorno; TTS Orpheus 10/min, 100/giorno.
  Account free, carta non richiesta per il free plan. Limiti per
  organizzazione, possono cambiare: console Limits fa fede.
- OpenRouter: solo modelli ``:free`` / ``openrouter/free`` a $0,
  20 req/min e 50/giorno senza crediti comprati; 1.000/giorno solo
  dopo $10 crediti comprati una volta (NON usato: zero spese).
  Carta non richiesta per account free. Saldo negativo blocca anche
  i free; fallback a modelli pagati vietato in AION.

Guardie zero-spesa: OpenRouter solo :free con max_price 0 e
allow_fallbacks False; Groq solo se AION_GROQ_FREE_VERIFIED=true e
chiave in secret. Chiavi mai in chat/repo/log: solo env/secret
(GROQ_API_KEY, OPENROUTER_API_KEY). Se mancano o quota finita,
fallback interno deterministico sempre disponibile.
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

try:
    from audit_fix_guard_25d import autorizza_chiamata, filtra_candidati, LedgerQuote
except Exception:  # pragma: no cover
    from studio.audit_fix_guard_25d import (  # type: ignore
        autorizza_chiamata, filtra_candidati, LedgerQuote)

PROVIDERS = {
    "groq": dict(
        kind="external-inference", free=True, card_required=False,
        quota="chat 10/min 100/giorno 8k tok/min 200k/giorno; "
              "Whisper 10/min 100/giorno 7200 audio-sec/giorno; "
              "TTS 10/min 100/giorno",
        aion_daily_cap=90, aion_rpm_cap=1,
        models=dict(storyboard="openai/gpt-oss-120b",
                    metadata="openai/gpt-oss-20b",
                    caption="openai/gpt-oss-20b",
                    qa="openai/gpt-oss-120b",
                    prompt="qwen/qwen3.8-27b",
                    transcribe="whisper-large-v3-turbo",
                    tts="canopylabs/orpheus-v1-english"),
        env_key="GROQ_API_KEY", env_verified="AION_GROQ_FREE_VERIFIED",
        setup=["account Groq free (console.groq.com), niente carta",
               "API Keys > crea chiave",
               "chiave solo nel link sicuro/secret, mai in chat"]),
    "openrouter": dict(
        kind="external-inference", free=True, card_required=False,
        quota="solo :free $0: 20/min, 50/giorno senza crediti; "
              "1000/giorno solo dopo $10 crediti (non usato)",
        aion_daily_cap=47, aion_rpm_cap=19,
        models=dict(storyboard="openrouter/free", metadata="openrouter/free",
                    caption="openrouter/free", qa="openrouter/free",
                    prompt="openrouter/free"),
        env_key="OPENROUTER_API_KEY",
        env_verified="AION_OPENROUTER_FREE_VERIFIED",
        setup=["account OpenRouter free, niente carta",
               "Keys > crea API key, NON comprare crediti",
               "chiave solo nel link sicuro/secret, mai in chat"]),
    "internal": dict(
        kind="internal", free=True, card_required=False,
        quota="illimitata (regole AION deterministiche)",
        aion_daily_cap=999999, aion_rpm_cap=999999,
        models={}, env_key="", env_verified="", setup=[]),
}

# Ordine per compito: Groq veloce per testo/audio, OpenRouter riserva
# modelli free vari, interno sempre ultimo fallback garantito.
PREFERENCE = {
    "storyboard": ["groq", "openrouter", "internal"],
    "metadata": ["groq", "openrouter", "internal"],
    "caption": ["groq", "openrouter", "internal"],
    "qa": ["openrouter", "groq", "internal"],
    "prompt": ["groq", "openrouter", "internal"],
    "transcribe": ["groq", "internal"],
    "tts": ["groq", "internal"],
}


@dataclass
class BrainLedger:
    """Contatore quote giornaliere prudente (sotto i limiti veri)."""
    used: dict = field(default_factory=dict)

    def remaining(self, provider: str) -> int:
        return PROVIDERS[provider]["aion_daily_cap"] - self.used.get(provider, 0)

    def reserve(self, provider: str) -> bool:
        if self.remaining(provider) <= 0:
            return False
        self.used[provider] = self.used.get(provider, 0) + 1
        return True


def provider_ready(provider: str, env=None) -> bool:
    env = os.environ if env is None else env
    p = PROVIDERS[provider]
    if provider == "internal":
        return True
    return bool(env.get(p["env_key"])) and env.get(p["env_verified"]) == "true"


def route(task: str, env=None, ledger: BrainLedger | None = None,
          audit_ledger=None, uso: str = "commerciale") -> dict:
    """Sceglie provider/modello per compito, senza chiamare rete."""
    if task not in PREFERENCE:
        raise ValueError(f"compito cervello sconosciuto: {task}")
    ledger = ledger or BrainLedger()
    attempts = []
    for name in PREFERENCE[task]:
        if not provider_ready(name, env):
            attempts.append((name, "chiave/attivazione mancante"))
            continue
        # Gate audit prima della chiamata: guard fail-closed + riserva
        # pool unico (Groq 90/giorno, OpenRouter 47/giorno).
        gate = autorizza_chiamata(
            name, uso=uso, quantita=None if name == "internal" else 1,
            ledger=audit_ledger if audit_ledger is not None
            else LedgerQuote())
        if not gate["ok"]:
            attempts.append((name, f"guard audit: {gate['motivo']}"))
            continue
        if not ledger.reserve(name):
            attempts.append((name, "quota AION giornaliera finita"))
            continue
        return dict(task=task, provider=name,
                    model=PROVIDERS[name]["models"].get(task, "internal-rules"),
                    attempts=attempts,
                    zero_spend_guard=("max_price=0, allow_fallbacks=false, "
                                      "solo :free" if name == "openrouter"
                                      else "free plan verificato, "
                                           "nessun fallback pagato"))
    return dict(task=task, provider="internal", model="internal-rules",
                attempts=attempts, zero_spend_guard="locale")


def status(env=None) -> dict:
    """Stato per sito/ledger: mai valori chiave, solo presente/assente."""
    return {name: dict(
        ready=provider_ready(name, env), quota=p["quota"],
        aion_daily_cap=p["aion_daily_cap"], card_required=p["card_required"],
        setup=p["setup"])
        for name, p in PROVIDERS.items()}
