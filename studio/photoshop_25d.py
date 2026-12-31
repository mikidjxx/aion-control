"""Suite di fotoritocco/compositing "equivalente Photoshop" per AION (2.5D).

Onesta': NON e' Photoshop e non lo sostituisce. E' una libreria headless
Pillow+numpy (OpenCV solo se gia' presente, mai installato da qui) che da'
al motore gli strumenti che servono alla ricetta di regia: livelli con
blend mode, maschere, scontorno (chroma/flood/bordo), pennelli
(paint/erase/clone/heal approssimati), ritocco (polvere/graffi/inpaint
semplice), correzione colore (livelli/curve/HSL/temperatura/LUT preset),
filtri, testo SOLO per title card/thumbnail/copertine (mai cartelli in
scena: regola 6 del Director System), compositing personaggio su plate
con ombra di contatto e riflesso sintetizzati, upscale non-AI, batch.

Zero spesa, offline, deterministico col seme. Immagini piccole/medie:
array float32, niente copie float64 a piena risoluzione.
"""
import colorsys
import math
import os
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

try:  # opzionale: usato solo se gia' installato nell'ambiente
    import cv2  # noqa: F401
    HAS_CV2 = True
except Exception:
    HAS_CV2 = False

ENGINE = "aion-photoshop-25d-v1"
BLEND_MODES = ("normal", "multiply", "screen", "overlay", "soft_light",
               "add", "darken", "lighten", "difference")
TEXT_PURPOSES = ("title_card", "thumbnail", "cover")  # mai "in_scene"
LUT_PRESETS = ("warm", "cold", "teal_orange", "mono", "vintage", "arena")


def _rgba(img):
    return img.convert("RGBA") if img.mode != "RGBA" else img.copy()


def _arr(img):
    return np.asarray(_rgba(img), dtype=np.float32) / 255.0


def _img(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8), "RGBA")


# ---------------------------------------------------------------- livelli
@dataclass
class Layer:
    image: Image.Image
    name: str = "layer"
    opacity: float = 1.0
    blend: str = "normal"
    mask: Image.Image = None          # 'L', stessa size del layer
    offset: tuple = (0, 0)
    visible: bool = True

    def __post_init__(self):
        if self.blend not in BLEND_MODES:
            raise ValueError(f"blend mode non valido: {self.blend}")
        self.opacity = float(min(1.0, max(0.0, self.opacity)))
        self.image = _rgba(self.image)


def _blend(base_rgb, top_rgb, mode):
    b, t = base_rgb, top_rgb
    if mode == "normal":
        return t
    if mode == "multiply":
        return b * t
    if mode == "screen":
        return 1 - (1 - b) * (1 - t)
    if mode == "overlay":
        return np.where(b < 0.5, 2 * b * t, 1 - 2 * (1 - b) * (1 - t))
    if mode == "soft_light":
        return (1 - 2 * t) * b * b + 2 * t * b
    if mode == "add":
        return np.clip(b + t, 0, 1)
    if mode == "darken":
        return np.minimum(b, t)
    if mode == "lighten":
        return np.maximum(b, t)
    if mode == "difference":
        return np.abs(b - t)
    raise ValueError(mode)


@dataclass
class Document:
    """Pila di livelli su tela fissa (come un PSD semplificato, in memoria)."""
    size: tuple
    layers: list = field(default_factory=list)

    def add(self, layer):
        self.layers.append(layer)
        return layer

    def flatten(self, background=(0, 0, 0, 0)):
        w, h = self.size
        canvas = np.zeros((h, w, 4), np.float32)
        canvas[:] = np.array(background, np.float32) / 255.0
        for lay in self.layers:
            if not lay.visible:
                continue
            a = _arr(lay.image)
            alpha = a[..., 3] * lay.opacity
            if lay.mask is not None:
                m = np.asarray(lay.mask.convert("L").resize(lay.image.size),
                               dtype=np.float32) / 255.0
                alpha = alpha * m
            ox, oy = lay.offset
            x0, y0 = max(0, ox), max(0, oy)
            x1, y1 = min(w, ox + a.shape[1]), min(h, oy + a.shape[0])
            if x1 <= x0 or y1 <= y0:
                continue
            sub = a[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            al = alpha[y0 - oy:y1 - oy, x0 - ox:x1 - ox][..., None]
            base = canvas[y0:y1, x0:x1]
            blended = _blend(base[..., :3], sub[..., :3], lay.blend)
            # 'normal' rispetta l'alpha classico; gli altri blend si
            # applicano in proporzione all'alpha del livello superiore.
            base[..., :3] = blended * al + base[..., :3] * (1 - al)
            base[..., 3] = np.maximum(base[..., 3], al[..., 0])
            canvas[y0:y1, x0:x1] = base
        return _img(canvas)


# ---------------------------------------------------------------- maschere
def alpha_mask(img):
    return _rgba(img).split()[3]


def luminance_mask(img, invert=False):
    g = _rgba(img).convert("L")
    if invert:
        g = Image.fromarray(255 - np.asarray(g))
    return g


def brush_mask(size, strokes, invert=False):
    """strokes: [(punti[(x,y)...], raggio, valore 0..255), ...]"""
    m = Image.new("L", size, 255 if invert else 0)
    d = ImageDraw.Draw(m)
    for points, radius, value in strokes:
        pts = list(points)
        if len(pts) == 1:
            x, y = pts[0]
            d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=value)
        else:
            d.line(pts, fill=value, width=max(1, int(radius * 2)), joint="curve")
            for x, y in (pts[0], pts[-1]):
                d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=value)
    return m


