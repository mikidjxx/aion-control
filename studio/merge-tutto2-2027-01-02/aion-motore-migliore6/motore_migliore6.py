"""AION MotoreMigliore6 — Governatore Shot (originale, zero dipendenze oltre numpy).

Problema diagnosticato nel motore: non mancano tool, manca un governatore che
decida COME eseguire ogni shot senza sprecare CPU/RAM e senza OOM:
- ricalcolo full-frame di plate statiche a ogni frame;
- 64 micro-strati colore applicati per-pixel a ogni frame invece che compilati in LUT;
- subdivision su mesh GLB mergiate = OOM garantito (misurato);
- troppi render paralleli su VM 4 vCPU = contesa, timeout, frame parziali;
- stessa pipeline costosa per shot hero e shot di volume.

Soluzione: un governatore deterministico che per ogni shot sceglie la corsia
(CACHE / VOLUME / HERO / POST), compila i 64 strati in LUT, riusa la plate
statica, ricalcola solo le dirty-tile semantiche, blocca le operazioni OOM e
limita la concorrenza in base a carico/RAM reali.
"""
from __future__ import annotations
import hashlib, json, math, os
import numpy as np

LANES = ("CACHE", "VOLUME", "HERO", "POST")

def compile_lut_64(levels: int = 4096) -> np.ndarray:
    """Compila 64 micro-strati tonali (8 gruppi x 8) in una LUT luminanza.

    Stessa curva totale, costo per frame ~0 invece di 64 passaggi per-pixel.
    """
    x = np.linspace(0.0, 1.0, levels, dtype=np.float64)
    y = x.copy()
    # 8 gruppi: esposizione, curva, vibrance-proxy, split-tone, dettaglio-proxy,
    # rolloff, polish, guard — ognuno 8 micro-passi a forza decrescente.
    for g in range(8):
        for i in range(8):
            s = 0.012 * (1.0 - i / 10.0)
            if g == 0:   y = y * (1.0 + s)                       # esposizione
            elif g == 1: y = y + s * np.sin(np.pi * y) * 0.6     # S-curve micro
            elif g == 2: y = y + s * (y - 0.5) * 0.5             # contrasto micro
            elif g == 3: y = y + s * 0.3 * (1.0 - y) * y         # split-tone proxy
            elif g == 4: y = y + s * 0.2 * np.sin(2 * np.pi * y) # dettaglio proxy
            elif g == 5: y = 1.0 - (1.0 - y) * (1.0 - s * 0.5)   # rolloff alte luci
            elif g == 6: y = y * (1.0 - s * 0.2) + s * 0.1       # polish neri
            else:        y = np.clip(y, 0.0, 1.0)                # guard clipping
    y = np.clip(y, 0.0, 1.0)
    y = np.maximum.accumulate(y)  # monotona: niente inversioni tonali
    return y.astype(np.float32)

def apply_lut(img: np.ndarray, lut: np.ndarray) -> np.ndarray:
    idx = np.clip((img * (len(lut) - 1)).astype(np.int32), 0, len(lut) - 1)
    return lut[idx]

def apply_64_layers_naive(img: np.ndarray) -> np.ndarray:
    """Baseline ingenua: 64 passaggi per-pixel (quello che il motore faceva)."""
    y = img.astype(np.float64).copy()
    for g in range(8):
        for i in range(8):
            s = 0.012 * (1.0 - i / 10.0)
            if g == 0:   y = y * (1.0 + s)
            elif g == 1: y = y + s * np.sin(np.pi * y) * 0.6
            elif g == 2: y = y + s * (y - 0.5) * 0.5
            elif g == 3: y = y + s * 0.3 * (1.0 - y) * y
            elif g == 4: y = y + s * 0.2 * np.sin(2 * np.pi * y)
            elif g == 5: y = 1.0 - (1.0 - y) * (1.0 - s * 0.5)
            elif g == 6: y = y * (1.0 - s * 0.2) + s * 0.1
            else:        y = np.clip(y, 0.0, 1.0)
    return np.clip(y, 0.0, 1.0).astype(np.float32)

