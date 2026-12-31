#!/usr/bin/env python3
"""AION ORBIT Ep.1 Pianeta Gelatina — REMAKE con tool veri.

Mirko sul primo Ep.1: "fa schifo". Questo remake usa davvero:
- Pillow layered compositing: cielo gradiente, nebulosa blur, 3 strati
  stelle parallasse, colline gelatina traslucide, primo piano sfocato;
- Blender 4.2.9 Cycles (portable): pianeta gelatina hero con anello,
  renderizzato una volta e compositato (fallback disegnato se assente);
- animation_tools_25d: xsheet beat/hold, tween easing, squash&stretch
  dalla velocita', braccio con IK a due ossa che preme il pulsante;
- OpenCV: inbetween optical-flow opzionale (--flow-inbetween: chiavi a
  15fps, intermedi flow) + QA jerk/frame-diff/flow (software_studio);
- ffmpeg: finishing curves/eq/unsharp/vignette + loudnorm, encode.
Niente voci (regola serie): musica + SFX sincronizzati ai contatti.
Nessun personaggio topo. Nessun testo in scena.
"""
import argparse
import json
import math
import os
import subprocess
import sys
import time
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, str(Path(__file__).resolve().parent))
import simple_style_25d as ss
import animation_tools_25d as at
import software_studio_25d as sw

PAL = ss.PALETTE
OUTLINE = ss.OUTLINE
W, H = 720, 1280
GROUND = 0.86 * H

XSHEET = at.XSheet([
    (0.0, 3.0, "fluttua nello spazio", "salto", "felice", 1),
    (3.0, 5.0, "preme pulsante + teleport", "salto", "determinato", 1),
    (5.0, 6.5, "caduta sul pianeta", "salto", "sorpreso", 1),
    (6.5, 14.0, "rimbalzi escalation", "salto", "sorpreso", 1),
    (14.0, 21.0, "trio rimbalza + cameo criceto", "esulta", "trionfo", 1),
    (21.0, 26.5, "twist: occhio gigante", "idle", "spaventato", 2),
    (26.5, 30.0, "cliffhanger teleport + occhiolino", "esulta", "trionfo", 1),
], fps=30)

# Contatti rimbalzo (per SFX, ripple, camera shake): bounce periodico.
BOUNCE_T0, BOUNCE_PERIOD = 6.5, 1.15
CONTACTS = [BOUNCE_T0 + BOUNCE_PERIOD * i for i in range(13)
            if BOUNCE_T0 + BOUNCE_PERIOD * i < 21.0]


def bounce_height(t, amp):
    """Parabola fisica tra contatti: 0 al contatto, amp a meta' periodo."""
    phase = ((t - BOUNCE_T0) % BOUNCE_PERIOD) / BOUNCE_PERIOD
    return 4 * amp * phase * (1 - phase), phase


def bounce_vy(t, amp):
    phase = ((t - BOUNCE_T0) % BOUNCE_PERIOD) / BOUNCE_PERIOD
    return -4 * amp * (1 - 2 * phase) / BOUNCE_PERIOD  # px/s, + = cade


# ------------------------------------------------------------------- plate
_plate_cache = {}


def sky_plate():
    if "sky" in _plate_cache:
        return _plate_cache["sky"]
    img = Image.new("RGB", (W, H))
    px = np.zeros((H, W, 3), dtype=np.uint8)
    top = np.array([24, 14, 58], float)
    mid = np.array([52, 28, 104], float)
    low = np.array([96, 44, 128], float)
    for y in range(H):
        k = y / H
        c = top + (mid - top) * (k / 0.55) if k < 0.55 else \
            mid + (low - mid) * ((k - 0.55) / 0.45)
        px[y, :, :] = c
    img = Image.fromarray(px)
    neb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(neb)
    for x, y, r, c, a in [(150, 420, 210, PAL["rosa"], 52),
                          (610, 560, 190, PAL["viola"], 60),
                          (380, 300, 150, PAL["azzurro"], 40),
                          (90, 760, 160, PAL["azzurro"], 30)]:
        d.ellipse([x - r, y - r * 0.5, x + r, y + r * 0.5], fill=c + (a,))
    img.paste(Image.alpha_composite(img.convert("RGBA"),
              neb.filter(ImageFilter.GaussianBlur(46))).convert("RGB"), (0, 0))
    _plate_cache["sky"] = img
    return img


