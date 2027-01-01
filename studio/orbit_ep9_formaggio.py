"""AION ORBIT Ep.9 — Pianeta Formaggio (pattern/layout animation).

Prova dell'insight Mirko: molti piu' disegni insieme per ogni cosa, piu'
pattern anche per i paesaggi; il movimento nasce CAMBIANDO I LAYOUT.
Qui quasi nulla e' disegnato "per questo frame": cielo, montagne-spicchio,
archi, terreno a buchi seamless, oggetti, topi, coriandoli-briciola sono
pattern della libreria (pattern_layout_25d) ricombinati a ogni beat con
offset, parallasse, swap di layout, cicli walk/run/bounce/dance/surf e
timing on-twos. Personaggi: cast dipinto Livello 2+ (painted_cast_25d),
criceto in evidenza e incoronato re dai topi astronauti (bible Ep.9).
720x1280 nativo, 60fps, niente voci, niente testo in scena.
Gate: dinamismo > 930/s (Ep.8) oppure ricchezza visiva superiore con
acting leggibile (lezione benchmark: non solo frenesia).
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
import pattern_layout_25d as pl
from quality_finish_25d import INK
from painted_cast_25d import CAST

W, H, FPS, DUR = 720, 1280, 60, 20.0
THEME = "formaggio"
PAL = pl.palette(THEME)
POPS = [1.6, 3.1, 4.4, 8.2, 11.6, 14.8, 17.4]
LANDINGS = [1.6, 5.2, 8.4, 11.8, 15.0, 18.0]

# ------------------------------------------------- strisce pattern (layout)
_STRIPS = {}


def strip(name):
    if name in _STRIPS:
        return _STRIPS[name]
    if name == "far":
        img = Image.new("RGBA", (2160, 760), (0, 0, 0, 0))
        for i in range(9):
            motif = ["wedge", "mountain", "moon", "wedge"][i % 4]
            spr = pl.draw_motif(motif, 430, THEME, seed=i, light="tramonto",
                                frame=i)
            pl.place(img, spr, 130 + i * 245, 560 - (i % 3) * 70,
                     rot=(i % 3 - 1) * 4, scale=1.0, alpha=0.92)
        img = img.filter(ImageFilter.GaussianBlur(1.6))
    elif name == "mid":
        img = Image.new("RGBA", (2160, 720), (0, 0, 0, 0))
        motifs = ["arch", "hole-door", "cracker", "grape", "wedge",
                  "hole-door", "arch", "wheel", "cracker"]
        for i, motif in enumerate(motifs):
            spr = pl.draw_motif(motif, 360, THEME, seed=i + 2, frame=i)
            pl.place(img, spr, 120 + i * 245, 540 - (i % 2) * 45,
                     rot=(i % 3 - 1) * 5, scale=0.72, alpha=0.92)
    elif name == "ground":
        img = qf.vgradient(2160, 560, PAL["base"], PAL["deep"], curve=1.2)
        gd = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(5)
        for i in range(90):
            x, y = rng.random() * 2160, 110 + rng.random() * 420
            r = rng.uniform(18, 58)
            for dx in (-2160, 0, 2160):
                gd.ellipse([x + dx - r, y - r * 0.72, x + dx + r, y + r * 0.72],
                           fill=PAL["deep"] + (235,), outline=PAL["dark"] + (255,), width=5)
                gd.arc([x + dx - r * 0.75, y - r * 0.5, x + dx + r * 0.75, y + r * 0.5],
                       200, 330, fill=PAL["light"] + (220,), width=4)
        for i in range(36):
            x, y = rng.random() * 2160, 130 + rng.random() * 390
            gd.line([x, y, x + rng.uniform(30, 90), y + rng.uniform(-14, 14)],
                    fill=PAL["dark"] + (130,), width=4)
        # bordo superiore ondulato + ombra di contatto paesaggio
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, 560)]
        for x in range(0, 2161, 60):
            pts.append((x, 70 + math.sin(x / 210) * 34 + math.sin(x / 67) * 10))
        pts.append((2160, 560))
        md.polygon(pts, fill=255)
        img.putalpha(mask)
        d = ImageDraw.Draw(img, "RGBA")
        d.line(pts[1:-1], fill=PAL["light"] + (235,), width=10)
        d.line([(x, y + 16) for x, y in pts[1:-1]], fill=PAL["dark"] + (160,),
               width=7)
    elif name == "fg":
        img = Image.new("RGBA", (2160, 620), (0, 0, 0, 0))
        for i in range(8):
            motif = ["wedge", "grape", "cracker", "holes"][i % 4]
            spr = pl.draw_motif(motif, 520, THEME, seed=i + 9,
                                light="tramonto", frame=i)
            y = 620 if i % 2 == 0 else 700
            pl.place(img, spr, 80 + i * 285, y, rot=(i % 3 - 1) * 9,
                     scale=0.78, alpha=0.88)
        img = img.filter(ImageFilter.GaussianBlur(6))
    elif name == "skyprops":
        img = Image.new("RGBA", (2160, 640), (0, 0, 0, 0))
        rng = np.random.default_rng(99)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(300):
            x, y = rng.random() * 2160, rng.random() * 560
            r = 1 + rng.random() * 3
            col = [(255, 255, 255), (255, 230, 170), (170, 240, 255)][i % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (200,))
        for i in range(10):
            motif = ["cloud", "star", "moon", "bubble"][i % 4]
            spr = pl.draw_motif(motif, 150 if motif != "moon" else 210,
                                THEME, seed=i, light="tramonto", frame=i)
            pl.place(img, spr, 120 + i * 225, 130 + (i % 3) * 95,
                     rot=(i % 3 - 1) * 6, alpha=0.95)
    _STRIPS[name] = img
    return img


def blit_strip(img, name, y, offset):
    spr = strip(name)
    x = -int(offset % 720)
    # le strisce sono larghe 2160 = 3 schermi: wrap senza cuciture visibili
    img.alpha_composite(spr.crop((720 + x, 0, 1440 + x, spr.size[1])), (0, y))


def scroll_speed(t):
    """Velocita' layout per beat: inseguimento/surf veloci, incoronazione lenta."""
    if t < 2:
        return 40
    if t < 5:
        return 150
    if t < 8:
        return 520
    if t < 11:
        return 430
    if t < 14:
        return 120
    if t < 17:
        return 360
    return 170