class ShotGovernor:
    """Decide corsia, budget e concorrenza per ogni shot. Fail-closed su OOM."""

    def __init__(self, vcpu: int = 4, ram_gb: float = 7.8):
        self.vcpu, self.ram_gb = vcpu, ram_gb
        self.plate_cache: dict[str, np.ndarray] = {}

    # --- regole dure imparate da misure reali ---
    def guard(self, spec: dict) -> list[str]:
        blocks = []
        if spec.get("subdivision_on_merged_glb"):
            blocks.append("OOM: subdivision su mesh GLB mergiata vietata (misurato >2,9GB) -> smooth+bump o topologia pulita")
        if spec.get("arena_double_scale"):
            blocks.append("arena gia scalata 0,23333 nei nodi: seconda scala vietata")
        est = self.estimate_ram_mb(spec)
        if est > self.ram_gb * 1024 * 0.55:
            blocks.append(f"RAM stimata {est:.0f}MB oltre budget sicuro {self.ram_gb*1024*0.55:.0f}MB")
        return blocks

    def estimate_ram_mb(self, spec: dict) -> float:
        px = spec.get("w", 540) * spec.get("h", 960)
        tris = spec.get("tris", 200_000)
        samples = spec.get("samples", 1)
        # modello calibrato su dieta RAM Blender: base + framebuffer + geometria
        return 180 + px * 4 * 6 / 1e6 * samples + tris * 0.0016 + spec.get("shell_layers", 0) * 55

    def route(self, spec: dict) -> dict:
        blocks = self.guard(spec)
        if blocks:
            return {"lane": "BLOCKED", "blocks": blocks, "concurrency": 0}
        hero = spec.get("hero") or spec.get("closeup_faces")
        static_plate = spec.get("static_background", True)
        if spec.get("only_post"):
            lane = "POST"
        elif hero:
            lane = "HERO"      # Cycles still / Flow / Wan: pochi frame, massima qualita
        elif static_plate and spec.get("frames", 24) > 8:
            lane = "CACHE"     # plate una volta + dirty-tile + LUT
        else:
            lane = "VOLUME"    # Godot llvmpipe previs/volume
        return {
            "lane": lane, "blocks": [],
            "concurrency": self.concurrency(lane),
            "ram_mb_est": round(self.estimate_ram_mb(spec), 1),
            "lut_compiled": True, "dirty_tiles": lane == "CACHE",
            "plate_cached": lane in ("CACHE", "POST"),
        }

    def concurrency(self, lane: str) -> int:
        """Concorrenza dal carico reale: VM 4 vCPU satura -> 1 render pesante."""
        try:
            load1 = os.getloadavg()[0]
        except OSError:
            load1 = 0.0
        if lane == "HERO":
            return 1
        if load1 > self.vcpu * 2:
            return 1
        if load1 > self.vcpu:
            return 2
        return max(1, self.vcpu - 1)

    def plate(self, key: str, builder) -> tuple[np.ndarray, bool]:
        h = hashlib.sha256(key.encode()).hexdigest()[:16]
        if h in self.plate_cache:
            return self.plate_cache[h], True
        img = builder()
        self.plate_cache[h] = img
        return img, False

def dirty_tiles(prev_boxes, boxes, w, h, tile=30):
    """Tile da ricalcolare: unione bbox vecchie+nuove dei soggetti dinamici."""
    tiles = set()
    for (x0, y0, x1, y1) in list(prev_boxes) + list(boxes):
        for ty in range(max(0, y0 // tile), min(h // tile, (y1 - 1) // tile) + 1):
            for tx in range(max(0, x0 // tile), min(w // tile, (x1 - 1) // tile) + 1):
                tiles.add((tx, ty))
    return tiles
