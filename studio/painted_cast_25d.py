"""Cast principale finitura dipinta Livello 2+ (pose/espressioni, strati).

Astronauta e criceto riusano gli sprite dipinti Ep.7; alieno, Robotino,
AION e carota arbitro sono nuovi con la stessa pipeline: supersampling
SS=3, ombre morbide sfumate, specular, guance glow, texture pennello,
rim azzurra (quality_finish_25d). Ogni sprite e' un cutout RGBA a strati
(cache per posa quantizzata) pronto per compositing/eco visiva.
Espressioni: 0 neutro/felice, 1 wow, 2 determinato, 3 risata.
Tutto procedurale originale, zero spese.
"""
from __future__ import annotations
import math, os, sys
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
from quality_finish_25d import INK, SS
from orbit_ep7_denti import astronaut_sprite, hamster_sprite, _canvas, _soft

_CACHE = {}


def _eyes(d, img, x, hy, sx, sy, s, expr, gap=0.16, ew=0.095, eh=0.13, look=0.02):
    wow = expr == 1
    for side in (-1, 1):
        ex = x + side * gap * sx + look * s
        if expr == 3:  # risata: occhi a mezzaluna
            d.arc([ex - ew * s, hy - eh * 0.7 * s, ex + ew * s, hy + eh * 0.9 * s],
                  180, 360, fill=INK, width=int(0.045 * s))
            continue
        w_, h_ = ew * (1.12 if wow else 1), eh * (1.15 if wow else 1)
        d.ellipse([ex - w_ * s, hy - h_ * s, ex + w_ * s, hy + h_ * 0.85 * s],
                  fill=(255, 255, 255), outline=INK, width=int(0.03 * s))
        pr = 0.034 if wow else 0.046
        d.ellipse([ex - pr * s, hy - pr * 1.3 * s, ex + pr * s, hy + pr * 0.7 * s],
                  fill=(30, 24, 54))
        d.ellipse([ex - 0.018 * s, hy - 0.05 * s, ex + 0.022 * s, hy - 0.01 * s],
                  fill=(255, 255, 255))
        d.ellipse([ex + 0.014 * s, hy + 0.022 * s, ex + 0.036 * s, hy + 0.046 * s],
                  fill=(255, 255, 255, 200))
        by = hy - (0.2 if wow else 0.175) * s
        if expr == 2:  # determinato: sopracciglia inclinate
            d.line([ex - 0.085 * s, by - side * 0.035 * s, ex + 0.085 * s, by + side * 0.035 * s],
                   fill=INK, width=int(0.032 * s))
        else:
            d.arc([ex - 0.085 * s, by - 0.05 * s, ex + 0.085 * s, by + 0.06 * s],
                  200, 335, fill=INK, width=int(0.028 * s))


def _mouth(d, x, my, s, expr, w=0.11):
    if expr == 1:
        d.ellipse([x - w * 0.55 * s, my - 0.02 * s, x + w * 0.55 * s, my + 0.13 * s],
                  fill=(120, 40, 70), outline=INK, width=int(0.024 * s))
        d.ellipse([x - w * 0.35 * s, my + 0.05 * s, x + w * 0.35 * s, my + 0.12 * s],
                  fill=(255, 130, 160))
    elif expr == 3:
        d.pieslice([x - w * s, my - 0.09 * s, x + w * s, my + 0.13 * s], 0, 180,
                   fill=(120, 40, 70), outline=INK, width=int(0.024 * s))
        d.pieslice([x - w * 0.6 * s, my + 0.01 * s, x + w * 0.6 * s, my + 0.13 * s], 0, 180,
                   fill=(255, 130, 160))
        d.rectangle([x - w * 0.85 * s, my - 0.005 * s, x + w * 0.85 * s, my + 0.035 * s],
                    fill=(255, 255, 255))
    elif expr == 2:
        d.line([x - w * 0.7 * s, my + 0.03 * s, x + w * 0.7 * s, my + 0.03 * s],
               fill=INK, width=int(0.034 * s))
    else:
        d.arc([x - w * s, my - 0.08 * s, x + w * s, my + 0.08 * s], 15, 165,
              fill=INK, width=int(0.036 * s))


