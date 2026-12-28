"""Deterministic timing policy for spoken lines and visual action, no external dependencies."""
import math


def fit_pauses(spoken, pauses, silent, *, lead=0.2, tail=2.6):
    """Keep normal timing unchanged; distribute only necessary adjustments within scene bounds.

    The final worker accepts 61–120 seconds. Aim inside that range, never pad with a long dead
    interval, and fail before encoding if a script cannot fit without distorting its rhythm.
    """
    pauses = [float(p) for p in pauses]
    if not pauses or len(pauses) != len(silent) or not all(math.isfinite(x) and x >= 0 for x in [spoken, lead, tail, *pauses]):
        raise ValueError("audio_timing_invalid")
    fixed = spoken + lead + tail
    total = fixed + sum(pauses)
    if 61 <= total <= 120:
        return pauses
    if total < 61:
        bounds = [max(p, min(4.0 if action else 1.25, max(p * 1.6, p + 0.6))) for p, action in zip(pauses, silent)]
        delta = [limit - p for p, limit in zip(pauses, bounds)]
        available = sum(delta)
        if fixed + sum(bounds) < 61 - 1e-8:
            raise ValueError("audio_timing_too_short")
        fraction = min(1.0, (62.5 - total) / max(available, 1e-9))
        return [p + fraction * d for p, d in zip(pauses, delta)]
    bounds = [min(p, 1.2 if action else 0.05) for p, action in zip(pauses, silent)]
    delta = [p - limit for p, limit in zip(pauses, bounds)]
    available = sum(delta)
    if fixed + sum(bounds) > 120 + 1e-8:
        raise ValueError("audio_timing_too_long")
    fraction = min(1.0, (total - 115) / max(available, 1e-9))
    return [p - fraction * d for p, d in zip(pauses, delta)]