_SCROLL = [0.0]


def scroll_at(t):
    # integrale numerico deterministico della velocita' (cache per frame)
    steps = int(t * FPS)
    total = 0.0
    for i in range(steps):
        total += scroll_speed(i / FPS) / FPS
    return total


# ------------------------------------------------------------------- pose
def hero_pose(t):
    if t < 2.0:
        u = min(1, t / 1.6)
        return (330 + math.sin(u * 8) * 36 * (1 - u), 230 + 570 * u * u,
                math.sin(u * 11) * 24 * (1 - u), 1 if t < 1.6 else 0,
                0.74 + 0.26 * u, "bounce")
    if t < 5.0:  # stupore: topi escono dai buchi
        dx, dy, rot, _sq, _ph = pl.cycle_transform("wave", t)
        return 300 + dx, 790 + dy * 0.6, rot, 1 if t < 3.6 else 0, 1.0, "wave"
    if t < 8.0:  # inseguimento ruota di formaggio
        dx, dy, rot, _sq, _ph = pl.cycle_transform("run", t)
        return 320 + math.sin((t - 5) * 1.9) * 120 + dx, 800 + dy, rot + 6, 2, 1.03, "run"
    if t < 11.0:  # surf fonduta su cracker
        dx, dy, rot, _sq, _ph = pl.cycle_transform("surf", t)
        return 330 + dx, 760 + dy, rot, 3, 1.04, "surf"
    if t < 14.0:  # incoronazione: applaude, acting leggibile
        dx, dy, rot, _sq, _ph = pl.cycle_transform("wave", t, 0.8)
        return 255 + dx * 0.6, 800 + dy * 0.45, rot * 0.6, 3, 1.0, "wave"
    if t < 17.0:  # parata del re
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t)
        return 300 + dx * 0.7, 800 + dy * 0.8, rot, 3, 1.02, "dance"
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9))
    dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t)
    return 320 + dx, 800 + dy * shrink, rot, 3, shrink, "bounce"