def stars_layer(seed, count, rmax):
    key = f"stars{seed}"
    if key in _plate_cache:
        return _plate_cache[key]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = np.random.default_rng(seed)
    for _ in range(count):
        x, y = rng.uniform(0, W), rng.uniform(0, 0.78 * H)
        r = rng.uniform(0.8, rmax)
        c = PAL["crema"] if rng.random() < 0.8 else PAL["azzurro"]
        d.ellipse([x - r, y - r, x + r, y + r], fill=c + (235,))
        if r > rmax * 0.75:  # croce scintillio
            d.line([(x - r * 3, y), (x + r * 3, y)], fill=c + (120,), width=2)
            d.line([(x, y - r * 3), (x, y + r * 3)], fill=c + (120,), width=2)
    _plate_cache[key] = img
    return img


def blender_planet(path=None):
    """Pianeta hero da Blender se il PNG esiste; altrimenti None (fallback)."""
    cands = [path] if path else [
        os.environ.get("AION_ORBIT_PLANET"),
        str(Path.home() / "workspace" / "tools" / "orbit-planet.png")]
    for c in cands:
        if c and Path(c).is_file():
            if "planet" not in _plate_cache:
                from PIL import ImageEnhance
                im = Image.open(c).convert("RGBA")
                im = ImageEnhance.Brightness(im).enhance(1.18)
                _plate_cache["planet"] = ImageEnhance.Color(im).enhance(1.25)
            return _plate_cache["planet"]
    return None


def draw_planet_fallback(d, cx, cy, r, t):
    d.ellipse([cx - r * 1.55, cy - r * 0.34, cx + r * 1.55, cy + r * 0.34],
              outline=PAL["giallo"], width=13)
    ss.circ(d, cx, cy, r, PAL["rosa"], ow=6)
    for dx, dy, rr, c in [(-0.4, -0.3, 0.22, PAL["giallo"]),
                          (0.3, 0.25, 0.18, (255, 150, 200)),
                          (0.05, -0.55, 0.14, (255, 150, 200))]:
        ss.circ(d, cx + dx * r, cy + dy * r, rr * r, c, ow=4)
    d.arc([cx - r * 1.55, cy - r * 0.34, cx + r * 1.55, cy + r * 0.34],
          15, 165, fill=PAL["giallo"], width=13)


def jelly_ground(img, t, ripples):
    """Suolo gelatina: colline, gloss, bolle candy, ripple ai contatti."""
    d = ImageDraw.Draw(img, "RGBA")
    # collina lontana traslucida
    d.ellipse([-0.5 * W, GROUND - 190, 0.75 * W, GROUND + 260],
              fill=(214, 74, 150, 190), outline=OUTLINE, width=6)
    d.ellipse([0.45 * W, GROUND - 150, 1.5 * W, GROUND + 280],
              fill=(232, 88, 162, 200), outline=OUTLINE, width=6)
    # suolo principale ondulato (wobble gelatina)
    pts = []
    for x in range(-10, W + 11, 10):
        wob = math.sin(x * 0.016 + t * 5.2) * 7 + math.sin(x * 0.005 - t * 2.6) * 9
        pts.append((x, GROUND + wob))
    d.polygon(pts + [(W + 10, H + 10), (-10, H + 10)], fill=PAL["rosa"])
    d.line(pts, fill=(255, 170, 210), width=9)
    d.line([(x, y + 16) for x, y in pts], fill=(255, 120, 190), width=5)
    if "candy" not in _plate_cache:
        rng = np.random.default_rng(9)
        _plate_cache["candy"] = [
            (rng.uniform(10, W - 10), rng.uniform(GROUND + 36, H - 26),
             rng.uniform(13, 34),
             [PAL["giallo"], PAL["azzurro"], (255, 170, 210), PAL["verde"]][
                 int(rng.integers(0, 4))]) for _ in range(15)]
    for x, y, r, c in _plate_cache["candy"]:  # bolle candy nel suolo
        d.ellipse([x - r, y - r * 0.62, x + r, y + r * 0.62],
                  fill=c + (215,), outline=OUTLINE, width=3)
        d.ellipse([x - r * 0.45, y - r * 0.42, x - r * 0.1, y - r * 0.12],
                   fill=(255, 255, 255, 190))
    for rx, age in ripples:  # anelli d'impatto che si allargano e svaniscono
        if age < 0 or age > 0.85:
            continue
        r = 26 + age * 300
        a = int(210 * (1 - age / 0.85))
        d.ellipse([rx - r, GROUND - r * 0.20, rx + r, GROUND + r * 0.20],
                  outline=(255, 246, 229, a), width=6)


