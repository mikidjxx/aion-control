#!/usr/bin/env python3
"""
benchmark_power.py — stessa scena sintetica, prima/dopo il power rack.

Misura su questa macchina (leggero, <1 min):
  A) seriale: N frame renderizzati uno alla volta (numpy, 512×288)
  B) worker pool: stessi frame, thread pool tarato CPU/RAM
     (le operazioni numpy rilasciano il GIL → i thread scalano davvero)
  C) cache hit: stessi frame richiesti di nuovo → zero re-render
Stampa JSON con tempi, fps di render, speedup e RAM di processo (RSS).
La scena è sintetica ma rappresentativa: campi sin/cos + gradiente + blur
approssimato = il tipo di lavoro per-pixel di compositing/effetti 2.5D.
"""
from __future__ import annotations

import json
import resource
import statistics
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np  # noqa: E402

from power_rack_25d import (  # noqa: E402
    FrameCache, detect_hardware_encode, detect_software_gl, detect_system,
    get_profile, hash_key, parallel_map, recommend_workers, simd_info,
)

W, H, FRAMES = 768, 432, 40


def render_frame(idx: int) -> bytes:
    """Un frame sintetico deterministico: stesso idx → stessi pixel.

    Warp iterativo sin/cos (come uno shader di distorsione/acqua) + blur:
    lavoro compute-bound per-pixel, il profilo che tile/pool devono scalare.
    """
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t = idx * 0.12
    u, v = xx / W * 6.0, yy / H * 6.0
    for k in range(5):
        u = u + 0.35 * np.sin(v * 1.7 + t + k)
        v = v + 0.35 * np.cos(u * 1.3 - t + k)
    img = np.stack([np.sin(u + t), np.sin(v - t), np.cos(u + v)], axis=-1)
    for _ in range(3):  # blur 3×3 approssimato via shift: lavoro per-pixel vero
        img = (img + np.roll(img, 1, 0) + np.roll(img, -1, 0)
               + np.roll(img, 1, 1) + np.roll(img, -1, 1)) / 5.0
    return ((img * 0.5 + 0.5) * 255).astype(np.uint8).tobytes()


def rss_mb() -> float:
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024, 1)


def timed(fn, repeats: int = 3):
    """Minimo di `repeats` run: la VM è condivisa, il minimo è la misura
    meno inquinata dal lavoro altrui (mai la media, che lo include)."""
    best_out, best_t = None, float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        out = fn()
        elapsed = time.perf_counter() - start
        if elapsed < best_t:
            best_out, best_t = out, elapsed
    return best_out, best_t


def interleaved(serial_fn, pool_fn, rounds: int = 5):
    """Round alternati seriale/pool (ABAB): su VM condivisa le condizioni
    cambiano in secondi, alternare appaia le misure; si prende il minimo
    di ciascuna serie e si riportano tutti i round per trasparenza."""
    serial_times, pool_times = [], []
    serial_out = pool_out = None
    for _ in range(rounds):
        serial_out, t = timed(serial_fn, repeats=1)
        serial_times.append(round(t, 3))
        pool_out, t = timed(pool_fn, repeats=1)
        pool_times.append(round(t, 3))
    return serial_out, min(serial_times), serial_times, pool_out, min(pool_times), pool_times


def main() -> dict:
    system_at_start = detect_system().to_dict()
    profile = get_profile("standard")
    # Il benchmark misura la CAPACITÀ del pool (thread = core, RAM condivisa),
    # mentre recommend_workers è la POLICY di produzione: con poca RAM libera
    # (altri render in corso sulla VM) scende a 1 per non andare in swap.
    # Entrambi i numeri sono riportati: confonderli sarebbe disonesto.
    workers = min(system_at_start["cpu_count"], profile.workers_cap)
    workers_recommended_thread = recommend_workers(profile, shared_memory=True)
    workers_process = recommend_workers(profile)
    indices = list(range(FRAMES))

    serial, t_serial, serial_rounds, pooled, t_pool, pool_rounds = interleaved(
        lambda: [render_frame(i) for i in indices],
        lambda: parallel_map(render_frame, indices, workers=workers))
    assert serial == pooled, "il pool deve produrre pixel identici al seriale"

    cache = FrameCache(max_ram_mb=profile.cache_ram_mb)
    for i, data in zip(indices, pooled):
        cache.put(hash_key("bench-scene", i, W, H), data)
    _, t_cache = timed(lambda: [cache.get(hash_key("bench-scene", i, W, H)) for i in indices])

    result = {
        "scene": {"width": W, "height": H, "frames": FRAMES,
                  "note": "sintetica numpy: warp sin/cos 5 iterazioni + 3 pass blur per frame"},
        "system_at_start": system_at_start,
        "workers_measured_thread_pool": workers,
        "workers_recommended_thread_pool_now": workers_recommended_thread,
        "workers_recommended_process_pool_now": workers_process,
        "rounds_interleaved": 5,
        "serial": {"seconds_min": round(t_serial, 3), "round_seconds": serial_rounds,
                   "render_fps": round(FRAMES / t_serial, 2)},
        "worker_pool": {"seconds_min": round(t_pool, 3), "round_seconds": pool_rounds,
                        "render_fps": round(FRAMES / t_pool, 2),
                        "speedup_min_vs_min": round(t_serial / t_pool, 2),
                        # Mediana dei rapporti appaiati per round: la stima
                        # onesta su VM condivisa con altri render in corso.
                        "speedup_paired_median": round(statistics.median(
                            [s / p for s, p in zip(serial_rounds, pool_rounds)]), 2),
                        "paired_speedups": [round(s / p, 2) for s, p in
                                            zip(serial_rounds, pool_rounds)]},
        "cache_hit_rerun": {"seconds": round(t_cache, 4),
                            "render_fps_equiv": round(FRAMES / max(t_cache, 1e-9), 1),
                            "speedup_vs_serial": round(t_serial / max(t_cache, 1e-9), 1),
                            "cache_stats": cache.stats()},
        "process_peak_rss_mb": rss_mb(),
        "simd": simd_info(),
        "software_gl": detect_software_gl(),
        "hardware_encode": detect_hardware_encode(),
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return result


if __name__ == "__main__":
    main()
