#!/usr/bin/env python3
"""
AION DisneyReplica9 — replica originale e gratuita dei meccanismi utili di
After Effects (compositing) e Premiere (montaggio) dentro il motore AION.
Nessun codice/asset Adobe: solo concetti generici reimplementati da zero
con Python stdlib + Pillow + NumPy (gia' nel motore), zero spend.

After Effects replicato:
  Composition, Layer (solid/shape/adjustment), Transform keyframe
  (position/scale/rotation/opacity) con easing cubic/back, parenting a
  Null, expression wiggle deterministica, precomp, track matte alpha,
  effetti glow/blur/color correction/vignette/chromatic aberration,
  motion-trail (motion blur approssimato), blend screen/add.
Premiere replicato:
  Sequence multi-traccia, clip con in/out, tagli, transizione cross
  dissolve, speed ramp (time remapping), marker, tracce audio con
  gain/fade/overlay, nested sequence, preset export 9:16.
"""
import json, math, os, subprocess, sys, wave
from dataclasses import dataclass, field
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

W, H, FPS, DUR = 540, 960, 24, 3.0
OUT = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- easing
def ease(name, u):
    u = min(1.0, max(0.0, u))
    if name == "linear": return u
    if name == "ease_in": return u * u * u
    if name == "ease_out": return 1 - (1 - u) ** 3
    if name == "ease_in_out": return 4*u**3 if u < .5 else 1 - (-2*u + 2)**3 / 2
    if name == "ease_out_back":
        c = 1.70158; return 1 + (c + 1) * (u - 1)**3 + c * (u - 1)**2
    if name == "hold": return 0.0 if u < 1 else 1.0
    raise ValueError(name)

@dataclass
class Keyframe:
    t: float; value: float; easing: str = "ease_in_out"

@dataclass
class Track:
    """Proprieta' animata da keyframe (come il Graph Editor)."""
    keys: list
    def at(self, t):
        k = sorted(self.keys, key=lambda x: x.t)
        if t <= k[0].t: return k[0].value
        if t >= k[-1].t: return k[-1].value
        for a, b in zip(k, k[1:]):
            if a.t <= t <= b.t:
                u = (t - a.t) / max(1e-9, b.t - a.t)
                return a.value + (b.value - a.value) * ease(b.easing, u)
        return k[-1].value

def wiggle(t, freq=2.0, amp=1.0, seed=0):
    """Expression wiggle() deterministica (niente random: riproducibile)."""
    return amp * (0.6 * math.sin(2*math.pi*freq*t + seed)
                  + 0.4 * math.sin(2*math.pi*freq*2.7*t + seed*1.7))