def feather_mask(mask, radius=2):
    return mask.filter(ImageFilter.GaussianBlur(radius)) if radius > 0 else mask


def apply_mask(img, mask):
    out = _rgba(img)
    a = np.asarray(out.split()[3], np.float32)
    m = np.asarray(mask.convert("L").resize(out.size), np.float32) / 255.0
    out.putalpha(Image.fromarray((a * m).astype(np.uint8)))
    return out


# ---------------------------------------------------------------- scontorno
def chroma_key(img, key_color=(0, 255, 0), tolerance=0.25, feather=0.15,
               despill=True):
    """Rimuove un colore chiave (green/blue screen) con bordo morbido."""
    a = _arr(img)
    key = np.array(key_color, np.float32) / 255.0
    dist = np.sqrt(((a[..., :3] - key) ** 2).sum(-1)) / math.sqrt(3)
    alpha = np.clip((dist - tolerance) / max(feather, 1e-6), 0, 1)
    a[..., 3] *= alpha
    if despill:  # limita il canale dominante del colore chiave
        ch = int(np.argmax(key))
        others = [c for c in range(3) if c != ch]
        cap = a[..., others].max(-1)
        a[..., ch] = np.minimum(a[..., ch], cap + 0.08)
    return _img(a)


def flood_cutout(img, tolerance=0.18, feather_px=1):
    """Scontorno per sfondo quasi uniforme: flood-fill dai bordi.

    Etichetta le regioni simili al colore medio dei bordi e rende
    trasparente solo quella connessa al bordo (il personaggio resta
    anche se contiene colori simili all'interno). Usa scipy se presente,
    altrimenti un flood-fill iterativo su immagine ridotta.
    """
    a = _arr(img)
    h, w = a.shape[:2]
    border = np.concatenate([a[0, :, :3], a[-1, :, :3],
                             a[:, 0, :3], a[:, -1, :3]])
    bg = np.median(border, axis=0)
    dist = np.sqrt(((a[..., :3] - bg) ** 2).sum(-1)) / math.sqrt(3)
    similar = dist < tolerance
    try:
        from scipy import ndimage
        labels, _ = ndimage.label(similar)
        edge_labels = set(np.unique(np.concatenate(
            [labels[0, :], labels[-1, :], labels[:, 0], labels[:, -1]]))) - {0}
        bg_mask = np.isin(labels, list(edge_labels)) if edge_labels \
            else np.zeros_like(similar)
    except Exception:
        bg_mask = np.zeros_like(similar)
        stack = [(0, x) for x in range(w)] + [(h - 1, x) for x in range(w)] \
            + [(y, 0) for y in range(h)] + [(y, w - 1) for y in range(h)]
        seen = np.zeros_like(similar)
        while stack:
            y, x = stack.pop()
            if seen[y, x] or not similar[y, x]:
                continue
            seen[y, x] = bg_mask[y, x] = True
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and not seen[ny, nx]:
                    stack.append((ny, nx))
    alpha = np.where(bg_mask, 0.0, 1.0).astype(np.float32)
    a[..., 3] *= alpha
    out = _img(a)
    if feather_px > 0:  # bordo morbido: sfuma solo l'alpha
        al = out.split()[3].filter(ImageFilter.GaussianBlur(feather_px))
        # ripristina l'interno pieno erodendo l'effetto con una curva
        al = al.point(lambda v: min(255, int(v * 1.6)))
        out.putalpha(al)
    return out


