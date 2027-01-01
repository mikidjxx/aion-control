"""AION ORBIT Ep.7 — Pianeta Denti (salto qualita' finitura dipinta).

Hook: "The whole planet bites back... on the beat."
Formula: teleport su molare -> mascella gigante morde a ritmo -> corsa
tra i molari -> zipline filo interdentale sul cratere-carie -> surf onda
dentifricio (criceto in evidenza su spazzolino) -> spazzolone schiuma ->
twist: denti che brillano, danza -> mini-dente clandestino sullo zaino,
teleport cliffhanger. Max 2 protagonisti, una camera move per beat,
niente voci, niente testo in scena.
Qualita': nativo 720x1280 (Ep.6 era 540x960 upscalato), sprite supersampled
SS=3 con finitura dipinta quality_finish_25d (ombre morbide, rim, texture
pennello, specular), smalto/gengiva materiali definiti, 6 piani profondita'
con DOF (far/FG sfocati), luce fotografica, bloom/vignetta/grana.
60fps, gate dinamismo >=839/s (record Ep.6).
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
from quality_finish_25d import INK, SS, lerp

W, H, FPS, DUR = 720, 1280, 60, 20.0
PAL = dict(pink=(255, 92, 168), violet=(124, 77, 255), azure=(38, 198, 255),
           teal=(0, 216, 178), sun=(255, 209, 46), orange=(255, 140, 40),
           mint=(120, 245, 205), cream=(255, 250, 238))
CHOMPS = [2.6, 4.1, 5.6, 12.9, 14.4]          # morsi mascella sul beat
LANDINGS = [1.5, 4.35, 5.85, 8.9, 13.15, 16.6]

# ------------------------------------------------------------ sprite dipinti
_SPRITES = {}

def _canvas(s):
    c = Image.new("RGBA", (int(s * 2.6), int(s * 2.6)), (0, 0, 0, 0))  # s gia supersampled
    return c, c.size[0] / 2, c.size[1] / 2

def _soft(d_img, box, color, alpha, blur):
    pad = blur * 3
    x0, y0 = max(0, int(box[0] - pad)), max(0, int(box[1] - pad))
    x1, y1 = min(d_img.size[0], int(box[2] + pad)), min(d_img.size[1], int(box[3] + pad))
    layer = Image.new("RGBA", (x1 - x0, y1 - y0), (0, 0, 0, 0))
    ImageDraw.Draw(layer).ellipse([box[0] - x0, box[1] - y0, box[2] - x0, box[3] - y0],
                                  fill=color + (alpha,))
    d_img.alpha_composite(layer.filter(ImageFilter.GaussianBlur(blur)), (x0, y0))

def astronaut_sprite(phase, expr, squash_q):
    """Astronauta Livello 2 finitura dipinta, cache per posa quantizzata."""
    key = ("astro", phase, expr, squash_q)
    if key in _SPRITES:
        return _SPRITES[key]
    s = 150.0 * SS
    img, x, y = _canvas(s)
    u = SS  # unita' supersampled
    sq = squash_q * 0.09
    sx, sy = s * (1 + sq), s * (1 - sq * 0.75)
    t = phase / 12 * math.pi * 2
    run = 1.0
    d = ImageDraw.Draw(img, "RGBA")
    leg = math.sin(t) * 0.36 * run
    for side, ph in ((-1, leg), (1, -leg)):  # gambe tuta con ombra tubo
        fx, fy = x + (side * 0.17 + ph) * sx * u / SS * SS / SS, y + 0.54 * sy
        fx = x + (side * 0.17 * sx + ph * sx)
        fy = y + 0.54 * sy
        d.line([x + side * 0.13 * sx, y + 0.2 * sy, fx, fy], fill=INK, width=int(0.19 * s))
        d.line([x + side * 0.13 * sx, y + 0.2 * sy, fx, fy], fill=(214, 226, 248), width=int(0.13 * s))
        d.line([x + side * 0.1 * sx, y + 0.2 * sy, fx - 0.03 * s, fy], fill=(255, 255, 255), width=int(0.06 * s))
        # stivale rosso dipinto: base, ombra morbida, specular
        d.ellipse([fx - 0.15 * s, fy - 0.06 * s, fx + 0.19 * s, fy + 0.08 * s],
                  fill=(232, 52, 72), outline=INK, width=int(0.035 * s))
        _soft(img, [fx - 0.13 * s, fy + 0.01 * s, fx + 0.17 * s, fy + 0.08 * s], (140, 20, 44), 130, 6)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([fx - 0.08 * s, fy - 0.045 * s, fx + 0.05 * s, fy - 0.005 * s], fill=(255, 190, 200, 220))
    arm = math.sin(t + math.pi) * 0.42 * run
    for side, ph in ((-1, -arm), (1, arm)):  # braccia
        hx, hy = x + side * 0.44 * sx + ph * sx, y + 0.06 * sy - abs(ph) * 0.22 * s
        d.line([x + side * 0.25 * sx, y - 0.2 * sy, hx, hy], fill=INK, width=int(0.17 * s))
        d.line([x + side * 0.25 * sx, y - 0.2 * sy, hx, hy], fill=(222, 232, 252), width=int(0.11 * s))
        d.ellipse([hx - 0.11 * s, hy - 0.11 * s, hx + 0.11 * s, hy + 0.11 * s],
                  fill=(255, 255, 255), outline=INK, width=int(0.032 * s))
        _soft(img, [hx - 0.1 * s, hy + 0.02 * s, hx + 0.1 * s, hy + 0.11 * s], (170, 190, 230), 120, 5)
        d = ImageDraw.Draw(img, "RGBA")
    # zaino azzurro con pannelli e luce
    d.rounded_rectangle([x - 0.38 * sx, y - 0.38 * sy, x - 0.04 * sx, y + 0.32 * sy],
                        int(0.09 * s), fill=(24, 140, 220), outline=INK, width=int(0.04 * s))
    d.rounded_rectangle([x - 0.34 * sx, y - 0.34 * sy, x - 0.2 * sx, y + 0.1 * sy],
                        int(0.05 * s), fill=(90, 200, 255))
    d.ellipse([x - 0.3 * sx, y + 0.14 * sy, x - 0.16 * sx, y + 0.28 * sy], fill=PAL["sun"], outline=INK, width=int(0.025 * s))
    # corpo tuta: base, ombra morbida destra, luce sinistra, cuciture
    d.ellipse([x - 0.32 * sx, y - 0.44 * sy, x + 0.32 * sx, y + 0.36 * sy],
              fill=(248, 250, 255), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.02 * sx, y - 0.4 * sy, x + 0.34 * sx, y + 0.36 * sy], (168, 188, 232), 150, 16)
    _soft(img, [x - 0.3 * sx, y - 0.42 * sy, x - 0.02 * sx, y + 0.05 * sy], (255, 255, 255), 170, 12)
    d = ImageDraw.Draw(img, "RGBA")
    d.arc([x - 0.26 * sx, y - 0.3 * sy, x + 0.26 * sx, y + 0.3 * sy], 100, 255,
          fill=(196, 212, 240), width=int(0.02 * s))
    # pannello petto con pulsanti lucidi + pulsante teleport rosso
    d.rounded_rectangle([x - 0.17 * sx, y - 0.1 * sy, x + 0.17 * sx, y + 0.17 * sy],
                        int(0.06 * s), fill=(96, 58, 220), outline=INK, width=int(0.032 * s))
    _soft(img, [x - 0.15 * sx, y - 0.09 * sy, x + 0.05 * sx, y + 0.05 * sy], (190, 160, 255), 130, 8)
    d = ImageDraw.Draw(img, "RGBA")
    for i, c in enumerate([PAL["pink"], PAL["sun"], PAL["teal"]]):
        cx = x + (i - 1) * 0.105 * sx
        d.ellipse([cx - 0.04 * s, y - 0.03 * s, cx + 0.04 * s, y + 0.05 * s], fill=c, outline=INK, width=int(0.02 * s))
        d.ellipse([cx - 0.018 * s, y - 0.02 * s, cx + 0.012 * s, y + 0.008 * s], fill=(255, 255, 255, 230))
    d.ellipse([x - 0.045 * s, y + 0.075 * s, x + 0.045 * s, y + 0.165 * s],
              fill=(255, 45, 70), outline=INK, width=int(0.022 * s))
    d.ellipse([x - 0.02 * s, y + 0.09 * s, x + 0.015 * s, y + 0.12 * s], fill=(255, 210, 215))
    # testa: pelle dipinta, guance subsurface, ciuffo a ciocche
    hy = y - 0.74 * sy
    d.ellipse([x - 0.35 * sx, hy - 0.35 * sy, x + 0.35 * sx, hy + 0.35 * sy],
              fill=(255, 212, 168), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.05 * sx, hy - 0.3 * sy, x + 0.36 * sx, hy + 0.34 * sy], (232, 158, 110), 130, 14)
    for side in (-1, 1):  # guance glow
        _soft(img, [x + side * 0.24 * sx - 0.11 * s, hy + 0.06 * sy,
                    x + side * 0.24 * sx + 0.11 * s, hy + 0.24 * sy], (255, 120, 130), 120, 10)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(5):  # ciocche capelli
        a = math.pi * (0.08 + i * 0.21)
        cx, cy = x + math.cos(a + math.pi) * -0.26 * sx, hy - 0.3 * sy + abs(i - 2) * 0.035 * s
        d.ellipse([cx - 0.14 * s, cy - 0.13 * s, cx + 0.14 * s, cy + 0.13 * s], fill=(86, 50, 30))
    d.pieslice([x - 0.35 * sx, hy - 0.42 * sy, x + 0.35 * sx, hy + 0.02 * sy], 180, 360, fill=(96, 58, 34))
    _soft(img, [x - 0.3 * sx, hy - 0.4 * sy, x + 0.05 * sx, hy - 0.18 * sy], (170, 110, 66), 120, 10)
    d = ImageDraw.Draw(img, "RGBA")
    # occhi grandi espressivi per espressione
    wow = expr == 1
    for side in (-1, 1):
        ex = x + side * 0.135 * sx + 0.02 * s
        ew, eh = (0.085, 0.115) if wow else (0.078, 0.098)
        d.ellipse([ex - ew * s, hy - eh * s, ex + ew * s, hy + eh * 0.85 * s],
                  fill=(255, 255, 255), outline=INK, width=int(0.03 * s))
        pr = 0.032 if wow else 0.04
        d.ellipse([ex - pr * s, hy - pr * 1.25 * s, ex + pr * s, hy + pr * 0.75 * s], fill=(30, 24, 54))
        d.ellipse([ex - 0.016 * s, hy - 0.045 * s, ex + 0.02 * s, hy - 0.008 * s], fill=(255, 255, 255))
        d.ellipse([ex + 0.012 * s, hy + 0.02 * s, ex + 0.032 * s, hy + 0.042 * s], fill=(255, 255, 255, 200))
        # sopracciglio
        by = hy - (0.17 if wow else 0.145) * s
        d.arc([ex - 0.08 * s, by - 0.05 * s, ex + 0.08 * s, by + 0.06 * s], 200, 335,
              fill=(70, 42, 26), width=int(0.028 * s))
    if expr == 1:      # bocca O wow
        d.ellipse([x - 0.055 * s, hy + 0.13 * sy, x + 0.055 * s, hy + 0.27 * sy],
                  fill=(120, 40, 52), outline=INK, width=int(0.025 * s))
        d.ellipse([x - 0.035 * s, hy + 0.2 * sy, x + 0.035 * s, hy + 0.26 * sy], fill=(255, 130, 150))
    elif expr == 2:    # grin con denti bianchi (tema!)
        d.pieslice([x - 0.14 * sx, hy + 0.02 * sy, x + 0.14 * sx, hy + 0.3 * sy], 15, 165,
                   fill=(255, 255, 255), outline=INK, width=int(0.03 * s))
        for i in (-1, 0, 1):
            d.line([x + i * 0.07 * sx, hy + 0.12 * sy, x + i * 0.07 * sx, hy + 0.24 * sy],
                   fill=(190, 200, 220), width=int(0.016 * s))
    else:
        d.arc([x - 0.11 * sx, hy + 0.04 * sy, x + 0.11 * sx, hy + 0.26 * sy], 18, 162,
              fill=INK, width=int(0.035 * s))
    # casco vetro: riflessi doppi + bordo luce
    d.ellipse([x - 0.37 * sx, hy - 0.39 * sy, x + 0.37 * sx, hy + 0.39 * sy],
              outline=(168, 232, 255), width=int(0.055 * s))
    d.arc([x - 0.32 * sx, hy - 0.35 * sy, x + 0.12 * sx, hy + 0.06 * sy], 168, 288,
          fill=(255, 255, 255, 235), width=int(0.045 * s))
    d.arc([x + 0.08 * sx, hy + 0.12 * sy, x + 0.34 * sx, hy + 0.36 * sy], 18, 88,
          fill=(190, 240, 255, 170), width=int(0.03 * s))
    # antenna a molla con pallina lucida
    ax = x + 0.27 * sx + math.sin(t * 2.2) * 0.04 * s
    pts = [(x + 0.22 * sx + math.sin(k * 2.4) * 0.03 * s, hy - 0.32 * sy - k * 0.045 * s)
           for k in range(6)]
    d.line(pts + [(ax, hy - 0.56 * sy)], fill=INK, width=int(0.026 * s))
    d.ellipse([ax - 0.065 * s, hy - 0.63 * sy, ax + 0.065 * s, hy - 0.5 * sy],
              fill=PAL["sun"], outline=INK, width=int(0.028 * s))
    d.ellipse([ax - 0.03 * s, hy - 0.6 * sy, ax + 0.01 * s, hy - 0.56 * sy], fill=(255, 250, 210))
    out = qf.finish_sprite(qf.downscale_ss(img, int(150 * 2.6)), seed=11)
    _SPRITES[key] = out
    return out

def hamster_sprite(phase, expr, squash_q):
    """Criceto in evidenza, finitura dipinta, casco-bolla."""
    key = ("ham", phase, expr, squash_q)
    if key in _SPRITES:
        return _SPRITES[key]
    s = 118.0 * SS
    img, x, y = _canvas(s)
    sq = squash_q * 0.09
    sx, sy = s * (1 + sq), s * (1 - sq * 0.75)
    t = phase / 12 * math.pi * 2
    d = ImageDraw.Draw(img, "RGBA")
    leg = math.sin(t) * 0.34
    for side, ph in ((-1, leg), (1, -leg)):
        fx, fy = x + side * 0.2 * sx + ph * sx, y + 0.52 * sy
        d.line([x + side * 0.14 * sx, y + 0.26 * sy, fx, fy], fill=INK, width=int(0.16 * s))
        d.line([x + side * 0.14 * sx, y + 0.26 * sy, fx, fy], fill=(255, 196, 128), width=int(0.1 * s))
        d.ellipse([fx - 0.12 * s, fy - 0.05 * s, fx + 0.16 * s, fy + 0.07 * s],
                  fill=(255, 110, 160), outline=INK, width=int(0.032 * s))
        d.ellipse([fx - 0.06 * s, fy - 0.04 * s, fx + 0.04 * s, fy - 0.005 * s], fill=(255, 205, 225))
    # zaino mini + corpo dipinto 4 toni morbidi
    d.rounded_rectangle([x - 0.5 * sx, y - 0.3 * sy, x - 0.22 * sx, y + 0.32 * sy],
                        int(0.08 * s), fill=(0, 190, 170), outline=INK, width=int(0.035 * s))
    d.ellipse([x - 0.44 * sx, y - 0.44 * sy, x + 0.44 * sx, y + 0.46 * sy],
              fill=(255, 196, 128), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.05 * sx, y - 0.42 * sy, x + 0.45 * sx, y + 0.44 * sy], (226, 140, 74), 150, 15)
    _soft(img, [x - 0.42 * sx, y - 0.44 * sy, x - 0.05 * sx, y - 0.05 * sy], (255, 226, 180), 160, 12)
    _soft(img, [x - 0.27 * sx, y + 0.0 * sy, x + 0.27 * sx, y + 0.44 * sy], (255, 244, 224), 235, 9)
    for side in (-1, 1):  # guance piene glow
        _soft(img, [x + side * 0.3 * sx - 0.15 * s, y - 0.05 * sy,
                    x + side * 0.3 * sx + 0.15 * s, y + 0.2 * sy], (255, 140, 130), 110, 10)
    d = ImageDraw.Draw(img, "RGBA")
    for side in (-1, 1):  # orecchie con interno rosa
        ex = x + side * 0.31 * sx
        d.ellipse([ex - 0.15 * s, y - 0.62 * sy, ex + 0.15 * s, y - 0.3 * sy],
                  fill=(255, 196, 128), outline=INK, width=int(0.035 * s))
        d.ellipse([ex - 0.08 * s, y - 0.54 * sy, ex + 0.08 * s, y - 0.37 * sy], fill=(255, 150, 175))
        _soft(img, [ex - 0.07 * s, y - 0.53 * sy, ex + 0.03 * s, y - 0.42 * sy], (255, 205, 220), 150, 5)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(3):  # ciuffo
        cx = x + (i - 1) * 0.09 * sx
        d.polygon([(cx - 0.06 * s, y - 0.44 * sy), (cx + 0.02 * s, y - 0.7 * sy),
                   (cx + 0.09 * s, y - 0.44 * sy)], fill=(168, 104, 54), outline=INK)
    for side in (-1, 1):  # occhi grandi lucidi
        ex = x + side * 0.17 * sx
        d.ellipse([ex - 0.1 * s, y - 0.28 * sy, ex + 0.1 * s, y - 0.02 * sy],
                  fill=(255, 255, 255), outline=INK, width=int(0.032 * s))
        d.ellipse([ex - 0.045 * s, y - 0.2 * sy, ex + 0.045 * s, y - 0.08 * sy], fill=(30, 24, 54))
        d.ellipse([ex - 0.02 * s, y - 0.21 * sy, ex + 0.022 * s, y - 0.155 * sy], fill=(255, 255, 255))
        d.ellipse([ex + 0.015 * s, y - 0.1 * sy, ex + 0.04 * s, y - 0.07 * sy], fill=(255, 255, 255, 200))
    d.ellipse([x - 0.05 * s, y - 0.07 * sy, x + 0.05 * s, y + 0.015 * sy],
              fill=(242, 105, 142), outline=INK, width=int(0.022 * s))
    d.ellipse([x - 0.022 * s, y - 0.06 * sy, x + 0.012 * s, y - 0.03 * sy], fill=(255, 205, 220))
    # dentoni criceto bianchi lucidi (protagonisti del pianeta!)
    d.rounded_rectangle([x - 0.085 * s, y + 0.05 * sy, x + 0.085 * s, y + 0.21 * sy],
                        int(0.03 * s), fill=(255, 255, 255), outline=INK, width=int(0.028 * s))
    d.line([x, y + 0.05 * sy, x, y + 0.21 * sy], fill=(185, 198, 220), width=int(0.018 * s))
    d.ellipse([x - 0.055 * s, y + 0.065 * sy, x - 0.015 * s, y + 0.12 * sy], fill=(255, 255, 255))
    arm = math.sin(t + math.pi) * 0.36
    for side, ph in ((-1, -arm), (1, arm)):
        hx, hy = x + side * 0.5 * sx + ph * sx, y + 0.08 * sy - abs(ph) * 0.18 * s
        d.line([x + side * 0.36 * sx, y - 0.06 * sy, hx, hy], fill=INK, width=int(0.14 * s))
        d.line([x + side * 0.36 * sx, y - 0.06 * sy, hx, hy], fill=(255, 196, 128), width=int(0.09 * s))
        d.ellipse([hx - 0.1 * s, hy - 0.1 * s, hx + 0.1 * s, hy + 0.1 * s],
                  fill=(255, 255, 255), outline=INK, width=int(0.03 * s))
    # casco-bolla vetro doppio riflesso
    d.ellipse([x - 0.58 * sx, y - 0.76 * sy, x + 0.58 * sx, y + 0.56 * sy],
              outline=(170, 232, 255), width=int(0.05 * s))
    d.arc([x - 0.52 * sx, y - 0.7 * sy, x + 0.14 * sx, y - 0.08 * sy], 165, 288,
          fill=(255, 255, 255, 235), width=int(0.042 * s))
    d.arc([x + 0.12 * sx, y + 0.14 * sy, x + 0.52 * sx, y + 0.5 * sy], 15, 85,
          fill=(190, 240, 255, 160), width=int(0.028 * s))
    out = qf.finish_sprite(qf.downscale_ss(img, int(118 * 2.6)), seed=23)
    _SPRITES[key] = out
    return out

# ------------------------------------------------------------ plate ambiente
_PLATES = {}

def plates():
    if _PLATES:
        return _PLATES
    # cielo: gradiente profondo + pianeta-dente lontano + stelle/bolle
    sky = qf.vgradient(W + 240, H + 240, (30, 18, 84), (122, 44, 118), curve=1.2)
    d = ImageDraw.Draw(sky, "RGBA")
    rng = np.random.default_rng(9)
    for _ in range(260):
        x, y = rng.uniform(0, W + 240), rng.uniform(0, H * 0.75)
        r = rng.uniform(1, 3.2)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 246, 220, int(rng.uniform(90, 230))))
    sky.alpha_composite(qf.radial_glow(560, (255, 150, 200), 90), (W - 260, -140))
    tooth_planet = qf.enamel_tooth(300, 360, seed=41)
    sky.alpha_composite(tooth_planet.rotate(-14, resample=Image.BICUBIC, expand=True), (W - 210, 90))
    d = ImageDraw.Draw(sky, "RGBA")
    _PLATES["sky"] = sky
    # far: montagne-dente bluastre sfocate (DOF)
    far = Image.new("RGBA", (1600, H), (0, 0, 0, 0))
    for i in range(9):
        tw, th = 200 + (i % 3) * 60, 300 + (i % 4) * 80
        tooth = qf.enamel_tooth(tw, th, seed=100 + i, tint=(150, 148, 205))
        far.alpha_composite(tooth, (i * 185 - 40, H - th - 330))
    far = far.filter(ImageFilter.GaussianBlur(4))
    far.putalpha(far.split()[3].point(lambda a: int(a * 0.55)))
    _PLATES["far"] = far
    # mascella superiore: gengiva + denti appesi (morde)
    jaw = Image.new("RGBA", (1600, 560), (0, 0, 0, 0))
    for i in range(8):
        tw, th = 185 + (i % 3) * 36, 330 + (i % 2) * 70
        tooth = qf.enamel_tooth(tw, th, seed=200 + i, flip=True)
        jaw.alpha_composite(tooth, (i * 205 - 30, 96))
    jaw.alpha_composite(qf.gum_plate(1600, 300, seed=5, flip=True), (0, -120))
    _PLATES["jaw"] = jaw
    # suolo: gengiva + molari calpestabili
    ground = Image.new("RGBA", (1600, 620), (0, 0, 0, 0))
    for i in range(8):
        tw, th = 195 + (i % 3) * 40, 350 + (i % 2) * 64
        tooth = qf.enamel_tooth(tw, th, seed=300 + i)
        ground.alpha_composite(tooth, (i * 208 - 36, 26 + (i % 2) * 26))
    ground.alpha_composite(qf.gum_plate(1600, 470, seed=8), (0, 155))  # radici sepolte
    _PLATES["ground"] = ground
    # FG: siluette dente scure sfocate che incorniciano (DOF vicino)
    fg = Image.new("RGBA", (1100, H + 200), (0, 0, 0, 0))
    for (fx, fy, fw, fh, rot) in [(-150, H - 420, 330, 470, 16), (W + 60, H - 360, 300, 430, -14),
                                  (-120, -160, 280, 400, 150)]:
        tooth = qf.enamel_tooth(fw, fh, seed=77, tint=(120, 100, 150))
        tooth = tooth.rotate(rot, resample=Image.BICUBIC, expand=True)
        fg.alpha_composite(tooth, (fx, fy))
    fg = fg.filter(ImageFilter.GaussianBlur(7))
    fg.putalpha(fg.split()[3].point(lambda a: int(a * 0.88)))
    _PLATES["fg"] = fg
    return _PLATES

# ------------------------------------------------------------ coreografia
def hero_pose(t):
    """(x, y, rot, expr, squash) astronauta per beat."""
    if t < 1.5:      # caduta teleport su molare
        u = t / 1.5
        return 360, 190 + 640 * u ** 1.7, 18 * (1 - u), 1, 0.0
    if t < 2.6:      # atterraggio, guarda mascella
        return 360, 868 - abs(math.sin((t - 1.5) * 6)) * 26, 0, 1, 0.5 * math.exp(-((t - 1.5) * 5) ** 2)
    if t < 6.2:      # corsa molari, salti sui morsi
        jump = sum(150 * math.exp(-((t - c - 0.28) * 3.4) ** 2) for c in CHOMPS[:3])
        return 350 + math.sin(t * 2.2) * 42, 868 - jump - abs(math.sin(t * 9)) * 22, math.sin(t * 9) * 5, 0, 0.0
    if t < 9.0:      # zipline filo sul cratere
        u = (t - 6.2) / 2.8
        return 170 + 380 * u, 545 + math.sin(u * math.pi) * 150, math.sin(u * math.pi * 2) * 16, 1, 0.0
    if t < 12.6:     # surf onda dentifricio
        return 360 + math.sin(t * 1.9) * 66, 700 + math.sin(t * 3.4) * 58, math.sin(t * 3.4 + 0.6) * 13, 2, 0.0
    if t < 16.4:     # schiva spazzolone/schiuma, salti
        jump = sum(170 * math.exp(-((t - c - 0.3) * 3.2) ** 2) for c in CHOMPS[3:])
        return 340 + math.sin(t * 2.6) * 95, 868 - jump - abs(math.sin(t * 10)) * 24, math.sin(t * 10) * 6, 1, 0.0
    if t < 18.6:     # danza denti brillanti
        return 320, 862 - abs(math.sin(t * 7.2)) * 88, math.sin(t * 7.2) * 11, 2, 0.0
    return 320, 862, 0, 2, 0.0   # teleport out

def ham_pose(t):
    if t < 2.6:
        return 545, 900 - abs(math.sin(t * 8)) * 30, 0
    if t < 6.2:
        jump = sum(165 * math.exp(-((t - c - 0.22) * 3.4) ** 2) for c in CHOMPS[:3])
        return 520 + math.sin(t * 2.2 + 1) * 40, 900 - jump - abs(math.sin(t * 11)) * 26, math.sin(t * 11) * 6
    if t < 9.0:      # appeso al filo accanto
        u = (t - 6.2) / 2.8
        return 130 + 380 * u, 625 + math.sin(u * math.pi) * 150, math.sin(u * math.pi * 2 + 0.5) * 18
    if t < 12.6:     # surf spazzolino in evidenza primo piano
        return 520 + math.sin(t * 2.1 + 2) * 52, 800 + math.sin(t * 3.8 + 1) * 52, math.sin(t * 3.8) * 14
    if t < 16.4:
        jump = sum(180 * math.exp(-((t - c - 0.24) * 3.2) ** 2) for c in CHOMPS[3:])
        return 545 + math.sin(t * 2.6 + 1.4) * 70, 900 - jump - abs(math.sin(t * 12)) * 28, math.sin(t * 12) * 7
    if t < 18.6:
        return 510, 892 - abs(math.sin(t * 7.2 + 0.9)) * 96, math.sin(t * 7.2 + 0.9) * 12
    return 510, 892, 0

def scroll_speed(t):
    if 2.6 <= t < 6.2: return 560
    if 6.2 <= t < 9.0: return 330
    if 9.0 <= t < 12.6: return 780
    if 12.6 <= t < 16.4: return 480
    return 130

_SCROLL = [0.0]
def scroll_at(t):
    # integrale numerico cache per frame
    n = int(t * FPS)
    while len(_SCROLL) <= n:
        i = len(_SCROLL)
        _SCROLL.append(_SCROLL[-1] + scroll_speed(i / FPS) / FPS)
    return _SCROLL[n]

def chomp_offset(t):
    """Mascella scende a scatto sui morsi, risale elastica."""
    off = math.sin(t * 2.4) * 16
    for c in CHOMPS:
        if c - 0.32 < t < c:
            off += 150 * ((t - (c - 0.32)) / 0.32) ** 2
        elif c <= t < c + 0.85:
            off += 150 * math.exp(-(t - c) * 4.5) * abs(math.cos((t - c) * 9))
    return off

# ------------------------------------------------------------ scena
def _tile(base, layer, ox, oy):
    """Plate larga con wrap orizzontale per scroll infinito."""
    lw = layer.size[0]
    start = (-int(ox)) % lw
    strip = Image.new("RGBA", (W, layer.size[1]), (0, 0, 0, 0))
    strip.alpha_composite(layer.crop((start, 0, min(lw, start + W), layer.size[1])), (0, 0))
    if start + W > lw:
        strip.alpha_composite(layer.crop((0, 0, start + W - lw, layer.size[1])), (lw - start, 0))
    base.alpha_composite(strip, (0, int(oy)))

def render_frame(t):
    P = plates()
    sc = scroll_at(t)
    rng = np.random.default_rng(int(t * FPS) + 31)
    shake = 3.2
    for c in CHOMPS:
        shake += 9 * math.exp(-((t - c) * 7) ** 2)
    for lt in LANDINGS:
        shake += 6 * math.exp(-((t - lt) * 8) ** 2)
    pan_x = math.sin(t * 1.7) * 30 + rng.normal(0, shake)
    pan_y = math.cos(t * 1.45) * 22 + rng.normal(0, shake)
    img = Image.new("RGBA", (W, H), (30, 18, 84, 255))
    img.alpha_composite(P["sky"], (int(-120 + pan_x * 0.1), int(-120 + pan_y * 0.1)))
    _tile(img, P["far"], -sc * 0.22 + pan_x * 0.35, pan_y * 0.35)
    # raggi luce fotografici
    img.alpha_composite(qf.radial_glow(760, (255, 190, 220), 66), (-60, -300))
    # mascella che morde (piano medio-superiore)
    _tile(img, P["jaw"], -sc * 0.55 + pan_x * 0.6, -330 + chomp_offset(t) + pan_y * 0.6)
    # suolo molari
    bounce = sum(16 * math.exp(-((t - c) * 6) ** 2) for c in CHOMPS)
    _tile(img, P["ground"], -sc + pan_x, H - 560 + bounce + pan_y)
    d = ImageDraw.Draw(img, "RGBA")
    # cratere-carie durante zipline
    if 5.9 < t < 9.3:
        cx = 360 + pan_x
        d.ellipse([cx - 300, 1030, cx + 300, 1240], fill=(52, 30, 66, 235))
        d.ellipse([cx - 230, 1060, cx + 230, 1210], fill=(26, 14, 44, 255))
        for i in range(26):  # bolle acide che salgono
            bx = cx + math.sin(i * 7.3) * 210
            by = 1180 - ((t * 130 + i * 47) % 190)
            r = 6 + (i % 5) * 3
            d.ellipse([bx - r, by - r, bx + r, by + r], outline=(150, 255, 190, 200), width=3)
        # filo interdentale teso
        d.line([40, 395 + pan_y, W - 40, 425 + pan_y], fill=(240, 255, 250), width=7)
        d.line([40, 400 + pan_y, W - 40, 430 + pan_y], fill=(140, 240, 220), width=3)
    # onda dentifricio menta (surf)
    if 8.8 < t < 12.9:
        fade = min(1, (t - 8.8) / 0.5, (12.9 - t) / 0.5)
        pts = [(0, H)]
        for x in range(0, W + 30, 30):
            y = 985 + math.sin(x / 130 + t * 7) * 58 + math.sin(x / 47 - t * 11) * 22
            pts.append((x, y))
        pts.append((W, H))
        wave = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        wd = ImageDraw.Draw(wave, "RGBA")
        wd.polygon(pts, fill=(64, 224, 196, int(238 * fade)))
        for x in range(0, W + 30, 30):  # cresta schiuma bianca
            y = 985 + math.sin(x / 130 + t * 7) * 58 + math.sin(x / 47 - t * 11) * 22
            wd.ellipse([x - 26, y - 20, x + 26, y + 16], fill=(255, 255, 255, int(235 * fade)))
            wd.line([x, y + 60, x - 70, y + 86], fill=(210, 255, 244, int(150 * fade)), width=6)
        img.alpha_composite(wave)
        d = ImageDraw.Draw(img, "RGBA")
    # spazzolone gigante che spazza schiuma (12.6-16.4)
    if 12.6 < t < 16.4:
        bx = W + 160 - ((t - 12.6) / 3.8) * (W + 420)
        by = 560 + math.sin(t * 5.2) * 90
        d.line([bx + 320, by - 330, bx, by], fill=(255, 92, 168), width=44)
        d.line([bx + 320, by - 330, bx, by], fill=(255, 160, 205), width=18)
        d.rounded_rectangle([bx - 150, by - 46, bx + 70, by + 52], 26,
                            fill=(255, 255, 255), outline=INK, width=5)
        for i in range(9):
            for j in range(3):
                fx, fy = bx - 132 + i * 24, by + 52 + j * 22 + math.sin(t * 14 + i) * 5
                d.line([fx, fy - 22, fx, fy + 8], fill=(170, 235, 255), width=9)
        for i in range(30):  # schiuma volante
            fx = bx - 120 - ((t * 420 + i * 83) % 460)
            fy = by + 90 + math.sin(i * 5.1 + t * 6) * 120
            r = 12 + (i % 6) * 7
            d.ellipse([fx - r, fy - r, fx + r, fy + r], fill=(255, 255, 255, 205),
                      outline=(190, 235, 255, 220), width=3)
            d.ellipse([fx - r * 0.4, fy - r * 0.5, fx, fy - r * 0.1], fill=(255, 255, 255, 240))
    # ombre contatto morbide
    ax, ay, arot, expr, sq = hero_pose(t)
    hx, hy, hrot = ham_pose(t)
    if t > 1.4:
        qf.soft_shadow(img, [ax + pan_x - 105, 972, ax + pan_x + 105, 1010], alpha=120, blur=14)
        qf.soft_shadow(img, [hx + pan_x - 82, 990, hx + pan_x + 82, 1022], alpha=120, blur=12)
    # personaggi sprite dipinti
    phase = int(t * 9) % 12
    sq_q = int(round(sq * 4)) if sq else (1 if any(abs(t - lt) < 0.14 for lt in LANDINGS) else 0)
    shrink = 1.0
    if t < 0.55:
        shrink = 0.35 + 0.65 * (t / 0.55)
    if t > 19.1:
        shrink = max(0.07, 1 - (t - 19.1) / 0.85)
    def place(sprite, cx, cy, rot, scale=1.0):
        sp = sprite
        if scale != 1.0:
            sp = sp.resize((max(16, int(sp.size[0] * scale)), max(16, int(sp.size[1] * scale))), Image.LANCZOS)
        if abs(rot) > 0.4:
            sp = sp.rotate(-rot, resample=Image.BILINEAR, expand=True)
        img.alpha_composite(sp, (int(cx + pan_x - sp.size[0] / 2), int(cy + pan_y - sp.size[1] / 2)))
    place(hamster_sprite(phase, 0, sq_q), hx, hy, hrot, scale=1.12 if t > 16.4 else 1.0)
    place(astronaut_sprite(phase, expr, sq_q), ax, ay, arot, scale=shrink)
    # mini-dente clandestino: salta sullo zaino nel finale
    if t > 17.4:
        u = min(1, (t - 17.4) / 1.1)
        mx = 640 - 250 * u + math.sin(u * math.pi) * -30
        my = 950 - 330 * u - math.sin(u * math.pi) * 130
        mini = qf.enamel_tooth(96, 116, seed=55)
        mini = mini.rotate(math.sin(t * 9) * 14, resample=Image.BICUBIC, expand=True)
        if t > 19.1:
            mini = mini.resize((max(10, int(mini.size[0] * shrink)), max(10, int(mini.size[1] * shrink))), Image.LANCZOS)
        img.alpha_composite(mini, (int(mx + pan_x), int(my + pan_y)))
        d = ImageDraw.Draw(img, "RGBA")
        for side in (-1, 1):  # occhietti clandestino
            ex = mx + pan_x + 48 + side * 17
            d.ellipse([ex - 10, my + pan_y + 34, ex + 10, my + pan_y + 58],
                      fill=(255, 255, 255), outline=INK, width=3)
            d.ellipse([ex - 4, my + pan_y + 42, ex + 4, my + pan_y + 54], fill=INK)
    d = ImageDraw.Draw(img, "RGBA")
    # particelle: bolle, scintille smalto, coriandoli twist
    rng2 = np.random.default_rng(2027)
    for i in range(110):
        sp = 90 + rng2.random() * 260
        x = (rng2.random() * (W + 120) - sc * (0.3 + rng2.random() * 0.9)) % (W + 120) - 60
        y = (rng2.random() * H - t * sp * 0.35) % H
        r = 2 + rng2.random() * 5
        col = [(255, 255, 255), (170, 240, 255), (255, 220, 160)][i % 3]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (170,))
    if t > 16.4:  # scintille a stella sui denti puliti + coriandoli
        for i in range(42):
            x = (i * 173 + t * 60) % W
            y = 300 + (i * 211) % 700 + math.sin(t * 5 + i) * 22
            r = 9 + 7 * abs(math.sin(t * 6 + i * 1.7))
            d.polygon([(x, y - r), (x + r * 0.28, y - r * 0.28), (x + r, y), (x + r * 0.28, y + r * 0.28),
                       (x, y + r), (x - r * 0.28, y + r * 0.28), (x - r, y), (x - r * 0.28, y - r * 0.28)],
                      fill=(255, 246, 190, 235))
        for i in range(60):
            x = (i * 97 + t * 130) % W
            y = (i * 149 + t * 330) % H
            col = [PAL["pink"], PAL["azure"], PAL["sun"], PAL["teal"]][i % 4]
            d.rectangle([x, y, x + 13, y + 7], fill=col + (225,))
    # speed lines nei tratti veloci
    if scroll_speed(t) > 430:
        for i in range(20):
            y = rng.random() * H
            x = rng.random() * W
            ln = 70 + rng.random() * 120
            d.line([x, y, x + ln, y], fill=(220, 245, 255, 95), width=3)
    # spirali teleport arrivo/uscita
    if t < 1.55 or t > 18.9:
        cx, cy = ax + pan_x, ay + pan_y - 60
        for i in range(20):
            a = t * 13 + i * 0.5; r = 26 + i * 7
            col = PAL["azure"] if t < 1.55 else PAL["pink"]
            d.ellipse([cx + math.cos(a) * r - 7, cy + math.sin(a) * r * 0.62 - 7,
                       cx + math.cos(a) * r + 7, cy + math.sin(a) * r * 0.62 + 7], fill=col + (228,))
    # FG sfocato incorniciante, parallasse inversa
    img.alpha_composite(P["fg"], (int(-190 - pan_x * 1.6), int(-100 - pan_y * 1.6)))
    # camera: zoom punch sui morsi + dutch leggero
    zoom = 1.07 + 0.06 * math.sin(t * 2.1)
    for c in CHOMPS:
        zoom += 0.09 * math.exp(-((t - c - 0.15) * 3.4) ** 2)
    if 16.4 < t < 18.6:
        zoom += 0.05 * math.sin((t - 16.4) / 2.2 * math.pi)
    cw, ch = int(W / zoom), int(H / zoom)
    img = img.crop(((W - cw) // 2, (H - ch) // 2, (W - cw) // 2 + cw, (H - ch) // 2 + ch)).resize((W, H), Image.BILINEAR)
    roll = 4.5 * math.sin(t * 1.6) + sum(9 * math.exp(-((t - c - 0.3) * 2.8) ** 2) * (1 if i % 2 == 0 else -1)
           for i, c in enumerate(CHOMPS))
    if abs(roll) > 0.4:
        img = img.rotate(roll, resample=Image.BILINEAR, fillcolor=(30, 18, 84, 255))
    return qf.photographic_finish(img, t=t)

# ------------------------------------------------------------ audio
def audio(path):
    sr = 44100; n = int(sr * DUR); t = np.arange(n) / sr
    bpm = 144; beat = t * bpm / 60
    notes = [523.25, 659.25, 783.99, 659.25, 880.0, 783.99, 659.25, 587.33]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.2)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.27
    mel += np.sin(4 * np.pi * np.cumsum(freq) / sr) * envv * 0.07
    bass_f = np.array([130.81, 98.0, 110.0, 146.83])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.27
    kick = np.sin(2 * np.pi * 54 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(6)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.065
    sig = mel + bass + kick + hat
    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur); u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / sr) * np.sin(u * np.pi) * amp
    def thump(when, amp=0.42):  # morso mascella
        m = (t >= when) & (t < when + 0.32); u = (t[m] - when)
        sig[m] += np.sin(2 * np.pi * (88 - 40 * u / 0.32) * u) * np.exp(-u * 13) * amp
        sig[m] += rng.normal(0, 1, m.sum()) * np.exp(-u * 26) * 0.12
    sweep(0.2, 340, 1600, 0.85, 0.23)                    # teleport arrivo
    for c in CHOMPS:
        sweep(c - 0.32, 900, 240, 0.3, 0.1)              # mascella che scende
        thump(c)
    for lt in LANDINGS:
        sweep(lt, 540, 150, 0.26, 0.2)                   # boing
    sweep(6.3, 500, 1250, 2.4, 0.1)                      # zipline
    sweep(9.2, 420, 980, 3.0, 0.1)                       # onda surf
    for k in range(7):                                   # scrub spazzolone
        when = 12.8 + k * 0.48
        m = (t >= when) & (t < when + 0.34)
        sig[m] += rng.normal(0, 1, m.sum()) * np.sin((t[m] - when) / 0.34 * np.pi) * 0.055
    for k, f in enumerate([1046.5, 1318.5, 1568.0, 2093.0]):  # scintille twist
        sweep(16.6 + k * 0.22, f, f * 1.5, 0.4, 0.13)
    sweep(19.1, 1600, 260, 0.85, 0.25)                   # teleport via
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())

def render(out_mp4):
    tmp = "/tmp/ep7denti"; os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-c:v", "libx264", "-preset", "fast", "-crf", "19",
                             "-pix_fmt", "yuv420p", f"{tmp}/video.mp4"], stdin=subprocess.PIPE)
    thumb = None; prev = None; diffs = []
    for i in range(frames):
        img = render_frame(i / FPS)
        if i == int(17.4 * FPS):
            thumb = img.copy()
        arr = np.asarray(img)
        small = arr[::4, ::4].astype(np.float32)
        if prev is not None:
            diffs.append(np.abs(small - prev).mean())
        prev = small
        proc.stdin.write(arr.tobytes())
    proc.stdin.close(); proc.wait()
    audio(f"{tmp}/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4", "-i", f"{tmp}/audio.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", out_mp4], check=True)
    dyn = float(np.mean(diffs) * FPS)
    frozen = float(np.mean(np.array(diffs) < 0.35) * 100)
    print(f"dinamismo {dyn:.0f}/s frozen {frozen:.2f}%")
    return thumb, dyn, frozen

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [0.9, 2.2, 3.4, 5.0, 7.4, 10.6, 14.0, 15.6, 17.4, 19.5]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), (22, 14, 48))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)), ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep7-stills.png"
        sheet.save(out); print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep7-pianeta-denti.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