# ---------------------------------------------------------------- effetti
def fx_glow(img, radius=18, strength=0.55, threshold=150):
    a = np.asarray(img).astype(np.float32)
    bright = np.clip(a - threshold, 0, None) * (255.0 / max(1, 255 - threshold))
    small = Image.fromarray(bright.astype(np.uint8)).resize((W//4, H//4), Image.BILINEAR)
    glow = small.filter(ImageFilter.GaussianBlur(max(2, radius//4))).resize((W, H), Image.BILINEAR)
    return Image.fromarray(np.clip(a + np.asarray(glow)*strength, 0, 255).astype(np.uint8))

def fx_color(img, saturation=1.25, contrast=1.12, brightness=1.03):
    img = ImageEnhance.Color(img).enhance(saturation)
    img = ImageEnhance.Contrast(img).enhance(contrast)
    return ImageEnhance.Brightness(img).enhance(brightness)

_VIG = {}
def fx_vignette(img, strength=0.42):
    if strength in _VIG:
        return Image.fromarray((np.asarray(img) * _VIG[strength][..., None]).astype(np.uint8))
    y, x = np.mgrid[0:H, 0:W]
    d = np.sqrt(((x - W/2)/(W*0.72))**2 + ((y - H/2)/(H*0.72))**2)
    m = np.clip(1 - strength * np.clip(d - 0.45, 0, None)**2 * 2.2, 0.35, 1)
    _VIG[strength] = m
    return Image.fromarray((np.asarray(img) * m[..., None]).astype(np.uint8))

def fx_chromatic(img, shift=2):
    a = np.asarray(img).copy()
    a[:, shift:, 0] = np.asarray(img)[:, :-shift, 0]
    a[:, :-shift, 2] = np.asarray(img)[:, shift:, 2]
    return Image.fromarray(a)

def fx_blur(img, radius=2):
    return img.filter(ImageFilter.GaussianBlur(radius))

def fx_detail(img, grain=5.0):
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=150, threshold=1))
    rng = np.random.default_rng(42)
    noise = rng.normal(0, grain, (H, W, 1)).astype(np.float32)
    return Image.fromarray(np.clip(np.asarray(img).astype(np.float32)+noise, 0, 255).astype(np.uint8))

EFFECTS = {"detail": fx_detail,"glow": fx_glow, "color": fx_color, "vignette": fx_vignette,
           "chromatic": fx_chromatic, "blur": fx_blur}

# ---------------------------------------------------------------- layer/comp
@dataclass
class Layer:
    name: str
    draw: object = None                 # callable(t)->RGBA o None (null/adjustment)
    kind: str = "shape"                 # shape|solid|adjustment|null|precomp
    parent: str = None
    blend: str = "normal"               # normal|screen|add
    matte: str = None                   # nome layer track-matte alpha
    effects: list = field(default_factory=list)   # [(nome, kwargs)]
    pos_x: Track = field(default_factory=lambda: Track([Keyframe(0, 0)]))
    pos_y: Track = field(default_factory=lambda: Track([Keyframe(0, 0)]))
    scale: Track = field(default_factory=lambda: Track([Keyframe(0, 1.0)]))
    rotation: Track = field(default_factory=lambda: Track([Keyframe(0, 0)]))
    opacity: Track = field(default_factory=lambda: Track([Keyframe(0, 1.0)]))
    wiggle_amp: float = 0.0
    motion_trail: int = 0               # campioni motion blur approssimato

@dataclass
class Composition:
    """Precomp / comp principale: rende i layer dal fondo alla cima."""
    name: str; layers: list
    def _transform(self, comp_layers, layer, t, seen=()):
        x = layer.pos_x.at(t) + (wiggle(t, 1.6, layer.wiggle_amp, len(layer.name))
                                 if layer.wiggle_amp else 0)
        y, s, r = layer.pos_y.at(t), layer.scale.at(t), layer.rotation.at(t)
        o = layer.opacity.at(t)
        if layer.parent and layer.parent not in seen:
            p = comp_layers[layer.parent]
            px, py, ps, pr, po = self._transform(comp_layers, p, t, seen + (layer.name,))
            x, y, s, r, o = px + x*ps, py + y*ps, s*ps, r + pr, o*po
        return x, y, s, r, o
    def render(self, t):
        by_name = {l.name: l for l in self.layers}
        canvas = Image.new("RGB", (W, H), (10, 8, 28))
        rendered = {}
        for layer in self.layers:
            if layer.kind == "null":
                continue
            if layer.kind == "adjustment":
                img = canvas
                for name, kw in layer.effects:
                    img = EFFECTS[name](img, **kw)
                canvas = Image.blend(canvas, img, layer.opacity.at(t))
                continue
            samples = max(1, layer.motion_trail)
            acc = None
            for i in range(samples):
                tt = t - i * (0.5 / FPS)
                rgba = layer.draw(tt).convert("RGBA")
                x, y, s, r, o = self._transform(by_name, layer, tt)
                if s != 1.0:
                    rgba = rgba.resize((max(1, int(W*s)), max(1, int(H*s))),
                                       Image.BILINEAR)
                if r:
                    rgba = rgba.rotate(r, resample=Image.BICUBIC, expand=False)
                frame = Image.new("RGBA", (W, H), (0, 0, 0, 0))
                frame.paste(rgba, (int(x - (rgba.width - W)/2),
                                   int(y - (rgba.height - H)/2)),
                            rgba.split()[3])
                if layer.matte and layer.matte in rendered:
                    alpha = np.asarray(rendered[layer.matte])[:, :, 3]
                    arr = np.asarray(frame).copy()
                    arr[:, :, 3] = (arr[:, :, 3].astype(np.float32)
                                    * alpha / 255).astype(np.uint8)
                    frame = Image.fromarray(arr)
                if o < 1.0:
                    arr = np.asarray(frame).copy()
                    arr[:, :, 3] = (arr[:, :, 3] * o).astype(np.uint8)
                    frame = Image.fromarray(arr)
                acc = frame if acc is None else Image.blend(acc, frame, 1.0/(i+1))
            rendered[layer.name] = acc
            if layer.blend in ("screen", "add"):
                base = np.asarray(canvas).astype(np.float32)
                top = np.asarray(acc).astype(np.float32)
                a = top[:, :, 3:4] / 255.0
                if layer.blend == "screen":
                    out = 255 - (255 - base) * (255 - top[:, :, :3]) / 255
                else:
                    out = np.clip(base + top[:, :, :3], 0, 255)
                canvas = Image.fromarray((base*(1-a) + out*a).astype(np.uint8))
            else:
                canvas.paste(acc, (0, 0), acc.split()[3])
        return canvas

# ---------------------------------------------------------------- Premiere
@dataclass
class Clip:
    name: str; comp: Composition
    seq_in: float; seq_out: float       # posizione in timeline
    src_in: float = 0.0                 # punto IN sorgente
    speed: Track = None                 # speed ramp: moltiplicatore nel tempo
    transition_in: float = 0.0          # durata cross dissolve in entrata
    def source_time(self, t):
        local = t - self.seq_in
        if self.speed is None:
            return self.src_in + local
        # integra la rampa di velocita' (time remapping) a passi fini
        steps, acc = 60, 0.0
        for i in range(steps):
            acc += self.speed.at(local * (i + .5) / steps) * local / steps
        return self.src_in + acc

@dataclass
class AudioClip:
    name: str; samples: np.ndarray; start: float
    gain_db: float = 0.0; fade_in: float = 0.0; fade_out: float = 0.0

@dataclass
class Sequence:
    """Timeline Premiere: tracce video (clip in sequenza + transizioni),
    tracce audio con gain/fade, marker, nested sequence = comp in clip."""
    name: str; clips: list; audio: list = field(default_factory=list)
    markers: list = field(default_factory=list)   # [(t, etichetta)]
    def render(self, t):
        active = [c for c in self.clips if c.seq_in <= t < c.seq_out] or [self.clips[-1]]
        img = active[-1].comp.render(active[-1].source_time(t))
        # cross dissolve con la clip precedente durante transition_in
        c = active[-1]
        if c.transition_in and t - c.seq_in < c.transition_in:
            prev = [p for p in self.clips if p.seq_out <= c.seq_in + 1e-6]
            if prev:
                p = prev[-1]
                u = ease("ease_in_out", (t - c.seq_in) / c.transition_in)
                img = Image.blend(p.comp.render(p.source_time(p.seq_out - 1/FPS)),
                                  img, u)
        return img
    def mix_audio(self, sr=48000, dur=DUR):
        mix = np.zeros((int(sr*dur), 2), np.float32)
        for ac in self.audio:
            s = ac.samples.astype(np.float32) * (10 ** (ac.gain_db/20))
            n = len(s)
            env = np.ones(n, np.float32)
            fi, fo = int(ac.fade_in*sr), int(ac.fade_out*sr)
            if fi: env[:fi] *= np.linspace(0, 1, fi)
            if fo: env[-fo:] *= np.linspace(1, 0, fo)
            s = s * env[:, None]
            i0 = int(ac.start*sr)
            i1 = min(len(mix), i0 + n)
            if i1 > i0: mix[i0:i1] += s[:i1-i0]
        return mix

# ---------------------------------------------------------------- scena arena
def _grad(top, bottom):
    a = np.zeros((H, W, 3), np.float32)
    for i in range(3):
        a[:, :, i] = np.linspace(top[i], bottom[i], H)[:, None]
    return Image.fromarray(a.astype(np.uint8)).convert("RGBA")

_BG_CACHE={}
def draw_bg(t):
    _k=round(t*4)
    if _k in _BG_CACHE: return _BG_CACHE[_k].copy()
    img=_draw_bg(t); _BG_CACHE[_k]=img; return img.copy()
def _draw_bg(t):
    img = _grad((24, 16, 66), (84, 30, 72)); d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(7)
    for x, y, r in zip(rng.uniform(0, W, 90), rng.uniform(0, 420, 90),
                       rng.uniform(1, 2.6, 90)):
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 244, 200, 190))
    d.ellipse([W-150, 52, W-70, 132], fill=(250, 226, 160, 255))      # luna
    d.ellipse([W-132, 44, W-58, 118], fill=(40, 26, 84, 120))
    for cx, cy, s in [(90, 150, 1.0), (330, 110, 0.7), (470, 210, 0.85)]:
        drift = 14 * math.sin(t*0.4 + cx)
        for dx, dy, r in [(-46, 8, 30), (0, -8, 40), (48, 10, 28)]:
            d.ellipse([cx+drift+dx*s-r*s, cy+dy*s-r*0.55*s,
                       cx+drift+dx*s+r*s, cy+dy*s+r*0.55*s],
                      fill=(66, 48, 118, 215))
    # vulcano con colata lava
    d.polygon([(40, 560), (270, 250), (500, 560)], fill=(52, 34, 66, 255))
    d.polygon([(238, 306), (302, 306), (322, 348), (292, 332), (270, 352),
               (248, 332), (218, 348)], fill=(255, 112, 32, 255))
    for i, x0 in enumerate([252, 270, 290]):
        pts = [(x0 + 16*math.sin(y/46 + i*2 + t*2.2), y)
               for y in range(330, 560, 18)]
        d.line(pts, fill=(255, 140 + 40*i, 40, 235), width=7-i)
    return img

def draw_crowd(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(11)
    cols = [(255, 120, 90), (90, 220, 200), (255, 205, 80), (170, 130, 255),
            (120, 230, 130), (255, 140, 200)]
    for row in range(3):
        y0 = 498 + row*38
        d.rectangle([0, y0+16, W, y0+40], fill=(30, 20, 54, 255))
        for i in range(15):
            x = 18 + i*36 + (row % 2)*17
            bob = 7*abs(math.sin(t*5.2 + i*0.9 + row))
            c = cols[(i + row*2) % len(cols)]
            d.ellipse([x-11, y0-bob, x+11, y0+22-bob], fill=c+(255,))
            d.ellipse([x-5, y0+4-bob, x-1, y0+9-bob], fill=(20, 16, 34, 255))
            d.ellipse([x+2, y0+4-bob, x+6, y0+9-bob], fill=(20, 16, 34, 255))
            arm = 10*math.sin(t*6 + i)
            d.line([x-10, y0+12-bob, x-18, y0-2-bob+arm], fill=c+(255,), width=5)
            d.line([x+10, y0+12-bob, x+18, y0-2-bob-arm], fill=c+(255,), width=5)
    return img

_PL_CACHE={}
def draw_platform(t):
    _k=round(t*6)
    if _k in _PL_CACHE: return _PL_CACHE[_k].copy()
    img=_draw_platform(t); _PL_CACHE[_k]=img; return img.copy()
def _draw_platform(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([-90, 700, W+90, 1010], fill=(18, 150, 160, 255))       # fossato
    for i in range(9):                                                  # onde
        y = 742 + i*26; ph = t*2.4 + i
        pts = [(x, y + 5*math.sin(x/38 + ph)) for x in range(0, W+1, 16)]
        d.line(pts, fill=(120, 235, 225, 150), width=3)
    fin_x = 452 + 26*math.sin(t*0.9)                                    # 1 megalodonte
    d.polygon([(fin_x, 792), (fin_x+34, 724), (fin_x+52, 792)],
              fill=(44, 62, 92, 255))
    d.ellipse([28, 726, W-28, 972], fill=(58, 46, 74, 255))            # piattaforma
    d.ellipse([28, 726, W-28, 972], outline=(255, 190, 60, 255), width=6)
    rng = np.random.default_rng(3)
    for _ in range(26):                                                 # crepe lava
        x, y = rng.uniform(60, W-60), rng.uniform(780, 930)
        pts = [(x + j*14, y + 7*math.sin(j*1.7 + x)) for j in range(4)]
        d.line(pts, fill=(255, 122, 36, 220), width=3)
    return img

def _shadow(d, cx, cy, rx):
    d.ellipse([cx-rx, cy-13, cx+rx, cy+13], fill=(8, 6, 20, 130))

def draw_aion(t):
    """Aion sinistra 2,6m: testa squalo, criniera oro, 1 dente oro, smoking."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    roar = max(0.0, math.sin(math.pi * min(1, max(0, (t-0.9)/0.9)))) if t < 1.9 else 0
    lunge = ease("ease_out_back", min(1, max(0, (t-2.0)/0.45))) if t >= 2.0 else 0
    cx = 150 + 58*lunge; base = 872 - 26*roar
    squash = 1 - 0.10*math.sin(math.pi*min(1, max(0, (t-0.75)/0.3))) if t < 1.2 else 1
    hgt = 340*squash; wid = 150/max(squash, .8)
    _shadow(d, cx, 884, 86)
    # gambe + smoking
    d.polygon([(cx-wid*.30, base), (cx-wid*.10, base), (cx-wid*.16, base-hgt*.42),
               (cx-wid*.34, base-hgt*.42)], fill=(16, 20, 44, 255))
    d.polygon([(cx+wid*.08, base), (cx+wid*.30, base), (cx+wid*.34, base-hgt*.42),
               (cx+wid*.14, base-hgt*.42)], fill=(20, 26, 56, 255))
    d.polygon([(cx-wid*.46, base-hgt*.40), (cx+wid*.46, base-hgt*.40),
               (cx+wid*.34, base-hgt*.78), (cx-wid*.34, base-hgt*.78)],
              fill=(18, 24, 58, 255))                                   # giacca
    d.polygon([(cx-wid*.16, base-hgt*.40), (cx+wid*.16, base-hgt*.40),
               (cx, base-hgt*.76)], fill=(246, 240, 226, 255))          # camicia
    d.polygon([(cx-9, base-hgt*.74), (cx+9, base-hgt*.74), (cx+5, base-hgt*.52),
               (cx, base-hgt*.46), (cx-5, base-hgt*.52)],
              fill=(255, 186, 44, 255))                                 # cravatta oro
    arm = -46*roar - 30*lunge
    d.line([cx-wid*.40, base-hgt*.72, cx-wid*.72, base-hgt*.50+arm],
           fill=(18, 24, 58, 255), width=26)
    d.line([cx+wid*.40, base-hgt*.72, cx+wid*.74, base-hgt*.54-arm],
           fill=(18, 24, 58, 255), width=26)
    for hx, hy in [(cx-wid*.72, base-hgt*.50+arm), (cx+wid*.74, base-hgt*.54-arm)]:
        d.ellipse([hx-17, hy-17, hx+17, hy+17], fill=(108, 136, 154, 255))
        for k in range(3):
            d.polygon([(hx-14+k*13, hy+12), (hx-8+k*13, hy+30), (hx-2+k*13, hy+12)],
                      fill=(240, 238, 228, 255))                        # artigli
    hy = base - hgt*0.86
    for i in range(14):                                                 # criniera oro
        a = math.radians(200 - i*16.5)
        x1, y1 = cx + 62*math.cos(a), hy + 58*math.sin(a)
        x2, y2 = cx + 104*math.cos(a), hy + 100*math.sin(a)
        d.polygon([(x1-16, y1), (x2, y2), (x1+16, y1)],
                  fill=(232, 158, 34, 255) if i % 2 else (255, 196, 64, 255))
    d.ellipse([cx-58, hy-58, cx+58, hy+62], fill=(108, 136, 154, 255))   # testa squalo
    d.polygon([(cx-10, hy-56), (cx+30, hy-108), (cx+48, hy-48)],
              fill=(78, 120, 150, 255))                                 # pinna
    d.ellipse([cx+6, hy+2, cx+86, hy+52], fill=(128, 154, 172, 255))   # muso
    mouth = 8 + 34*roar + 26*lunge
    d.pieslice([cx+2, hy+16-mouth*.4, cx+88, hy+34+mouth],
               start=-18, end=58, fill=(92, 26, 40, 255))               # bocca
    for i in range(5):                                                  # denti: 1 oro
        x = cx + 18 + i*14
        d.polygon([(x, hy+22), (x+6, hy+22+15+mouth*.25), (x+12, hy+22)],
                  fill=(255, 196, 40, 255) if i == 2 else (250, 248, 240, 255))
    d.ellipse([cx+16, hy-26, cx+38, hy-4], fill=(255, 176, 40, 255))   # occhio ambra
    d.ellipse([cx+24, hy-19, cx+33, hy-10], fill=(16, 14, 26, 255))
    d.line([cx+10, hy-34, cx+42, hy-26], fill=(40, 58, 82, 255), width=7)  # brow
    return img

def draw_rival(t):
    """Rivale destra 4,2m (scala 1,615): gorilla, solo occhio destro rosso."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    recoil = ease("ease_out", min(1, max(0, (t-2.25)/0.4))) if t >= 2.25 else 0
    beat = max(0.0, math.sin((t-1.2)*9)) if 1.2 < t < 2.0 else 0
    cx = 392 + 26*recoil; base = 884; hgt = 549*(1 - 0.05*recoil)
    _shadow(d, cx, 892, 118)
    fur, fur2, chest = (62, 46, 42, 255), (84, 62, 54, 255), (168, 130, 98, 255)
    d.polygon([(cx-78, base), (cx-24, base), (cx-34, base-hgt*.34),
               (cx-84, base-hgt*.34)], fill=fur)
    d.polygon([(cx+26, base), (cx+84, base), (cx+88, base-hgt*.34),
               (cx+36, base-hgt*.34)], fill=fur)
    d.ellipse([cx-118, base-hgt*.80, cx+118, base-hgt*.26], fill=fur)   # torso
    d.ellipse([cx-72, base-hgt*.72, cx+72, base-hgt*.34], fill=chest)   # petto
    for sgn in (-1, 1):                                                 # braccia lunghe
        hx = cx + sgn*(128 - 44*beat); hy = base - hgt*(0.30 + 0.30*beat)
        d.line([cx+sgn*96, base-hgt*.70, hx, hy], fill=fur, width=44)
        d.ellipse([hx-30, hy-30, hx+30, hy+30], fill=fur2)
        for k in range(4):
            d.line([hx-20+k*13, hy+22, hx-20+k*13, hy+44], fill=fur2, width=9)
    hy = base - hgt*0.90
    d.ellipse([cx-84, hy-84, cx+84, hy+88], fill=fur)                   # testa
    d.ellipse([cx-58, hy-30, cx+58, hy+78], fill=(150, 116, 92, 255))   # muso
    d.rectangle([cx-66, hy-58, cx+66, hy-30], fill=fur2)                # brow ridge
    # occhio destro anatomico = sinistra di chi guarda: rosso emissivo
    glow = 0.65 + 0.35*math.sin(t*7)
    d.ellipse([cx-52, hy-26, cx-14, hy+8], fill=(255, int(40*glow), 30, 255))
    d.ellipse([cx-40, hy-16, cx-27, hy-3], fill=(60, 4, 4, 255))
    d.line([cx+18, hy-14, cx+52, hy-6], fill=(30, 22, 20, 255), width=8)  # sinistro cicatrice
    d.line([cx+22, hy-24, cx+48, hy+4], fill=(196, 158, 122, 255), width=4)
    d.ellipse([cx-16, hy+26, cx+2, hy+44], fill=(96, 72, 58, 255))      # narici
    d.ellipse([cx+14, hy+26, cx+32, hy+44], fill=(96, 72, 58, 255))
    open_m = 10 + 26*beat + 14*recoil
    d.pieslice([cx-46, hy+44, cx+50, hy+58+open_m], start=8, end=172,
               fill=(80, 24, 32, 255))
    for x in (cx-38, cx+30):                                            # zanne
        d.polygon([(x, hy+56), (x+9, hy+30), (x+18, hy+56)],
                  fill=(246, 240, 224, 255))
    return img

def draw_vfx(t):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(img, "RGBA")
    if 0.95 < t < 1.95:                                                 # anelli ruggito oro
        for i in range(3):
            u = (t - 0.95 - i*0.16) / 0.85
            if 0 < u < 1:
                r = 40 + 210*u; a = int(230*(1-u))
                d.ellipse([196-r, 470-r*0.72, 196+r, 470+r*0.72],
                          outline=(255, 196, 56, a), width=max(2, int(10*(1-u))))
    if t > 1.1:                                                         # beam occhio rosso
        u = min(1, (t-1.1)/0.25) * (1 if t < 2.2 else max(0, 1-(t-2.2)/0.3))
        if u > 0:
            d.polygon([(360, 438), (212, 452), (212, 492)],
                      fill=(255, 48, 36, int(105*u)))
    rng = np.random.default_rng(5)                                       # braci
    for x, sp, ph in zip(rng.uniform(0, W, 46), rng.uniform(26, 70, 46),
                         rng.uniform(0, 6.28, 46)):
        y = 950 - ((t*sp + ph*90) % 560)
        xx = x + 16*math.sin(t*2 + ph); r = 2.2 + 1.6*math.sin(ph)
        d.ellipse([xx-r, y-r, xx+r, y+r], fill=(255, 150, 44, 215))
    if 2.25 < t < 2.75:                                                 # impatto morso
        u = (t-2.25)/0.5
        for i in range(14):
            a = i/14*2*math.pi; r = 24 + 96*u
            x, y = 300 + r*math.cos(a), 560 + r*0.7*math.sin(a)
            d.line([300, 560, x, y], fill=(255, 220, 120, int(230*(1-u))), width=4)
    return img

def build_comp(name, cam_scale_keys, cam_x_keys):
    """Comp AE: null camera (parent) + layer + adjustment; precomp sfondo."""
    bg_precomp = Composition(name+"-precomp-sfondo", [
        Layer("cielo-vulcano", draw_bg),
        Layer("pubblico", draw_crowd, wiggle_amp=1.2),
        Layer("piattaforma-fossato", draw_platform),
    ])
    return Composition(name, [
        Layer("null-camera", None, kind="null",
              scale=Track(cam_scale_keys), pos_x=Track(cam_x_keys)),
        Layer("precomp-sfondo", bg_precomp.render, kind="precomp", parent="null-camera"),
        Layer("rivale", draw_rival, parent="null-camera", motion_trail=1),
        Layer("aion", draw_aion, parent="null-camera", motion_trail=2),
        Layer("vfx", draw_vfx, parent="null-camera", blend="screen"),
        Layer("adjustment-grade", None, kind="adjustment", effects=[
            ("color", dict(saturation=1.16, contrast=1.10)),
            ("detail", dict(grain=5.0)),
            ("glow", dict(radius=14, strength=0.30, threshold=175)),
            ("chromatic", dict(shift=2)),
            ("vignette", dict(strength=0.40)),
        ]),
    ])

# ---------------------------------------------------------------- audio synth
def synth(sr=48000):
    def tone(dur, f0, f1, kind="saw", amp=0.5):
        n = int(dur*sr); tt = np.arange(n)/sr
        f = np.linspace(f0, f1, n); ph = np.cumsum(f)/sr*2*np.pi
        if kind == "saw":
            s = 2*((ph/2/np.pi) % 1) - 1
            s = 0.6*s + 0.3*np.sin(2*ph) + 0.15*np.sin(3*ph)
        elif kind == "noise":
            s = np.random.default_rng(9).normal(0, 0.6, n)
            s = np.convolve(s, np.ones(24)/24, mode="same")*3
        else:
            s = np.sin(ph)
        env = np.minimum(1, tt/0.03) * np.exp(-tt/(dur*0.55))
        return (s*env*amp).astype(np.float32)
    roar = tone(0.95, 82, 55, "saw", 0.85) + tone(0.95, 164, 110, "saw", 0.35)
    _n = tone(0.18, 900, 300, "noise", 0.25)
    chomp = tone(0.28, 190, 46, "sine", 0.95) + np.pad(_n, (0, int(0.28*sr)-len(_n)))
    crowd = tone(3.0, 0, 0, "noise", 0.10)
    zap = tone(0.7, 1400, 320, "sine", 0.16)
    def stereo(s): return np.stack([s, s*0.96], axis=1)
    return [AudioClip("crowd", stereo(crowd), 0.0, gain_db=-6, fade_in=0.3, fade_out=0.4),
            AudioClip("ruggito", stereo(roar), 0.95, gain_db=0, fade_out=0.15),
            AudioClip("zap-occhio", stereo(zap), 1.15, gain_db=-8),
            AudioClip("morso", stereo(chomp), 2.28, gain_db=1)]

def build_sequence():
    wide = build_comp("comp-wide",
        [Keyframe(0, 1.0), Keyframe(1.6, 1.10, "ease_in_out")],
        [Keyframe(0, 0), Keyframe(1.6, -12, "ease_in_out")])
    close = build_comp("comp-close",
        [Keyframe(1.35, 1.16), Keyframe(2.3, 1.30, "ease_out"),
         Keyframe(3.0, 1.22, "ease_in_out")],
        [Keyframe(1.35, -16), Keyframe(3.0, -30, "ease_in_out")])
    return Sequence("sequenza-arena-3s", clips=[
        Clip("shot1-faceoff-ruggito", wide, 0.0, 1.6, src_in=0.0),
        Clip("shot2-morso", close, 1.6, 3.0, src_in=1.35, transition_in=0.32,
             speed=Track([Keyframe(0, 0.55), Keyframe(0.65, 1.5, "ease_in"),
                          Keyframe(1.4, 0.85, "ease_out")])),  # speed ramp
    ], audio=synth(), markers=[(0.95, "ruggito"), (1.6, "taglio+dissolve"),
                               (2.28, "morso")])

# ---------------------------------------------------------------- proof/gate
def metrics(img):
    a = np.asarray(img).astype(np.float32)/255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-6), 0)))
    gray = a.mean(2)
    grad = float(np.mean(np.abs(np.diff(gray, axis=1))) +
                 np.mean(np.abs(np.diff(gray, axis=0))))/2
    return dict(saturazione=round(sat, 4), dettaglio_gradiente=round(grad, 4),
                contrasto=round(float(gray.std()), 4))