def _limbs(d, img, x, y, sx, sy, s, t, skin, shoe, arm_y=0.02, leg_spread=0.16):
    leg = math.sin(t) * 0.34
    for side, ph in ((-1, leg), (1, -leg)):
        fx, fy = x + side * leg_spread * sx + ph * sx, y + 0.56 * sy
        d.line([x + side * 0.12 * sx, y + 0.22 * sy, fx, fy], fill=INK, width=int(0.15 * s))
        d.line([x + side * 0.12 * sx, y + 0.22 * sy, fx, fy], fill=skin, width=int(0.095 * s))
        d.ellipse([fx - 0.12 * s, fy - 0.05 * s, fx + 0.17 * s, fy + 0.07 * s],
                  fill=shoe, outline=INK, width=int(0.032 * s))
        _soft(img, [fx - 0.1 * s, fy + 0.01 * s, fx + 0.15 * s, fy + 0.07 * s], (60, 30, 80), 110, 5)
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([fx - 0.06 * s, fy - 0.04 * s, fx + 0.04 * s, fy - 0.005 * s],
                  fill=(255, 255, 255, 190))
    arm = math.sin(t + math.pi) * 0.4
    for side, ph in ((-1, -arm), (1, arm)):
        hx, hy = x + side * 0.46 * sx + ph * sx, y + arm_y * sy - abs(ph) * 0.2 * s
        d.line([x + side * 0.27 * sx, y - 0.18 * sy, hx, hy], fill=INK, width=int(0.14 * s))
        d.line([x + side * 0.27 * sx, y - 0.18 * sy, hx, hy], fill=skin, width=int(0.088 * s))
        d.ellipse([hx - 0.1 * s, hy - 0.1 * s, hx + 0.1 * s, hy + 0.1 * s],
                  fill=skin, outline=INK, width=int(0.03 * s))
        _soft(img, [hx - 0.09 * s, hy + 0.02 * s, hx + 0.09 * s, hy + 0.1 * s], (60, 40, 90), 100, 5)
        d = ImageDraw.Draw(img, "RGBA")
    return d


