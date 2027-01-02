"""AION AnimeTech1 — tecnologie anime ricostruite originalmente dentro AION.

Nessun codice copiato da software proprietari o open source: meccanismi di
produzione anime (cel shading, inchiostro, screentone, speed lines, smear,
impact frame, timing on-twos, multiplane, satsuei glow) reimplementati da
zero con numpy/PIL, CPU, zero GPU, zero spend.

Software di riferimento studiati solo per licenza/ruolo nel registro:
OpenToonz (BSD-3), Tahoma2D (BSD-3), Blender Grease Pencil (GPL),
Krita (GPL-3), Synfig (GPL-3), Pencil2D (GPL-2). I GPL restano processi
esterni separati se mai usati; qui dentro AION gira solo codice originale.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- util
def _f(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("RGB")).astype(np.float32) / 255.0

def _img(a: np.ndarray) -> Image.Image:
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

_GRID_CACHE = {}
def _grid(h: int, w: int):
    if (h, w) not in _GRID_CACHE:
        _GRID_CACHE[(h, w)] = np.mgrid[0:h, 0:w]
    return _GRID_CACHE[(h, w)]

def luminance(a: np.ndarray) -> np.ndarray:
    return a @ np.array([0.2126, 0.7152, 0.0722], np.float32)

def _dilate(mask: np.ndarray, r: int = 1) -> np.ndarray:
    out = mask.copy()
    for dy in range(-r, r + 1):
        for dx in range(-r, r + 1):
            out |= np.roll(np.roll(mask, dy, 0), dx, 1)
    return out

# ------------------------------------------------- 1. cel shading a toni
def cel_shade(img: Image.Image, tones: int = 3, shadow_boost: float = 0.82,
              highlight_boost: float = 1.10) -> Image.Image:
    """1-shadow / 2-shadow cel: luminanza quantizzata a bande dure,
    tinta preservata (niente gradiente airbrush sulle superfici)."""
    a = _f(img)
    lum = luminance(a)
    edges = np.linspace(0, 1, tones + 1)[1:-1]
    band = np.digitize(lum, edges)                      # 0..tones-1
    centers = (np.arange(tones) + 0.5) / tones
    target = centers[band]
    # miscela: 70% banda cel + 30% luminanza originale (volume leggibile)
    new_lum = 0.55 * target + 0.45 * lum
    factor = np.where(lum > 1e-4, new_lum / np.maximum(lum, 1e-4), 1.0)
    factor = np.clip(factor, shadow_boost, highlight_boost * 1.6)
    return _img(a * factor[..., None])

# ------------------------------------------------- 2. inchiostro / line art
def ink_lines(img: Image.Image, threshold: float = 0.23, boil_seed: int = 0,
              ink=(0.08, 0.05, 0.10), strength: float = 0.78) -> tuple[Image.Image, float]:
    """Linea d'inchiostro da gradiente Sobel; boil_seed varia soglia/spessore
    di 1px tra disegni (line boil controllato, non flicker casuale)."""
    rng = np.random.default_rng(boil_seed)
    a = _f(img)
    lum = luminance(a)
    gx = np.zeros_like(lum); gy = np.zeros_like(lum)
    gx[:, 1:-1] = lum[:, 2:] - lum[:, :-2]
    gy[1:-1, :] = lum[2:, :] - lum[:-2, :]
    grad = np.hypot(gx, gy)
    thr = threshold * float(rng.uniform(0.92, 1.08))
    mask = grad > thr
    if boil_seed % 2 == 1:
        mask = _dilate(mask, 1) & (grad > thr * 0.55)
    ink_arr = np.array(ink, np.float32)
    out = a.copy()
    out[mask] = out[mask] * (1 - strength) + ink_arr * strength
    return _img(out), float(mask.mean())

# ------------------------------------------------- 3. screentone manga
def screentone(img: Image.Image, cell: int = 9, lum_max: float = 0.34,
               strength: float = 0.22) -> Image.Image:
    """Retino a punti nelle ombre (screentone), densita' dalla luminanza."""
    a = _f(img)
    h, w = a.shape[:2]
    yy, xx = _grid(h, w)
    # griglia ruotata 15 gradi circa via coordinate oblique
    u = (xx + 0.27 * yy) % cell
    v = (yy - 0.27 * xx) % cell
    dist = np.hypot(u - cell / 2, v - cell / 2)
    lum = luminance(a)
    radius = np.clip((lum_max - lum) / max(lum_max, 1e-4), 0, 1) * cell * 0.34
    dots = (dist < radius) & (lum < lum_max)
    out = a.copy()
    out[dots] *= (1 - strength)
    return _img(out)

# ------------------------------------------------- 4. rim light satsuei
def satsuei_glow(img: Image.Image, radius: int = 6, strength: float = 0.35,
                 warm=(1.0, 0.85, 0.55)) -> Image.Image:
    """Compositing fotografico anime: alone caldo sulle alte luci (halation)."""
    a = _f(img)
    lum = luminance(a)
    bright = np.clip((lum - 0.55) / 0.45, 0, 1)[..., None] * a
    glow = np.asarray(_img(bright).filter(ImageFilter.GaussianBlur(radius)),
                      np.float32) / 255.0
    tint = np.array(warm, np.float32)
    out = 1 - (1 - a) * (1 - glow * tint * strength)   # screen blend
    return _img(out)