def refine_alpha(img, contrast=1.4, choke_px=0):
    """Rifinitura bordo scontorno: curva sull'alpha + eventuale choke."""
    out = _rgba(img)
    al = np.asarray(out.split()[3], np.float32) / 255.0
    al = np.clip((al - 0.5) * contrast + 0.5, 0, 1)
    alpha_img = Image.fromarray((al * 255).astype(np.uint8))
    if choke_px > 0:
        alpha_img = alpha_img.filter(ImageFilter.MinFilter(2 * choke_px + 1))
    out.putalpha(alpha_img)
    return out


def cutout(img, method="auto", **kw):
    if method == "chroma":
        return refine_alpha(chroma_key(img, **kw))
    if method == "flood":
        return refine_alpha(flood_cutout(img, **kw))
    if method == "auto":
        # verde/blu dominante ai bordi -> chroma, altrimenti flood
        a = _arr(img)
        border = np.concatenate([a[0, :, :3], a[-1, :, :3]])
        mean = border.mean(0)
        if mean.max() - np.sort(mean)[1] > 0.25:
            key = tuple(int(c * 255) for c in mean)
            return refine_alpha(chroma_key(img, key_color=key))
        return refine_alpha(flood_cutout(img))
    raise ValueError(f"metodo scontorno non valido: {method}")