def ham_pose(t):
    if t < 2.0:
        u = min(1, max(0, (t - 0.3) / 1.55))
        return (535 - 45 * u, 290 + 610 * u * u, math.sin(u * 13) * 28 * (1 - u),
                1, 0.82 + 0.38 * u, "bounce")
    if t < 5.0:  # fiuta il formaggio, salti enormi in primo piano
        dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.15)
        return 520 + math.sin((t - 2) * 2.2) * 62, 925 + dy * 1.25, rot * 1.3, 3, 1.22, "bounce"
    if t < 8.0:  # corre davanti a tutti dietro la ruota
        dx, dy, rot, _sq, _ph = pl.cycle_transform("run", t, 1.2)
        return 430 + math.sin((t - 5) * 2.1 + 0.8) * 165 + dx, 915 + dy * 1.2, rot + 8, 2, 1.26, "run"
    if t < 11.0:  # surf davanti, piu' grande
        dx, dy, rot, _sq, _ph = pl.cycle_transform("surf", t, 1.1)
        return 470 + dx * 1.4, 885 + dy * 1.25, rot * 1.2, 3, 1.3, "surf"
    if t < 14.0:  # incoronazione: esita, poi accetta (acting ECU)
        if t < 12.2:
            return 475 + math.sin(t * 7) * 7, 905, math.sin(t * 7) * 3, 1, 1.3, "wave"
        dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.1)
        return 475 + dx, 905 + dy * 1.1, rot, 3, 1.3, "bounce"
    if t < 17.0:  # re in parata, saluta con mano separata
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t, 1.05)
        return 480 + dx, 915 + dy, rot, 3, 1.28, "dance"
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9))
    dx, dy, rot, _sq, _ph = pl.cycle_transform("bounce", t, 1.15)
    return 520 + dx, 920 + dy * shrink, rot, 3, 1.24 * shrink, "bounce"


def sprite_at(name, t, expr, cycle):
    lt = pl.quantize_time(t, "twos", FPS)
    _dx, _dy, _rot, sq, phase = pl.cycle_transform(cycle, lt)
    return CAST[name](phase, expr, int(round(sq * 1.6)))


# ------------------------------------------------------------- layout beat
def mice_layout(t):
    """Topi astronauti: posizioni = layout che si scambiano a ogni beat."""
    if t < 2.2:
        return []
    # griglia base; ogni 0.5s i posti ruotano (swap layout, timing twos)
    base = [(82, 620), (642, 610), (92, 1015), (638, 1025),
            (70, 835), (660, 850), (205, 545), (525, 535)]
    shift = int(t * 2) % len(base)
    spots = base[shift:] + base[:shift]
    n = 6 if t > 4 else 4
    if 8 < t < 11:      # surf: topi sui lati come pubblico
        spots = [(72, 700), (655, 690), (82, 985), (650, 995),
                 (105, 520), (625, 515), (62, 850), (668, 860)]
    return spots[:n]


def props_layout(t):
    """Oggetti pattern che cambiano layout a ogni mezzo secondo."""
    motifs = ["cracker", "grape", "wheel", "crown", "flag", "crumb",
              "spark", "bubble"]
    variant = int(t * 2)
    out = []
    rng = np.random.default_rng(500 + variant)
    for i in range(5):
        out.append((motifs[(i + variant) % len(motifs)],
                    float(rng.uniform(50, 670)), float(rng.uniform(190, 640)),
                    float(rng.uniform(0.2, 0.42)), float(rng.uniform(-18, 18))))
    return out


