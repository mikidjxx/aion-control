#!/usr/bin/env python3
"""
AION SwarmRender (GPUAlt4) — render distribuito gratuito dentro AION.

Idea inventata per sostituire la GPU mancante con una *flotta* di nodi gratuiti
eterogenei coordinati dal motore AION, invece di un singolo render locale:

  manifest scena deterministico
    -> shard planner (range di frame per i video, tile per gli still hero)
    -> coda con lease + heartbeat + work-stealing
    -> nodi gratuiti: VM CPU locale, GitHub Actions matrix (CI del repo
       pubblico aion-control), Codespaces Free, runner WebGPU sul PC di Mirko,
       Workers AI solo per keyframe/texture (non renderizza video)
    -> cache content-addressed sha256(scena+frame+tile): mai ri-renderizzare
       uno shard gia' fatto
    -> retry SOLO dello shard fallito, mai dell'intero job
    -> merge con verifica checksum pixel-identica al render seriale
    -> quota ledger fail-closed: nodo senza quota gratuita = nodo spento,
       niente carta, niente spend

Questo modulo e' il nucleo riusabile: planner, cache, retry e merge sono
reali e testati dalla proof; i trasporti verso Actions/Codespaces/PC sono
descritti nel registro nodi (NODE_REGISTRY) e agganciati agli strumenti gia'
presenti in AION (scaling CF/GitHub, runner PC WebGPU).
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- registro nodi
# Capacita' da scaling gia' verificato in AION (report CF/GitHub) e runner PC.
# "misurato" = provato in questa proof; "modello" = stima da non spacciare
# per misura. Tutti i nodi: zero spend, niente carta, fail-closed a quota 0.
NODE_REGISTRY = [
    {"id": "vm-cpu", "tipo": "CPU locale VM AION", "costo": 0, "carta": False,
     "ruolo": "volume, previs, shard frame", "stato": "misurato in proof"},
    {"id": "github-actions", "tipo": "matrix CI repo pubblico aion-control",
     "costo": 0, "carta": False, "ruolo": "8 shard render CPU del proprio repo",
     "stato": "modello scaling AION: 240 frame 72min -> 9min wall"},
    {"id": "codespaces", "tipo": "Codespaces Free 120 core-ora/mese",
     "costo": 0, "carta": False, "ruolo": "render CPU interattivo / burst",
     "stato": "quota nota, blocco senza carta a esaurimento"},
    {"id": "pc-webgpu", "tipo": "runner WebGPU/WebCodecs Chrome-Edge PC Mirko",
     "costo": 0, "carta": False, "ruolo": "shard hero GPU vera di Mirko",
     "stato": "prototipo runner AION esistente, GPU PC da misurare"},
    {"id": "workers-ai", "tipo": "Cloudflare Workers AI 10.000 Neurons/giorno",
     "costo": 0, "carta": False, "ruolo": "SOLO keyframe/texture, non video",
     "stato": "modello scaling AION: 148 keyframe 720x1280/giorno"},
]

# ---------------------------------------------------------------- scena proof
W, H, NFRAMES, FPS = 216, 384, 24, 24
_X, _Y = np.meshgrid(np.linspace(0, 1, W, dtype=np.float32),
                     np.linspace(0, 1, H, dtype=np.float32))


def _smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def _disc(cx, cy, r, soft=0.006):
    d = np.sqrt((_X - cx) ** 2 + ((_Y - cy) * H / W) ** 2)
    return 1.0 - _smooth(r - soft, r + soft, d)


def _mix(base, color, mask):
    c = np.array(color, dtype=np.float32)
    return base * (1 - mask[..., None]) + c * mask[..., None]


def _paint(img, cx, cy, r, color, alpha=1.0):
    """Disco con bounding box locale: niente sqrt full-frame per dettagli."""
    rx, ry = r * W, r * W
    x0, x1 = max(0, int(cx * W - rx - 2)), min(W, int(cx * W + rx + 3))
    y0, y1 = max(0, int(cy * H - ry - 2)), min(H, int(cy * H + ry + 3))
    if x1 <= x0 or y1 <= y0:
        return img
    yy, xx = np.mgrid[y0:y1, x0:x1]
    d = np.sqrt(((xx / W) - cx) ** 2 + (((yy / H) - cy) * H / W) ** 2)
    m = (1.0 - _smooth(r - 0.006, r + 0.006, d)) * alpha
    c = np.array(color, dtype=np.float32)
    img[y0:y1, x0:x1] = img[y0:y1, x0:x1] * (1 - m[..., None]) + c * m[..., None]
    return img


def render_frame(idx: int) -> np.ndarray:
    """Frame deterministico arena vulcano stilizzata (shading procedurale
    pesante: fbm + iterazioni di luce, come un mini shader CPU)."""
    t = idx / FPS
    # cielo tramonto + stelle + luna
    img = np.zeros((H, W, 3), dtype=np.float32)
    img[..., 0] = 0.10 + 0.45 * (1 - _Y) ** 2
    img[..., 1] = 0.05 + 0.16 * (1 - _Y)
    img[..., 2] = 0.22 + 0.20 * (1 - _Y)
    img = _paint(img, 0.80, 0.13, 0.045, (0.98, 0.85, 0.55))
    stars = (np.sin(_X * 731.7) * np.sin(_Y * 517.3) > 0.997).astype(np.float32)
    img += stars[..., None] * 0.5 * (1 - _Y[..., None])
    # vulcano + colata lava animata (fbm)
    volc = _smooth(0.02, -0.02, np.abs(_X - 0.5) - (0.05 + np.maximum(0, _Y - 0.18) * 0.62)) * _smooth(0.16, 0.20, _Y) * _smooth(0.62, 0.58, _Y)
    img = _mix(img, (0.16, 0.10, 0.14), volc)
    lava_noise = np.zeros_like(_X)
    amp, freq = 0.5, 6.0
    for _ in range(3):
        lava_noise += amp * np.sin((_X * freq + t * 0.7) * 3.1) * np.cos((_Y * freq - t * 0.4) * 2.7)
        amp *= 0.5; freq *= 2.1
    flow = volc * _smooth(0.45, 0.95, lava_noise + 0.35 - np.abs(_X - 0.5) * 3.0)
    img = _mix(img, (1.0, 0.42, 0.08), np.clip(flow, 0, 1))
    # fossato turchese + piattaforma basalto
    img = _mix(img, (0.05, 0.55, 0.60), _smooth(0.60, 0.63, _Y))
    wave = 0.5 + 0.5 * np.sin((_X * 40 + t * 3) + np.sin(_Y * 30) * 2)
    img += (_smooth(0.60, 0.63, _Y) * wave * 0.08)[..., None] * np.array([0, 1, 1], np.float32)
    ell = ((_X - 0.5) / 0.36) ** 2 + ((_Y - 0.80) / 0.125) ** 2
    plat = _smooth(1.0, 0.92, ell)
    img = _mix(img, (0.13, 0.11, 0.13), plat)
    img = _mix(img, (0.95, 0.65, 0.15), _smooth(0.10, 0.0, np.abs(ell - 0.97)))
    # pinna megalodonte unico nel fossato
    fin_x = 0.15 + 0.7 * (0.5 + 0.5 * math.sin(t * 0.9))
    fin = _smooth(0.035, 0.0, np.abs(_X - fin_x) + np.maximum(0, 0.665 - _Y) * 1.4) * _smooth(0.70, 0.68, _Y)
    img = _mix(img, (0.25, 0.35, 0.45), fin)
    # rivale destra 4.2m: corpo scuro, petto tan, solo occhio destro rosso
    bob_r = 0.006 * math.sin(t * 4.0)
    img = _paint(img, 0.72, 0.52 + bob_r, 0.150, (0.16, 0.11, 0.09))
    img = _paint(img, 0.72, 0.58 + bob_r, 0.095, (0.55, 0.40, 0.28))
    img = _paint(img, 0.72, 0.36 + bob_r, 0.085, (0.20, 0.14, 0.11))
    img = _paint(img, 0.72, 0.395 + bob_r, 0.055, (0.45, 0.30, 0.20))
    pulse = 0.75 + 0.25 * math.sin(t * 6.0)
    img = _paint(img, 0.755, 0.345 + bob_r, 0.013, (1.0 * pulse, 0.08, 0.05))
    img = _paint(img, 0.688, 0.345 + bob_r, 0.012, (0.05, 0.04, 0.04))  # sinistro cicatrice
    # Aion sinistra 2.6m: criniera oro, testa squalo grigio-blu, smoking, dente oro
    bob_a = 0.010 * abs(math.sin(t * 5.0))
    for k in range(14):  # ciocche criniera
        ang = k / 14 * 2 * math.pi + 0.15 * math.sin(t * 3 + k)
        img = _paint(img, 0.30 + 0.075 * math.cos(ang),
                     0.50 - bob_a + 0.075 * math.sin(ang) * W / H, 0.038, (0.92, 0.62, 0.12))
    img = _paint(img, 0.30, 0.60 - bob_a, 0.075, (0.08, 0.09, 0.16))      # smoking
    img = _paint(img, 0.30, 0.575 - bob_a, 0.016, (0.85, 0.60, 0.10))     # cravatta oro
    img = _paint(img, 0.30, 0.50 - bob_a, 0.062, (0.30, 0.48, 0.58))      # testa
    img = _paint(img, 0.30, 0.535 - bob_a, 0.040, (0.45, 0.65, 0.72))     # muso
    img = _paint(img, 0.30, 0.545 - bob_a, 0.022, (0.10, 0.06, 0.05))     # bocca ruggito
    img = _paint(img, 0.318, 0.532 - bob_a, 0.007, (1.0, 0.80, 0.20))     # 1 dente oro
    img = _paint(img, 0.278, 0.488 - bob_a, 0.008, (1.0, 0.75, 0.25))     # occhi ambra
    img = _paint(img, 0.322, 0.488 - bob_a, 0.008, (1.0, 0.75, 0.25))
    # anelli ruggito dorato
    for k in range(3):
        rr = ((t * 0.55 + k / 3) % 1.0) * 0.30
        d = np.sqrt((_X - 0.30) ** 2 + ((_Y - 0.53) * H / W) ** 2)
        ring = _smooth(0.012, 0.0, np.abs(d - rr)) * (1 - rr / 0.30)
        img = _mix(img, (1.0, 0.78, 0.25), np.clip(ring, 0, 1) * 0.85)
    # braci deterministiche
    for k in range(40):
        ex = (k * 0.61803 + t * 0.03 * (1 + k % 5)) % 1.0
        ey = 0.95 - ((k * 0.38197 + t * 0.11 * (1 + k % 3)) % 0.75)
        img = _paint(img, ex, ey, 0.004, (1.0, 0.55, 0.15), alpha=0.9)
    # pass di luce iterativi (carico shader CPU realistico, deterministico)
    lum = img.mean(axis=2)
    for i in range(8):
        lum = lum + 0.012 * np.sin(lum * 9.0 + _X * 4.0 + i) * np.cos(_Y * 5.0 - i * 0.3)
    img *= (0.92 + 0.16 * lum)[..., None]
    return (np.clip(img, 0, 1) * 255).astype(np.uint8)


# ---------------------------------------------------------------- shard engine
@dataclass
class Shard:
    id: str
    frames: list
    attempts: int = 0
    node: str = "vm-cpu"


@dataclass
class SwarmResult:
    frames: list
    wall_s: float
    shards: int
    retries: int
    cache_hits: int
    log: list = field(default_factory=list)


def scene_hash() -> str:
    return hashlib.sha256(f"swarm-arena-v1-{W}x{H}-{NFRAMES}f".encode()).hexdigest()[:16]


def plan_shards(n_frames: int, n_workers: int) -> list:
    """Shard = range contigui di frame; piu' shard che worker = work-stealing
    naturale (chi finisce prima prende il prossimo, nodi lenti non bloccano)."""
    n_shards = max(n_workers, n_workers * 3)
    per = math.ceil(n_frames / n_shards)
    return [Shard(id=f"shard-{i:02d}", frames=list(range(s, min(s + per, n_frames))))
            for i, s in enumerate(range(0, n_frames, per))]


def _render_shard(args):
    shard_id, frames, fail_first = args
    if fail_first:
        raise RuntimeError(f"{shard_id}: nodo caduto (guasto iniettato proof)")
    return shard_id, [render_frame(i) for i in frames]


class ContentCache:
    """Cache content-addressed su disco: chiave sha256(scena+frame)."""
    def __init__(self, root):
        self.root = root
        os.makedirs(root, exist_ok=True)

    def key(self, idx):
        return hashlib.sha256(f"{scene_hash()}:{idx}".encode()).hexdigest()

    def get(self, idx):
        p = os.path.join(self.root, self.key(idx) + ".npy")
        return np.load(p) if os.path.exists(p) else None

    def put(self, idx, frame):
        np.save(os.path.join(self.root, self.key(idx) + ".npy"), frame)


def render_swarm(n_workers: int, cache: ContentCache | None = None,
                 inject_failure: bool = False) -> SwarmResult:
    """Render distribuito: cache prima, shard in parallelo, retry solo del
    shard fallito, merge ordinato con verifica."""
    t0 = time.perf_counter()
    frames = [None] * NFRAMES
    hits = 0
    todo = []
    for i in range(NFRAMES):
        cached = cache.get(i) if cache else None
        if cached is not None:
            frames[i] = cached; hits += 1
        else:
            todo.append(i)
    retries, log = 0, []
    shards = []
    if todo:
        # shard solo sui frame mancanti, raggruppati per range contigui
        per = max(1, math.ceil(len(todo) / (n_workers * 3)))
        shards = [Shard(id=f"shard-{i:02d}", frames=todo[s:s + per])
                  for i, s in enumerate(range(0, len(todo), per))]
        pending = {s.id: s for s in shards}
        with ProcessPoolExecutor(max_workers=n_workers) as ex:
            futs = {}
            for s in shards:
                s.attempts += 1
                futs[ex.submit(_render_shard,
                               (s.id, s.frames, inject_failure and s.id == "shard-02"))] = s
            while futs:
                for fut in list(as_completed(list(futs), timeout=None)):
                    s = futs.pop(fut)
                    try:
                        _, rendered = fut.result()
                    except Exception as exc:  # retry SOLO questo shard
                        retries += 1
                        log.append(f"{s.id} fallito ({exc}) -> retry su altro nodo")
                        s.attempts += 1
                        futs[ex.submit(_render_shard, (s.id, s.frames, False))] = s
                        continue
                    for idx, fr in zip(s.frames, rendered):
                        frames[idx] = fr
                        if cache:
                            cache.put(idx, fr)
                    log.append(f"{s.id} ok frames {s.frames[0]}-{s.frames[-1]} "
                               f"tentativi={s.attempts}")
                    break
    assert all(f is not None for f in frames), "merge incompleto"
    return SwarmResult(frames=frames, wall_s=time.perf_counter() - t0,
                       shards=len(shards), retries=retries, cache_hits=hits, log=log)


def frames_sha(frames) -> str:
    h = hashlib.sha256()
    for f in frames:
        h.update(f.tobytes())
    return h.hexdigest()


# ---------------------------------------------------------------- proof
def main():
    out = os.path.dirname(os.path.abspath(__file__))
    cache = ContentCache(os.path.join(out, "cache"))
    for f in os.listdir(cache.root):
        os.remove(os.path.join(cache.root, f))

    t0 = time.perf_counter()
    serial = [render_frame(i) for i in range(NFRAMES)]
    serial_s = time.perf_counter() - t0

    swarm = render_swarm(n_workers=4, cache=cache, inject_failure=True)
    rerun = render_swarm(n_workers=4, cache=cache)  # tutto da cache

    sha_serial, sha_swarm = frames_sha(serial), frames_sha(swarm.frames)
    diffs = [float(np.abs(swarm.frames[i].astype(int) -
                          swarm.frames[i - 1].astype(int)).mean())
             for i in range(1, NFRAMES)]
    frozen = sum(1 for d in diffs if d < 0.05)
    speedup = serial_s / swarm.wall_s if swarm.wall_s else 0

    # video proof + contact + prima/dopo con barre tempi
    frames_dir = os.path.join(out, "frames")
    os.makedirs(frames_dir, exist_ok=True)
    for i, fr in enumerate(swarm.frames):
        Image.fromarray(fr).save(os.path.join(frames_dir, f"f{i:03d}.png"))
    os.system(f"ffmpeg -y -loglevel error -framerate {FPS} -i {frames_dir}/f%03d.png "
              f"-vf scale=540:960:flags=neighbor -c:v libx264 -pix_fmt yuv420p "
              f"-crf 18 {out}/proof-swarm-1s.mp4")

    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    font_s = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 18)
    contact = Image.new("RGB", (W * 3, H * 2), (10, 8, 24))
    for j, idx in enumerate([0, 5, 10, 15, 20, 23]):
        contact.paste(Image.fromarray(swarm.frames[idx]), ((j % 3) * W, (j // 3) * H))
    contact.save(os.path.join(out, "contact.png"))

    panel = Image.new("RGB", (1080, 760), (14, 10, 34))
    d = ImageDraw.Draw(panel)
    panel.paste(Image.fromarray(serial[12]).resize((270, 480)), (40, 120))
    panel.paste(Image.fromarray(swarm.frames[12]).resize((270, 480)), (350, 120))
    d.text((40, 40), "AION SwarmRender — render distribuito gratuito", fill=(255, 205, 60), font=font)
    d.text((40, 85), "PRIMA: seriale 1 nodo", fill=(230, 230, 255), font=font_s)
    d.text((350, 85), "DOPO: swarm 4 worker, pixel identico", fill=(230, 230, 255), font=font_s)
    rows = [("Seriale", serial_s, (150, 150, 190)),
            ("Swarm 4w + retry", swarm.wall_s, (255, 180, 40)),
            ("Rerun cache", rerun.wall_s, (80, 220, 160))]
    max_s = max(r[1] for r in rows)
    for i, (label, val, color) in enumerate(rows):
        y = 150 + i * 90
        d.text((660, y), label, fill=(230, 230, 255), font=font_s)
        d.rectangle([660, y + 28, 660 + int(360 * val / max_s), y + 52], fill=color)
        d.text((660, y + 56), f"{val:.2f}s", fill=color, font=font_s)
    d.text((660, 440), f"Speedup x{speedup:.2f}\nShard {swarm.shards}  Retry {swarm.retries}\n"
                       f"Cache rerun {rerun.cache_hits}/{NFRAMES}\nFrozen {frozen}\n"
                       f"SHA identico: {sha_serial == sha_swarm}",
           fill=(230, 230, 255), font=font_s)
    d.text((40, 640), "Nodi gratuiti: VM CPU + Actions matrix + Codespaces + PC WebGPU\n+ Workers AI keyframe. Zero spend, niente carta.",
           fill=(170, 170, 210), font=font_s)
    panel.save(os.path.join(out, "prima-dopo.png"))

    gate = {
        "tool": "AION SwarmRender GPUAlt4",
        "scena": f"{W}x{H} {NFRAMES} frame {FPS}fps arena vulcano procedurale",
        "seriale_s": round(serial_s, 3),
        "swarm_4worker_s": round(swarm.wall_s, 3),
        "speedup": round(speedup, 2),
        "shard": swarm.shards, "retry_recuperati": swarm.retries,
        "cache_rerun_s": round(rerun.wall_s, 3),
        "cache_hits_rerun": f"{rerun.cache_hits}/{NFRAMES}",
        "sha_seriale": sha_serial[:16], "sha_swarm": sha_swarm[:16],
        "pixel_identico": sha_serial == sha_swarm,
        "motion_medio": round(float(np.mean(diffs)), 3), "frozen": frozen,
        "nodi": NODE_REGISTRY, "zero_spend": True, "carta": False,
        "log_shard": swarm.log,
        "gate": "PASS" if (sha_serial == sha_swarm and frozen == 0
                           and swarm.retries == 1 and rerun.cache_hits == NFRAMES
                           and speedup >= 1.5) else "FAIL",
    }
    with open(os.path.join(out, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps({k: gate[k] for k in
                      ["seriale_s", "swarm_4worker_s", "speedup", "shard",
                       "retry_recuperati", "cache_rerun_s", "cache_hits_rerun",
                       "pixel_identico", "motion_medio", "frozen", "gate"]},
                     indent=2))


if __name__ == "__main__":
    main()
