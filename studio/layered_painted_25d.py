#!/usr/bin/env python3
"""Compositing multi-strato (cel animation) per la pipeline dipinta AION.

Idea di Mirko: "molti disegni da sovrapporre". Ogni frame e' una pila di
decine di disegni separati, come gli acetati dell'animazione classica:

  ambiente   cielo / sfondo lontano / medio / suolo / primo piano occludente
  personaggio ombra contatto, corpo, costume, testa, criniera/capelli,
              occhi (blink/gaze), bocca (lip-sync), braccia/props, effetti
  effetti    polvere, scintille, sudore, linee velocita', cuori, stelle
  luce       rim/specular, glow, vignetta, color script per scena

Ogni strato ha z-order, ancora, parallasse e moto secondario indipendenti
(offset di timing: capelli/orecchie/coda in ritardo sul corpo). Gli strati
statici sono cachati: comporre 30-60 strati a 720x1280 resta economico.

Inbetweening anti-jerk: crossfade pose con warp sub-pixel (flusso ottico
approssimato a traslazione) invece del cambio posa secco.
Zero chiavi, zero spesa: PIL + numpy. Asset dipinti opzionali da manifest
(~/workspace/aion-assets-painted); fallback procedurale palette AION.
"""
import json
import math
import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

PALETTE = {
    "rosa": (255, 105, 180), "viola": (88, 44, 160), "viola_scuro": (43, 24, 74),
    "giallo": (255, 210, 60), "azzurro": (80, 200, 255), "crema": (255, 246, 226),
    "inchiostro": (35, 20, 60),
}
Z = {"sky": 0, "far": 10, "mid": 20, "ground": 30, "crowd": 35,
     "shadow": 40, "body": 50, "costume": 55, "head": 60, "hair": 65,
     "eyes": 70, "mouth": 72, "arms": 75, "props": 78, "fx": 85,
     "foreground": 90, "light": 95, "grade": 99}
MOUTH_SHAPES = ("chiusa", "piccola", "o", "aperta", "larga", "sorriso")
EXPRESSIONS = ("neutra", "felice", "sorpresa", "arrabbiata", "stanca", "innamorata")


def default_assets_path():
    env = os.environ.get("AION_PAINTED_ASSETS")
    if env:
        return Path(env).expanduser()
    return Path.home() / "workspace" / "aion-assets-painted"


def assets_available(path=None):
    p = Path(path).expanduser() if path else default_assets_path()
    return (p / "manifest.json").exists()


# ---------------------------------------------------------------- strati
@dataclass
class Layer:
    """Un disegno separato della pila."""
    name: str
    image: Image.Image
    z: int = 50
    x: float = 0.0            # centro, px schermo
    y: float = 0.0            # ancora bassa, px schermo
    anchor: tuple = (0.5, 1.0)
    parallax: float = 1.0     # 0 = fermo col cielo, 1 = col mondo
    opacity: float = 1.0
    lag: float = 0.0          # ritardo moto secondario (s)
    bob_amp: float = 0.0
    bob_freq: float = 2.2
    phase: float = 0.0
    sway_deg: float = 0.0
    static: bool = False      # cachabile tra frame
    blend: str = "normal"     # normal | screen | multiply

    def offset_at(self, t):
        tt = t - self.lag
        dy = -abs(math.sin(tt * self.bob_freq * math.pi + self.phase)) * self.bob_amp
        rot = math.sin(tt * self.bob_freq * math.pi + self.phase) * self.sway_deg
        return dy, rot