def render_frame(t):
    scroll = scroll_at(t)
    # cielo: gradiente tramonto viola->arancio formaggio
    img = qf.vgradient(W, H, (52, 30, 96), (255, 150, 70), curve=1.35)
    blit_strip(img, "skyprops", 0, scroll * 0.12 + t * 14)
    blit_strip(img, "far", 300, scroll * 0.32)
    blit_strip(img, "mid", 430, scroll * 0.58)
    blit_strip(img, "ground", 720, scroll)
    d = ImageDraw.Draw(img, "RGBA")

    # fiume di fonduta animato (pattern wave che scorre) 8-11 + riflessi
    if 7.7 < t < 11.4:
        fade = min(1, (t - 7.7) / 0.4, (11.4 - t) / 0.4)
        for band in range(5):
            pts = []
            for xi in range(-20, W + 21, 12):
                yy = 985 + math.sin(xi / 82 - t * 8 + band * 0.6) * (40 - band * 5) + band * 34
                pts.append((xi, yy))
            col = [(255, 190, 60), (255, 160, 40), (255, 220, 120),
                   (240, 130, 30), (255, 200, 90)][band]
            d.line(pts, fill=col + (int(225 * fade),), width=17 - band * 2)
        for i in range(26):  # bolle fonduta che salgono
            x = (i * 97 + t * 210) % W
            y = 1080 - ((i * 61 + t * 260) % 190)
            r = 5 + (i % 4) * 3
            d.ellipse([x - r, y - r, x + r, y + r],
                      fill=(255, 230, 150, int(200 * fade)), outline=(200, 120, 30, int(200 * fade)), width=2)

    # oggetti pattern con layout swap
    for i, (motif, x, y, sc, rot) in enumerate(props_layout(t)):
        if motif == "crown" and t < 11:
            motif = "spark"
        spr = pl.draw_motif(motif, 220, THEME, seed=i + int(t * 2) % 4,
                            frame=int(t * 12 + i) % 8)
        bob = math.sin(t * 4 + i * 1.7) * 16
        pl.place(img, spr, x, y + bob, rot + math.sin(t * 3 + i) * 8,
                 scale=sc, alpha=0.82)

    # ruota di formaggio inseguita 5-8 (rotola, layout run)
    if 4.8 < t < 8.3:
        u = (t - 5) / 3
        wx = 650 - u * 520 + math.sin(u * 9) * 30
        wy = 900 - abs(math.sin(u * 12)) * 90
        wheel = pl.draw_motif("wheel", 330, THEME, seed=4, frame=int(t * 12) % 8)
        qf.soft_shadow(img, [wx - 130, wy + 130, wx + 130, wy + 175], alpha=110, blur=14)
        pl.place(img, wheel, wx, wy, rot=-t * 260, scale=1.0)
        smear = pl.draw_motif("smear", 300, THEME, seed=2, frame=int(t * 12) % 8)
        pl.place(img, smear, wx + 190, wy + 40, scale=0.9, alpha=0.75)

    # topi astronauti (layout chorus, cicli dance/bounce sfalsati)
    for i, (mx, my) in enumerate(mice_layout(t)):
        cycle = "dance" if t > 11 else "bounce"
        dx, dy, rot, _sq, _ph = pl.cycle_transform(cycle, t + i * 0.23)
        spr = pl.draw_motif("mouse", 250, THEME, seed=i % 4,
                            frame=int((t + i * 0.23) * 12) % 8)
        qf.soft_shadow(img, [mx - 62, my + 92, mx + 62, my + 118], alpha=85, blur=10)
        pl.place(img, spr, mx + dx * 0.5, my + dy * 0.55, rot,
                 scale=0.58 if my < 700 else 0.72)

    # cracker-surf sotto i protagonisti 8-11
    hx, hy, hr, he, hs, hcycle = hero_pose(t)
    mx, my, mr, me, ms, mcycle = ham_pose(t)
    if 7.9 < t < 11.2:
        for px, py, sc in [(hx, hy + 205, 1.0), (mx, my + 225, 1.15)]:
            board = pl.draw_motif("cracker", 340, THEME, seed=7,
                                  frame=int(t * 12) % 8)
            pl.place(img, board, px, py, rot=math.sin(t * 5.2) * 10, scale=sc)

    # ombre contatto + protagonisti (cast dipinto, timing twos)
    for px, py, psc in [(hx, hy, hs), (mx, my, ms)]:
        qf.soft_shadow(img, [px - 105 * psc, py + 165 * psc,
                             px + 105 * psc, py + 202 * psc], alpha=105, blur=15)
    # scia smear dietro il criceto nei tratti veloci
    if 5 < t < 8 or 14 < t < 17:
        for k in range(3, 0, -1):
            tt = t - k * 0.09
            gx, gy, gr, ge, gs, gc = ham_pose(tt)
            spr = sprite_at("criceto", tt, ge, gc)
            pl.place(img, spr, gx, gy, gr, scale=gs * 1.12, alpha=0.16 + 0.08 * k)
    pl.place(img, sprite_at("astronauta", t, he, hcycle), hx, hy, hr, scale=hs * 1.16)
    pl.place(img, sprite_at("criceto", t, me, mcycle), mx, my, mr, scale=ms * 1.14)

    # corona del re sul criceto dall'incoronazione + mano che saluta
    if t > 11.6:
        drop = min(1, (t - 11.6) / 0.7)
        crown = pl.draw_motif("crown", 260, THEME, seed=1,
                              frame=int(t * 12) % 8)
        cy = my - 158 * ms - (1 - drop) * 260 + math.sin(t * 5) * 6
        pl.place(img, crown, mx + math.sin(t * 3) * 8, cy,
                 rot=math.sin(t * 4.4) * 9, scale=0.58 * ms)
        if t > 14:  # mano separata che saluta la folla (parte pattern)
            hand = pl.draw_part("mano-aperta", 190, seed=int(t * 6) % 6,
                                owner="criceto")
            pl.place(img, hand, mx + 150 * ms, my - 120 * ms + math.sin(t * 9) * 22,
                     rot=math.sin(t * 9) * 24, scale=0.9)
    # carota arbitro cameo incoronazione/parata
    if 11.2 < t < 17.2:
        dx, dy, rot, _sq, _ph = pl.cycle_transform("dance", t + 0.4)
        pl.place(img, sprite_at("carota", t, 3, "dance"), 120 + dx * 0.5,
                 620 + dy * 0.6, rot, scale=0.9)

    # pop dai buchi + impact frame ai beat
    d = ImageDraw.Draw(img, "RGBA")
    for ev in POPS:
        dt = t - ev
        if 0 < dt < 0.55:
            r = 40 + dt * 430
            a = int(210 * (1 - dt / 0.55))
            d.ellipse([mx - r, my + 120 - r * 0.4, mx + r, my + 120 + r * 0.4],
                      outline=(255, 236, 170, a), width=8)
            impact = pl.draw_motif("impact", 300, THEME, seed=int(ev * 10) % 6,
                                   frame=int(t * 24) % 8)
            pl.place(img, impact, mx, my - 60, rot=dt * 160,
                     scale=0.7 + dt * 1.6, alpha=a / 255)

    # particelle: briciole + scintille in movimento continuo
    rng = np.random.default_rng(2029)
    for i in range(125):
        sp = 180 + rng.random() * 460
        x = (rng.random() * (W + 140) - t * sp * 0.6) % (W + 140) - 70
        y = (rng.random() * H - t * sp * 0.32) % H
        r = 2 + rng.random() * 6
        col = [(255, 236, 170), (255, 201, 58), (255, 255, 255),
               (255, 150, 210)][i % 4]
        if i % 5 == 0:
            d.rectangle([x, y, x + r * 2.2, y + r * 1.4], fill=col + (225,))
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (190,))
    if t > 14.2:  # coriandoli parata
        for i in range(80):
            x = (i * 83 + t * 170) % W
            y = (i * 149 + t * 390) % H
            col = [(255, 92, 168), (38, 198, 255), (255, 209, 46),
                   (0, 216, 178)][i % 4]
            d.rectangle([x, y, x + 14, y + 8], fill=col + (232,))
    if 5 < t < 8 or 8 < t < 11:  # speed lines
        for i in range(26):
            y = rng.random() * H
            x = (rng.random() * W - t * 900) % W
            d.line([x, y, x + 90 + rng.random() * 150, y],
                   fill=(255, 245, 220, 105), width=3)

    # mini topo clandestino sullo zaino nel finale
    if t > 17.3:
        u2 = min(1, (t - 17.3) / 1.1)
        ex = 655 - 250 * u2
        ey = 1010 - 330 * u2 - math.sin(u2 * math.pi) * 140
        mini = pl.draw_motif("mouse", 220, THEME, seed=3, frame=int(t * 12) % 8)
        pl.place(img, mini, ex, ey, rot=math.sin(t * 9) * 14, scale=0.42 * hs)

    # spirali teleport arrivo/uscita
    if t < 1.7 or t > 18.8:
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(24):
            a = t * 13 + i * 0.5
            r = 30 + i * 8
            col = (38, 198, 255) if t < 1.7 else (255, 92, 168)
            d.ellipse([hx + math.cos(a) * r - 7, hy - 60 + math.sin(a) * r * 0.62 - 7,
                       hx + math.cos(a) * r + 7, hy - 60 + math.sin(a) * r * 0.62 + 7],
                      fill=col + (232,))

    # primo piano sfocato (DOF) con parallasse inversa
    blit_strip(img, "fg", 760, scroll * 1.35 + 360)

    # camera: respiro + zoom punch + grammatica wide/medium/ECU
    zoom = 1.09 + 0.08 * math.sin(t * 3.0)
    for ev in LANDINGS:
        zoom += 0.08 * math.exp(-((t - ev - 0.12) * 3.6) ** 2)
    focal_x, focal_y = W / 2, H / 2
    for t0, t1, z, fx, fy in [(11.0, 12.4, 1.85, 475, 850),   # ECU incoronazione
                              (14.6, 15.3, 1.55, 480, 860),   # medium re
                              (2.6, 3.3, 1.45, 520, 860)]:    # ECU fiuta
        if t0 < t < t1:
            u2 = min(1, (t - t0) / 0.28, (t1 - t) / 0.28)
            zoom = zoom * (1 - u2) + z * u2
            focal_x = focal_x * (1 - u2) + fx * u2
            focal_y = focal_y * (1 - u2) + fy * u2
    cw, ch = int(W / zoom), int(H / zoom)
    cx0 = int(min(max(focal_x - cw / 2, 0), W - cw))
    cy0 = int(min(max(focal_y - ch / 2, 0), H - ch))
    img = img.crop((cx0, cy0, cx0 + cw, cy0 + ch)).resize((W, H), Image.BILINEAR)
    roll = 2.2 * math.sin(t * 1.65)
    if abs(roll) > 0.4:
        img = img.rotate(roll, resample=Image.BILINEAR, fillcolor=(52, 30, 96, 255))
    return qf.photographic_finish(img, t=t)