def alien_sprite(phase, expr, squash_q):
    key = ("alien", phase, expr, squash_q)
    if key in _CACHE: return _CACHE[key]
    s = 132.0 * SS; img, x, y = _canvas(s); y += 0.22 * s
    sq = squash_q * 0.09; sx, sy = s * (1 + sq), s * (1 - sq * 0.75)
    t = phase / 12 * math.pi * 2
    d = ImageDraw.Draw(img, "RGBA")
    d = _limbs(d, img, x, y, sx, sy, s, t, (120, 235, 170), (124, 77, 255))
    # corpo tuta viola dipinta con cintura e gemma
    d.ellipse([x - 0.3 * sx, y - 0.42 * sy, x + 0.3 * sx, y + 0.38 * sy],
              fill=(150, 110, 255), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.02 * sx, y - 0.4 * sy, x + 0.31 * sx, y + 0.38 * sy], (96, 62, 205), 150, 15)
    _soft(img, [x - 0.29 * sx, y - 0.42 * sy, x - 0.02 * sx, y + 0.02 * sy], (205, 180, 255), 165, 12)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([x - 0.26 * sx, y + 0.14 * sy, x + 0.26 * sx, y + 0.26 * sy],
                        int(0.05 * s), fill=(255, 209, 46), outline=INK, width=int(0.03 * s))
    d.polygon([(x, y - 0.24 * sy), (x + 0.11 * s, y - 0.08 * sy), (x, y + 0.08 * sy),
               (x - 0.11 * s, y - 0.08 * sy)], fill=(0, 216, 178), outline=INK)
    d.ellipse([x - 0.035 * s, y - 0.17 * sy, x + 0.01 * s, y - 0.1 * sy], fill=(255, 255, 255, 230))
    # testa verde grande, antenna a molla con sfera luminosa
    hy = y - 0.72 * sy
    wob = math.sin(t * 2) * 0.05 * s
    d.line([x, hy - 0.34 * sy, x + wob, hy - 0.62 * sy], fill=INK, width=int(0.035 * s))
    img.alpha_composite(qf.radial_glow(int(0.34 * s), (255, 209, 46), 170),
                        (int(x + wob - 0.17 * s), int(hy - 0.79 * sy)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([x + wob - 0.085 * s, hy - 0.72 * sy, x + wob + 0.085 * s, hy - 0.55 * sy],
              fill=(255, 209, 46), outline=INK, width=int(0.03 * s))
    d.ellipse([x + wob - 0.04 * s, hy - 0.69 * sy, x + wob + 0.005 * s, hy - 0.63 * sy],
              fill=(255, 250, 210))
    d.ellipse([x - 0.4 * sx, hy - 0.38 * sy, x + 0.4 * sx, hy + 0.36 * sy],
              fill=(140, 240, 180), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.06 * sx, hy - 0.34 * sy, x + 0.41 * sx, hy + 0.36 * sy], (74, 190, 128), 145, 15)
    _soft(img, [x - 0.38 * sx, hy - 0.36 * sy, x - 0.05 * sx, hy - 0.02 * sy], (205, 255, 225), 170, 12)
    for side in (-1, 1):
        _soft(img, [x + side * 0.27 * sx - 0.1 * s, hy + 0.08 * sy,
                    x + side * 0.27 * sx + 0.1 * s, hy + 0.24 * sy], (90, 220, 170), 120, 10)
        # orecchie a punta
        d = ImageDraw.Draw(img, "RGBA")
        d.polygon([(x + side * 0.36 * sx, hy - 0.12 * sy), (x + side * 0.62 * sx, hy - 0.3 * sy),
                   (x + side * 0.4 * sx, hy + 0.08 * sy)], fill=(140, 240, 180), outline=INK)
        d.polygon([(x + side * 0.42 * sx, hy - 0.1 * sy), (x + side * 0.55 * sx, hy - 0.22 * sy),
                   (x + side * 0.43 * sx, hy + 0.02 * sy)], fill=(255, 170, 200))
    d = ImageDraw.Draw(img, "RGBA")
    _eyes(d, img, x, hy, sx, sy, s, expr, gap=0.17, ew=0.11, eh=0.15)
    _mouth(d, x + 0.02 * s, hy + 0.2 * sy, s, expr)
    out = qf.finish_sprite(qf.downscale_ss(img, int(132 * 2.6)), seed=41)
    _CACHE[key] = out; return out


def robot_sprite(phase, expr, squash_q):
    key = ("robot", phase, expr, squash_q)
    if key in _CACHE: return _CACHE[key]
    s = 128.0 * SS; img, x, y = _canvas(s); y += 0.18 * s
    sq = squash_q * 0.07; sx, sy = s * (1 + sq), s * (1 - sq * 0.7)
    t = phase / 12 * math.pi * 2
    d = ImageDraw.Draw(img, "RGBA")
    d = _limbs(d, img, x, y, sx, sy, s, t, (170, 195, 225), (38, 198, 255))
    # corpo metallico dipinto: pannelli, rivetti, nucleo luminoso, ventola
    d.rounded_rectangle([x - 0.34 * sx, y - 0.44 * sy, x + 0.34 * sx, y + 0.4 * sy],
                        int(0.12 * s), fill=(196, 216, 240), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.05 * sx, y - 0.42 * sy, x + 0.35 * sx, y + 0.4 * sy], (128, 155, 200), 155, 14)
    _soft(img, [x - 0.33 * sx, y - 0.44 * sy, x - 0.04 * sx, y - 0.05 * sy], (255, 255, 255), 175, 11)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([x - 0.34 * sx, y - 0.44 * sy, x + 0.34 * sx, y - 0.3 * sy],
                        int(0.08 * s), fill=(255, 92, 168), outline=INK, width=int(0.03 * s))
    img.alpha_composite(qf.radial_glow(int(0.5 * s), (38, 198, 255), 150),
                        (int(x - 0.25 * s), int(y - 0.2 * sy)))
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([x - 0.15 * s, y - 0.19 * sy, x + 0.15 * s, y + 0.11 * sy],
              fill=(38, 198, 255), outline=INK, width=int(0.035 * s))
    d.ellipse([x - 0.09 * s, y - 0.15 * sy, x + 0.09 * s, y + 0.05 * sy], fill=(190, 245, 255))
    d.ellipse([x - 0.05 * s, y - 0.14 * sy, x + 0.005 * s, y - 0.08 * sy], fill=(255, 255, 255))
    for i in range(4):  # ventole/griglia
        yy = y + (0.18 + i * 0.055) * sy
        d.line([x - 0.2 * sx, yy, x + 0.2 * sx, yy], fill=(110, 135, 180), width=int(0.022 * s))
    for cx, cy in [(-0.27, -0.36), (0.27, -0.36), (-0.27, 0.32), (0.27, 0.32)]:
        d.ellipse([x + cx * sx - 0.028 * s, y + cy * sy - 0.028 * s,
                   x + cx * sx + 0.028 * s, y + cy * sy + 0.028 * s],
                  fill=(90, 110, 155), outline=INK, width=int(0.016 * s))
    # testa schermo con faccia LED espressiva + antenna parabolica
    hy = y - 0.78 * sy
    wob = math.sin(t * 2 + 1) * 0.04 * s
    d.line([x + 0.2 * sx, hy - 0.3 * sy, x + 0.34 * sx + wob, hy - 0.58 * sy],
           fill=INK, width=int(0.03 * s))
    d.pieslice([x + 0.18 * sx + wob, hy - 0.74 * sy, x + 0.52 * sx + wob, hy - 0.42 * sy],
               200, 340, fill=(255, 209, 46), outline=INK, width=int(0.028 * s))
    d.rounded_rectangle([x - 0.42 * sx, hy - 0.34 * sy, x + 0.42 * sx, hy + 0.34 * sy],
                        int(0.14 * s), fill=(210, 228, 250), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.08 * sx, hy - 0.32 * sy, x + 0.43 * sx, hy + 0.34 * sy], (140, 168, 215), 140, 13)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([x - 0.34 * sx, hy - 0.26 * sy, x + 0.34 * sx, hy + 0.26 * sy],
                        int(0.1 * s), fill=(24, 30, 74), outline=INK, width=int(0.03 * s))
    # riflesso vetro diagonale
    d.polygon([(x - 0.3 * sx, hy + 0.24 * sy), (x - 0.05 * sx, hy - 0.26 * sy),
               (x + 0.08 * sx, hy - 0.26 * sy), (x - 0.16 * sx, hy + 0.24 * sy)],
              fill=(160, 220, 255, 70))
    led = (120, 245, 205)
    for side in (-1, 1):
        ex = x + side * 0.16 * sx
        if expr == 3:
            d.arc([ex - 0.09 * s, hy - 0.1 * sy, ex + 0.09 * s, hy + 0.06 * sy],
                  180, 360, fill=led, width=int(0.04 * s))
        elif expr == 2:
            d.line([ex - 0.085 * s, hy - 0.1 * sy - side * 0.03 * s,
                    ex + 0.085 * s, hy - 0.1 * sy + side * 0.03 * s], fill=led, width=int(0.04 * s))
            d.ellipse([ex - 0.04 * s, hy - 0.04 * sy, ex + 0.04 * s, hy + 0.04 * sy], fill=led)
        else:
            r = 0.075 if expr == 1 else 0.06
            d.ellipse([ex - r * s, hy - 0.13 * sy, ex + r * s, hy + 0.03 * sy], fill=led)
            d.ellipse([ex - 0.02 * s, hy - 0.11 * sy, ex + 0.015 * s, hy - 0.06 * sy],
                      fill=(255, 255, 255))
    if expr == 1:
        d.ellipse([x - 0.06 * s, hy + 0.08 * sy, x + 0.06 * s, hy + 0.2 * sy], outline=led,
                  width=int(0.035 * s))
    elif expr == 2:
        d.line([x - 0.1 * s, hy + 0.15 * sy, x + 0.1 * s, hy + 0.15 * sy], fill=led,
               width=int(0.035 * s))
    else:
        d.arc([x - 0.13 * s, hy + 0.02 * sy, x + 0.13 * s, hy + 0.2 * sy], 15, 165,
              fill=led, width=int(0.04 * s))
    for side in (-1, 1):  # guance LED rosa
        _soft(img, [x + side * 0.25 * sx - 0.07 * s, hy + 0.08 * sy,
                    x + side * 0.25 * sx + 0.07 * s, hy + 0.2 * sy], (255, 92, 168), 130, 8)
    out = qf.finish_sprite(qf.downscale_ss(img, int(128 * 2.6)), seed=53)
    _CACHE[key] = out; return out