# ---------------------------------------------------------------- pennelli
def paint_stroke(img, points, radius=8, color=(255, 0, 0, 255), opacity=1.0):
    out = _rgba(img)
    layer = Image.new("RGBA", out.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    rgba = tuple(color[:3]) + (int(255 * opacity),)
    if len(points) == 1:
        x, y = points[0]
        d.ellipse([x - radius, y - radius, x + radius, y + radius], fill=rgba)
    else:
        d.line(list(points), fill=rgba, width=int(radius * 2), joint="curve")
    layer = layer.filter(ImageFilter.GaussianBlur(max(0.5, radius * 0.25)))
    return Image.alpha_composite(out, layer)


def erase_stroke(img, points, radius=8):
    out = _rgba(img)
    mask = brush_mask(out.size, [(points, radius, 255)])
    mask = feather_mask(mask, max(1, radius // 4))
    a = np.asarray(out.split()[3], np.float32)
    a *= 1 - np.asarray(mask, np.float32) / 255.0
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    return out


def clone_stamp(img, src, dst_points, radius=10):
    """Timbro clone: copia pixel da src seguendo il percorso dst."""
    out = _rgba(img)
    src_img = _rgba(img)
    dx, dy = dst_points[0][0] - src[0], dst_points[0][1] - src[1]
    for x, y in dst_points:
        patch = src_img.crop((x - dx - radius, y - dy - radius,
                              x - dx + radius, y - dy + radius))
        m = Image.new("L", patch.size, 0)
        ImageDraw.Draw(m).ellipse([0, 0, patch.size[0], patch.size[1]], fill=255)
        m = feather_mask(m, max(1, radius // 3))
        out.paste(patch, (x - radius, y - radius), m)
    return out


def heal_brush(img, points, radius=10):
    """Pennello correttivo approssimato: riempie col contesto sfumato
    (media dell'anello intorno al tratto), non e' content-aware vero."""
    out = _rgba(img)
    blurred = out.filter(ImageFilter.GaussianBlur(radius))
    mask = feather_mask(brush_mask(out.size, [(points, radius, 255)]),
                        max(1, radius // 3))
    return Image.composite(blurred, out, mask)


# ---------------------------------------------------------------- ritocco
def remove_dust(img, threshold=28, radius=3):
    """Rimuove polvere/graffi piccoli: pixel lontani dalla mediana locale."""
    base = _rgba(img)
    med = base.filter(ImageFilter.MedianFilter(2 * radius + 1))
    a = np.asarray(base, np.int16)
    m = np.asarray(med, np.int16)
    diff = np.abs(a[..., :3] - m[..., :3]).max(-1)
    bad = diff > threshold
    out = np.asarray(base).copy()
    out[bad] = np.asarray(med)[bad]
    return Image.fromarray(out, "RGBA"), int(bad.sum())


def inpaint_simple(img, mask, iterations=60):
    """Inpaint per diffusione dai bordi della maschera (difetti piccoli).
    Onesto: riempie con colore vicino sfumato, non inventa dettaglio."""
    a = _arr(img)
    hole = np.asarray(mask.convert("L").resize(img.size)) > 127
    if not hole.any():
        return _rgba(img)
    filled = a.copy()
    known = ~hole
    for _ in range(iterations):
        if known.all():
            break
        acc = np.zeros_like(filled)
        cnt = np.zeros(hole.shape, np.float32)
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            shifted = np.roll(filled, (dy, dx), (0, 1))
            sk = np.roll(known, (dy, dx), (0, 1))
            acc += shifted * sk[..., None]
            cnt += sk
        frontier = hole & (cnt > 0)
        if not frontier.any():
            break
        filled[frontier] = acc[frontier] / cnt[frontier][..., None]
        known |= frontier
        hole &= ~frontier
    a[~known] = filled[~known]
    a[known & (np.asarray(mask.convert("L").resize(img.size)) > 127)] = \
        filled[known & (np.asarray(mask.convert("L").resize(img.size)) > 127)]
    return _img(a)


def cleanup_sheet(img, threshold=28):
    """Pulizia scheda personaggio: polvere via, scontorno, bordo rifinito."""
    cleaned, dust_px = remove_dust(img, threshold=threshold)
    out = cutout(cleaned, method="auto")
    return out, {"dust_px": dust_px, "size": out.size}


# ---------------------------------------------------------------- colore
def levels(img, black=0.0, white=1.0, gamma=1.0):
    a = _arr(img)
    a[..., :3] = np.clip((a[..., :3] - black) / max(white - black, 1e-6), 0, 1)
    a[..., :3] = a[..., :3] ** (1.0 / max(gamma, 1e-6))
    return _img(a)


def curves(img, points):
    """points: [(x,y),...] in 0..1, interpolazione lineare -> LUT 256."""
    xs = np.array([p[0] for p in points], np.float32)
    ys = np.array([p[1] for p in points], np.float32)
    lut = (np.interp(np.linspace(0, 1, 256), xs, ys) * 255).astype(np.uint8)
    out = _rgba(img)
    r, g, b, al = out.split()
    return Image.merge("RGBA", (r.point(lut.tolist()), g.point(lut.tolist()),
                                b.point(lut.tolist()), al))


def hsl_adjust(img, hue_deg=0, saturation=1.0, lightness=1.0):
    out = _rgba(img)
    hsv = np.asarray(out.convert("RGB").convert("HSV"), np.float32)
    hsv[..., 0] = (hsv[..., 0] + hue_deg / 360.0 * 255) % 255
    hsv[..., 1] = np.clip(hsv[..., 1] * saturation, 0, 255)
    hsv[..., 2] = np.clip(hsv[..., 2] * lightness, 0, 255)
    rgb = Image.fromarray(hsv.astype(np.uint8), "HSV").convert("RGB")
    rgb.putalpha(out.split()[3])
    return rgb


def temperature(img, kelvin_shift=0):
    """+ caldo (piu' rosso, meno blu), - freddo. Approssimazione lineare."""
    a = _arr(img)
    t = max(-1.0, min(1.0, kelvin_shift / 2000.0))
    a[..., 0] = np.clip(a[..., 0] * (1 + 0.18 * t), 0, 1)
    a[..., 2] = np.clip(a[..., 2] * (1 - 0.22 * t), 0, 1)
    return _img(a)


def lut_preset(img, preset="warm"):
    if preset not in LUT_PRESETS:
        raise ValueError(f"LUT non valida: {preset} (usa {LUT_PRESETS})")
    a = _arr(img)
    rgb = a[..., :3]
    if preset == "warm":
        rgb = rgb * np.array([1.08, 1.0, 0.88], np.float32)
    elif preset == "cold":
        rgb = rgb * np.array([0.88, 0.98, 1.12], np.float32)
    elif preset == "mono":
        lum = (rgb * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
        rgb = np.repeat(lum, 3, -1)
    elif preset == "vintage":
        rgb = rgb @ np.array([[0.9, 0.2, 0.0], [0.1, 0.85, 0.1],
                              [0.0, 0.15, 0.75]], np.float32).T
        rgb = rgb * 0.92 + 0.06
    elif preset == "teal_orange":
        lum = (rgb * [0.299, 0.587, 0.114]).sum(-1, keepdims=True)
        shadow = np.array([0.0, 0.35, 0.45], np.float32)
        high = np.array([1.0, 0.62, 0.25], np.float32)
        rgb = rgb * 0.72 + (shadow * (1 - lum) + high * lum) * 0.28
    elif preset == "arena":  # contrasto caldo da arena, saturazione su
        rgb = np.clip((rgb - 0.5) * 1.14 + 0.5, 0, 1) \
            * np.array([1.06, 1.0, 0.92], np.float32)
    a[..., :3] = np.clip(rgb, 0, 1)
    out = _img(a)
    if preset in ("teal_orange", "arena"):
        out = hsl_adjust(out, saturation=1.12)
    return out


def grade(img, preset=None, saturation=1.0, contrast=1.0, brightness=1.0,
          temp=0):
    out = _rgba(img)
    if preset:
        out = lut_preset(out, preset)
    if temp:
        out = temperature(out, temp)
    if saturation != 1.0 or brightness != 1.0:
        out = hsl_adjust(out, saturation=saturation, lightness=brightness)
    if contrast != 1.0:
        a = _arr(out)
        a[..., :3] = np.clip((a[..., :3] - 0.5) * contrast + 0.5, 0, 1)
        out = _img(a)
    return out


# ---------------------------------------------------------------- filtri
def blur(img, radius=2):
    return _rgba(img).filter(ImageFilter.GaussianBlur(radius))


def sharpen(img, amount=1.0):
    out = _rgba(img)
    soft = out.filter(ImageFilter.GaussianBlur(1.2))
    a, s = _arr(out), _arr(soft)
    a[..., :3] = np.clip(a[..., :3] + amount * (a[..., :3] - s[..., :3]), 0, 1)
    return _img(a)


def denoise(img, strength=0.6):
    """Denoise approssimato: mediana + blend guidato dai bordi."""
    base = _rgba(img)
    med = base.filter(ImageFilter.MedianFilter(3))
    a, m = _arr(base), _arr(med)
    edge = np.abs(a[..., :3] - m[..., :3]).max(-1, keepdims=True)
    w = np.clip(strength * (1 - edge * 4), 0, 1)
    a[..., :3] = a[..., :3] * (1 - w) + m[..., :3] * w
    return _img(a)


def glow(img, radius=8, strength=0.5):
    base = _rgba(img)
    bright = levels(base, black=0.55, white=1.0)
    halo = bright.filter(ImageFilter.GaussianBlur(radius))
    doc = Document(base.size, [Layer(base), Layer(halo, blend="screen",
                                                  opacity=strength)])
    return doc.flatten()


def vignette(img, strength=0.45):
    out = _rgba(img)
    w, h = out.size
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2)
    factor = np.clip(1 - strength * np.clip(d - 0.55, 0, 1) ** 2, 0, 1)
    a = _arr(out)
    a[..., :3] *= factor[..., None]
    return _img(a)


def grain(img, amount=0.04, seed=7):
    rng = np.random.default_rng(seed)
    a = _arr(img)
    noise = rng.normal(0, amount, a.shape[:2]).astype(np.float32)
    a[..., :3] = np.clip(a[..., :3] + noise[..., None], 0, 1)
    return _img(a)


def upscale(img, factor=2.0, sharpen_amount=0.6):
    """Upscale Lanczos + sharpen. NON e' super-resolution AI."""
    out = _rgba(img)
    size = (max(1, int(out.size[0] * factor)), max(1, int(out.size[1] * factor)))
    return sharpen(out.resize(size, Image.LANCZOS), sharpen_amount)


# ---------------------------------------------------------------- testo
_FONT_CANDIDATES = [
    Path(__file__).resolve().parent / "fonts" / "Baloo2.ttf",
    Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
    Path("/usr/share/fonts/truetype/noto/NotoSans-Bold.ttf"),
]


def find_font(size=48):
    """Fallback font procedurale: Baloo2 del repo -> DejaVu/Noto -> default."""
    for path in _FONT_CANDIDATES:
        if path.exists():
            return ImageFont.truetype(str(path), size), path.name
    return ImageFont.load_default(), "pillow-default"


def draw_title(img, text, purpose="thumbnail", size=None, color=(255, 255, 255),
               stroke=(20, 10, 40), position="bottom"):
    """Testo SOLO per title card/thumbnail/copertina. In scena vietato
    (regola 6 Director): purpose='in_scene' solleva errore."""
    if purpose not in TEXT_PURPOSES:
        raise ValueError(f"testo vietato per '{purpose}': solo {TEXT_PURPOSES}, "
                         "mai cartelli/scritte dentro la scena")
    out = _rgba(img)
    w, h = out.size
    size = size or max(24, w // 11)
    font, _ = find_font(size)
    d = ImageDraw.Draw(out)
    lines = str(text).split("\n")
    heights = [d.textbbox((0, 0), ln, font=font, stroke_width=max(2, size // 12))[3]
               for ln in lines]
    total = sum(heights) + 6 * (len(lines) - 1)
    y = {"bottom": h - total - h // 14, "top": h // 14,
         "center": (h - total) // 2}[position]
    for ln, lh in zip(lines, heights):
        box = d.textbbox((0, 0), ln, font=font, stroke_width=max(2, size // 12))
        x = (w - (box[2] - box[0])) // 2 - box[0]
        d.text((x + 3, y + 3), ln, font=font, fill=(0, 0, 0, 160),
               stroke_width=max(2, size // 12), stroke_fill=(0, 0, 0, 160))
        d.text((x, y), ln, font=font, fill=color + (255,),
               stroke_width=max(2, size // 12), stroke_fill=stroke + (255,))
        y += lh + 6
    return out


# ---------------------------------------------------------------- compositing
def contact_shadow(char_img, plate_size, pos, scale=1.0, opacity=0.45,
                   squash=0.22, blur_px=6):
    """Ombra di contatto ellittica sotto i piedi, dalla sagoma alpha."""
    char = _rgba(char_img)
    alpha = np.asarray(char.split()[3])
    cols = np.where(alpha.max(0) > 30)[0]
    width = (cols[-1] - cols[0]) if len(cols) else char.size[0]
    sw, sh = int(width * scale), max(6, int(width * scale * squash))
    shadow = Image.new("RGBA", plate_size, (0, 0, 0, 0))
    d = ImageDraw.Draw(shadow)
    cx, feet_y = pos[0] + char.size[0] * scale / 2, pos[1] + char.size[1] * scale
    d.ellipse([cx - sw / 2, feet_y - sh / 2, cx + sw / 2, feet_y + sh / 2],
              fill=(0, 0, 0, int(255 * opacity)))
    return shadow.filter(ImageFilter.GaussianBlur(blur_px))


def reflection(char_img, height_ratio=0.35, opacity=0.28):
    char = _rgba(char_img)
    h = max(1, int(char.size[1] * height_ratio))
    flipped = char.transpose(Image.FLIP_TOP_BOTTOM).crop(
        (0, char.size[1] - h, char.size[0], char.size[1]))
    a = np.asarray(flipped.split()[3], np.float32)
    fade = np.linspace(opacity, 0, h, dtype=np.float32)[:, None]
    flipped.putalpha(Image.fromarray((a * fade).astype(np.uint8)))
    return flipped


def match_light(char_img, plate_img, strength=0.35):
    """Avvicina il bilanciamento del personaggio alla luce del plate."""
    char, plate = _rgba(char_img), _rgba(plate_img)
    pa = _arr(plate)[..., :3].reshape(-1, 3).mean(0)
    ca = _arr(char)
    mask = ca[..., 3] > 0.1
    if mask.sum() < 10:
        return char
    cm = ca[..., :3][mask].mean(0)
    ratio = np.clip(pa / np.maximum(cm, 1e-3), 0.6, 1.6)
    ca[..., :3] = np.clip(ca[..., :3] * (1 - strength + strength * ratio), 0, 1)
    return _img(ca)


def composite_over_plate(char_img, plate_img, pos=(0, 0), scale=1.0,
                         shadow=True, reflect=False, match=True):
    plate = _rgba(plate_img)
    char = _rgba(char_img)
    if scale != 1.0:
        char = char.resize((max(1, int(char.size[0] * scale)),
                            max(1, int(char.size[1] * scale))), Image.LANCZOS)
    if match:
        char = match_light(char, plate)
    layers = [Layer(plate, "plate")]
    if shadow:
        layers.append(Layer(contact_shadow(char, plate.size, pos),
                            "ombra-contatto", blend="multiply"))
    if reflect:
        layers.append(Layer(reflection(char), "riflesso",
                            offset=(pos[0], pos[1] + char.size[1])))
    layers.append(Layer(char, "personaggio", offset=pos))
    return Document(plate.size, layers).flatten()


# ---------------------------------------------------------------- batch
_OPS = {
    "cleanup": lambda im: cleanup_sheet(im)[0],
    "cutout": lambda im: cutout(im),
    "grade_arena": lambda im: grade(im, preset="arena", saturation=1.08),
    "grade_warm": lambda im: grade(im, preset="warm"),
    "sharpen": lambda im: sharpen(im, 0.8),
    "denoise": lambda im: denoise(im),
    "upscale2": lambda im: upscale(im, 2.0),
    "vignette": lambda im: vignette(im),
}


def batch_process(paths, ops, out_dir):
    """Applica ops (nomi in _OPS) a piu' file; report con tempi per file."""
    unknown = [o for o in ops if o not in _OPS]
    if unknown:
        raise ValueError(f"operazioni batch sconosciute: {unknown} (usa {sorted(_OPS)})")
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    report = []
    for p in paths:
        t0 = time.perf_counter()
        img = Image.open(p)
        for op in ops:
            img = _OPS[op](img)
        dest = out_dir / (Path(p).stem + ".png")
        img.save(dest)
        report.append({"input": str(p), "output": str(dest),
                       "size": img.size,
                       "seconds": round(time.perf_counter() - t0, 3)})
    return report


# ------------------------------------------------- ricetta Director (wire-in)
def director_clean_sheet(sheet_img):
    """Regola 1: scheda personaggio pulita e scontornata prima del render."""
    out, info = cleanup_sheet(sheet_img)
    return sharpen(out, 0.5), info


def director_composite_keyframe(char_img, plate_img, pos=(0, 0), scale=1.0,
                                reflect=False):
    """Regola 1: keyframe inizio/fine = personaggio su plate vuoto."""
    return composite_over_plate(char_img, plate_img, pos, scale,
                                shadow=True, reflect=reflect)


def director_grade_plate(plate_img, preset="arena"):
    """Plate ambiente: grading coerente + vignetta leggera."""
    return vignette(grade(plate_img, preset=preset, saturation=1.06), 0.3)


def director_thumbnail(frame_img, title, size=(1280, 720)):
    """Thumbnail/copertina dal frame payoff: crop, grade, titolo grande.
    Il testo vive SOLO qui, mai dentro la scena."""
    img = _rgba(frame_img)
    scale = max(size[0] / img.size[0], size[1] / img.size[1])
    img = img.resize((int(img.size[0] * scale), int(img.size[1] * scale)),
                     Image.LANCZOS)
    x, y = (img.size[0] - size[0]) // 2, (img.size[1] - size[1]) // 2
    img = img.crop((x, y, x + size[0], y + size[1]))
    img = vignette(grade(img, preset="arena", saturation=1.15,
                         contrast=1.08), 0.4)
    return draw_title(img, title, purpose="thumbnail")


def director_qa_retouch(frame_img, defect_mask=None, max_defect_ratio=0.04):
    """Regola 7: prima di rigenerare un segmento, prova il ritocco.
    Difetto piccolo -> inpaint/dust e si tiene il frame; difetto grande
    -> needs_regen=True (la rigenerazione resta del Director)."""
    img = _rgba(frame_img)
    if defect_mask is None:
        cleaned, dust_px = remove_dust(img)
        ratio = dust_px / max(1, img.size[0] * img.size[1])
        return cleaned, {"dust_px": dust_px, "defect_ratio": round(ratio, 5),
                         "needs_regen": ratio > max_defect_ratio,
                         "action": "ritocco" if ratio <= max_defect_ratio
                         else "rigenera segmento"}
    hole = np.asarray(defect_mask.convert("L").resize(img.size)) > 127
    ratio = float(hole.mean())
    if ratio > max_defect_ratio:
        return img, {"defect_ratio": round(ratio, 5), "needs_regen": True,
                     "action": "rigenera segmento"}
    return inpaint_simple(img, defect_mask), {
        "defect_ratio": round(ratio, 5), "needs_regen": False,
        "action": "inpaint difetto piccolo"}


def capabilities():
    return {"engine": ENGINE, "pillow_numpy": True, "opencv": HAS_CV2,
            "blend_modes": list(BLEND_MODES), "lut_presets": list(LUT_PRESETS),
            "batch_ops": sorted(_OPS), "text_purposes": list(TEXT_PURPOSES),
            "font": find_font(24)[1],
            "note": "equivalente software headless, non e' Photoshop"}