# ------------------------------------------------------------------- audio
def audio(path):
    """Musica+SFX niente voci: funk formaggio, pop buchi, fanfara corona."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    bpm = 150
    beat = t * bpm / 60
    notes = [523.25, 659.25, 783.99, 659.25, 880.0, 783.99, 659.25, 587.33]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.2)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.24
    mel += np.sin(4 * np.pi * np.cumsum(freq) / sr) * envv * 0.055
    bass_f = np.array([130.81, 98.0, 110.0, 146.83])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.27
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(9)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.06
    sig = mel + bass + kick + hat

    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur)
        u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / sr) \
            * np.sin(u * np.pi) * amp

    def pop(when, amp=0.3):
        sweep(when, 900, 240, 0.14, amp)

    sweep(0.2, 340, 1700, 0.85, 0.22)
    for ev in POPS:
        pop(ev)
    for lt in LANDINGS:
        sweep(lt, 540, 145, 0.26, 0.19)
    sweep(5.1, 300, 900, 2.6, 0.09)       # inseguimento ruota
    sweep(8.2, 420, 1080, 2.7, 0.1)       # surf fonduta
    for k, f in enumerate([659.25, 783.99, 1046.5, 1318.5]):  # fanfara corona
        sweep(11.7 + k * 0.24, f, f * 1.01, 0.55, 0.16)
    for k in range(6):                     # squittii SFX topi (non voci)
        sweep(14.3 + k * 0.42, 1500 + (k % 3) * 260, 2100 + (k % 3) * 260, 0.16, 0.07)
    sweep(19.0, 1700, 260, 0.85, 0.24)
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())


def render(out_mp4):
    tmp = "/tmp/ep9formaggio"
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
        if i == int(12.8 * FPS):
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
        times = [0.9, 2.9, 4.2, 6.4, 9.6, 11.7, 13.2, 15.6, 18.2, 19.5]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), (52, 30, 96))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep9-stills.png"
        sheet.save(out)
        print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep9-pianeta-formaggio.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