def aion_sprite(phase, expr, squash_q):
    """AION: corpo leone umanizzato, testa squalo leonizzata, dente oro, smoking."""
    key = ("aion", phase, expr, squash_q)
    if key in _CACHE: return _CACHE[key]
    s = 140.0 * SS; img, x, y = _canvas(s); y += 0.16 * s
    sq = squash_q * 0.09; sx, sy = s * (1 + sq), s * (1 - sq * 0.75)
    t = phase / 12 * math.pi * 2
    d = ImageDraw.Draw(img, "RGBA")
    # coda leone con ciuffo
    wag = math.sin(t * 2) * 0.12 * s
    d.line([x - 0.28 * sx, y + 0.3 * sy, x - 0.62 * sx, y + 0.05 * sy + wag],
           fill=INK, width=int(0.09 * s))
    d.line([x - 0.28 * sx, y + 0.3 * sy, x - 0.62 * sx, y + 0.05 * sy + wag],
           fill=(232, 170, 80), width=int(0.055 * s))
    d.ellipse([x - 0.72 * sx, y - 0.08 * sy + wag, x - 0.52 * sx, y + 0.16 * sy + wag],
              fill=(150, 95, 40), outline=INK, width=int(0.03 * s))
    d = _limbs(d, img, x, y, sx, sy, s, t, (232, 170, 80), (30, 28, 48))
    # smoking nero dipinto, camicia, cravatta gazzella, pochette
    d.ellipse([x - 0.33 * sx, y - 0.44 * sy, x + 0.33 * sx, y + 0.4 * sy],
              fill=(38, 36, 58), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.05 * sx, y - 0.42 * sy, x + 0.34 * sx, y + 0.4 * sy], (16, 14, 34), 160, 14)
    _soft(img, [x - 0.32 * sx, y - 0.44 * sy, x - 0.06 * sx, y - 0.02 * sy], (96, 92, 140), 150, 12)
    d = ImageDraw.Draw(img, "RGBA")
    d.polygon([(x - 0.16 * sx, y - 0.42 * sy), (x + 0.16 * sx, y - 0.42 * sy),
               (x + 0.05 * sx, y + 0.3 * sy), (x - 0.05 * sx, y + 0.3 * sy)],
              fill=(255, 252, 245), outline=INK)
    for side in (-1, 1):  # revers satin
        d.polygon([(x + side * 0.16 * sx, y - 0.42 * sy), (x + side * 0.3 * sx, y - 0.3 * sy),
                   (x + side * 0.06 * sx, y + 0.05 * sy)], fill=(70, 66, 105), outline=INK)
    # cravatta tema gazzella: base crema, macchie, corna stilizzate
    d.polygon([(x - 0.055 * s, y - 0.4 * sy), (x + 0.055 * s, y - 0.4 * sy),
               (x + 0.075 * s, y + 0.12 * sy), (x, y + 0.24 * sy), (x - 0.075 * s, y + 0.12 * sy)],
              fill=(245, 220, 170), outline=INK)
    for i, (cx, cy) in enumerate([(0, -0.3), (-0.03, -0.12), (0.035, 0.02), (0, 0.14)]):
        d.ellipse([x + (cx - 0.028) * s, y + (cy - 0.03) * sy,
                   x + (cx + 0.028) * s, y + (cy + 0.03) * sy], fill=(180, 120, 60))
    d.polygon([(x - 0.14 * sx, y - 0.16 * sy), (x - 0.05 * sx, y - 0.22 * sy),
               (x - 0.06 * sx, y - 0.08 * sy)], fill=(255, 92, 168), outline=INK)
    d.ellipse([x + 0.2 * sx - 0.035 * s, y + 0.18 * sy, x + 0.2 * sx + 0.035 * s, y + 0.25 * sy],
              fill=(255, 209, 46), outline=INK, width=int(0.02 * s))
    # criniera leone a ciocche dietro testa squalo
    hy = y - 0.74 * sy
    for i in range(14):
        a = i / 14 * math.pi * 2
        cx, cy = x + math.cos(a) * 0.42 * sx, hy + math.sin(a) * 0.4 * sy
        r = 0.17 * s * (1 + 0.18 * math.sin(t * 2 + i))
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=(196, 124, 44) if i % 2 else (226, 158, 66), outline=INK,
                  width=int(0.026 * s))
    _soft(img, [x - 0.5 * sx, hy - 0.48 * sy, x - 0.05 * sx, hy - 0.05 * sy], (255, 205, 120), 120, 14)
    d = ImageDraw.Draw(img, "RGBA")
    # testa squalo: muso, pinna dorsale tra criniera, branchie
    d.polygon([(x - 0.08 * sx, hy - 0.34 * sy), (x + 0.1 * sx, hy - 0.66 * sy),
               (x + 0.2 * sx, hy - 0.32 * sy)], fill=(96, 150, 190), outline=INK)
    d.ellipse([x - 0.36 * sx, hy - 0.36 * sy, x + 0.4 * sx, hy + 0.34 * sy],
              fill=(130, 185, 220), outline=INK, width=int(0.045 * s))
    _soft(img, [x + 0.08 * sx, hy - 0.32 * sy, x + 0.41 * sx, hy + 0.34 * sy], (84, 132, 180), 150, 14)
    _soft(img, [x - 0.34 * sx, hy - 0.34 * sy, x - 0.02 * sx, hy - 0.04 * sy], (205, 238, 255), 165, 12)
    d = ImageDraw.Draw(img, "RGBA")
    d.ellipse([x - 0.2 * sx, hy + 0.02 * sy, x + 0.36 * sx, hy + 0.34 * sy],
              fill=(245, 250, 252))  # ventre muso chiaro
    for i in range(3):  # branchie
        gx = x - 0.3 * sx + i * 0.07 * s
        d.arc([gx, hy - 0.12 * sy, gx + 0.12 * s, hy + 0.16 * sy], 300, 60,
              fill=(84, 132, 180), width=int(0.024 * s))
    d.ellipse([x + 0.3 * sx, hy - 0.14 * sy, x + 0.37 * sx, hy - 0.07 * sy], fill=INK)  # narice
    _eyes(d, img, x, hy - 0.08 * sy, sx, sy, s, expr, gap=0.15, ew=0.085, eh=0.11)
    # ghigno squalo con denti + dente oro protagonista
    my = hy + 0.14 * sy
    if expr == 1:
        d.pieslice([x - 0.05 * sx, my - 0.05 * sy, x + 0.34 * sx, my + 0.2 * sy], 0, 180,
                   fill=(120, 40, 70), outline=INK, width=int(0.026 * s))
    else:
        d.arc([x - 0.08 * sx, my - 0.1 * sy, x + 0.36 * sx, my + 0.14 * sy], 8, 150,
              fill=INK, width=int(0.04 * s))
    for i in range(5):
        tx = x + (0.02 + i * 0.07) * sx
        ty = my + 0.055 * sy + math.sin(i / 4 * math.pi) * 0.03 * sy
        gold = i == 3
        d.polygon([(tx - 0.032 * s, ty), (tx + 0.032 * s, ty), (tx, ty + 0.085 * s)],
                  fill=(255, 209, 46) if gold else (255, 255, 255), outline=INK)
        if gold:
            img.alpha_composite(qf.radial_glow(int(0.22 * s), (255, 220, 90), 190),
                                (int(tx - 0.11 * s), int(ty - 0.04 * s)))
            d = ImageDraw.Draw(img, "RGBA")
            d.polygon([(tx - 0.032 * s, ty), (tx + 0.032 * s, ty), (tx, ty + 0.085 * s)],
                      fill=(255, 209, 46), outline=INK)
            d.line([tx - 0.015 * s, ty + 0.01 * s, tx - 0.005 * s, ty + 0.06 * s],
                   fill=(255, 246, 190), width=int(0.018 * s))
    out = qf.finish_sprite(qf.downscale_ss(img, int(140 * 2.6)), seed=67)
    _CACHE[key] = out; return out


