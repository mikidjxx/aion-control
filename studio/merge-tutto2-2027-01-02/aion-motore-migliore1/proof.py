"""Proof MotoreMigliore1: Shot Compiler kernel vs baseline ricalcola-tutto.

Stessa pipeline, stessi pixel: la differenza e' solo COME il motore la esegue.
Baseline: cache azzerata a ogni frame (come le proof sparse di oggi).
Kernel: nodi statici calcolati 1 volta, per frame solo il nodo dinamico;
gate proxy fail-fast; dirty propagation; checkpoint/resume.
"""
import json
import os
import subprocess
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from motore_kernel import EngineKernel, Node, gate

HERE = os.path.dirname(os.path.abspath(__file__))
PLATE_SRC = os.path.expanduser(
    "~/workspace/your_files/aion-dettagli-grafica2/prima-dopo.png")
W, H, FRAMES = 270, 480, 24


# --- nodi della pipeline (operazioni reali su immagine) ----------------------
def nodo_plate() -> np.ndarray:
    img = Image.open(PLATE_SRC).convert("RGB")
    w, h = img.size
    img = img.crop((w // 2, 0, w, h)).resize((W, H), Image.LANCZOS)  # meta' "dopo"
    return np.asarray(img).astype(np.float32) / 255.0


def _blur(img: np.ndarray, radius: float) -> np.ndarray:
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    return np.asarray(pil.filter(ImageFilter.GaussianBlur(radius))).astype(np.float32) / 255.0


def nodo_grade(img: np.ndarray, saturazione: float = 1.15) -> np.ndarray:
    gray = img.mean(axis=2, keepdims=True)
    out = gray + (img - gray) * saturazione
    out = np.clip(out, 0, 1) ** 0.96  # curva tonale leggera
    return out.astype(np.float32)


def nodo_detail(img: np.ndarray, amount: float = 0.85) -> np.ndarray:
    return np.clip(img + (img - _blur(img, 2.0)) * amount, 0, 1).astype(np.float32)


_VIGNETTE = None


def nodo_finish(img: np.ndarray, glow: float = 0.25, shift: int = 0) -> np.ndarray:
    """Nodo dinamico per frame: glow emissivo + vignetta + micro-shift camera."""
    global _VIGNETTE
    if _VIGNETTE is None:
        yy, xx = np.mgrid[0:H, 0:W]
        r2 = ((xx - W / 2) / (W / 2)) ** 2 + ((yy - H / 2) / (H / 2)) ** 2
        _VIGNETTE = (1.0 - 0.28 * np.clip(r2 - 0.35, 0, 1)).astype(np.float32)[..., None]
    bright = np.clip(img - 0.72, 0, 1) * 3.0
    out = img + _blur(bright, 6.0) * glow
    out = np.clip(out * _VIGNETTE, 0, 1)
    if shift:
        out = np.roll(out, shift, axis=1)
    return out.astype(np.float32)


def costruisci_kernel() -> EngineKernel:
    k = EngineKernel(budget=100.0)
    k.add(Node("plate", nodo_plate, static=True, cost=10))
    k.add(Node("grade", nodo_grade, inputs=("plate",),
               params={"saturazione": 1.15}, static=True, cost=6))
    k.add(Node("detail", nodo_detail, inputs=("grade",),
               params={"amount": 0.85}, static=True, cost=8))
    k.add(Node("finish", nodo_finish, inputs=("detail",),
               params={"glow": 0.25, "shift": 0}, static=False, cost=5))
    return k


def frame_params(t: int) -> dict:
    return {"glow": round(0.25 + 0.20 * np.sin(t / FRAMES * 2 * np.pi), 4),
            "shift": int(round(3 * np.sin(t / FRAMES * 2 * np.pi)))}


def main() -> None:
    risultati = {}

    # 1) GATE PROXY FAIL-FAST: pipeline a 1/4 risoluzione prima del pieno.
    plate = nodo_plate()
    proxy = np.asarray(Image.fromarray((plate * 255).astype(np.uint8))
                       .resize((W // 4, H // 4), Image.LANCZOS)).astype(np.float32) / 255.0
    g_proxy = gate(nodo_detail(nodo_grade(proxy)))
    # variante debole (desaturata): deve bocciare al proxy, senza render pieno
    debole = nodo_grade(proxy, saturazione=0.25)
    g_debole = gate(debole)
    risultati["gate_proxy"] = {"forte": g_proxy, "debole_bocciata_al_proxy": g_debole}

    # 2) BASELINE: ricalcola tutto a ogni frame (cache azzerata).
    t0 = time.perf_counter()
    frames_base = []
    eseguiti_base = 0
    for t in range(FRAMES):
        k = costruisci_kernel()
        k.nodes["finish"].params = frame_params(t)
        frames_base.append(k.run("finish"))
        eseguiti_base += k.stats["executed"]
    tempo_base = time.perf_counter() - t0

    # 3) KERNEL: statici 1 volta, per frame solo il nodo dinamico.
    kernel = costruisci_kernel()
    t0 = time.perf_counter()
    frames_kernel = []
    for t in range(FRAMES):
        kernel.nodes["finish"].params = frame_params(t)
        frames_kernel.append(kernel.run("finish"))
    tempo_kernel = time.perf_counter() - t0
    stats_kernel = dict(kernel.stats)

    diff_max = float(max(np.abs(a - b).max() for a, b in zip(frames_base, frames_kernel)))
    motion = float(np.mean([np.abs(frames_kernel[i + 1] - frames_kernel[i]).mean() * 255
                            for i in range(FRAMES - 1)]))
    frozen = int(sum(1 for i in range(FRAMES - 1)
                     if np.abs(frames_kernel[i + 1] - frames_kernel[i]).mean() * 255 < 0.05))
    g_finale = gate(frames_kernel[FRAMES // 2])

    # 4) DIRTY PROPAGATION: cambio 1 parametro a monte / a valle.
    kernel.reset_stats()
    kernel.nodes["grade"].params = {"saturazione": 1.25}
    kernel.run("finish")
    dirty_monte = list(kernel.stats["executed_names"])
    kernel.reset_stats()
    kernel.nodes["finish"].params = {"glow": 0.4, "shift": 1}
    kernel.run("finish")
    dirty_valle = list(kernel.stats["executed_names"])

    # 5) CHECKPOINT / RESUME: riavvio senza ricalcolare gli statici.
    manifest = os.path.join(HERE, "checkpoint-manifest.json")
    cache_npz = "/tmp/aion-motore-migliore1-cache.npz"
    kernel.save_checkpoint(manifest, cache_npz)
    k2 = costruisci_kernel()
    k2.nodes["grade"].params = {"saturazione": 1.25}
    ripristinati = k2.load_checkpoint(cache_npz)
    k2.nodes["finish"].params = {"glow": 0.4, "shift": 1}
    out_resume = k2.run("finish")
    eseguiti_resume = list(k2.stats["executed_names"])

    risultati.update({
        "frame": FRAMES, "risoluzione": f"{W}x{H}",
        "baseline": {"tempo_s": round(tempo_base, 3), "nodi_eseguiti": eseguiti_base},
        "kernel": {"tempo_s": round(tempo_kernel, 3),
                   "nodi_eseguiti": stats_kernel["executed"],
                   "nodi_da_cache": stats_kernel["cached"],
                   "costo_pagato": stats_kernel["cost_paid"],
                   "costo_risparmiato": stats_kernel["cost_saved"]},
        "speedup": round(tempo_base / max(tempo_kernel, 1e-9), 2),
        "diff_pixel_max_baseline_vs_kernel": diff_max,
        "motion_medio": round(motion, 3), "frame_congelati": frozen,
        "gate_frame_finale": g_finale,
        "dirty_cambio_grade": dirty_monte,
        "dirty_cambio_finish": dirty_valle,
        "resume": {"nodi_statici_ripristinati": ripristinati,
                   "nodi_eseguiti_dopo_resume": eseguiti_resume},
    })
    risultati["gate_pass"] = bool(
        g_proxy["pass"] and not g_debole["pass"] and diff_max == 0.0
        and frozen == 0 and dirty_monte == ["grade", "detail", "finish"]
        and dirty_valle == ["finish"] and eseguiti_resume == ["finish"]
        and risultati["speedup"] > 1.5)

    with open(os.path.join(HERE, "gate.json"), "w", encoding="utf-8") as f:
        json.dump(risultati, f, indent=1, ensure_ascii=False)
    print(json.dumps(risultati, indent=1, ensure_ascii=False))

    # prima/dopo: baseline frame vs kernel frame (identici) + pannello numeri
    a = Image.fromarray((frames_base[12] * 255).astype(np.uint8)).resize((270, 480))
    b = Image.fromarray((frames_kernel[12] * 255).astype(np.uint8)).resize((270, 480))
    canvas = Image.new("RGB", (560, 560), (16, 14, 32))
    canvas.paste(a, (5, 40)); canvas.paste(b, (285, 40))
    d = ImageDraw.Draw(canvas)
    d.text((10, 12), "PRIMA baseline ricalcola tutto", fill=(255, 220, 120))
    d.text((290, 12), "DOPO kernel Shot Compiler", fill=(140, 255, 190))
    d.text((10, 528),
           f"speedup {risultati['speedup']}x  nodi {eseguiti_base}->{stats_kernel['executed']}"
           f"  diff pixel {diff_max}  frozen {frozen}",
           fill=(235, 235, 245))
    canvas.save(os.path.join(HERE, "prima-dopo.png"))

    # proof video 1s dai frame kernel (upscale dichiarato 270x480 -> 540x960)
    raw = b"".join((np.clip(fr, 0, 1) * 255).astype(np.uint8).tobytes()
                   for fr in frames_kernel)
    subprocess.run(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", "24", "-i", "-",
         "-vf", "scale=540:960:flags=lanczos", "-c:v", "libx264",
         "-pix_fmt", "yuv420p", "-crf", "20",
         os.path.join(HERE, "proof-1s.mp4")],
        input=raw, check=True, capture_output=True)


if __name__ == "__main__":
    main()
