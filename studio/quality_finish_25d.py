"""Finitura qualita' dipinta Livello 2+ per il motore AION.

Salto rispetto ai pupazzi cel piatti:
- sprite disegnati in supersampling (SS) e ridotti con LANCZOS: contorni
  lisci, niente aliasing scalettato;
- ombre morbide sfumate (blur) ritagliate sulle maschere, non pieslice netti;
- luce di contorno (rim) colorata, specular puntuali, glow sottocutaneo
  sulle guance/gengive;
- texture pennello: striature di rumore mascherate a bassa opacita';
- materiali definiti: smalto dentale con gradiente, bande di ombra, gloss,
  crepe; gengiva con subsurface rosa;
- finishing fotografico: bloom sulle alte luci, aberrazione cromatica
  leggera ai bordi, vignetta, grana pellicola, curva colore.
Tutto procedurale originale, zero spese, nessuna IA esterna.
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

INK = (38, 28, 64)
SS = 3  # supersampling sprite


def lerp(c1, c2, u):
    return tuple(int(a + (b - a) * u) for a, b in zip(c1, c2))


def vgradient(w, h, top, bottom, curve=1.0):
    u = (np.linspace(0, 1, h) ** curve)[:, None, None]
    arr = np.array(top, float)[None, None, :] * (1 - u) + np.array(bottom, float)[None, None, :] * u
    return Image.fromarray(np.repeat(arr, w, axis=1).astype(np.uint8)).convert("RGBA")


def radial_glow(size, color, alpha=160):
    yy, xx = np.mgrid[0:size, 0:size]
    r = np.sqrt(((xx - size / 2) / (size / 2)) ** 2 + ((yy - size / 2) / (size / 2)) ** 2)
    a = np.clip(1 - r, 0, 1) ** 2 * alpha
    arr = np.zeros((size, size, 4), np.uint8)
    arr[..., 0], arr[..., 1], arr[..., 2] = color
    arr[..., 3] = a.astype(np.uint8)
    return Image.fromarray(arr)


def soft_shadow(img, box, alpha=110, blur=18, color=(30, 18, 70)):
    """Ombra morbida ellittica (contatto/AO) con blur vero."""
    pad = blur * 3
    x0, y0 = max(0, int(box[0] - pad)), max(0, int(box[1] - pad))
    x1, y1 = min(img.size[0], int(box[2] + pad)), min(img.size[1], int(box[3] + pad))
    sh = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0],
                               fill=color + (alpha,))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(blur)), (x0, y0))


def brush_texture(img, seed=7, strength=14):
    """Striature pennello mascherate dall'alpha: superficie dipinta, non plastica."""
    rng = np.random.default_rng(seed)
    w, h = img.size
    noise = rng.normal(0, 1, (h // 6 + 2, w // 3 + 2)).astype(np.float32)
    noise = np.asarray(Image.fromarray(((noise - noise.min()) /
                     (noise.ptp() + 1e-6) * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), float)
    arr = np.asarray(img).astype(np.float32)
    delta = (noise - 128) / 128 * strength
    mask = arr[..., 3:4] / 255.0
    arr[..., :3] = np.clip(arr[..., :3] + delta[..., None] * mask, 0, 255)
    return Image.fromarray(arr.astype(np.uint8))


def rim_light(img, color=(140, 230, 255), width=7, side="right"):
    """Luce di contorno: bordo alpha sfumato colorato sul lato luce."""
    alpha = img.split()[3]
    edge = Image.fromarray(np.clip(
        np.asarray(alpha.filter(ImageFilter.MaxFilter(width * 2 + 1))).astype(int)
        - np.asarray(alpha).astype(int), 0, 255).astype(np.uint8))
    w, h = img.size
    grad = np.tile(np.linspace(0, 1, w)[None, :], (h, 1))
    if side == "left":
        grad = 1 - grad
    a = (np.asarray(edge, float) * grad ** 2 * 0.85).astype(np.uint8)
    rim = Image.new("RGBA", img.size, color + (0,))
    rim.putalpha(Image.fromarray(a).filter(ImageFilter.GaussianBlur(2)))
    out = img.copy()
    out.alpha_composite(rim)
    return out


def finish_sprite(img, seed=7):
    """Pipeline finitura sprite: texture pennello + rim + saturazione."""
    img = brush_texture(img, seed=seed)
    img = rim_light(img)
    rgb = ImageEnhance.Color(img.convert("RGB")).enhance(1.12)
    out = rgb.convert("RGBA")
    out.putalpha(img.split()[3])
    return out


def downscale_ss(img, target_w):
    """Riduzione supersampled con unsharp leggero: bordi puliti e definiti."""
    w, h = img.size
    out = img.resize((target_w, int(h * target_w / w)), Image.LANCZOS)
    return out.filter(ImageFilter.UnsharpMask(radius=2, percent=68, threshold=2))


# ------------------------------------------------------------ materiali
def enamel_tooth(w, h, seed=0, flip=False, tint=(255, 250, 238)):
    """Dente scolpito: smalto gradiente, bande ombra, gloss, crepe, contorno."""
    rng = np.random.default_rng(seed)
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    # corona tonda + due radici
    d.rounded_rectangle([w * 0.06, h * 0.04, w * 0.94, h * 0.62], radius=int(w * 0.34), fill=255)
    for cx in (0.3, 0.7):
        d.polygon([(w * (cx - 0.17), h * 0.5), (w * (cx + 0.17), h * 0.5),
                   (w * cx, h * 0.98)], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(2))
    body = vgradient(w, h, (255, 255, 252), lerp(tint, (214, 196, 168), 0.75), curve=1.25)
    arr = np.asarray(body).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    # ombra laterale cilindrica + banda cel morbida
    cyl = 1 - 0.34 * ((xx / w - 0.42) ** 2) * 2.2
    band = np.where(yy / h > 0.55, 0.92, 1.0)
    arr[..., :3] *= (cyl * band)[..., None]
    body = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    body.putalpha(mask)
    d = ImageDraw.Draw(body, "RGBA")
    # gloss saliva: striscia speculare morbida
    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    gd.rounded_rectangle([w * 0.18, h * 0.1, w * 0.34, h * 0.52], radius=max(2,int(w * 0.055)),
                         fill=(255, 255, 255, 165))
    gd.ellipse([w * 0.6, h * 0.14, w * 0.74, h * 0.3], fill=(255, 255, 255, 110))
    gloss.putalpha(Image.composite(gloss.split()[3], Image.new("L", (w, h), 0), mask))
    body.alpha_composite(gloss.filter(ImageFilter.GaussianBlur(3)))
    d = ImageDraw.Draw(body, "RGBA")
    # crepe sottili + macchie smalto
    for _ in range(2):
        x0, y0 = rng.uniform(0.25, 0.75) * w, rng.uniform(0.15, 0.4) * h
        pts = [(x0, y0)]
        for _ in range(4):
            x0 += rng.normal(0, w * 0.03); y0 += rng.uniform(0.05, 0.11) * h
            pts.append((x0, y0))
        d.line(pts, fill=(212, 198, 175, 70), width=max(2, w // 90))
    # contorno inchiostro variabile dal bordo maschera
    edge = np.clip(np.asarray(mask.filter(ImageFilter.MaxFilter(9))).astype(int)
                   - np.asarray(mask.filter(ImageFilter.MinFilter(5))).astype(int), 0, 255)
    ink = Image.new("RGBA", (w, h), INK + (0,))
    ink.putalpha(Image.fromarray((edge * 0.92).astype(np.uint8)))
    body.alpha_composite(ink)
    if flip:
        body = body.transpose(Image.FLIP_TOP_BOTTOM)
    return brush_texture(body, seed=seed + 31, strength=9)


def gum_plate(w, h, seed=0, flip=False):
    """Gengiva: colline rosa subsurface, gloss umido, pieghe morbide."""
    rng = np.random.default_rng(seed)
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    pts = [(0, h)]
    for x in range(0, w + 40, 40):
        y = h * 0.42 + math.sin(x / w * 9 + seed) * h * 0.13 + rng.normal(0, h * 0.02)
        pts.append((x, y))
    pts.append((w, h))
    d.polygon(pts, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(3))
    body = vgradient(w, h, (255, 138, 168), (196, 52, 96), curve=1.15)
    arr = np.asarray(body).astype(np.float32)
    yy, xx = np.mgrid[0:h, 0:w]
    arr[..., :3] *= (1 - 0.22 * ((yy / h) ** 2))[..., None]          # AO in basso
    arr[..., 0] = np.clip(arr[..., 0] + 26 * np.exp(-((yy / h - 0.45) ** 2) / 0.01), 0, 255)  # subsurface
    body = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    body.putalpha(mask)
    gloss = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gloss)
    for i in range(14):
        x = rng.uniform(0, w); y = h * rng.uniform(0.4, 0.62)
        gd.ellipse([x, y, x + rng.uniform(40, 130), y + rng.uniform(8, 20)],
                   fill=(255, 220, 232, 90))
    gloss.putalpha(Image.composite(gloss.split()[3], Image.new("L", (w, h), 0), mask))
    body.alpha_composite(gloss.filter(ImageFilter.GaussianBlur(5)))
    if flip:
        body = body.transpose(Image.FLIP_TOP_BOTTOM)
    return brush_texture(body, seed=seed + 57, strength=10)


# ------------------------------------------------------------ finishing foto
_VIG = {}
def photographic_finish(img, t=0.0, grain=3.0):
    """Bloom alte luci (meta' risoluzione) + aberrazione + vignetta + grana."""
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    h, w = arr.shape[:2]
    bright = np.clip(arr[::4, ::4] - 185, 0, 255).astype(np.uint8)
    bloom_small = Image.fromarray(bright).filter(ImageFilter.GaussianBlur(4))
    bloom = np.asarray(bloom_small.resize((w, h), Image.BILINEAR), float)
    arr = 255 - (255 - arr) * (255 - bloom * 0.85) / 255
    shift = 2
    arr[shift:, :, 0] = arr[:-shift, :, 0] * 0.35 + arr[shift:, :, 0] * 0.65
    arr[:-shift, :, 2] = arr[shift:, :, 2] * 0.35 + arr[:-shift, :, 2] * 0.65
    arr = np.clip((arr / 255) ** 1.06 * 255 * 1.04, 0, 255)
    if (w, h) not in _VIG:
        yy, xx = np.mgrid[0:h, 0:w]
        vig = 1 - 0.36 * (((xx - w / 2) / (w * 0.74)) ** 2 + ((yy - h / 2) / (h * 0.74)) ** 2)
        _VIG[(w, h)] = np.clip(vig, 0.52, 1).astype(np.float32)
    arr *= _VIG[(w, h)][..., None]
    if "grain" not in _VIG:
        _VIG["grain"] = np.random.default_rng(4242).normal(0, 1, (h, w, 1)).astype(np.float32)
    g = _VIG["grain"]
    off = int(t * 60) % h
    arr += np.roll(g, off, axis=0) * grain
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