def carrot_sprite(phase, expr, squash_q):
    """Carota vivente riferimento Livello 2, arbitro con fischietto."""
    key = ("carrot", phase, expr, squash_q)
    if key in _CACHE: return _CACHE[key]
    s = 124.0 * SS; img, x, y = _canvas(s); y += 0.2 * s
    sq = squash_q * 0.1; sx, sy = s * (1 + sq), s * (1 - sq * 0.8)
    t = phase / 12 * math.pi * 2
    d = ImageDraw.Draw(img, "RGBA")
    d = _limbs(d, img, x, y, sx, sy, s, t, (255, 150, 70), (38, 198, 255), leg_spread=0.13)
    # corpo carota affusolato dipinto con anelli e texture
    pts = []
    for i in range(21):
        u = i / 20
        w_ = 0.36 * sx * (1 - u * 0.72) * (1 + 0.1 * math.sin(u * math.pi))
        pts.append((x - w_, y - 0.44 * sy + u * 0.92 * sy))
    for i in range(20, -1, -1):
        u = i / 20
        w_ = 0.36 * sx * (1 - u * 0.72) * (1 + 0.1 * math.sin(u * math.pi))
        pts.append((x + w_, y - 0.44 * sy + u * 0.92 * sy))
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).polygon(pts, fill=255)
    body = qf.vgradient(img.size[0], img.size[1], (255, 166, 66), (232, 96, 32))
    body.putalpha(mask.filter(ImageFilter.GaussianBlur(2)))
    img.alpha_composite(body)
    _soft(img, [x + 0.04 * sx, y - 0.42 * sy, x + 0.37 * sx, y + 0.46 * sy], (200, 76, 26), 150, 14)
    _soft(img, [x - 0.35 * sx, y - 0.44 * sy, x - 0.04 * sx, y + 0.02 * sy], (255, 214, 140), 165, 12)
    d = ImageDraw.Draw(img, "RGBA")
    d.line(pts + [pts[0]], fill=INK, width=int(0.04 * s), joint="curve")
    for i, u in enumerate([0.22, 0.42, 0.62, 0.8]):  # anelli carota
        yy = y - 0.44 * sy + u * 0.92 * sy
        w_ = 0.3 * sx * (1 - u * 0.72)
        d.arc([x - w_, yy - 0.05 * s, x + w_, yy + 0.07 * s], 15, 165,
              fill=(196, 82, 30), width=int(0.026 * s))
    for side in (-1, 1):
        _soft(img, [x + side * 0.22 * sx - 0.09 * s, y - 0.14 * sy,
                    x + side * 0.22 * sx + 0.09 * s, y + 0.02 * sy], (255, 110, 90), 125, 9)
    # foglie verdi a ciocche ondeggianti
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(5):
        a = -math.pi / 2 + (i - 2) * 0.42 + math.sin(t * 2 + i) * 0.08
        lx, ly = x + math.cos(a) * 0.42 * sx, y - 0.46 * sy + math.sin(a) * 0.4 * sy
        d.line([x, y - 0.44 * sy, lx, ly], fill=INK, width=int(0.11 * s))
        d.line([x, y - 0.44 * sy, lx, ly], fill=(46, 190, 90), width=int(0.07 * s))
        d.ellipse([lx - 0.09 * s, ly - 0.13 * s, lx + 0.09 * s, ly + 0.05 * s],
                  fill=(64, 214, 110), outline=INK, width=int(0.028 * s))
        _soft(img, [lx - 0.08 * s, ly - 0.12 * s, lx + 0.01 * s, ly - 0.02 * s],
              (170, 255, 190), 140, 6)
        d = ImageDraw.Draw(img, "RGBA")
    _eyes(d, img, x, y - 0.24 * sy, sx, sy, s, expr, gap=0.15, ew=0.09, eh=0.12)
    _mouth(d, x + 0.01 * s, y - 0.02 * sy, s, expr)
    # fischietto arbitro al collo
    d.line([x - 0.14 * sx, y + 0.08 * sy, x, y + 0.2 * sy], fill=(124, 77, 255), width=int(0.028 * s))
    d.line([x + 0.14 * sx, y + 0.08 * sy, x, y + 0.2 * sy], fill=(124, 77, 255), width=int(0.028 * s))
    d.rounded_rectangle([x - 0.09 * s, y + 0.18 * sy, x + 0.11 * s, y + 0.3 * sy],
                        int(0.04 * s), fill=(210, 228, 250), outline=INK, width=int(0.028 * s))
    d.ellipse([x + 0.01 * s, y + 0.2 * sy, x + 0.08 * s, y + 0.27 * sy], fill=(90, 120, 170))
    out = qf.finish_sprite(qf.downscale_ss(img, int(124 * 2.6)), seed=71)
    _CACHE[key] = out; return out