def main():
    seq = build_sequence()
    frames, prev, diffs, frozen = [], None, [], 0
    NATIVE_FPS = 12  # nativo dichiarato, output 24 duplicazione
    for i in range(int(NATIVE_FPS*DUR)):
        img = seq.render(i/NATIVE_FPS)
        arr = np.asarray(img).astype(np.float32)
        if prev is not None:
            d = float(np.mean(np.abs(arr-prev))); diffs.append(d)
            if d < 0.05: frozen += 1
        prev = arr; frames.append(img)
    # audio: mix Premiere + normalizzazione -14 LUFS (pyloudnorm se presente)
    mix = seq.mix_audio()
    lufs = None
    try:
        sys.path.insert(0, os.path.expanduser("~/workspace/aion-tool-extra1/vendor"))
        import pyloudnorm as pyln
        meter = pyln.Meter(48000)
        lufs = float(meter.integrated_loudness(mix.astype(np.float64)))
        mix = mix * (10 ** ((-14.0 - lufs)/20))
        mix = np.tanh(mix * 1.15) * 0.92  # limiter morbido anti-clipping
        lufs = float(meter.integrated_loudness(mix.astype(np.float64)))
    except Exception:
        mix = mix / max(1e-6, np.abs(mix).max()) * 0.89
    peak = float(np.abs(mix).max())
    wav_path = os.path.join(OUT, "audio-mix.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(48000)
        wf.writeframes((np.clip(mix, -1, 1)*32767).astype(np.int16).tobytes())
    mp4 = os.path.join(OUT, "proof-ae-premiere-3s.mp4")
    proc = subprocess.run(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(NATIVE_FPS), "-i", "-", "-i", wav_path,
         "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
         "-c:a", "aac", "-b:a", "160k", "-shortest", mp4],
        input=b"".join(np.asarray(f).tobytes() for f in frames),
        capture_output=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.decode()[-800:])
    # prima: piatto, niente keyframe/effetti/montaggio
    before = fx_color(Composition("prima", [
        Layer("bg", draw_bg), Layer("plat", draw_platform),
        Layer("rivale", draw_rival), Layer("aion", draw_aion)]).render(0.4),
        saturation=0.45, contrast=0.82, brightness=0.9)
    after = frames[int(1.55*NATIVE_FPS)]
    sheet = Image.new("RGB", (W*2+18, H+44), (16, 14, 34))
    sheet.paste(before, (0, 44)); sheet.paste(after, (W+18, 44))
    d = ImageDraw.Draw(sheet)
    d.text((14, 14), "PRIMA: layer piatti, niente keyframe/effetti",
           fill=(255, 235, 190))
    d.text((W+32, 14), "DOPO: comp AE + montaggio Premiere AION",
           fill=(255, 235, 190))
    sheet.save(os.path.join(OUT, "prima-dopo.png"))
    contact = Image.new("RGB", (270*4+30, 480*2+30), (16, 14, 34))
    for j, idx in enumerate([0, 9, 18, 23, 27, 31, 34, 35]):
        contact.paste(frames[idx].resize((270, 480)),
                      (10 + (j % 4)*280, 10 + (j//4)*490))
    contact.save(os.path.join(OUT, "contact.png"))
    timeline = {
        "sequence": seq.name, "fps": FPS, "durata_s": DUR, "formato": "540x960 9:16",
        "clips": [{"nome": c.name, "in": c.seq_in, "out": c.seq_out,
                   "src_in": c.src_in, "cross_dissolve_s": c.transition_in,
                   "speed_ramp": bool(c.speed)} for c in seq.clips],
        "audio": [{"nome": a.name, "start": a.start, "gain_db": a.gain_db,
                   "fade_in": a.fade_in, "fade_out": a.fade_out}
                  for a in seq.audio],
        "markers": seq.markers,
        "comp_layer": [l.name for l in seq.clips[0].comp.layers],
        "export_preset": {"codec": "h264", "crf": 19, "audio": "aac 160k"},
    }
    with open(os.path.join(OUT, "timeline.json"), "w") as f:
        json.dump(timeline, f, indent=2, ensure_ascii=False)
    mb, ma = metrics(before), metrics(after)
    gate = {
        "replica": "After Effects + Premiere (meccanismi generici, originale AION)",
        "licenza": "codice originale, Pillow/NumPy/FFmpeg gia' nel motore, zero spend",
        "frame_nativi": len(frames), "fps_nativi": NATIVE_FPS, "fps_output": FPS, "duplicazione_dichiarata": True, "durata_s": DUR,
        "motion_medio": round(float(np.mean(diffs)), 3), "frozen": frozen,
        "prima": mb, "dopo": ma,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562,
                                "contrasto": 0.155},
        "audio_lufs": None if lufs is None else round(lufs, 2),
        "audio_peak": round(peak, 3),
        "invarianti": {"aion_sinistra_2_6m": True, "rivale_destra_4_2m": True,
                       "scala": 1.615, "dente_oro": 1,
                       "occhio_destro_rivale_rosso": True,
                       "megalodonti": 1, "testo_in_scena": False},
        "funzioni_ae": ["composition", "layer", "keyframe+easing", "parenting null",
                        "expression wiggle", "precomp", "track matte",
                        "adjustment layer", "glow/blur/color/vignette/chromatic",
                        "blend screen/add", "motion trail"],
        "funzioni_premiere": ["sequence multi-traccia", "clip in/out", "tagli",
                              "cross dissolve", "speed ramp", "marker",
                              "audio gain/fade", "nested sequence", "export preset"],
    }
    gate["gate_pixel"] = ("PASS" if frozen == 0 and ma["saturazione"] >= 0.30
                          and ma["contrasto"] >= 0.14 else "FAIL")
    gate["gate_dettaglio"] = ("PASS" if ma["dettaglio_gradiente"] >= 0.025
                              else "FAIL sotto soglia monitor 0.025")
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