# ------------------------------------------------- 5. speed lines
def speed_lines(img: Image.Image, center=(0.5, 0.42), count: int = 90,
                seed: int = 7, strength: float = 0.55,
                color=(1.0, 0.97, 0.90)) -> tuple[Image.Image, float]:
    """Linee di velocita' radiali sullo sfondo, soggetto nitido al centro."""
    a = _f(img)
    h, w = a.shape[:2]
    rng = np.random.default_rng(seed)
    yy, xx = [g.astype(np.float32) for g in _grid(h, w)]
    cx, cy = center[0] * w, center[1] * h
    dx, dy = xx - cx, yy - cy
    r = np.hypot(dx, dy) / max(w, h)
    ang = np.arctan2(dy, dx)
    lines = np.zeros((h, w), bool)
    for _ in range(count):
        a0 = rng.uniform(-math.pi, math.pi)
        width = rng.uniform(0.0015, 0.005)
        r0, r1 = rng.uniform(0.30, 0.48), rng.uniform(0.62, 0.95)
        d = np.abs((ang - a0 + math.pi) % (2 * math.pi) - math.pi)
        lines |= (d < width) & (r > r0) & (r < r1)
    out = a.copy()
    col = np.array(color, np.float32)
    out[lines] = out[lines] * (1 - strength) + col * strength
    return _img(out), float(lines.mean())

# ------------------------------------------------- 6. smear frame (obake)
def smear_frame(img: Image.Image, velocity_px: int = 26, ghosts: int = 5) -> Image.Image:
    """Smear direzionale: copie allungate lungo il moto, niente motion blur
    fotografico. Usare 1-2 frame al picco di velocita'."""
    a = _f(img)
    acc = a.copy(); wsum = 1.0
    for i in range(1, ghosts + 1):
        shift = int(velocity_px * i / ghosts)
        weight = 0.55 / i
        acc += np.roll(a, -shift, axis=1) * weight
        acc += np.roll(a, shift // 2, axis=1) * weight * 0.5
        wsum += weight * 1.5
    return _img(acc / wsum)

# ------------------------------------------------- 7. impact frame
def impact_frame(img: Image.Image, seed: int = 3) -> Image.Image:
    """Impact frame monocromatico alto contrasto (1-2 frame al contatto)."""
    a = _f(img)
    lum = luminance(a)
    mono = np.where(lum > 0.45, 0.96, 0.05).astype(np.float32)
    out = np.repeat(mono[..., None], 3, axis=2)
    out[..., 0] = np.clip(out[..., 0] * 1.04, 0, 1)   # bianco caldo
    out[..., 2] *= 0.92
    im, _ = speed_lines(_img(out), count=130, seed=seed, strength=0.9,
                        color=(0.05, 0.04, 0.08))
    return im

# ------------------------------------------------- 8. timing / x-sheet
def xsheet(beats: list[tuple[str, int, int]], fps: int = 24) -> list[dict]:
    """X-sheet anime: beat (nome, frame_inizio, hold) con modulazione
    ones/twos/threes. Ritorna piano disegni unici -> frame esposti."""
    plan = []
    for name, start, hold in beats:
        plan.append({"beat": name, "start_frame": start, "hold": hold,
                     "drawings_per_sec": fps // hold,
                     "mode": {1: "ones", 2: "twos", 3: "threes",
                              4: "fours"}.get(hold, f"hold{hold}")})
    return plan

def drawing_index(frame: int, hold: int) -> int:
    """Indice disegno unico per timing limited (on-twos = hold 2)."""
    return frame // max(hold, 1)

# ------------------------------------------------- 9. multiplane camera
def multiplane(layers: list[tuple[Image.Image, float]], camera_x: float,
               size: tuple[int, int]) -> Image.Image:
    """Camera multiplane: strati con parallasse 1/Z (depth piccolo = vicino,
    si muove di piu'). Layer RGBA dal fondo al primo piano."""
    w, h = size
    canvas = Image.new("RGBA", size, (0, 0, 0, 255))
    for layer, depth in layers:
        shift = int(camera_x * 60.0 / max(depth, 0.1))
        canvas.alpha_composite(layer.convert("RGBA"), (shift, 0))
    return canvas.convert("RGB")

# ------------------------------------------------- pipeline completa
def anime_pipeline(img: Image.Image, boil_seed: int = 0,
                   speed: float = 0.0, impact: bool = False,
                   smear_px: int = 0) -> tuple[Image.Image, dict]:
    """Cel -> screentone -> ink -> satsuei (+ speed/smear/impact al picco)."""
    if impact:
        return impact_frame(img, seed=boil_seed), {"impact": True, "ink_coverage": 0.0,
                                                   "speedline_coverage": 0.0}
    out = cel_shade(img, tones=3)
    out = screentone(out)
    out, ink_cov = ink_lines(out, boil_seed=boil_seed)
    out = satsuei_glow(out)
    speed_cov = 0.0
    if speed > 0:
        out, speed_cov = speed_lines(out, count=int(40 + 90 * speed),
                                     seed=100 + boil_seed,
                                     strength=0.25 + 0.4 * speed)
    if smear_px > 0:
        out = smear_frame(out, velocity_px=smear_px)
    # finitura compositing: inchiostro nitido (unsharp protetto)
    out = out.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=2))
    return out, {"impact": False, "ink_coverage": ink_cov,
                 "speedline_coverage": speed_cov}