CAST = {
    "astronauta": astronaut_sprite, "criceto": hamster_sprite,
    "alieno": alien_sprite, "robotino": robot_sprite,
    "aion": aion_sprite, "carota": carrot_sprite,
}
EXPRESSIONS = ["felice", "wow", "determinato", "risata"]


def cast_sheet(path, cell=300):
    """Foglio cast: 6 personaggi x 4 espressioni (pose run phase diverse)."""
    names = list(CAST)
    sheet = Image.new("RGB", (4 * cell, len(names) * cell), (26, 18, 66))
    d = ImageDraw.Draw(sheet, "RGBA")
    for r, name in enumerate(names):
        for c in range(4):
            d.rounded_rectangle([c * cell + 8, r * cell + 8, (c + 1) * cell - 8,
                                 (r + 1) * cell - 8], 28, fill=(44, 34, 96, 255),
                                outline=(110, 90, 220, 255), width=3)
            sp = CAST[name]((c * 3 + r) % 12, c, 0)
            sp = sp.resize((cell - 30, int(sp.size[1] * (cell - 30) / sp.size[0])), Image.LANCZOS)
            sheet.paste(sp, (c * cell + 15, r * cell + (cell - sp.size[1]) // 2), sp)
    sheet.save(path)
    return path


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "/tmp/aion-cast-dipinto-sheet.png"
    print("cast sheet", cast_sheet(out), "personaggi", len(CAST), "espressioni", len(EXPRESSIONS))
