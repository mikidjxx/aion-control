"""AION ORBIT Ep.10 — Pianeta Punto Interrogativo (finale stagione 1).

Benchmark traits integrati (reference Mirko "deve fare tipo queste", tratti
tecnici originali): mani con dita articolate che recitano, materiali
pietra/sabbia/tessuto definiti, portale vortice, rack focus, push-in tenuto
sull'esitazione ECU pulsante rosso, particelle di contatto, facce grandi.
Metodo pattern/layout: paesaggio/oggetti/abitananti sono disegni-pattern
ricombinati cambiando layout (pattern_layout_25d, tema "domanda").
Gag: il teleport si rompe, il criceto esita sul pulsante, poi tutti i
clandestini dei pianeti tornano insieme (bible Ep.10).
720x1280 nativo, 60fps, niente voci, niente testo in scena.
Gate: dinamismo > 933/s (Ep.9) oppure acting piu' ricco con gate 650/s.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
import pattern_layout_25d as pl
import benchmark_finish_25d as bf
from painted_cast_25d import CAST

W, H, FPS, DUR = 720, 1280, 60, 20.0
THEME = "domanda"
PAL = pl.palette(THEME)
POPS = [1.6, 3.2, 5.0, 8.4, 11.4, 14.2, 17.6]
LANDINGS = [1.6, 5.4, 8.6, 14.4, 18.0]
PRESS_T = 14.2

_STRIPS = {}


def strip(name):
    if name in _STRIPS:
        return _STRIPS[name]
    if name == "far":
        img = Image.new("RGBA", (2160, 780), (0, 0, 0, 0))
        for i in range(9):
            motif = ["obelisk", "question", "mountain", "obelisk"][i % 4]
            spr = pl.draw_motif(motif, 460, THEME, seed=i, light="notte",
                                frame=i)
            pl.place(img, spr, 130 + i * 245, 570 - (i % 3) * 80,
                     rot=(i % 3 - 1) * 3, scale=1.0, alpha=0.9)
        img = img.filter(ImageFilter.GaussianBlur(1.8))
    elif name == "mid":
        img = Image.new("RGBA", (2160, 720), (0, 0, 0, 0))
        motifs = ["arch", "banner", "stone-block", "question", "pedestal",
                  "banner", "arch", "question", "stone-block"]
        for i, motif in enumerate(motifs):
            spr = pl.draw_motif(motif, 380, THEME, seed=i + 2, frame=i)
            pl.place(img, spr, 120 + i * 245, 545 - (i % 2) * 50,
                     rot=(i % 3 - 1) * 4, scale=0.74, alpha=0.94)
    elif name == "ground":
        # sabbia definita (materiale) su base viola domanda
        img = bf.material_texture("sand", 2160, 560, seed=4,
                                  base=(232, 196, 150))
        tint = Image.new("RGBA", (2160, 560), PAL["deep"] + (70,))
        img.alpha_composite(tint, (0, 0))
        gd = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(11)
        for i in range(26):  # lastre di pietra nel terreno
            x, y = rng.random() * 2160, 150 + rng.random() * 370
            r = rng.uniform(34, 86)
            for dx in (-2160, 0, 2160):
                gd.rounded_rectangle([x + dx - r, y - r * 0.34,
                                      x + dx + r, y + r * 0.34], int(r * 0.3),
                                     fill=(150, 128, 185, 235),
                                     outline=PAL["dark"] + (255,), width=5)
                gd.line([x + dx - r * 0.7, y - r * 0.18, x + dx + r * 0.4,
                         y - r * 0.18], fill=(230, 220, 250, 220), width=4)
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, 560)]
        for x in range(0, 2161, 60):
            pts.append((x, 76 + math.sin(x / 230) * 32
                        + math.sin(x / 71) * 11))
        pts.append((2160, 560))
        md.polygon(pts, fill=255)
        img.putalpha(mask)
        d = ImageDraw.Draw(img, "RGBA")
        d.line(pts[1:-1], fill=(255, 242, 210, 240), width=10)
        d.line([(x, y + 15) for x, y in pts[1:-1]],
               fill=PAL["dark"] + (150,), width=7)
    elif name == "fg":
        img = Image.new("RGBA", (2160, 620), (0, 0, 0, 0))
        for i in range(8):
            motif = ["stone-block", "question", "dune", "obelisk"][i % 4]
            spr = pl.draw_motif(motif, 540, THEME, seed=i + 9,
                                light="notte", frame=i)
            pl.place(img, spr, 80 + i * 285, 640 if i % 2 == 0 else 720,
                     rot=(i % 3 - 1) * 8, scale=0.8, alpha=0.88)
        img = img.filter(ImageFilter.GaussianBlur(6))
    elif name == "skyprops":
        img = Image.new("RGBA", (2160, 640), (0, 0, 0, 0))
        rng = np.random.default_rng(101)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(320):
            x, y = rng.random() * 2160, rng.random() * 560
            r = 1 + rng.random() * 3
            col = [(255, 255, 255), (255, 230, 170), (190, 170, 255)][i % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (205,))
        for i in range(10):
            motif = ["question", "cloud", "star", "moon"][i % 4]
            spr = pl.draw_motif(motif, 170 if motif != "moon" else 220,
                                THEME, seed=i, light="notte", frame=i)
            pl.place(img, spr, 120 + i * 225, 135 + (i % 3) * 95,
                     rot=(i % 3 - 1) * 7, alpha=0.95)
    _STRIPS[name] = img
    return img


def blit_strip(img, name, y, offset):
    spr = strip(name)
    x = -int(offset % 720)
    img.alpha_composite(spr.crop((720 + x, 0, 1440 + x, spr.size[1])),
                        (0, y))


def scroll_speed(t):
    if t < 2:
        return 50
    if t < 5:
        return 190
    if t < 8:
        return 560
    if t < 11:
        return 470
    if t < 14.2:
        return 90       # esitazione ECU: camera tiene, mondo respira
    if t < 17:
        return 420
    return 210


def scroll_at(t):
    steps = int(t * FPS)
    return sum(scroll_speed(i / FPS) / FPS for i in range(steps))


# ------------------------------------------------------------------- pose
def hero_pose(t):
    if t < 2.0:
        u = min(1, t / 1.6)
        return (300 + math.sin(u * 8) * 34 * (1 - u), 220 + 580 * u * u,
                math.sin(u * 11) * 22 * (1 - u), 1 if t < 1.6 else 0,
                0.74 + 0.26 * u, "bounce")
    if t < 5.0:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("wave", t)
        return 275 + dx, 800 + dy * 0.6, rot, 1 if t < 3.8 else 0, 1.0, "wave"
    if t < 8.0:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("run", t)
        return 300 + math.sin((t - 5) * 2.0) * 125 + dx, 810 + dy, rot + 6, \
            2, 1.03, "run"
    if t < 11.0:  # salta sui blocchi levitanti
        dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.2)
        return 300 + math.sin((t - 8) * 2.4) * 110 + dx, 790 + dy * 1.15, \
            rot, 3, 1.04, "bounce"
    if t < 14.2:  # guarda il criceto esitare, mani sulla testa
        dx, dy, rot, _sq, _ph = pl.cycle_transform("wave", t, 0.7)
        return 235 + dx * 0.5, 820 + dy * 0.4, rot * 0.5, 1, 0.98, "wave"
    if t < 17.0:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t)
        return 285 + dx * 0.7, 805 + dy * 0.8, rot, 3, 1.02, "dance"
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9))
    dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t)
    return 300 + dx, 805 + dy * shrink, rot, 3, shrink, "bounce"


def ham_pose(t):
    if t < 2.0:
        u = min(1, max(0, (t - 0.3) / 1.55))
        return (520 - 40 * u, 280 + 640 * u * u,
                math.sin(u * 13) * 26 * (1 - u), 1, 0.82 + 0.4 * u, "bounce")
    if t < 5.0:  # fiuta il punto interrogativo, salti enormi
        dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.15)
        return 505 + math.sin((t - 2) * 2.3) * 66, 930 + dy * 1.25, \
            rot * 1.3, 3, 1.24, "bounce"
    if t < 8.0:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("run", t, 1.2)
        return 430 + math.sin((t - 5) * 2.2 + 0.8) * 170 + dx, 920 + dy * 1.2, \
            rot + 8, 2, 1.28, "run"
    if t < 11.0:  # rimbalza sui blocchi davanti a tutti
        dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.3)
        return 470 + math.sin((t - 8) * 2.6) * 120 + dx, 900 + dy * 1.3, \
            rot * 1.2, 3, 1.32, "bounce"
    if t < PRESS_T:  # ESITAZIONE ECU: fermo, tremolio, sguardo al pulsante
        tremble = math.sin(t * 16) * 4
        return 355 + tremble, 915 + math.sin(t * 5) * 5, math.sin(t * 7) * 3, \
            1, 1.34, "wave"
    if t < 17.0:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t, 1.1)
        return 440 + dx, 920 + dy, rot, 3, 1.3, "dance"
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9))
    dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.15)
    return 510 + dx, 925 + dy * shrink, rot, 3, 1.26 * shrink, "bounce"


def sprite_at(name, t, expr, cycle):
    lt = pl.quantize_time(t, "twos", FPS)
    _dx, _dy, _rot, sq, phase = pl.cycle_transform(cycle, lt)
    return CAST[name](phase, expr, int(round(sq * 1.6)))


# ------------------------------------------------------------- layout beat
def question_layout(t):
    """Punti interrogativi fluttuanti: layout che ruota ogni mezzo secondo."""
    base = [(86, 600), (638, 590), (96, 1000), (642, 1010),
            (72, 820), (656, 835), (210, 520), (520, 510)]
    shift = int(t * 2) % len(base)
    spots = base[shift:] + base[:shift]
    return spots[:6 if t > 4 else 4]


def props_layout(t):
    motifs = ["stone-block", "banner", "star", "bubble", "spark",
              "crystal", "ring", "flag"]
    variant = int(t * 2)
    rng = np.random.default_rng(700 + variant)
    return [(motifs[(i + variant) % len(motifs)],
             float(rng.uniform(50, 670)), float(rng.uniform(180, 620)),
             float(rng.uniform(0.2, 0.42)), float(rng.uniform(-18, 18)))
            for i in range(5)]


# clandestini di tutti i pianeti (finale): motivi pattern esistenti
STOWAWAYS = [("mouse", "formaggio"), ("tooth", "denti"), ("jelly", "gelatina"),
             ("sock", "calzini"), ("bubble", "bolle"), ("crystal", "eco"),
             ("question", "domanda"), ("moon", "gravita")]


def render_frame(t):
    scroll = scroll_at(t)
    img = qf.vgradient(W, H, (30, 16, 72), (150, 80, 220), curve=1.3)
    blit_strip(img, "skyprops", 0, scroll * 0.12 + t * 16)
    blit_strip(img, "far", 290, scroll * 0.32)
    blit_strip(img, "mid", 425, scroll * 0.58)
    blit_strip(img, "ground", 720, scroll)
    d = ImageDraw.Draw(img, "RGBA")

    # blocchi di pietra levitanti con glow (8-11, benchmark blocchi)
    if 7.7 < t < 11.4:
        fade = min(1, (t - 7.7) / 0.4, (11.4 - t) / 0.4)
        for i in range(6):
            bx = 90 + i * 112 + math.sin(t * 2.2 + i * 1.4) * 18
            by = 1010 - (i % 3) * 95 + math.sin(t * 3.4 + i * 2.0) * 26
            glow = qf.radial_glow(240, (255, 220, 90), alpha=int(90 * fade))
            img.alpha_composite(glow, (int(bx - 120), int(by - 120)))
            spr = pl.draw_motif("stone-block", 230, THEME, seed=i,
                                frame=int(t * 12 + i) % 8)
            qf.soft_shadow(img, [bx - 80, by + 92, bx + 80, by + 118],
                           alpha=int(85 * fade), blur=12)
            pl.place(img, spr, bx, by, rot=math.sin(t * 2.6 + i) * 7,
                     scale=0.82, alpha=fade)

    # oggetti pattern layout swap
    for i, (motif, x, y, sc, rot) in enumerate(props_layout(t)):
        spr = pl.draw_motif(motif, 220, THEME, seed=i + int(t * 2) % 4,
                            frame=int(t * 12 + i) % 8)
        bob = math.sin(t * 4.2 + i * 1.7) * 17
        pl.place(img, spr, x, y + bob, rot + math.sin(t * 3 + i) * 8,
                 scale=sc, alpha=0.84)

    # punti interrogativi abitanti (layout chorus)
    for i, (qx, qy) in enumerate(question_layout(t)):
        dx, dy, rot, _sq, _ph = pl.cycle_transform(
            "dance" if t > PRESS_T else "bounce", t + i * 0.23)
        spr = pl.draw_motif("question", 250, THEME, seed=i % 4,
                            frame=int((t + i * 0.23) * 12) % 8)
        qf.soft_shadow(img, [qx - 56, qy + 104, qx + 56, qy + 128],
                       alpha=80, blur=10)
        pl.place(img, spr, qx + dx * 0.5, qy + dy * 0.55, rot,
                 scale=0.56 if qy < 700 else 0.7)

    hx, hy, hr, he, hs, hcycle = hero_pose(t)
    mx, my, mr, me, ms, mcycle = ham_pose(t)

    # piedistallo di pietra + pulsante rosso (dal beat esitazione)
    if t > 10.6:
        fade = min(1, (t - 10.6) / 0.5)
        ped = pl.draw_motif("pedestal", 330, THEME, seed=2,
                            frame=int(t * 12) % 8)
        qf.soft_shadow(img, [575 - 120, 1085, 575 + 120, 1115],
                       alpha=int(100 * fade), blur=13)
        pl.place(img, ped, 575, 985, scale=0.95, alpha=fade)
        btn = pl.draw_motif("button", 230, THEME, seed=1,
                            frame=int(t * 12) % 8)
        press = 26 if PRESS_T < t < PRESS_T + 0.35 else 0
        pl.place(img, btn, 575, 838 + press, scale=0.92, alpha=fade)

    # ombre contatto + protagonisti
    for px, py, psc in [(hx, hy, hs), (mx, my, ms)]:
        qf.soft_shadow(img, [px - 105 * psc, py + 165 * psc,
                             px + 105 * psc, py + 202 * psc], alpha=108,
                       blur=15)
    if 5 < t < 8 or 14.2 < t < 17:
        for k in range(3, 0, -1):
            tt = t - k * 0.09
            gx, gy, gr, ge, gs, gc = ham_pose(tt)
            pl.place(img, sprite_at("criceto", tt, ge, gc), gx, gy, gr,
                     scale=gs * 1.12, alpha=0.16 + 0.08 * k)
    pl.place(img, sprite_at("astronauta", t, he, hcycle), hx, hy, hr,
             scale=hs * 1.16)
    pl.place(img, sprite_at("criceto", t, me, mcycle), mx, my, mr,
             scale=ms * 1.14)

    # MANI RECITANTI: esitazione ECU -> preme -> pollice finale
    if 11.0 < t < PRESS_T:
        u = (t - 11.0) / (PRESS_T - 11.0)
        hand = bf.hand_pose("hesitate", 230, "criceto",
                            phase=(t * 2.4) % 1.0)
        hx2 = 478 + math.sin(t * 13) * 8 - (1 - u) * 46
        hy2 = 782 + math.sin(t * 9) * 10 + u * 30
        pl.place(img, hand, hx2, hy2, rot=96 + math.sin(t * 11) * 6,
                 scale=1.0)
        brow = pl.draw_part("sopracciglio", 170, seed=int(t * 4) % 3,
                            owner="criceto")
        pl.place(img, brow, mx - 62, my - 150 * ms, rot=-14, scale=0.9)
        pl.place(img, brow, mx + 62, my - 150 * ms, rot=14, scale=0.9,
                 flip=True)
    elif PRESS_T <= t < PRESS_T + 0.8:
        hand = bf.hand_pose("press", 230, "criceto",
                            phase=min(1, (t - PRESS_T) / 0.3))
        pl.place(img, hand, 492, 800, rot=100, scale=1.0)
    elif t > 17.0:
        hand = bf.hand_pose("thumbs", 260, "criceto", phase=0.5)
        pl.place(img, hand, mx + 165 * ms, my - 130 * ms
                 + math.sin(t * 8) * 16, rot=math.sin(t * 8) * 14,
                 scale=0.92)
    # astronauta indica il portale nel finale
    if 14.4 < t < 17.0:
        hand = bf.hand_pose("point", 240, "astronauta", phase=0.4)
        pl.place(img, hand, hx + 150, hy - 110 + math.sin(t * 6) * 12,
                 rot=62, scale=0.9)

    # carota arbitro + alieno/robotino cameo finale
    if t > PRESS_T:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t + 0.4)
        pl.place(img, sprite_at("carota", t, 3, "dance"), 112 + dx * 0.5,
                 630 + dy * 0.6, rot, scale=0.9)
        pl.place(img, sprite_at("alieno", t, 3, "dance"), 622 - dx * 0.5,
                 615 + dy * 0.6, -rot, scale=0.88)
        pl.place(img, sprite_at("robotino", t, 0, "bounce"), 128,
                 1010 + dy * 0.5, rot * 0.7, scale=0.82)

    # PORTALE VORTICE: arrivo, ritorno clandestini, uscita
    if t < 1.9:
        u = min(1, t / 1.4)
        portal = bf.portal_vortex(560, t * 1.6)
        pl.place(img, portal, 410, 470, scale=0.4 + 0.75 * u,
                 alpha=0.95 * (1 - max(0, t - 1.5) / 0.4))
    if PRESS_T < t < 17.4:
        u = min(1, (t - PRESS_T) / 0.7)
        portal = bf.portal_vortex(640, t * 1.9)
        pl.place(img, portal, 360, 430, scale=0.3 + 0.85 * u,
                 alpha=0.96 * min(1, (17.4 - t) / 0.5))
        # tutti i clandestini escono dal portale in cascata
        for i, (motif, theme) in enumerate(STOWAWAYS):
            lt = t - PRESS_T - 0.25 - i * 0.22
            if lt <= 0:
                continue
            u2 = min(1, lt / 1.1)
            ex = 360 + (i - 3.5) * 82 * u2
            ey = 430 + 560 * u2 * u2 - math.sin(u2 * math.pi) * 150
            spr = pl.draw_motif(motif, 210, theme, seed=i,
                                frame=int(t * 12 + i) % 8)
            qf.soft_shadow(img, [ex - 52, ey + 86, ex + 52, ey + 108],
                           alpha=80, blur=9)
            pl.place(img, spr, ex, ey, rot=math.sin(t * 7 + i) * 13,
                     scale=0.34 + 0.4 * u2)
    if t > 18.7:
        u = min(1, (t - 18.7) / 0.8)
        portal = bf.portal_vortex(560, t * 2.1,
                                  colors=((255, 92, 168), (38, 198, 255),
                                          (255, 220, 90)))
        pl.place(img, portal, 420, 760, scale=0.3 + 0.8 * u, alpha=0.95)
        # tutti i clandestini insieme sullo zaino (bible Ep.10)
        for i, (motif, theme) in enumerate(STOWAWAYS):
            spr = pl.draw_motif(motif, 150, theme, seed=i,
                                frame=int(t * 12 + i) % 8)
            ang = t * 3.4 + i * 0.785
            pl.place(img, spr, hx + math.cos(ang) * 128,
                     hy - 40 + math.sin(ang) * 92, rot=math.sin(t * 8 + i) * 16,
                     scale=0.42 * hs)

    # pop/impact + particelle di contatto agli atterraggi
    d = ImageDraw.Draw(img, "RGBA")
    for ev in POPS:
        dt = t - ev
        if 0 < dt < 0.55:
            r = 40 + dt * 440
            a = int(215 * (1 - dt / 0.55))
            d.ellipse([mx - r, my + 120 - r * 0.4, mx + r, my + 120 + r * 0.4],
                      outline=(255, 236, 170, a), width=8)
            impact = pl.draw_motif("impact", 300, THEME, seed=int(ev * 10) % 6,
                                   frame=int(t * 24) % 8)
            pl.place(img, impact, mx, my - 60, rot=dt * 165,
                     scale=0.7 + dt * 1.6, alpha=a / 255)
    for ev in LANDINGS:
        dt = t - ev
        if 0 < dt < 0.8:
            burst = bf.contact_burst(460, dt / 0.8, seed=int(ev * 10))
            pl.place(img, burst, mx, my + 205, alpha=0.95)
            burst2 = bf.contact_burst(380, dt / 0.8, seed=int(ev * 10) + 3)
            pl.place(img, burst2, hx, hy + 195, alpha=0.85)

    # particelle continue + coriandoli finale + speed lines
    rng = np.random.default_rng(2030)
    for i in range(135):
        sp = 190 + rng.random() * 480
        x = (rng.random() * (W + 140) - t * sp * 0.62) % (W + 140) - 70
        y = (rng.random() * H - t * sp * 0.34) % H
        r = 2 + rng.random() * 6
        col = [(255, 236, 170), (196, 160, 255), (255, 255, 255),
               (255, 220, 90)][i % 4]
        if i % 5 == 0:
            d.rectangle([x, y, x + r * 2.2, y + r * 1.4], fill=col + (228,))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (195,))
    if t > PRESS_T + 0.3:
        for i in range(90):
            x = (i * 79 + t * 180) % W
            y = (i * 151 + t * 410) % H
            col = [(255, 92, 168), (38, 198, 255), (255, 220, 90),
                   (0, 216, 178)][i % 4]
            d.rectangle([x, y, x + 14, y + 8], fill=col + (235,))
    if 5 < t < 11:
        for i in range(28):
            y = rng.random() * H
            x = (rng.random() * W - t * 950) % W
            d.line([x, y, x + 95 + rng.random() * 155, y],
                   fill=(255, 245, 220, 108), width=3)

    blit_strip(img, "fg", 760, scroll * 1.35 + 360)

    # CAMERA: respiro + punch; esitazione = push-in tenuto + rack focus
    zoom = 1.09 + 0.08 * math.sin(t * 3.0)
    for ev in LANDINGS:
        zoom += 0.08 * math.exp(-((t - ev - 0.12) * 3.6) ** 2)
    focal_x, focal_y = W / 2, H / 2
    for t0, t1, z, fx, fy in [(2.6, 3.3, 1.45, 505, 870),
                              (15.2, 16.0, 1.5, 475, 880)]:
        if t0 < t < t1:
            u2 = min(1, (t - t0) / 0.28, (t1 - t) / 0.28)
            zoom = zoom * (1 - u2) + z * u2
            focal_x = focal_x * (1 - u2) + fx * u2
            focal_y = focal_y * (1 - u2) + fy * u2
    cw, ch = int(W / zoom), int(H / zoom)
    cx0 = int(min(max(focal_x - cw / 2, 0), W - cw))
    cy0 = int(min(max(focal_y - ch / 2, 0), H - ch))
    img = img.crop((cx0, cy0, cx0 + cw, cy0 + ch)).resize((W, H),
                                                           Image.BILINEAR)
    if 11.0 < t < PRESS_T + 0.9:
        # push-in tenuto verso faccia+mano+pulsante, rack focus alternato
        u = min(1, (t - 11.0) / (PRESS_T - 11.0))
        img = bf.held_push_in(img, u, focal=(0.64, 0.64),
                              zoom_from=1.0, zoom_to=1.62)
        focus_y = 0.52 + 0.2 * (0.5 + 0.5 * math.sin(t * 2.6))
        img = bf.rack_focus(img, focus=(0.64, focus_y), radius=0.34, blur=8)
    roll = 2.2 * math.sin(t * 1.65)
    if abs(roll) > 0.4 and not (11.0 < t < PRESS_T):
        img = img.rotate(roll, resample=Image.BILINEAR,
                         fillcolor=(30, 16, 72, 255))
    return qf.photographic_finish(img, t=t)


# ------------------------------------------------------------------- audio
def audio(path):
    """Musica+SFX niente voci: mistero, esitazione, boom pulsante, finale."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    bpm = 152
    beat = t * bpm / 60
    notes = [587.33, 698.46, 880.0, 698.46, 1046.5, 880.0, 783.99, 659.25]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.2)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.23
    mel += np.sin(4 * np.pi * np.cumsum(freq) / sr) * envv * 0.05
    bass_f = np.array([146.83, 110.0, 130.81, 98.0])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.27
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(10)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.06
    sig = mel + bass + kick + hat

    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur)
        u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(
            np.linspace(f0, f1, m.sum())) / sr) * np.sin(u * np.pi) * amp

    sweep(0.2, 300, 1900, 0.9, 0.22)          # portale arrivo
    for ev in POPS:
        sweep(ev, 920, 240, 0.14, 0.28)
    for lt in LANDINGS:
        sweep(lt, 540, 140, 0.26, 0.19)
    sweep(5.1, 320, 960, 2.6, 0.09)
    sweep(8.2, 420, 1180, 2.7, 0.1)
    for k in range(5):                        # esitazione: battito + salita
        sweep(11.3 + k * 0.58, 180, 120, 0.18, 0.3)
        sweep(11.5 + k * 0.58, 700 + k * 180, 760 + k * 180, 0.3, 0.08)
    sweep(PRESS_T, 1400, 120, 0.7, 0.34)      # boom pulsante
    for k, f in enumerate([659.25, 783.99, 1046.5, 1318.5, 1568.0]):
        sweep(PRESS_T + 0.35 + k * 0.22, f, f * 1.01, 0.6, 0.16)
    for k in range(8):                        # squittii clandestini SFX
        sweep(15.0 + k * 0.3, 1400 + (k % 4) * 220, 2050 + (k % 4) * 220,
              0.15, 0.06)
    sweep(19.0, 1900, 260, 0.85, 0.24)
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())


def render(out_mp4):
    tmp = "/tmp/ep10domanda"
    os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
         f"{tmp}/video.mp4"], stdin=subprocess.PIPE)
    thumb = None
    prev = None
    diffs = []
    for i in range(frames):
        img = render_frame(i / FPS)
        if i == int(15.6 * FPS):
            thumb = img.copy()
        arr = np.asarray(img)
        small = arr[::4, ::4].astype(np.float32)
        if prev is not None:
            diffs.append(np.abs(small - prev).mean())
        prev = small
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    proc.wait()
    audio(f"{tmp}/audio.wav")
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4",
         "-i", f"{tmp}/audio.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out_mp4],
        check=True)
    dyn = float(np.mean(diffs) * FPS)
    frozen = float(np.mean(np.array(diffs) < 0.35) * 100)
    print(f"dinamismo {dyn:.0f}/s frozen {frozen:.2f}%")
    return thumb, dyn, frozen


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [0.9, 2.9, 4.2, 6.4, 9.6, 12.6, 13.8, 15.6, 18.2, 19.5]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), (30, 16, 72))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep10-stills.png"
        sheet.save(out)
        print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep10-pianeta-punto-interrogativo.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