class LayerStack:
    """Pila ordinata per z; cache degli strati statici gia' composti."""

    def __init__(self, width, height):
        self.w, self.h = int(width), int(height)
        self.layers = []
        self._static_cache = {}

    def add(self, layer):
        self.layers.append(layer)
        return layer

    def __len__(self):
        return len(self.layers)

    def _paste(self, canvas, layer, t, cam_x=0.0, cam_y=0.0):
        if layer.opacity <= 0:
            return
        img = layer.image
        dy, rot = layer.offset_at(t)
        if rot:
            img = img.rotate(rot, resample=Image.BICUBIC, expand=True)
        if layer.opacity < 1.0:
            img = img.copy()
            img.putalpha(img.split()[3].point(
                lambda v, s=layer.opacity: int(v * s)))
        x = layer.x - cam_x * layer.parallax - layer.anchor[0] * img.width
        y = layer.y + dy - cam_y * layer.parallax - layer.anchor[1] * img.height
        xi, yi = int(round(x)), int(round(y))
        if layer.blend == "normal":
            canvas.alpha_composite(img, (xi, yi))
            return
        # screen/multiply su regione ritagliata
        box = (max(0, xi), max(0, yi),
               min(self.w, xi + img.width), min(self.h, yi + img.height))
        if box[2] <= box[0] or box[3] <= box[1]:
            return
        crop = img.crop((box[0] - xi, box[1] - yi, box[2] - xi, box[3] - yi))
        base = np.asarray(canvas.crop(box)).astype(np.float32) / 255.0
        over = np.asarray(crop).astype(np.float32) / 255.0
        a = over[..., 3:4]
        if layer.blend == "screen":
            mixed = 1 - (1 - base[..., :3]) * (1 - over[..., :3])
        else:
            mixed = base[..., :3] * over[..., :3]
        out = base.copy()
        out[..., :3] = mixed * a + base[..., :3] * (1 - a)
        canvas.paste(Image.fromarray((out * 255).astype(np.uint8), "RGBA"),
                     (box[0], box[1]))

    def composite(self, t=0.0, cam_x=0.0, cam_y=0.0, background=None):
        canvas = Image.new("RGBA", (self.w, self.h),
                           (background or PALETTE["viola"]) + (255,))
        ordered = sorted(self.layers, key=lambda l: l.z)
        # fondo statico cachato (cielo+far+mid+ground senza parallasse attiva)
        static = [l for l in ordered if l.static and not cam_x and not cam_y]
        key = tuple(id(l.image) for l in static)
        if static and key in self._static_cache:
            canvas = self._static_cache[key].copy()
            done = {id(l) for l in static}
        else:
            done = set()
            if static:
                base = canvas.copy()
                for l in static:
                    self._paste(base, l, 0.0)
                self._static_cache[key] = base
                canvas = base.copy()
                done = {id(l) for l in static}
        for layer in ordered:
            if id(layer) not in done:
                self._paste(canvas, layer, t, cam_x, cam_y)
        return canvas

    def breakdown_sheet(self, t=0.0, cols=5, cell=220, labels=True):
        """Foglio con ogni strato separato + finale: la prova dei disegni."""
        ordered = sorted(self.layers, key=lambda l: l.z)
        rows = math.ceil((len(ordered) + 1) / cols)
        sheet = Image.new("RGB", (cols * cell, rows * (cell + 22)),
                          PALETTE["crema"])
        d = ImageDraw.Draw(sheet)
        items = [(l.name, self._solo(l, t)) for l in ordered]
        items.append(("FINALE", self.composite(t).convert("RGB")))
        for i, (name, img) in enumerate(items):
            cx, cy = (i % cols) * cell, (i // cols) * (cell + 22)
            thumb = img.copy()
            thumb.thumbnail((cell - 8, cell - 8), Image.LANCZOS)
            bg = Image.new("RGBA", (cell - 8, cell - 8), (210, 205, 225, 255))
            if thumb.mode == "RGBA":
                bg.alpha_composite(thumb, ((bg.width - thumb.width) // 2,
                                           (bg.height - thumb.height) // 2))
            else:
                bg.paste(thumb, ((bg.width - thumb.width) // 2,
                                 (bg.height - thumb.height) // 2))
            sheet.paste(bg.convert("RGB"), (cx + 4, cy + 4))
            if labels:
                d.text((cx + 6, cy + cell - 2), name[:26],
                       fill=PALETTE["inchiostro"])
        return sheet

    def _solo(self, layer, t):
        canvas = Image.new("RGBA", (self.w, self.h), (0, 0, 0, 0))
        self._paste(canvas, layer, t)
        bbox = canvas.split()[3].getbbox()
        if bbox:
            pad = 12
            bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                    min(self.w, bbox[2] + pad), min(self.h, bbox[3] + pad))
            return canvas.crop(bbox)
        return canvas


# ------------------------------------------------------- disegni overlay
def _canvas(w, h):
    return Image.new("RGBA", (int(w), int(h)), (0, 0, 0, 0))


def draw_mouth(shape="chiusa", w=120, h=70, color=(120, 40, 60)):
    """Bocca separata per lip-sync sulle facce dipinte."""
    img = _canvas(w, h)
    d = ImageDraw.Draw(img)
    cx, cy = w / 2, h / 2
    ink = PALETTE["inchiostro"] + (255,)
    if shape == "chiusa":
        d.arc([cx - w * .32, cy - h * .30, cx + w * .32, cy + h * .30],
              15, 165, fill=ink, width=max(3, w // 22))
    elif shape == "sorriso":
        d.pieslice([cx - w * .36, cy - h * .42, cx + w * .36, cy + h * .42],
                   10, 170, fill=color + (255,), outline=ink, width=3)
        d.rectangle([cx - w * .30, cy - 2, cx + w * .30, cy + h * .10],
                    fill=(255, 255, 255, 255))
    elif shape in ("o", "piccola"):
        r = w * (0.13 if shape == "o" else 0.09)
        d.ellipse([cx - r, cy - r * 1.25, cx + r, cy + r * 1.25],
                  fill=color + (255,), outline=ink, width=3)
    else:  # aperta / larga
        rw, rh = (w * .30, h * .40) if shape == "aperta" else (w * .40, h * .30)
        d.ellipse([cx - rw, cy - rh, cx + rw, cy + rh],
                  fill=color + (255,), outline=ink, width=3)
        d.ellipse([cx - rw * .55, cy + rh * .15, cx + rw * .55, cy + rh * .9],
                  fill=(235, 120, 140, 255))  # lingua
        d.rectangle([cx - rw * .8, cy - rh, cx + rw * .8, cy - rh * .45],
                    fill=(255, 255, 255, 255))  # denti
    return img


def draw_eyes(expression="neutra", blink=0.0, gaze=(0.0, 0.0), w=220, h=90):
    """Occhi separati: blink 0..1, gaze -1..1, espressioni."""
    img = _canvas(w, h)
    d = ImageDraw.Draw(img)
    ink = PALETTE["inchiostro"] + (255,)
    for side in (-1, 1):
        cx = w / 2 + side * w * 0.24
        cy = h / 2
        ew, eh = w * 0.17, h * 0.42 * (1 - 0.92 * min(1.0, blink))
        if expression == "felice" or blink > 0.85:
            d.arc([cx - ew, cy - eh, cx + ew, cy + eh], 180, 360,
                  fill=ink, width=max(4, w // 40))
            continue
        if expression == "innamorata":
            r = ew * 0.8
            d.ellipse([cx - r, cy - r * .8, cx + r * .1, cy + r * .5],
                      fill=PALETTE["rosa"] + (255,))
            d.ellipse([cx - r * .1, cy - r * .8, cx + r, cy + r * .5],
                      fill=PALETTE["rosa"] + (255,))
            d.polygon([(cx - r * .85, cy), (cx + r * .85, cy),
                       (cx, cy + r * 1.15)], fill=PALETTE["rosa"] + (255,))
            continue
        d.ellipse([cx - ew, cy - eh, cx + ew, cy + eh],
                  fill=(255, 255, 255, 255), outline=ink, width=3)
        gx, gy = gaze[0] * ew * 0.4, gaze[1] * eh * 0.35
        pr = ew * (0.52 if expression == "sorpresa" else 0.42)
        d.ellipse([cx + gx - pr, cy + gy - pr, cx + gx + pr, cy + gy + pr],
                  fill=ink)
        d.ellipse([cx + gx - pr * .35, cy + gy - pr * .55,
                   cx + gx + pr * .15, cy + gy - pr * .05],
                  fill=(255, 255, 255, 255))
        # sopracciglia per espressione
        by = cy - eh - h * 0.16
        tilt = {"arrabbiata": side * h * 0.14, "sorpresa": -h * 0.10,
                "stanca": h * 0.05}.get(expression, 0)
        d.line([cx - ew, by + tilt, cx + ew, by - tilt], fill=ink,
               width=max(4, w // 36))
    return img


def draw_fx(kind, w=260, h=200, seed=0, intensity=1.0):
    """Effetti separati: sudore, scintille, polvere, velocita', cuori, stelle."""
    rng = np.random.default_rng(seed)
    img = _canvas(w, h)
    d = ImageDraw.Draw(img)
    n = max(3, int(9 * intensity))
    if kind == "sudore":
        for _ in range(n):
            x, y = rng.uniform(0, w), rng.uniform(0, h * .7)
            r = rng.uniform(6, 13)
            d.polygon([(x, y - r * 1.6), (x - r, y + r), (x + r, y + r)],
                      fill=PALETTE["azzurro"] + (230,))
            d.ellipse([x - r, y, x + r, y + r * 1.4],
                      fill=PALETTE["azzurro"] + (230,))
    elif kind == "scintille":
        for _ in range(n + 4):
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            r = rng.uniform(5, 15)
            d.polygon([(x, y - r), (x + r * .28, y - r * .28), (x + r, y),
                       (x + r * .28, y + r * .28), (x, y + r),
                       (x - r * .28, y + r * .28), (x - r, y),
                       (x - r * .28, y - r * .28)],
                      fill=PALETTE["giallo"] + (255,))
    elif kind == "polvere":
        for _ in range(n):
            x, y = rng.uniform(0, w), rng.uniform(h * .4, h)
            r = rng.uniform(14, 42)
            d.ellipse([x - r, y - r * .55, x + r, y + r * .55],
                      fill=(235, 220, 200, 110))
        img = img.filter(ImageFilter.GaussianBlur(6))
    elif kind == "velocita":
        for i in range(n + 5):
            y = (i + rng.uniform(0, .6)) * h / (n + 5)
            x0 = rng.uniform(0, w * .35)
            d.line([x0, y, x0 + rng.uniform(w * .35, w * .8), y],
                   fill=(255, 255, 255, 200), width=max(3, h // 45))
    elif kind == "cuori":
        for _ in range(n):
            x, y, r = rng.uniform(20, w - 20), rng.uniform(20, h - 20), \
                rng.uniform(9, 20)
            d.ellipse([x - r, y - r * .8, x + r * .1, y + r * .5],
                      fill=PALETTE["rosa"] + (255,))
            d.ellipse([x - r * .1, y - r * .8, x + r, y + r * .5],
                      fill=PALETTE["rosa"] + (255,))
            d.polygon([(x - r * .85, y), (x + r * .85, y), (x, y + r * 1.15)],
                      fill=PALETTE["rosa"] + (255,))
    elif kind == "stelle_ko":
        for i in range(5):
            a = i / 5 * math.tau
            x, y = w / 2 + math.cos(a) * w * .36, h / 2 + math.sin(a) * h * .3
            r = 16
            pts = []
            for k in range(10):
                ang = -math.pi / 2 + k * math.pi / 5
                rr = r if k % 2 == 0 else r * .45
                pts.append((x + math.cos(ang) * rr, y + math.sin(ang) * rr))
            d.polygon(pts, fill=PALETTE["giallo"] + (255,),
                      outline=PALETTE["inchiostro"] + (255,))
    return img


def contact_shadow(w=300, h=60, alpha=130):
    img = _canvas(w, h)
    d = ImageDraw.Draw(img)
    d.ellipse([4, 4, w - 4, h - 4], fill=PALETTE["viola_scuro"] + (alpha,))
    return img.filter(ImageFilter.GaussianBlur(max(3, h // 6)))


def rim_glow(sprite, rim=PALETTE["azzurro"], glow=PALETTE["rosa"], pad=26):
    """Strato luce: alone + bordo luminoso ricavati dalla sagoma."""
    alpha = sprite.split()[3]
    glow_img = Image.new("RGBA", sprite.size, glow + (0,))
    glow_img.putalpha(alpha.point(lambda v: int(v * 0.55)))
    glow_img = glow_img.filter(ImageFilter.GaussianBlur(pad // 2))
    edge = alpha.filter(ImageFilter.MaxFilter(7))
    edge = Image.fromarray(np.maximum(
        np.asarray(edge).astype(int) - np.asarray(alpha).astype(int),
        0).astype(np.uint8))
    rim_img = Image.new("RGBA", sprite.size, rim + (0,))
    rim_img.putalpha(edge.point(lambda v: int(v * 0.9)))
    out = _canvas(sprite.width + 2 * pad, sprite.height + 2 * pad)
    out.alpha_composite(glow_img, (pad, pad))
    out.alpha_composite(rim_img, (pad, pad))
    return out


# ------------------------------------------------------------- inbetween
def warp_shift(img, dx, dy):
    """Traslazione sub-pixel (flusso ottico approssimato) con canvas."""
    if not dx and not dy:
        return img
    out = Image.new("RGBA", img.size, (0, 0, 0, 0))
    out.alpha_composite(img, (int(round(dx)), int(round(dy))))
    frac_x, frac_y = dx - round(dx), dy - round(dy)
    if frac_x or frac_y:
        shifted = Image.new("RGBA", img.size, (0, 0, 0, 0))
        shifted.alpha_composite(
            img, (int(round(dx)) + (1 if frac_x > 0 else -1),
                  int(round(dy)) + (1 if frac_y > 0 else -1)))
        out = Image.blend(out, shifted,
                          min(1.0, abs(frac_x) + abs(frac_y)) / 2)
    return out


def inbetween(a, b, u, flow=(0.0, 0.0)):
    """In-between tra due pose: warp verso l'altra + crossfade morbido.

    Uccide il cambio posa secco (jerk): a meta' transizione entrambe le
    pose sono traslate verso il punto medio e fuse con peso smootherstep.
    """
    u = min(max(float(u), 0.0), 1.0)
    s = u * u * u * (u * (u * 6 - 15) + 10)
    if b.size != a.size:
        b = b.resize(a.size, Image.LANCZOS)
    dx, dy = flow
    aw = warp_shift(a, dx * s, dy * s)
    bw = warp_shift(b, -dx * (1 - s), -dy * (1 - s))
    return Image.blend(aw, bw, s)


def motion_metrics(frames):
    """frame-diff medio, jerk (variazione del diff), % frame quasi fermi."""
    diffs = []
    prev = None
    for f in frames:
        if f.mode == "RGBA":
            bg = Image.new("RGBA", f.size, (128, 128, 128, 255))
            bg.alpha_composite(f)
            f = bg
        arr = np.asarray(f.convert("L"), dtype=np.float32)
        if prev is not None:
            diffs.append(float(np.abs(arr - prev).mean()))
        prev = arr
    if not diffs:
        return {"frame_diff": 0.0, "jerk": 0.0, "fermi_pct": 100.0, "frame": 0}
    d = np.array(diffs)
    jerk = float(np.abs(np.diff(d)).mean()) if len(d) > 1 else 0.0
    return {"frame_diff": round(float(d.mean()), 3), "jerk": round(jerk, 3),
            "max_frame_diff": round(float(d.max()), 3),
            "fermi_pct": round(float((d < 0.15).mean() * 100), 1),
            "frame": len(diffs) + 1}


# ------------------------------------------------------------ lip-sync
def mouth_for_amplitude(amp, talking=True):
    if not talking or amp < 0.04:
        return "chiusa"
    if amp < 0.14:
        return "piccola"
    if amp < 0.30:
        return "o"
    if amp < 0.55:
        return "aperta"
    return "larga"


def amplitude_track(wav_path, fps=30):
    """Ampiezza RMS per frame da WAV (per bocca sincronizzata vera)."""
    import wave
    with wave.open(str(wav_path)) as wf:
        n, ch, sw, rate = wf.getnframes(), wf.getnchannels(), \
            wf.getsampwidth(), wf.getframerate()
        raw = wf.readframes(n)
    dtype = {1: np.uint8, 2: np.int16, 4: np.int32}[sw]
    data = np.frombuffer(raw, dtype=dtype).astype(np.float32)
    if ch > 1:
        data = data.reshape(-1, ch).mean(axis=1)
    data /= max(1.0, float(np.abs(data).max()))
    per = max(1, int(rate / fps))
    out = []
    for i in range(0, len(data), per):
        seg = data[i:i + per]
        out.append(float(np.sqrt((seg ** 2).mean())) if len(seg) else 0.0)
    return out


def blink_at(t, period=3.4, phase=0.0):
    """Blink naturale: chiusura rapida ogni ~3.4s."""
    u = ((t + phase) % period) / period
    width = 0.045
    if u > width:
        return 0.0
    return math.sin(u / width * math.pi)


# --------------------------------------------------------- plate a strati
def split_plate_layers(plate, width, height):
    """Plate dipinta -> cielo/far/mid/suolo/primo piano separati.

    Le bande orizzontali con sfumatura alpha diventano disegni sovrapposti
    con parallasse diversa: la profondita' nasce dagli strati, non dal piatto.
    """
    img = plate.convert("RGBA").resize((width, int(height * 1.12)),
                                       Image.LANCZOS)
    bands = [("sky", 0.0, 0.42, 0.15), ("far", 0.30, 0.62, 0.35),
             ("mid", 0.52, 0.84, 0.6), ("ground", 0.76, 1.0, 1.0)]
    layers = []
    for name, y0, y1, par in bands:
        top, bot = int(img.height * y0), int(img.height * y1)
        band = img.crop((0, top, width, bot))
        if name != "sky":  # bordo superiore sfumato
            fade = max(8, band.height // 5)
            alpha = np.asarray(band.split()[3]).astype(np.float32)
            ramp = np.linspace(0, 1, fade)[:, None]
            alpha[:fade] *= ramp
            band.putalpha(Image.fromarray(alpha.astype(np.uint8)))
        layers.append(Layer(name, band, z=Z[name], x=width / 2,
                            y=top - int(height * 0.06), anchor=(0.5, 0.0),
                            parallax=par, static=(par < 0.4)))
    # primo piano occludente: silhouette bassa sfocata (profondita')
    fg = _canvas(width, int(height * 0.16))
    d = ImageDraw.Draw(fg)
    rng = np.random.default_rng(11)
    for i in range(9):
        x = i * width / 8 + rng.uniform(-30, 30)
        r = rng.uniform(60, 150)
        d.ellipse([x - r, fg.height - r * .7, x + r, fg.height + r * .5],
                  fill=PALETTE["viola_scuro"] + (200,))
    fg = fg.filter(ImageFilter.GaussianBlur(10))
    layers.append(Layer("foreground", fg, z=Z["foreground"], x=width / 2,
                        y=height, parallax=1.35))
    return layers


PLATE_THEMES = {
    "vulcano": {"sky": [(40, 16, 70), (150, 50, 90), (255, 140, 60)],
                "far": (70, 30, 80), "mid": (45, 25, 60), "ground": (30, 18, 40),
                "accent": (255, 110, 40)},
    "savana": {"sky": [(120, 200, 255), (255, 220, 150), (255, 180, 90)],
               "far": (190, 150, 90), "mid": (215, 175, 95),
               "ground": (230, 195, 110), "accent": (90, 140, 60)},
    "citta-neon": {"sky": [(15, 10, 50), (60, 20, 110), (140, 40, 160)],
                   "far": (35, 25, 80), "mid": (25, 18, 60),
                   "ground": (18, 14, 45), "accent": (80, 230, 255)},
    "spiaggia": {"sky": [(110, 210, 255), (190, 240, 255), (255, 240, 200)],
                 "far": (60, 190, 220), "mid": (250, 225, 170),
                 "ground": (252, 232, 185), "accent": (255, 105, 180)},
    "caramelle": {"sky": [(255, 190, 225), (255, 225, 245), (255, 250, 230)],
                  "far": (255, 150, 200), "mid": (255, 180, 215),
                  "ground": (255, 205, 230), "accent": (150, 90, 255)},
    "pista": {"sky": [(90, 180, 255), (170, 225, 255), (255, 240, 210)],
              "far": (110, 190, 110), "mid": (90, 170, 95),
              "ground": (70, 70, 85), "accent": (255, 210, 60)},
    "arena": {"sky": [(35, 18, 80), (90, 40, 140), (200, 90, 160)],
              "far": (80, 50, 120), "mid": (105, 70, 90),
              "ground": (225, 195, 140), "accent": (255, 210, 60)},
}


def procedural_plate_layers(theme, width, height, seed=7):
    """Plate procedurale a strati per temi senza plate dipinta."""
    cfg = PLATE_THEMES.get(theme, PLATE_THEMES["arena"])
    rng = np.random.default_rng(seed)
    layers = []
    # cielo gradiente + sole/luna + nuvole/stelle
    sky = _canvas(width, int(height * 0.55))
    arr = np.zeros((sky.height, width, 4), dtype=np.uint8)
    stops = cfg["sky"]
    for y in range(sky.height):
        u = y / max(1, sky.height - 1) * (len(stops) - 1)
        i = min(len(stops) - 2, int(u))
        f = u - i
        arr[y, :, :3] = [int(stops[i][c] * (1 - f) + stops[i + 1][c] * f)
                         for c in range(3)]
        arr[y, :, 3] = 255
    sky = Image.fromarray(arr, "RGBA")
    d = ImageDraw.Draw(sky)
    d.ellipse([width * .68, height * .05, width * .68 + 110,
               height * .05 + 110], fill=PALETTE["giallo"] + (255,))
    for _ in range(7):
        x, y, r = rng.uniform(0, width), rng.uniform(20, sky.height * .6), \
            rng.uniform(35, 90)
        d.ellipse([x - r, y - r * .4, x + r, y + r * .4],
                  fill=(255, 255, 255, 150))
    layers.append(Layer("sky", sky, z=Z["sky"], x=width / 2, y=0,
                        anchor=(0.5, 0.0), parallax=0.1, static=True))
    # colline lontane / medie con sagome
    for name, ybase, amp, col, par in (
            ("far", 0.52, 0.10, cfg["far"], 0.3),
            ("mid", 0.66, 0.08, cfg["mid"], 0.55)):
        img = _canvas(width, int(height * 0.4))
        d = ImageDraw.Draw(img)
        pts = [(0, img.height)]
        for x in range(0, width + 40, 40):
            pts.append((x, img.height * (1 - amp * 2.2)
                        + math.sin(x / width * 9 + seed) * height * amp * .4
                        + rng.uniform(-8, 8)))
        pts.append((width, img.height))
        d.polygon(pts, fill=col + (255,))
        layers.append(Layer(name, img, z=Z[name], x=width / 2,
                            y=height * ybase, anchor=(0.5, 0.0), parallax=par))
    # suolo con strisce prospettiche + accenti tema
    ground = _canvas(width, int(height * 0.38))
    d = ImageDraw.Draw(ground)
    d.rectangle([0, 0, width, ground.height], fill=cfg["ground"] + (255,))
    for i in range(6):
        y = ground.height * (i / 6) ** 1.6
        d.line([0, y, width, y], fill=cfg["accent"] + (120,), width=3)
    for i in range(-4, 9):
        d.line([width / 2 + i * 30, 0, width / 2 + i * width * .22,
                ground.height], fill=(0, 0, 0, 60), width=4)
    layers.append(Layer("ground", ground, z=Z["ground"], x=width / 2,
                        y=height * 0.64, anchor=(0.5, 0.0), parallax=1.0))
    # primo piano occludente
    fg = _canvas(width, int(height * 0.14))
    d = ImageDraw.Draw(fg)
    for i in range(8):
        x = i * width / 7 + rng.uniform(-25, 25)
        r = rng.uniform(55, 130)
        d.ellipse([x - r, fg.height - r * .65, x + r, fg.height + r * .5],
                  fill=PALETTE["viola_scuro"] + (190,))
    fg = fg.filter(ImageFilter.GaussianBlur(9))
    layers.append(Layer("foreground", fg, z=Z["foreground"], x=width / 2,
                        y=height, parallax=1.35))
    return layers


def color_script_grade(frame, mood="festa"):
    """Color script per scena: tinta/luce coerenti su tutta la pila."""
    img = frame.convert("RGB")
    if mood == "notte":
        img = ImageEnhance.Brightness(img).enhance(0.88)
        img = ImageEnhance.Color(img).enhance(1.12)
        tint = Image.new("RGB", img.size, (70, 60, 160))
        img = Image.blend(img, tint, 0.10)
    elif mood == "tramonto":
        img = ImageEnhance.Color(img).enhance(1.15)
        tint = Image.new("RGB", img.size, (255, 150, 70))
        img = Image.blend(img, tint, 0.10)
    elif mood == "festa":
        img = ImageEnhance.Color(img).enhance(1.18)
        img = ImageEnhance.Contrast(img).enhance(1.05)
    # vignetta morbida
    w, h = img.size
    y, x = np.mgrid[0:h, 0:w]
    dist = ((x - w / 2) / (w * .72)) ** 2 + ((y - h / 2) / (h * .72)) ** 2
    vig = np.clip(1 - 0.28 * np.maximum(0, dist - 0.55), 0.72, 1.0)
    arr = (np.asarray(img).astype(np.float32) * vig[..., None])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGB")


# ------------------------------------------------- personaggio a strati
@dataclass
class CharacterRig:
    """Personaggio come pila di disegni: corpo + overlays animati a parte."""
    char_id: str
    body: Image.Image
    x: float = 0.0
    ground_y: float = 0.0
    height: float = 400.0
    flip: bool = False
    face_anchor: tuple = (0.5, 0.16)   # frazione del corpo (occhi/bocca)
    expression: str = "neutra"
    mouth: str = "chiusa"
    gaze: tuple = (0.0, 0.0)
    fx: list = field(default_factory=list)
    phase: float = 0.0
    squash: float = 0.0
    rot: float = 0.0
    talking_amp: float = 0.0
    face_overlay: bool = False  # corpi dipinti hanno gia' la faccia: overlay solo su richiesta/ancora nota

    def layers(self, t):
        body = self.body
        if self.flip:
            body = body.transpose(Image.FLIP_LEFT_RIGHT)
        scale = self.height / body.height
        w = int(body.width * scale)
        sx = 1 + self.squash
        sy = 1 - self.squash * 0.8
        body_r = body.resize((max(2, int(w * sx)), max(2, int(self.height * sy))),
                             Image.LANCZOS)
        if self.rot:
            body_r = body_r.rotate(self.rot, resample=Image.BICUBIC, expand=True)
        bob = -abs(math.sin(t * 2.2 * math.pi + self.phase)) * self.height * 0.012
        breathe = 1 + math.sin(t * 1.6 * math.pi + self.phase) * 0.008
        body_r = body_r.resize((body_r.width, int(body_r.height * breathe)),
                               Image.LANCZOS)
        out = [Layer(f"{self.char_id}:ombra",
                     contact_shadow(int(w * .85), int(self.height * .07)),
                     z=Z["shadow"], x=self.x, y=self.ground_y + 6),
               Layer(f"{self.char_id}:luce", rim_glow(body_r), z=Z["body"] - 1,
                     x=self.x, y=self.ground_y + bob, blend="screen",
                     opacity=0.8),
               Layer(f"{self.char_id}:corpo", body_r, z=Z["body"], x=self.x,
                     y=self.ground_y + bob, bob_amp=0, phase=self.phase)]
        if not self.face_overlay:
            for i, kind in enumerate(self.fx):
                fx_img = draw_fx(kind, w=int(w * 1.15), h=int(self.height * .4),
                                 seed=int(t * 4) + i * 31)
                out.append(Layer(f"{self.char_id}:fx-{kind}", fx_img, z=Z["fx"],
                                 x=self.x, y=self.ground_y - self.height * .55 + bob,
                                 anchor=(0.5, 0.5), lag=0.06 + i * 0.03,
                                 bob_amp=self.height * 0.01, phase=self.phase + i))
            return out
        # faccia: occhi + bocca disegni separati, ancorati e con lag proprio
        fx = self.x + (self.face_anchor[0] - 0.5) * w * (1 if not self.flip else -1)
        fy = self.ground_y - self.height * (1 - self.face_anchor[1]) + bob
        eyes = draw_eyes(self.expression, blink_at(t, phase=self.phase),
                         self.gaze, w=int(w * .52), h=int(self.height * .11))
        out.append(Layer(f"{self.char_id}:occhi", eyes, z=Z["eyes"], x=fx,
                         y=fy, anchor=(0.5, 0.5), lag=0.03,
                         bob_amp=self.height * 0.004, phase=self.phase))
        mouth_shape = mouth_for_amplitude(self.talking_amp) \
            if self.talking_amp > 0 else self.mouth
        mouth = draw_mouth(mouth_shape, w=int(w * .30),
                           h=int(self.height * .075))
        out.append(Layer(f"{self.char_id}:bocca", mouth, z=Z["mouth"], x=fx,
                         y=fy + self.height * 0.075, anchor=(0.5, 0.5),
                         lag=0.02, bob_amp=self.height * 0.003,
                         phase=self.phase))
        for i, kind in enumerate(self.fx):
            fx_img = draw_fx(kind, w=int(w * 1.15), h=int(self.height * .4),
                             seed=int(t * 4) + i * 31)
            out.append(Layer(f"{self.char_id}:fx-{kind}", fx_img, z=Z["fx"],
                             x=self.x, y=self.ground_y - self.height * .55 + bob,
                             anchor=(0.5, 0.5), lag=0.06 + i * 0.03,
                             bob_amp=self.height * 0.01, phase=self.phase + i))
        return out


def run_cycle_pose(t, frames=4, rate=9.0):
    """Indice frame del ciclo corsa (pose vere, non una sola che rimbalza)."""
    return int(t * rate) % max(1, frames)


def load_manifest(path=None):
    p = Path(path).expanduser() if path else default_assets_path()
    mf = p / "manifest.json"
    if not mf.exists():
        return p, {}
    return p, json.loads(mf.read_text(encoding="utf-8"))


def sprite_from_manifest(manifest, base, char_id, pose):
    entry = (manifest.get("characters", {}).get(char_id, {})
             .get("poses", {}).get(pose))
    if not entry:
        return None
    f = Path(base) / entry["file"]
    return Image.open(f).convert("RGBA") if f.exists() else None
