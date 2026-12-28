"""Plan specialist inference using operator-owned diagnostics, never agent claims.

The router does not reserve quota or launch inference. No provider is presumed free.
"""
from datetime import datetime, timezone
import math
from ai_candidates import CANDIDATES

MODELS = {
    "tooncrafter":"animation", "rife":"interpolation", "sam2":"segmentation",
    "depth-anything-v2":"depth", "controlnet":"pose", "ip-adapter":"identity",
    "charai":"animation", "liveportrait":"face", "mimicmotion":"motion",
    "animatediff":"animation", "framepack":"video", "real-esrgan":"upscale",
    "musetalk":"lipsync", "whisper":"transcription", "demucs":"audio-separation",
    "musicgen":"music", "florence-2":"vision", "qwen-vl":"vision",
}

MODELS.update({name: row["task"] for name,row in CANDIDATES.items() if row["status"]=="candidate"})

def finite(value, default):
    return value if type(value) in (int, float) and math.isfinite(value) else default

def expiry_valid(value, now):
    try:
        dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        return dt.tzinfo is not None and dt > now
    except (AttributeError, ValueError, TypeError):
        return False

def route(task, runtimes, commercial=True, now=None):
    now = now or datetime.now(timezone.utc)
    eligible = []
    for r in runtimes:
        if not isinstance(r, dict) or MODELS.get(r.get("model")) != task:
            continue
        if not all(r.get(k) is True for k in ("verified", "zero_cost", "hard_budget_cap")):
            continue
        if commercial and r.get("commercial_license_verified") is not True:
            continue
        if not isinstance(r.get("evidence_id"), str) or not r["evidence_id"].strip():
            continue
        if not expiry_valid(r.get("expires_at"), now):
            continue
        if finite(r.get("remaining"), 0) <= 0:
            continue
        if not isinstance(r.get("provider"), str) or not r["provider"].strip():
            continue
        # Public customer-facing routing fields only; never return credentials/config.
        eligible.append({
            "model":r["model"], "provider":r["provider"], "remaining":r["remaining"],
            "quality":finite(r.get("quality"), 0), "latency":finite(r.get("latency"), 1e9),
            "evidence_id":r["evidence_id"], "expires_at":r["expires_at"],
        })
    return sorted(eligible,key=lambda r:(-r["quality"],r["latency"],r["model"]))

def plan(task, runtimes, commercial=True, now=None):
    if task not in MODELS.values():
        raise ValueError("Unknown AI capability")
    candidates = route(task, runtimes, commercial, now)
    return {
        "task":task, "status":"eligible_for_reservation" if candidates else "blocked",
        "candidates":candidates, "execution":False,
        "reason":"Quota reservation and inference are separate" if candidates else "No current verified zero-cost runtime",
    }