def foreground_blobs(img, t):
    """Primo piano sfocato: profondita' (cel foreground)."""
    if "fg" in _plate_cache:
        fg = _plate_cache["fg"]
        img.paste(fg, (int(math.sin(t * 1.8) * 8), 0), fg)
        return
    fg = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg)
    sway = 0
    for x, y, r, c in [(-40 + sway, H - 30, 130, (200, 60, 140)),
                       (W + 30 - sway, H - 10, 150, (180, 52, 128)),
                       (W - 60, H + 60, 110, PAL["viola"])]:
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7], fill=c + (235,),
                  outline=OUTLINE, width=7)
        d.ellipse([x - r * 0.5, y - r * 0.5, x - r * 0.12, y - r * 0.2],
                   fill=(255, 255, 255, 120))
    _plate_cache["fg"] = fg.filter(ImageFilter.GaussianBlur(5))
    img.paste(_plate_cache["fg"], (0, 0), _plate_cache["fg"])


def paste_squashed(img, name, cx, ground_y, h, pose, expr, t, sx=1.0, sy=1.0,
                   phase=0.0, look=(0, 0), blink=0.0, flip=1):
    """Personaggio su cel separato, squash&stretch vero, poi compositato."""
    pad = int(h * 0.55)
    cel = Image.new("RGBA", (int(h * 1.1) + pad, int(h * 1.35) + pad),
                    (0, 0, 0, 0))
    ss.draw_character(cel, name, cel.width / 2, cel.height - pad // 2, h,
                      pose, expr, t, phase=phase, flip=flip, look=look,
                      blink=blink)
    nw, nh = max(8, int(cel.width * sx)), max(8, int(cel.height * sy))
    cel = cel.resize((nw, nh), Image.LANCZOS)
    img.paste(cel, (int(cx - nw / 2), int(ground_y - nh + pad // 2 * sy)), cel)


def particles(d, cx, cy, t, n=16, spread=120, colors=None):
    colors = colors or [PAL["giallo"], PAL["azzurro"], PAL["rosa"], PAL["crema"]]
    rng = np.random.default_rng(42)  # deterministico: niente flicker/jerk
    for i in range(n):
        a = rng.uniform(0, 6.283) + t * (0.6 + (i % 5) * 0.17)
        r = rng.uniform(0.25, 1.0) * spread * (0.85 + 0.15 * math.sin(t * 3 + i))
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.8
        s = rng.uniform(4, 11)
        c = colors[i % len(colors)]
        d.polygon([(x, y - s), (x + s * 0.35, y - s * 0.35), (x + s, y),
                   (x + s * 0.35, y + s * 0.35), (x, y + s),
                   (x - s * 0.35, y + s * 0.35), (x - s, y),
                   (x - s * 0.35, y - s * 0.35)], fill=c)


def render_frame(t, planet_path=None):
    beat = XSHEET.beat_at(t)
    tt = XSHEET.held_time(t)  # hold on twos nel twist: recitazione classica
    # camera: push-in lento + shake ai contatti grandi + follow verticale
    zoom = 1.0 + 0.10 * at.tween(0, 1, min(1, t / 21), "ease_in_out")
    shake = 0.0
    for c in CONTACTS:
        age = t - c
        if 0 <= age < 0.28:
            shake = max(shake, (1 - age / 0.28) * 7)
    cam_x = math.sin(t * 47) * shake
    cam_y = math.cos(t * 53) * shake * 0.7

    img = sky_plate().copy()
    # parallasse stelle (3 strati, velocita' diverse)
    for seed, count, rmax, speed in [(3, 90, 1.8, 4), (5, 60, 2.6, 10),
                                     (8, 34, 3.8, 20)]:
        layer = stars_layer(seed, count, rmax)
        off = int(-t * speed) % W
        img.paste(layer, (off - W, 0), layer)
        img.paste(layer, (off, 0), layer)
    # stella cadente 8-9.5s
    if 8.0 < t < 9.5:
        k = (t - 8.0) / 1.5
        d = ImageDraw.Draw(img, "RGBA")
        x, y = 620 - k * 420, 150 + k * 260
        d.line([(x, y), (x + 90, y - 56)], fill=(255, 246, 229, 220), width=5)
        ss.circ(d, x, y, 7, PAL["crema"], ow=2)
    # pianeta hero Blender (o fallback) + luna
    planet = blender_planet(planet_path)
    px, py = 0.76 * W, 0.185 * H + math.sin(t * 0.9) * 9
    if planet is not None:
        if "glow" not in _plate_cache:
            glow = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
            ImageDraw.Draw(glow).ellipse([20, 20, 400, 400],
                                         fill=(255, 92, 168, 66))
            _plate_cache["glow"] = glow.filter(ImageFilter.GaussianBlur(38))
        g = _plate_cache["glow"]
        img.paste(g, (int(px - 210), int(py - 210)), g)
        size = 400
        p = planet.resize((size, size), Image.LANCZOS)
        img.paste(p, (int(px - size / 2), int(py - size / 2)), p)
    else:
        draw_planet_fallback(ImageDraw.Draw(img, "RGBA"), px, py, 92, t)
    d = ImageDraw.Draw(img, "RGBA")
    ss.circ(d, 0.15 * W, 0.115 * H, 40, PAL["crema"], ow=5)
    ss.circ(d, 0.15 * W - 13, 0.115 * H - 10, 10, (226, 214, 196), ow=2)
    ss.circ(d, 0.15 * W + 15, 0.115 * H + 14, 7, (226, 214, 196), ow=2)

    ripples = [(0.44 * W, t - c) for c in CONTACTS if 0 <= t - c < 0.85]
    jelly_ground(img, t, ripples)
    d = ImageDraw.Draw(img, "RGBA")
    cx = 0.44 * W
    blink = 1.0 if (t % 3.4) > 3.28 else 0.0
    HERO = 500

    if t < 3.0:  # fluttua, guarda il pianeta, anticipazione pulsante
        y = 0.60 * H + math.sin(t * 2.2) * 16
        lean = at.tween(0, 26, max(0, (t - 2.2) / 0.8), "anticipation")
        paste_squashed(img, "astronauta", cx, y, HERO, "salto",
                       "felice" if t < 2.2 else "determinato", t,
                       look=(0.7, -0.3), blink=blink)
        if t > 2.2:  # braccio IK che raggiunge il pulsante al polso
            d = ImageDraw.Draw(img, "RGBA")
            root = (cx + 92, y - 330)
            target = (cx + 150 + lean, y - 268 + math.sin(t * 9) * 4)
            pts, end = at.bone_chain_points(root, target, 105, 105, bend=1)
            d.line(pts, fill=OUTLINE, width=34, joint="curve")
            d.line(pts, fill=PAL["bianco"], width=24, joint="curve")
            ss.white_glove(d, end[0], end[1], 26)
            ss.circ(d, end[0] + 30, end[1] - 6, 17, PAL["viola"], ow=4)
            ss.circ(d, end[0] + 30, end[1] - 6, 9, PAL["rosso"], ow=2)
            if t > 2.85:
                particles(d, end[0] + 30, end[1] - 6, t, n=10, spread=64)
    elif t < 5.0:  # teleport: risucchio a spirale (scala giu', particelle)
        k = (t - 3.0) / 2.0
        cy = 0.44 * H
        ss.fx_teleport(d, cx, cy, 250 * (0.5 + k * 0.7), t * 1.6,
                       strength=0.7 + k * 0.6)
        particles(d, cx, cy, t, n=22, spread=190 + k * 120)
        scale = max(0.02, 1 - at.tween(0, 1, k, "ease_in"))
        if scale > 0.05:
            paste_squashed(img, "astronauta", cx, cy + 250 * scale,
                           HERO * scale, "salto", "sorpreso", t,
                           sx=1 / max(0.4, scale ** 0.4), sy=scale ** 0.2)
    elif t < 6.5:  # caduta con stretch, atterraggio squash
        k = (t - 5.0) / 1.5
        y = at.tween(0.30 * H, GROUND, k, "ease_in")
        sx, sy = at.squash_from_velocity(500 + k * 700)
        ss.fx_teleport(d, cx, 0.26 * H, 170 * (1 - k * 0.6), t * 1.6,
                       strength=1 - k * 0.5)
        paste_squashed(img, "astronauta", cx, y, HERO, "salto", "sorpreso",
                       t, sx=sx, sy=sy, look=(0, 0.8))
        if k > 0.86:
            particles(d, cx, GROUND - 10, t, n=14, spread=130)
    elif t < 21.0:  # rimbalzi: parabola + squash velocita' + escalation
        esc = at.tween(0, 1, min(1, (t - 6.5) / 7.5), "ease_in_out")
        amp = 120 + esc * 300
        hgt, phase = bounce_height(t, amp)
        vy = bounce_vy(t, amp)
        near_contact = phase < 0.10 or phase > 0.90
        sx, sy = (1.16, 0.84) if near_contact else at.squash_from_velocity(vy)
        expr = "sorpreso" if t < 10 else "spaventato" if t < 12.5 else "trionfo"
        pose = "salto" if hgt > 40 else "idle"
        paste_squashed(img, "astronauta", cx, GROUND - hgt, HERO, pose, expr,
                       t, sx=sx, sy=sy, look=(0.3, 0.4 if vy > 0 else -0.3),
                       blink=blink)
        if near_contact:
            ss.fx_dust(d, cx - 70, GROUND - 4, 150, t, seed=2)
        if t > 9.5:  # alieno entra rimbalzando fuori fase
            ah, _ = bounce_height(t + 0.38, 190)
            paste_squashed(img, "alieno", 0.80 * W, GROUND - ah, 330,
                           "salto", "trionfo", t, phase=1.0, look=(-0.7, -0.3))
        if t > 14.0:  # robot + cameo criceto in bolla (mai topo)
            rh, _ = bounce_height(t + 0.76, 140)
            paste_squashed(img, "robot", 0.15 * W, GROUND - rh, 320,
                           "salto", "felice", t, phase=2.0, look=(0.6, -0.3))
            bx = at.tween(-0.12 * W, 1.12 * W, (t - 14) / 7, "linear")
            by = 0.27 * H + math.sin(t * 2.1) * 24
            paste_squashed(img, "criceto", bx, by + 86, 170, "esulta",
                           "trionfo", t)
            d = ImageDraw.Draw(img, "RGBA")
            d.ellipse([bx - 104, by - 104, bx + 104, by + 104],
                      outline=PAL["azzurro"], width=7)
            d.arc([bx - 86, by - 86, bx + 12, by + 8], 140, 225,
                  fill=PAL["bianco"], width=7)
            particles(d, bx, by, t, n=6, spread=120)
    elif t < 26.5:  # twist: occhio gigante si apre, freeze recitativo
        k = at.tween(0, 1, min(1, (tt - 21) / 2.2), "ease_out")
        tremble = math.sin(tt * 31) * 3 * k
        ex, ey = 0.5 * W + tremble, GROUND + 96
        d.ellipse([ex - 265, ey - 150 * k, ex + 265, ey + 92],
                  fill=PAL["bianco"], outline=OUTLINE, width=9)
        look_x = math.sin(tt * 1.7) * 74
        ss.circ(d, ex + look_x, ey - 34 * k, 66 * k, OUTLINE, ow=4)
        ss.circ(d, ex + look_x + 20, ey - 58 * k, 19 * k, PAL["bianco"], ow=1)
        # ciglia gelatina
        for dx in (-190, -95, 0, 95, 190):
            d.line([(ex + dx, ey - 138 * k), (ex + dx * 1.12, ey - 196 * k)],
                   fill=OUTLINE, width=9)
        paste_squashed(img, "astronauta", cx - 60, GROUND - 235, HERO,
                       "salto", "spaventato", tt, look=(0.2, 0.9))
        paste_squashed(img, "alieno", 0.82 * W, GROUND - 70, 310,
                       "esulta", "felice", tt, phase=1.0, look=(-0.4, 0.7))
        paste_squashed(img, "robot", 0.14 * W, GROUND - 40, 300,
                       "idle", "sorpreso", tt, phase=2.0, look=(0.5, 0.7))
        if 23.4 < t < 24.2:
            particles(d, cx - 60, GROUND - 560, t, n=8, spread=80)
    else:  # cliffhanger: teleport via, pianeta fa l'occhiolino
        k = (t - 26.5) / 3.5
        cy = 0.46 * H
        ss.fx_teleport(d, cx, cy, 260 * (0.6 + k * 0.7), t * 1.7,
                       strength=0.8 + k * 0.5)
        particles(d, cx, cy, t, n=26, spread=220)
        if k < 0.62:
            scale = 1 - at.tween(0, 1, k / 0.62, "ease_in") * 0.96
            paste_squashed(img, "astronauta", cx, cy + 250 * scale,
                           HERO * scale, "esulta", "trionfo", t)
        # occhio che si chiude in occhiolino
        wink = at.tween(0, 1, max(0, (t - 28.2) / 1.2), "ease_in_out")
        ex, ey = 0.5 * W, GROUND + 96
        d.ellipse([ex - 265, ey - 150 * (1 - wink * 0.88), ex + 265, ey + 92],
                  fill=PAL["bianco"], outline=OUTLINE, width=9)
        if wink < 0.7:
            ss.circ(d, ex, ey - 34, 66 * (1 - wink), OUTLINE, ow=4)
            ss.circ(d, ex + 20, ey - 58, 19 * (1 - wink), PAL["bianco"], ow=1)
        paste_squashed(img, "alieno", 0.82 * W, GROUND, 310, "esulta",
                       "trionfo", t, phase=1.0, look=(-0.6, -0.5))
        paste_squashed(img, "robot", 0.14 * W, GROUND, 300, "esulta",
                       "felice", t, phase=2.0, look=(0.6, -0.5))

    foreground_blobs(img, t)
    # camera zoom + shake (crop centrale)
    if zoom > 1.001 or shake > 0.1:
        cw, ch = int(W / zoom), int(H / zoom)
        x0 = int((W - cw) / 2 + cam_x); y0 = int((H - ch) / 2 + cam_y)
        x0 = max(0, min(W - cw, x0)); y0 = max(0, min(H - ch, y0))
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H),
                                                          Image.LANCZOS)
    return img


# -------------------------------------------------------------------- audio
def make_audio(path, duration=30.0, sr=44100):
    """Musica (basso+arp+hat) + SFX ai contatti. Niente voci, asciutta."""
    n = int(duration * sr); t = np.arange(n) / sr
    mix = np.zeros(n)
    bass_notes = [130.8, 98.0, 110.0, 87.3]  # Do Sol La Fa
    arp = [523.3, 659.3, 784.0, 1046.5, 784.0, 659.3, 587.3, 783.99]
    step = 0.25
    for i in range(int(duration / step)):
        s0, s1 = int(i * step * sr), int((i + 1) * step * sr)
        env = np.exp(-np.arange(s1 - s0) / sr * 6)
        f = arp[i % len(arp)]
        mix[s0:s1] += np.sin(2 * np.pi * f * t[s0:s1]) * env * 0.10
        mix[s0:s1] += np.sin(2 * np.pi * f * 2 * t[s0:s1]) * env * 0.025
        if i % 4 == 0:
            b = bass_notes[(i // 4) % 4]
            e2 = np.exp(-np.arange(min(n - s0, sr)) / sr * 3.2)
            mix[s0:s0 + len(e2)] += np.sin(
                2 * np.pi * b * t[s0:s0 + len(e2)]) * e2 * 0.16
        if i % 2 == 1:  # hat noise breve
            rng = np.random.default_rng(i)
            mix[s0:s0 + 900] += rng.normal(0, 0.05, 900) * np.exp(
                -np.arange(900) / 160)
    def sweep(t0, dur, f0, f1, amp):
        s0, s1 = int(t0 * sr), min(n, int((t0 + dur) * sr))
        if s1 <= s0:
            return
        tt = np.arange(s1 - s0) / sr
        fr = f0 * (f1 / f0) ** (tt / dur)
        mix[s0:s1] += np.sin(2 * np.pi * np.cumsum(fr) / sr) * amp * \
            np.sin(np.pi * tt / dur)
    sweep(2.9, 0.25, 900, 1800, 0.14)          # click pulsante
    sweep(3.0, 2.0, 280, 2600, 0.20)           # teleport andata
    sweep(5.0, 1.4, 2400, 420, 0.16)           # caduta
    for i, c in enumerate(CONTACTS):           # boing sincronizzati
        sweep(c, 0.36, 560 - i * 14, 120, 0.20)
    sweep(21.1, 1.8, 82, 48, 0.30)             # occhio gigante (rumble)
    sweep(23.5, 0.5, 1400, 2100, 0.10)         # scintilla idea/paura
    sweep(26.5, 2.2, 2600, 300, 0.20)          # teleport cliffhanger
    sweep(28.9, 0.5, 700, 1400, 0.14)          # occhiolino pop
    fade = np.minimum(1, np.minimum(t / 0.15, (duration - t) / 0.5))
    pcm = (np.clip(mix, -0.92, 0.92) * fade * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())


# ------------------------------------------------------------------- render
def render(out, duration=30.0, fps=30, flow_inbetween=False, planet_path=None,
           finishing=True):
    t0 = time.time()
    frames = int(duration * fps)
    wav = out + ".wav"; make_audio(wav, duration)
    raw = out + ".raw.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt",
           "rgb24", "-s", f"{W}x{H}", "-r", str(fps), "-i", "-", "-i", wav,
           "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
           "-crf", "18", "-c:a", "aac", "-b:a", "160k", "-shortest", raw]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    drawn = flowed = 0
    if flow_inbetween:
        prev = None
        for i in range(0, frames, 2):  # chiavi a 15fps, intermedi flow
            frame = np.asarray(render_frame(i / fps, planet_path))
            drawn += 1
            if prev is not None:
                mid = at.flow_inbetween(prev, frame, 0.5)
                proc.stdin.write(mid.tobytes()); flowed += 1
            proc.stdin.write(frame.tobytes())
            prev = frame
        if frames % 2 == 0:
            proc.stdin.write(prev.tobytes())
    else:
        for i in range(frames):
            proc.stdin.write(np.asarray(
                render_frame(i / fps, planet_path)).tobytes())
            drawn += 1
    proc.stdin.close(); proc.wait()
    if proc.returncode != 0:
        raise RuntimeError("ffmpeg encode fallito")
    os.remove(wav)
    finish_s = 0.0
    if finishing:
        tf = time.time()
        adapter = sw.FFmpegAdapter()
        res = adapter.run_command(adapter.cmd_finishing(raw, out),
                                  timeout_s=600, est_ram_mb=400)
        if not res.get("ok"):
            raise RuntimeError(f"finishing ffmpeg fallito: {res}")
        os.remove(raw)
        finish_s = time.time() - tf
    else:
        os.replace(raw, out)
    dt = time.time() - t0
    return {"out": out, "duration": duration, "fps": fps, "frames": frames,
            "frames_drawn": drawn, "frames_flow_inbetween": flowed,
            "render_s": round(dt, 1), "finishing_s": round(finish_s, 1),
            "size_mb": round(os.path.getsize(out) / 1e6, 2),
            "voices": "nessuna", "blender_planet": bool(blender_planet(planet_path)),
            "xsheet_beats": len(XSHEET.beats)}


def main(argv=None):
    ap = argparse.ArgumentParser(description="AION ORBIT Ep.1 remake")
    ap.add_argument("--out", required=True)
    ap.add_argument("--duration", type=float, default=30.0)
    ap.add_argument("--flow-inbetween", action="store_true",
                    help="chiavi 15fps + inbetween optical flow OpenCV")
    ap.add_argument("--planet", default=None, help="PNG pianeta Blender")
    ap.add_argument("--no-finishing", action="store_true")
    ap.add_argument("--frame", type=float, default=None,
                    help="renderizza un solo frame PNG a t secondi")
    args = ap.parse_args(argv)
    if args.frame is not None:
        render_frame(args.frame, args.planet).save(args.out)
        print(json.dumps({"frame": args.frame, "out": args.out}))
        return 0
    print(json.dumps(render(args.out, args.duration,
                            flow_inbetween=args.flow_inbetween,
                            planet_path=args.planet,
                            finishing=not args.no_finishing),
                     ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
