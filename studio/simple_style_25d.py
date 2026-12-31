#!/usr/bin/env python3
"""Stile AION Rubber-Hose — cartoon semplice retro, riproducibile, identico a ogni episodio.

Idea di Mirko: invece di inseguire dettaglio dipinto/Disney che il motore
riproduce male, uno stile cartonato SEMPLICE da riprodurre sempre uguale.

Regole (bibbia in docs/stile-aion-rubber-hose.md):
- forme tonde e grandi, contorno spesso e pulito (viola scuro, mai nero puro)
- palette firma limitata: rosa, viola, giallo sole, azzurro + neutri
- colore piatto + UNA ombra morbida + UN riflesso; niente texture
- occhi grandi espressivi, bocche semplici (6 forme), proporzioni fisse
- personaggi costruiti da PARTI riutilizzabili (teste, occhi, bocche, arti)
  disegnate proceduralmente: stessa identita' in ogni frame ed episodio
- sfondi: forme semplici, 3 piani di profondita', texture quasi zero
- vocabolario effetti: linee velocita', stelle, sbuffi polvere, coriandoli
- niente testo nelle scene
- cel a strati mantenuto: sfondo / medio / personaggi / effetti / primo piano
- render veloce, 30fps fluidi veri

CLI:
  python3 studio/simple_style_25d.py --scene gara-vulcano --out gara.mp4
  python3 studio/simple_style_25d.py --sheet scheda.png
  python3 studio/simple_style_25d.py --qa
"""
import argparse, hashlib, json, math, os, subprocess, sys, time, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

# ---------------------------------------------------------------- palette
PALETTE = {
    "rosa":      (255, 92, 168),   # #FF5CA8
    "viola":     (124, 77, 255),   # #7C4DFF
    "viola_scuro": (43, 27, 84),   # #2B1B54 contorno
    "giallo":    (255, 201, 40),   # #FFC928 giallo sole
    "azzurro":   (64, 196, 255),   # #40C4FF
    "crema":     (255, 246, 229),  # #FFF6E5
    "bianco":    (255, 255, 255),
    "arancio":   (255, 138, 61),
    "verde":     (76, 217, 130),
    "rosso":     (255, 82, 82),
    "grigio":    (120, 130, 160),
    "pelle":     (255, 205, 160),
    "marrone":   (150, 95, 55),
}
OUTLINE = PALETTE["viola_scuro"]
CAST = ["aion", "criceto", "papera", "cavernicolo", "gorilla"]
RACERS = ["banana", "fragola", "pinguino", "cipolla"]
EXPRESSIONS = ["felice", "determinato", "spaventato", "trionfo", "sorpreso", "arrabbiato"]
POSES = ["idle", "corsa", "salto", "esulta", "colpito"]
# Proporzioni fisse testa:corpo (in unita' testa) — mai cambiarle per episodio.
PROPORTIONS = {"aion": 2.6, "criceto": 1.4, "papera": 1.8,
               "cavernicolo": 2.4, "gorilla": 2.2}

def shade(c, f):
    return tuple(max(0, min(255, int(v * f))) for v in c)

def _font(size):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "studio/fonts/DejaVuSans-Bold.ttf"):
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()

# ---------------------------------------------------------------- parti
def ell(d, box, fill, ow=6):
    d.ellipse(box, fill=fill, outline=OUTLINE, width=ow)

def circ(d, cx, cy, r, fill, ow=6):
    ell(d, [cx - r, cy - r, cx + r, cy + r], fill, ow)

def rrect(d, box, rad, fill, ow=6):
    d.rounded_rectangle(box, radius=rad, fill=fill, outline=OUTLINE, width=ow)

def limb(d, p1, p2, w, fill, glove=False, bend=0.32):
    """Arto rubber-hose: tubo flessibile curvo, senza gomiti/giunture."""
    mx, my = (p1[0]+p2[0])/2, (p1[1]+p2[1])/2
    dx, dy = p2[0]-p1[0], p2[1]-p1[1]
    L = max(1.0, (dx*dx+dy*dy) ** 0.5)
    cxp, cyp = mx - dy/L*L*bend*0.5, my + dx/L*L*bend*0.5
    pts = []
    for i in range(17):
        q = i/16
        pts.append(((1-q)**2*p1[0]+2*(1-q)*q*cxp+q*q*p2[0],
                    (1-q)**2*p1[1]+2*(1-q)*q*cyp+q*q*p2[1]))
    d.line(pts, fill=OUTLINE, width=int(w+10), joint="curve")
    d.line(pts, fill=fill, width=int(w), joint="curve")
    circ(d, p1[0], p1[1], w/2, fill, ow=5)
    if glove:
        white_glove(d, p2[0], p2[1], w*1.05)
    else:
        circ(d, p2[0], p2[1], w/2, fill, ow=5)

def white_glove(d, cx, cy, r):
    """Guanto bianco vintage: palmo tondo + 3 dita a salsiccia + pollice."""
    for dx, dy, rr in ((-0.55,-0.55,0.42),(0,-0.78,0.46),(0.55,-0.55,0.42),(0.82,0.15,0.4)):
        circ(d, cx+dx*r, cy+dy*r, rr*r, PALETTE["bianco"], ow=5)
    circ(d, cx, cy, r*0.78, PALETTE["bianco"], ow=5)
    for dx in (-0.3, 0.05):
        d.arc([cx+(dx-0.28)*r, cy-0.75*r, cx+(dx+0.28)*r, cy-0.05*r],
              300, 80, fill=OUTLINE, width=3)

def eye(d, cx, cy, r, look=(0, 0), blink=0.0, happy=False):
    if happy:
        d.arc([cx - r, cy - r * 0.7, cx + r, cy + r * 0.9], 200, 340,
              fill=OUTLINE, width=max(4, int(r * 0.28)))
        return
    h = r * (1.25 - blink * 1.1)
    ell(d, [cx - r * 0.78, cy - h, cx + r * 0.78, cy + h], PALETTE["bianco"], ow=5)
    if blink < 0.8:
        px, py = cx + look[0] * r * 0.35, cy + look[1] * r * 0.4
        ell(d, [px-r*0.40, py-r*0.58, px+r*0.40, py+r*0.58], OUTLINE, ow=1)
        d.polygon([(px, py), (px+r*0.42, py-r*0.62), (px+r*0.10, py-r*0.66)],
                  fill=PALETTE["bianco"])  # pie-cut vintage

def mouth(d, cx, cy, w, expr="felice", open_amt=0.0):
    ow = max(5, int(w * 0.14))
    if expr == "trionfo" or open_amt > 0.5:
        ell(d, [cx - w * 0.42, cy - w * 0.3, cx + w * 0.42, cy + w * 0.55],
            (140, 40, 60), ow=ow)
        d.pieslice([cx - w * 0.42, cy, cx + w * 0.42, cy + w * 0.55], 0, 180,
                   fill=PALETTE["rosa"])
    elif expr == "spaventato" or expr == "sorpreso":
        circ(d, cx, cy + w * 0.1, w * 0.26, (140, 40, 60), ow=ow)
    elif expr == "arrabbiato":
        d.arc([cx - w * 0.5, cy, cx + w * 0.5, cy + w * 0.8], 200, 340,
              fill=OUTLINE, width=ow)
    elif expr == "determinato":
        d.line([(cx - w * 0.45, cy + w * 0.12), (cx + w * 0.45, cy - w * 0.05)],
               fill=OUTLINE, width=ow)
    else:  # felice
        d.arc([cx - w * 0.55, cy - w * 0.45, cx + w * 0.55, cy + w * 0.55],
              15, 165, fill=OUTLINE, width=ow)

def brows(d, cx, cy, dx, w, expr):
    ow = max(5, int(w * 0.16))
    for s in (-1, 1):
        x = cx + s * dx
        if expr == "arrabbiato" or expr == "determinato":
            d.line([(x - s * w * 0.5, cy - w * 0.35), (x + s * w * 0.5, cy + w * 0.1)],
                   fill=OUTLINE, width=ow)
        elif expr in ("spaventato", "sorpreso", "trionfo"):
            d.arc([x - w * 0.5, cy - w * 0.5, x + w * 0.5, cy + w * 0.3],
                  200, 340, fill=OUTLINE, width=ow)

def cheek(d, cx, cy, r):
    d.ellipse([cx - r, cy - r * 0.6, cx + r, cy + r * 0.6],
              fill=(255, 170, 190))

def shadow_ellipse(d, cx, cy, rx):
    d.ellipse([cx - rx, cy - rx * 0.22, cx + rx, cy + rx * 0.22],
              fill=(30, 20, 70, 90))

# ---------------------------------------------------------------- personaggi
def _pose_offsets(pose, t, phase):
    """Ritorna (bob, lean, arm_swing, leg_swing, squash) continui, mai bloccati."""
    if pose == "corsa":
        s = math.sin(t * 11 + phase)
        return abs(math.sin(t * 11 + phase)) * 0.08, 0.12, s, -s, 1 + 0.10 * math.sin(t * 22 + phase)
    if pose == "salto":
        return 0.16 * abs(math.sin(t * 4.2 + phase)), -0.05, 1.0, 0.4, 1 + 0.08 * math.sin(t * 8.4 + phase)
    if pose == "esulta":
        return 0.10 * abs(math.sin(t * 6.5 + phase)), 0.0, 1.0, 0.2, 1 + 0.06 * math.sin(t * 13 + phase)
    if pose == "colpito":
        return 0.0, -0.18, -0.8, 0.3, 0.92
    return 0.03 * abs(math.sin(t * 3.4 + phase)), 0.02 * math.sin(t * 1.7 + phase), \
        0.15 * math.sin(t * 2.2 + phase), 0.0, 1 + 0.015 * math.sin(t * 2.2 + phase)

def draw_character(img, name, cx, ground, h, pose="idle", expr="felice",
                   t=0.0, phase=0.0, flip=1, look=(0, 0), blink=0.0):
    """Disegna un personaggio semplice: piedi a `ground`, alto `h` px."""
    d = ImageDraw.Draw(img, "RGBA")
    bob, lean, arm, leg, squash = _pose_offsets(pose, t, phase)
    u = h / 100.0                      # unita' stile: 100 = altezza
    gy = ground - bob * h
    cx = cx + lean * h * flip
    ow = max(4, int(2.2 * u))
    shadow_ellipse(d, cx, ground + 4 * u, 26 * u)
    fn = {"aion": _aion, "criceto": _criceto, "papera": _papera,
          "cavernicolo": _cavernicolo, "gorilla": _gorilla,
          "astronauta": _astronauta, "alieno": _alieno, "robot": _robot}[name]
    fn(d, cx, gy, u, squash, arm, leg, expr, flip, look, blink, ow, pose)

def _aion(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    # coda pinna squalo
    d.polygon([(cx - 20 * u * flip, gy - 34 * u), (cx - 44 * u * flip, gy - 20 * u),
               (cx - 40 * u * flip, gy - 46 * u)], fill=PALETTE["azzurro"],
              outline=OUTLINE, width=ow)
    # gambe + scarpe
    for s, sw in ((-1, leg), (1, -leg)):
        limb(d, (cx + s * 9 * u, gy - 26 * u),
             (cx + s * 11 * u + sw * 7 * u, gy - 4 * u), 8 * u, (35, 32, 60))
        ell(d, [cx + s * 11 * u + sw * 7 * u - 8 * u, gy - 7 * u,
                cx + s * 11 * u + sw * 7 * u + 10 * u, gy + 1 * u],
            (25, 22, 45), ow)
    # corpo smoking
    bh = 40 * u * sq
    rrect(d, [cx - 21 * u, gy - 26 * u - bh, cx + 21 * u, gy - 22 * u],
          16 * u, (35, 32, 60), ow)
    d.polygon([(cx - 10 * u, gy - 26 * u - bh + 4 * u),
               (cx + 10 * u, gy - 26 * u - bh + 4 * u),
               (cx, gy - 30 * u)], fill=PALETTE["crema"])
    # cravatta gazzella: rosa con macchie gialle
    d.polygon([(cx - 4 * u, gy - 26 * u - bh + 6 * u),
               (cx + 4 * u, gy - 26 * u - bh + 6 * u),
               (cx + 3 * u, gy - 40 * u), (cx, gy - 34 * u),
               (cx - 3 * u, gy - 40 * u)], fill=PALETTE["giallo"], outline=OUTLINE, width=3)
    for dx, dy in ((-1.5, 12), (1.5, 19), (-1, 25)):
        circ(d, cx + dx * u, gy - 26 * u - bh + dy * u, 1.6 * u, PALETTE["marrone"], ow=1)
    # braccia
    for s, sw in ((-1, arm), (1, -arm)):
        up = pose in ("esulta", "salto")
        hand = (cx + s * (30 * u), gy - (78 * u if up else 34 * u + sw * 6 * u))
        limb(d, (cx + s * 19 * u, gy - 58 * u), hand, 7.5 * u, (35, 32, 60))
        white_glove(d, hand[0], hand[1], 8 * u)
    # criniera leone: petali tondi arancio/viola
    hy = gy - 26 * u - bh - 17 * u
    for i in range(12):
        a = i / 12 * math.tau
        circ(d, cx + math.cos(a) * 24 * u, hy + math.sin(a) * 23 * u, 10.5 * u,
             PALETTE["giallo"] if i % 3 else shade(PALETTE["giallo"],0.88), ow)
    # testa squalo azzurra, muso crema
    ell(d, [cx - 21 * u, hy - 21 * u, cx + 21 * u, hy + 21 * u],
        PALETTE["azzurro"], ow)
    ell(d, [cx - 8 * u, hy + 1 * u, cx + 30 * u, hy + 19 * u],
        PALETTE["azzurro"], ow)  # muso squalo allungato
    ell(d, [cx - 14 * u, hy + 4 * u, cx + 28 * u, hy + 20 * u],
        PALETTE["crema"], ow)
    # pinna dorsale
    d.polygon([(cx - 5 * u, hy - 19 * u), (cx + 8 * u, hy - 34 * u),
               (cx + 9 * u, hy - 17 * u)], fill=PALETTE["azzurro"],
              outline=OUTLINE, width=ow)
    eye(d, cx - 9 * u, hy - 5 * u, 5.2 * u, look, blink, expr == "trionfo")
    eye(d, cx + 9 * u, hy - 5 * u, 5.2 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 13 * u, 9 * u, 7 * u, expr)
    mouth(d, cx + 7 * u, hy + 9 * u, 15 * u, expr)
    # dente d'oro firma
    d.polygon([(cx + 13 * u, hy + 13 * u), (cx + 18 * u, hy + 13 * u),
               (cx + 15.5 * u, hy + 19 * u)], fill=PALETTE["giallo"],
              outline=OUTLINE, width=3)
    cheek(d, cx - 15 * u, hy + 7 * u, 4 * u); cheek(d, cx + 15 * u, hy + 7 * u, 4 * u)

def _criceto(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    for s in (-1, 1):  # orecchie
        circ(d, cx + s * 20 * u, gy - 82 * u * sq, 11 * u, (255, 183, 140), ow)
        circ(d, cx + s * 20 * u, gy - 82 * u * sq, 5.5 * u, PALETTE["rosa"], ow=3)
    ell(d, [cx - 34 * u, gy - 88 * u * sq, cx + 34 * u, gy - 4 * u],
        (255, 183, 140), ow)                       # corpo-palla
    ell(d, [cx - 21 * u, gy - 46 * u, cx + 21 * u, gy - 6 * u],
        PALETTE["crema"], ow)                         # pancia
    for s, sw in ((-1, arm), (1, -arm)):              # zampette
        up = pose in ("esulta", "salto")
        hand = (cx + s * 38 * u, gy - (72 * u if up else 34 * u + sw * 5 * u))
        limb(d, (cx + s * 28 * u, gy - 44 * u), hand, 7 * u, (255, 183, 140), glove=True)
    for s, sw in ((-1, leg), (1, -leg)):
        ell(d, [cx + s * 15 * u + sw * 6 * u - 9 * u, gy - 8 * u,
                cx + s * 15 * u + sw * 6 * u + 9 * u, gy + 1 * u],
            PALETTE["rosa"], ow)
    hy = gy - 62 * u * sq
    eye(d, cx - 12 * u, hy, 6.5 * u, look, blink, expr == "trionfo")
    eye(d, cx + 12 * u, hy, 6.5 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 10 * u, 12 * u, 8 * u, expr)
    circ(d, cx, hy + 8 * u, 3.4 * u, PALETTE["rosa"], ow=3)     # naso
    mouth(d, cx, hy + 13 * u, 11 * u, expr)
    rrect(d, [cx - 4 * u, hy + 17 * u, cx + 4 * u, hy + 25 * u], 2 * u,
          PALETTE["bianco"], ow=3)                              # dentoni
    d.line([(cx, hy + 17 * u), (cx, hy + 25 * u)], fill=OUTLINE, width=3)
    cheek(d, cx - 23 * u, hy + 10 * u, 6 * u); cheek(d, cx + 23 * u, hy + 10 * u, 6 * u)

def _papera(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    d.polygon([(cx - 26 * u * flip, gy - 44 * u), (cx - 46 * u * flip, gy - 60 * u),
               (cx - 42 * u * flip, gy - 34 * u)], fill=PALETTE["giallo"],
              outline=OUTLINE, width=ow)              # coda
    ell(d, [cx - 30 * u, gy - 62 * u * sq, cx + 30 * u, gy - 8 * u],
        PALETTE["giallo"], ow)                        # corpo giallo
    ell(d, [cx - 18 * u, gy - 44 * u, cx + 16 * u, gy - 12 * u],
        PALETTE["crema"], ow)                         # pancia crema
    for s, sw in ((-1, arm), (1, -arm)):              # ali
        up = pose in ("esulta", "salto")
        wy = gy - (70 * u if up else 34 * u + sw * 5 * u)
        d.polygon([(cx + s * 22 * u, gy - 48 * u), (cx + s * 46 * u, wy),
                   (cx + s * 24 * u, gy - 24 * u)], fill=PALETTE["azzurro"],
                  outline=OUTLINE, width=ow)  # ala azzurra
    for s, sw in ((-1, leg), (1, -leg)):
        ell(d, [cx + s * 13 * u + sw * 6 * u - 10 * u, gy - 7 * u,
                cx + s * 13 * u + sw * 6 * u + 11 * u, gy + 1 * u],
            PALETTE["arancio"], ow)
    hy = gy - 78 * u * sq
    circ(d, cx, hy, 23 * u, PALETTE["giallo"], ow)    # testa
    for dx in (-6, 0, 6):                             # ciuffo
        d.line([(cx + dx * u, hy - 21 * u), (cx + dx * 1.6 * u, hy - 31 * u)],
               fill=OUTLINE, width=max(4, int(2 * u)))
    eye(d, cx - 9 * u, hy - 6 * u, 5.6 * u, look, blink, expr == "trionfo")
    eye(d, cx + 9 * u, hy - 6 * u, 5.6 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 15 * u, 9 * u, 7 * u, expr)
    ell(d, [cx - 13 * u, hy + 2 * u, cx + 13 * u, hy + 14 * u],
        PALETTE["arancio"], ow)                       # becco
    d.line([(cx - 12 * u, hy + 8 * u), (cx + 12 * u, hy + 8 * u)],
           fill=OUTLINE, width=3)
    cheek(d, cx - 17 * u, hy + 4 * u, 4.5 * u); cheek(d, cx + 17 * u, hy + 4 * u, 4.5 * u)

def _cavernicolo(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    for s, sw in ((-1, leg), (1, -leg)):
        limb(d, (cx + s * 10 * u, gy - 28 * u),
             (cx + s * 13 * u + sw * 8 * u, gy - 4 * u), 9 * u, PALETTE["pelle"])
        ell(d, [cx + s * 13 * u + sw * 8 * u - 9 * u, gy - 7 * u,
                cx + s * 13 * u + sw * 8 * u + 11 * u, gy + 1 * u],
            PALETTE["pelle"], ow)
    bh = 38 * u * sq
    d.polygon([(cx - 22 * u, gy - 24 * u), (cx + 22 * u, gy - 24 * u),
               (cx + 16 * u, gy - 24 * u - bh), (cx - 16 * u, gy - 24 * u - bh)],
              fill=PALETTE["arancio"], outline=OUTLINE, width=ow)  # tunica
    for dx, dy in ((-11, 8), (6, 14), (-3, 24), (12, 28), (-14, 30)):
        circ(d, cx + dx * u, gy - 24 * u - dy * u, 3.6 * u, PALETTE["marrone"], ow=2)
    for s, sw in ((-1, arm), (1, -arm)):
        up = pose in ("esulta", "salto") and s == 1
        hand = (cx + s * 34 * u, gy - (86 * u if up else 36 * u + sw * 7 * u))
        limb(d, (cx + s * 18 * u, gy - 56 * u), hand, 8.5 * u, PALETTE["pelle"], glove=True)
        if s == 1:  # clava
            limb(d, hand, (hand[0] + 14 * u, hand[1] - 26 * u), 11 * u,
                 PALETTE["marrone"])
    hy = gy - 24 * u - bh - 18 * u
    circ(d, cx, hy, 22 * u, PALETTE["pelle"], ow)
    d.pieslice([cx - 23 * u, hy - 26 * u, cx + 23 * u, hy + 12 * u], 180, 360,
               fill=(60, 40, 30), outline=OUTLINE, width=ow)       # capelli
    circ(d, cx, hy - 24 * u, 6 * u, (60, 40, 30), ow)              # osso/ciuffo
    eye(d, cx - 9 * u, hy - 2 * u, 5.4 * u, look, blink, expr == "trionfo")
    eye(d, cx + 9 * u, hy - 2 * u, 5.4 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 11 * u, 9 * u, 8 * u, expr)
    circ(d, cx, hy + 5 * u, 4 * u, shade(PALETTE["pelle"], 0.92), ow=3)
    mouth(d, cx, hy + 11 * u, 12 * u, expr)
    cheek(d, cx - 16 * u, hy + 8 * u, 4 * u); cheek(d, cx + 16 * u, hy + 8 * u, 4 * u)

def _gorilla(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    body = (74, 64, 110)
    for s, sw in ((-1, leg), (1, -leg)):
        limb(d, (cx + s * 15 * u, gy - 26 * u),
             (cx + s * 19 * u + sw * 7 * u, gy - 4 * u), 12 * u, body)
        ell(d, [cx + s * 19 * u + sw * 7 * u - 11 * u, gy - 8 * u,
                cx + s * 19 * u + sw * 7 * u + 13 * u, gy + 1 * u], body, ow)
    ell(d, [cx - 34 * u, gy - 76 * u * sq, cx + 34 * u, gy - 16 * u], body, ow)
    ell(d, [cx - 20 * u, gy - 58 * u, cx + 20 * u, gy - 20 * u],
        (150, 140, 190), ow)                          # petto
    for s, sw in ((-1, arm), (1, -arm)):              # braccia lunghe
        up = pose in ("esulta", "salto")
        hand = (cx + s * 46 * u, gy - (88 * u if up else 16 * u + sw * 8 * u))
        limb(d, (cx + s * 30 * u, gy - 64 * u), hand, 12 * u, body)
        white_glove(d, hand[0], hand[1], 11 * u)
    hy = gy - 84 * u * sq
    for s in (-1, 1):
        circ(d, cx + s * 21 * u, hy, 7 * u, body, ow)
    circ(d, cx, hy, 22 * u, body, ow)
    ell(d, [cx - 16 * u, hy - 12 * u, cx + 16 * u, hy + 18 * u],
        (190, 180, 220), ow)                          # muso
    eye(d, cx - 8 * u, hy - 5 * u, 4.8 * u, look, blink, expr == "trionfo")
    eye(d, cx + 8 * u, hy - 5 * u, 4.8 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 13 * u, 8 * u, 7 * u, expr)
    for s in (-1, 1):
        circ(d, cx + s * 4.5 * u, hy + 5 * u, 2.2 * u, OUTLINE, ow=1)
    mouth(d, cx, hy + 11 * u, 12 * u, expr)

# ---------------------------------------------------------------- piloti auto
def draw_racer(img, name, cx, ground, w, t=0.0, phase=0.0, expr="determinato"):
    """Pilota semplice in auto semplice. w = larghezza auto px."""
    d = ImageDraw.Draw(img, "RGBA")
    u = w / 100.0
    bob = abs(math.sin(t * 13 + phase)) * 2.2 * u
    gy = ground - bob
    ow = max(4, int(2.4 * u))
    shadow_ellipse(d, cx, ground + 3 * u, 46 * u)
    car = {"banana": PALETTE["giallo"], "fragola": PALETTE["rosso"],
           "pinguino": PALETTE["azzurro"], "cipolla": PALETTE["viola"]}[name]
    # pilota sopra l'auto
    hy = gy - 52 * u
    if name == "banana":
        d.pieslice([cx - 26 * u, hy - 30 * u, cx + 26 * u, hy + 34 * u], 300, 160,
                   fill=PALETTE["giallo"], outline=OUTLINE, width=ow)
        circ(d, cx, hy - 2 * u, 15 * u, PALETTE["crema"], ow)
    elif name == "fragola":
        d.polygon([(cx - 19 * u, hy - 14 * u), (cx + 19 * u, hy - 14 * u),
                   (cx, hy + 26 * u)], fill=PALETTE["rosso"],
                  outline=OUTLINE, width=ow)
        for dx in (-12, 0, 12):
            d.polygon([(cx + dx * u - 7 * u, hy - 14 * u),
                       (cx + dx * u + 7 * u, hy - 14 * u),
                       (cx + dx * u, hy - 30 * u)], fill=PALETTE["verde"],
                      outline=OUTLINE, width=3)
        circ(d, cx, hy, 13 * u, PALETTE["crema"], ow)
    elif name == "pinguino":
        ell(d, [cx - 17 * u, hy - 24 * u, cx + 17 * u, hy + 24 * u],
            (40, 40, 70), ow)
        ell(d, [cx - 11 * u, hy - 12 * u, cx + 11 * u, hy + 20 * u],
            PALETTE["bianco"], ow)
    else:  # cipolla
        circ(d, cx, hy, 19 * u, (220, 190, 255), ow)
        for r in (13, 7):
            d.arc([cx - r * u, hy - r * u, cx + r * u, hy + r * u], 90, 270,
                  fill=PALETTE["viola"], width=3)
        for dx in (-5, 0, 5):
            d.line([(cx + dx * u, hy - 18 * u), (cx + dx * 2 * u, hy - 34 * u)],
                   fill=PALETTE["verde"], width=max(4, int(2.4 * u)))
    eye(d, cx - 6 * u, hy - 4 * u, 4.2 * u)
    eye(d, cx + 6 * u, hy - 4 * u, 4.2 * u)
    if name == "pinguino":
        d.polygon([(cx - 5 * u, hy + 3 * u), (cx + 5 * u, hy + 3 * u),
                   (cx, hy + 10 * u)], fill=PALETTE["arancio"],
                  outline=OUTLINE, width=3)
    else:
        mouth(d, cx, hy + 5 * u, 9 * u, expr)
    # auto: corpo tondo + abitacolo + ruote con razze rotanti
    rrect(d, [cx - 48 * u, gy - 34 * u, cx + 48 * u, gy - 10 * u], 14 * u, car, ow)
    d.polygon([(cx + 30 * u, gy - 34 * u), (cx + 52 * u, gy - 24 * u),
               (cx + 48 * u, gy - 14 * u)], fill=shade(car, 0.85),
              outline=OUTLINE, width=ow)
    circ(d, cx + 40 * u, gy - 24 * u, 4.5 * u, PALETTE["crema"], ow=3)  # faro
    for s in (-1, 1):
        wx, wy = cx + s * 30 * u, gy - 8 * u
        circ(d, wx, wy, 13 * u, (35, 32, 60), ow)
        circ(d, wx, wy, 6 * u, PALETTE["crema"], ow=3)
        for k in range(3):
            a = t * 14 + phase + k * math.tau / 3
            d.line([(wx, wy), (wx + math.cos(a) * 11 * u, wy + math.sin(a) * 11 * u)],
                   fill=PALETTE["crema"], width=max(3, int(2 * u)))

# ---------------------------------------------------------------- sfondi
def bg_arena(img, t=0.0, scroll=0.0):
    W, H = img.size; d = ImageDraw.Draw(img, "RGBA"); u = W / 720.0
    d.rectangle([0, 0, W, H], fill=(140, 220, 255))
    circ(d, W * 0.82, H * 0.10, 52 * u, PALETTE["giallo"], ow=6)      # sole
    for i, (x, y, s) in enumerate([(0.16, 0.09, 1), (0.55, 0.06, 0.7)]):
        cx = ((x * W - scroll * 0.2 * u) % (W + 300 * u)) - 150 * u
        for dx, r in ((-46, 34), (0, 46), (48, 32)):
            circ(d, cx + dx * u * s, y * H, r * u * s, PALETTE["bianco"], ow=5)
    # tribune viola a gradoni + folla puntini (3 piani)
    for i, (y0, col) in enumerate([(0.24, (150, 110, 255)), (0.33, (124, 77, 255)),
                                   (0.42, (100, 60, 220))]):
        d.rectangle([0, y0 * H, W, (y0 + 0.10) * H], fill=col)
        rng = np.random.default_rng(7 + i)
        cols = [PALETTE[k] for k in ("rosa", "giallo", "azzurro", "crema", "verde")]
        for _ in range(90):
            x, y = rng.uniform(0, W), rng.uniform(y0 * H + 8 * u, (y0 + 0.09) * H)
            bob = math.sin(t * 5 + x * 0.05) * 3 * u
            circ(d, x, y + bob, 7 * u, cols[int(rng.integers(0, 5))], ow=2)
    for i, x in enumerate((0.08, 0.36, 0.64, 0.92)):                  # banner
        col = PALETTE["rosa"] if i % 2 else PALETTE["giallo"]
        rrect(d, [x * W - 34 * u, 0.20 * H, x * W + 34 * u, 0.38 * H], 10 * u, col, ow=6)
        circ(d, x * W, 0.27 * H, 13 * u, PALETTE["crema"], ow=4)
    d.rectangle([0, 0.52 * H, W, H], fill=(255, 224, 168))             # sabbia
    d.ellipse([-0.25 * W, 0.56 * H, 1.25 * W, 1.12 * H],
              fill=(255, 236, 196), outline=OUTLINE, width=6)
    d.ellipse([0.14 * W, 0.66 * H, 0.86 * W, 1.0 * H],
              outline=PALETTE["rosa"], width=int(10 * u))
    circ(d, W / 2, 0.83 * H, 30 * u, PALETTE["giallo"], ow=6)          # emblema
    d.polygon([(W / 2 - 10 * u, 0.83 * H - 8 * u), (W / 2 + 12 * u, 0.83 * H - 8 * u),
               (W / 2 + 1 * u, 0.83 * H + 16 * u)], fill=PALETTE["crema"],
              outline=OUTLINE, width=4)                               # dente

def bg_volcano(img, t=0.0, scroll=0.0):
    W, H = img.size; d = ImageDraw.Draw(img, "RGBA"); u = W / 720.0
    for i, col in enumerate([(255, 150, 120), (255, 120, 140), (200, 90, 180),
                             (124, 77, 255)]):                          # cielo tramonto
        d.rectangle([0, i * 0.13 * H, W, (i + 1) * 0.13 * H], fill=col)
    circ(d, W * 0.16, H * 0.13, 46 * u, PALETTE["giallo"], ow=6)
    # vulcano piano lontano
    vx = W * 0.72 - (scroll * 0.05 * u) % (W * 0.1)
    d.polygon([(vx - 300 * u, 0.52 * H), (vx - 70 * u, 0.16 * H),
               (vx + 70 * u, 0.16 * H), (vx + 300 * u, 0.52 * H)],
              fill=(90, 60, 110), outline=OUTLINE, width=7)
    d.polygon([(vx - 70 * u, 0.16 * H), (vx + 70 * u, 0.16 * H),
               (vx + 34 * u, 0.24 * H), (vx - 34 * u, 0.24 * H)],
              fill=PALETTE["arancio"], outline=OUTLINE, width=6)       # cratere
    for i in range(5):                                                  # lava
        x = vx + math.sin(i * 2.1 + t * 2) * 40 * u
        d.line([(x, 0.22 * H), (x + math.sin(t * 3 + i) * 26 * u, 0.50 * H)],
               fill=PALETTE["giallo"] if i % 2 else PALETTE["arancio"],
               width=int(13 * u))
    for i in range(7):                                                  # fumo tondo
        a = (t * 0.35 + i / 7) % 1.0
        circ(d, vx + math.sin(a * 9) * 36 * u, (0.15 - a * 0.11) * H,
             (16 + a * 34) * u, (235, 225, 245), ow=4)
    # colline piano medio
    for i, (off, col) in enumerate([(0, (70, 45, 95)), (360, (55, 38, 85))]):
        pts = [(x, (0.52 + 0.05 * math.sin((x + scroll * (0.3 + i * 0.2) + off) * 0.008)) * H)
               for x in range(0, W + 40, 40)]
        d.polygon(pts + [(W, 0.66 * H), (0, 0.66 * H)], fill=col)
    d.rectangle([0, 0.62 * H, W, H], fill=(52, 42, 78))                # pista
    for lane, y in enumerate((0.72, 0.86)):                             # corsie
        d.line([(0, y * H), (W, y * H)], fill=PALETTE["crema"], width=int(5 * u))
        for k in range(8):
            x = ((k * 130 - scroll * (1.6 + lane * 0.5)) % (W / u + 160)) * u - 80 * u
            rrect(d, [x, (y + 0.055) * H, x + 64 * u, (y + 0.075) * H], 6 * u,
                  PALETTE["giallo"] if k % 2 else PALETTE["rosa"], ow=3)
    rng = np.random.default_rng(3)                                      # braci
    for _ in range(36):
        x = (rng.uniform(0, W) - scroll * 2.2 * u) % W
        y = (rng.uniform(0.3, 0.95) * H - (t * 30 * u) % (60 * u))
        circ(d, x, y, rng.uniform(2.5, 5.5) * u, PALETTE["giallo"], ow=1)

# ---------------------------------------------------------------- effetti
def fx_speed(d, cx, cy, w, t, seed=0):
    rng = np.random.default_rng(seed)
    for i in range(7):
        y = cy + rng.uniform(-0.5, 0.5) * w
        x = cx - w * (0.7 + ((t * 2.4 + rng.uniform(0, 1)) % 1) * 0.9)
        d.line([(x, y), (x + w * rng.uniform(0.25, 0.5), y)],
               fill=PALETTE["bianco"], width=max(4, int(w * 0.03)))

def fx_dust(d, cx, cy, w, t, seed=0):
    for i in range(5):
        a = (t * 2.6 + i / 5 + seed) % 1.0
        circ(d, cx - a * w * 1.1, cy - a * w * 0.22, (0.08 + a * 0.16) * w,
             (240, 230, 250), ow=3)

def fx_confetti(d, W, H, t, seed=1):
    rng = np.random.default_rng(seed)
    cols = [PALETTE[k] for k in ("rosa", "giallo", "azzurro", "verde", "viola")]
    for i in range(90):
        x = rng.uniform(0, W); y = ((rng.uniform(0, 1) + t * 0.22) % 1.15) * H
        s = rng.uniform(7, 15) * W / 720
        d.rectangle([x, y, x + s, y + s * 0.55], fill=cols[i % 5],
                    outline=OUTLINE, width=2)

def fx_stars(d, cx, cy, r, t):
    for i in range(5):
        a = t * 3 + i * math.tau / 5
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.45
        s = r * 0.22
        d.polygon([(x, y - s), (x + s * 0.3, y - s * 0.3), (x + s, y),
                   (x + s * 0.3, y + s * 0.3), (x, y + s), (x - s * 0.3, y + s * 0.3),
                   (x - s, y), (x - s * 0.3, y - s * 0.3)],
                  fill=PALETTE["giallo"], outline=OUTLINE, width=3)

# ---------------------------------------------------------------- scena prova
def render_frame(t, duration=12.0, W=720, H=1280):
    """Gara vulcano semplice: criceto vs papera, fotofinish, AION arbitro."""
    SS = 2
    img = Image.new("RGB", (W * SS, H * SS))
    scroll = t * 260
    bg_volcano(img, t, scroll)
    d = ImageDraw.Draw(img, "RGBA"); u = W * SS / 720.0
    p = min(1.0, t / duration)
    # posizioni: papera avanti, criceto rimonta e vince al fotofinish
    lead = math.sin(p * math.pi * 2.2) * 0.5 + (p - 0.55) * 1.6
    ham_x = (0.40 + 0.16 * lead) * W * SS
    duck_x = (0.56 - 0.10 * lead) * W * SS
    if p > 0.86:
        ham_x += (p - 0.86) * 2.2 * W * SS * 0.35
    lanes = [(duck_x, 0.80 * H * SS, "papera"), (ham_x, 0.93 * H * SS, "criceto")]
    # auto semplici per i due protagonisti (corpo tondo + pilota)
    for x, gy, who in lanes:
        fx_speed(d, x - 90 * u, gy - 60 * u, 130 * u, t, seed=hash(who) % 99)
        fx_dust(d, x - 110 * u, gy - 8 * u, 90 * u, t, seed=len(who))
        car = PALETTE["rosa"] if who == "criceto" else PALETTE["azzurro"]
        rrect(d, [x - 105 * u, gy - 52 * u, x + 105 * u, gy - 16 * u], 26 * u, car, ow=7)
        for s in (-1, 1):
            wx, wy = x + s * 66 * u, gy - 12 * u
            circ(d, wx, wy, 27 * u, (35, 32, 60), ow=7)
            circ(d, wx, wy, 12 * u, PALETTE["crema"], ow=4)
            for k in range(3):
                a = t * 15 + k * math.tau / 3
                d.line([(wx, wy), (wx + math.cos(a) * 23 * u, wy + math.sin(a) * 23 * u)],
                       fill=PALETTE["crema"], width=int(5 * u))
        expr = "trionfo" if (p > 0.9 and who == "criceto") else "determinato"
        pose = "esulta" if (p > 0.9 and who == "criceto") else "idle"
        draw_character(img, who, x - 6 * u, gy - 40 * u, 150 * u, pose, expr,
                       t, phase=1.0 if who == "papera" else 0.0,
                       look=(0.7, 0), blink=1.0 if (t % 3.1) > 2.95 else 0.0)
    # traguardo a scacchi (niente testo)
    if p > 0.78:
        fx_ = (0.92 - (p - 0.78) * 0.4) * W * SS
        for row in range(14):
            for col in range(2):
                c = PALETTE["bianco"] if (row + col) % 2 else OUTLINE
                d.rectangle([fx_ + col * 22 * u, (0.66 + row * 0.024) * H * SS,
                             fx_ + (col + 1) * 22 * u, (0.66 + (row + 1) * 0.024) * H * SS],
                            fill=c)
    # AION arbitro primo piano + trofeo finale
    aion_pose = "esulta" if p > 0.88 else "idle"
    draw_character(img, "aion", 0.15 * W * SS, 0.995 * H * SS, 215 * u,
                   aion_pose, "trionfo" if p > 0.88 else "felice", t, phase=2.0,
                   look=(0.6, -0.2))
    if p > 0.9:
        fx_confetti(d, W * SS, H * SS, t - duration * 0.9)
        fx_stars(d, ham_x, 0.93 * H * SS - 235 * u, 62 * u, t)
        tx, ty = ham_x + 120 * u, 0.93 * H * SS - 190 * u      # trofeo
        d.pieslice([tx - 34 * u, ty - 40 * u, tx + 34 * u, ty + 34 * u], 0, 180,
                   fill=PALETTE["giallo"], outline=OUTLINE, width=6)
        rrect(d, [tx - 7 * u, ty + 8 * u, tx + 7 * u, ty + 34 * u], 4 * u,
              PALETTE["giallo"], ow=5)
        rrect(d, [tx - 24 * u, ty + 32 * u, tx + 24 * u, ty + 46 * u], 5 * u,
              PALETTE["viola"], ow=5)
    return img.resize((W, H), Image.LANCZOS)

def _audio(path, duration, sr=44100):
    """Musica chiptune + motore, asciutta: nessun eco/riverbero."""
    n = int(duration * sr); t = np.arange(n) / sr
    notes = [523, 659, 784, 1047, 784, 659, 587, 784]
    music = np.zeros(n)
    step = 0.25
    for i in range(int(duration / step)):
        f = notes[i % len(notes)] * (1.5 if i > duration / step * 0.88 else 1)
        s0, s1 = int(i * step * sr), int((i + 1) * step * sr)
        env = np.exp(-np.arange(s1 - s0) / sr * 7)
        music[s0:s1] += np.sign(np.sin(2 * np.pi * f * t[s0:s1])) * env * 0.16
        music[s0:s1] += np.sin(2 * np.pi * f / 2 * t[s0:s1]) * env * 0.14
    engine = np.sin(2 * np.pi * (85 + 35 * np.sin(2 * np.pi * 0.7 * t)) * t) * 0.10
    rng = np.random.default_rng(5)
    whoosh = np.convolve(rng.normal(0, 1, n), np.ones(220) / 220, "same") * 0.05
    mix = np.clip(music + engine + whoosh, -0.92, 0.92)
    fade = np.minimum(1, np.minimum(t / 0.2, (duration - t) / 0.4))
    pcm = (mix * fade * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

def render_video(out, duration=12.0, fps=30, W=720, H=1280):
    t0 = time.time(); frames = int(duration * fps)
    wav = out + ".wav"; _audio(wav, duration)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(fps), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-c:a", "aac", "-b:a", "160k", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(frames):
        proc.stdin.write(render_frame(i / fps, duration, W, H).tobytes())
    proc.stdin.close(); proc.wait(); os.remove(wav)
    dt = time.time() - t0
    return {"out": out, "duration": duration, "fps": fps, "frames": frames,
            "render_s": round(dt, 1), "render_fps": round(frames / dt, 2),
            "size_mb": round(os.path.getsize(out) / 1e6, 2)}

# ---------------------------------------------------------------- scheda stile
def style_sheet(path, W=1440, H=1800):
    img = Image.new("RGB", (W, H), PALETTE["crema"])
    d = ImageDraw.Draw(img, "RGBA"); u = W / 720.0
    d.rectangle([0, 0, W, 120 * u], fill=PALETTE["viola"])
    d.text((36 * u, 34 * u), "STILE AION RUBBER-HOSE", font=_font(int(40 * u)),
           fill=PALETTE["bianco"])
    d.text((36 * u, 128 * u), "Arti a tubo - occhi pie-cut - guanti bianchi - rimbalzo",
           font=_font(int(22 * u)), fill=OUTLINE)
    # cast
    for i, name in enumerate(CAST):
        x = (0.11 + i * 0.195) * W
        draw_character(img, name, x, 520 * u, 245 * u, "idle", "felice", 0.4, i)
        d.text((x, 540 * u), name.upper(), font=_font(int(19 * u)),
               fill=OUTLINE, anchor="ma")
    # piloti
    for i, name in enumerate(RACERS):
        x = (0.14 + i * 0.24) * W
        draw_racer(img, name, x, 820 * u, 205 * u, 0.4, i)
        d.text((x, 840 * u), name.upper(), font=_font(int(24 * u)),
               fill=OUTLINE, anchor="ma")
    # espressioni AION
    d.text((36 * u, 900 * u), "ESPRESSIONI (stesse parti, cambia solo bocca/sopracciglia)",
           font=_font(int(25 * u)), fill=OUTLINE)
    for i, expr in enumerate(EXPRESSIONS):
        x = (0.09 + i * 0.164) * W
        draw_character(img, "aion", x, 1210 * u, 235 * u, "idle", expr, 0.4, i)
        d.text((x, 1228 * u), expr, font=_font(int(21 * u)), fill=OUTLINE, anchor="ma")
    # palette
    d.text((36 * u, 1290 * u), "PALETTE FIRMA", font=_font(int(25 * u)), fill=OUTLINE)
    keys = ["rosa", "viola", "giallo", "azzurro", "arancio", "verde", "crema", "viola_scuro"]
    for i, k in enumerate(keys):
        x = 36 * u + i * 84 * u
        rrect(d, [x, 1330 * u, x + 72 * u, 1402 * u], 14 * u, PALETTE[k], ow=5)
        d.text((x + 36 * u, 1412 * u), "#%02X%02X%02X" % PALETTE[k],
               font=_font(int(16 * u)), fill=OUTLINE, anchor="ma")
    # costruzione + si/no
    d.text((36 * u, 1470 * u), "COSTRUZIONE: cerchi ed ellissi, proporzioni fisse",
           font=_font(int(25 * u)), fill=OUTLINE)
    cx, cy = 170 * u, 1630 * u
    for r in (95, 62, 34):
        d.ellipse([cx - r * u, cy - r * u, cx + r * u, cy + r * u],
                  outline=PALETTE["azzurro"], width=4)
    draw_character(img, "criceto", cx, cy + 105 * u, 210 * u, "idle", "felice", 0.4)
    # SI: semplice / NO: dettaglio confuso
    rrect(d, [330 * u, 1520 * u, 500 * u, 1700 * u], 18 * u, PALETTE["bianco"], ow=6)
    draw_character(img, "papera", 415 * u, 1685 * u, 150 * u, "esulta", "trionfo", 0.4)
    d.text((415 * u, 1708 * u), "SI", font=_font(int(26 * u)),
           fill=(30, 160, 80), anchor="ma")
    rrect(d, [540 * u, 1520 * u, 700 * u, 1700 * u], 18 * u, (225, 220, 235), ow=6)
    rng = np.random.default_rng(9)
    for _ in range(46):
        x, y = rng.uniform(555, 685) * u, rng.uniform(1535, 1685) * u
        d.line([(x, y), (x + rng.uniform(-46, 46) * u, y + rng.uniform(-30, 30) * u)],
               fill=tuple(rng.integers(60, 200, 3)), width=3)
    d.line([(548 * u, 1528 * u), (692 * u, 1692 * u)], fill=PALETTE["rosso"], width=int(10 * u))
    d.line([(692 * u, 1528 * u), (548 * u, 1692 * u)], fill=PALETTE["rosso"], width=int(10 * u))
    d.text((620 * u, 1708 * u), "NO", font=_font(int(26 * u)),
           fill=PALETTE["rosso"], anchor="ma")
    img.save(path)
    return path

# ---------------------------------------------------------------- QA
def qa():
    f1 = render_frame(3.0); f2 = render_frame(3.0)
    h = lambda im: hashlib.sha256(im.tobytes()).hexdigest()[:16]
    arr = np.asarray(f1).reshape(-1, 3)
    def near(c, tol=46):
        return float((np.abs(arr.astype(int) - np.array(c)).max(axis=1) < tol).mean())
    cast_ok = {}
    for name in CAST:
        im = Image.new("RGB", (360, 480), PALETTE["crema"])
        draw_character(im, name, 180, 440, 380, "corsa", "determinato", 0.7)
        cast_ok[name] = bool(np.asarray(im).std() > 25)
    return {"deterministic": h(f1) == h(f2), "frame_hash": h(f1),
            "palette_rosa": round(near(PALETTE["rosa"]), 4),
            "palette_azzurro": round(near(PALETTE["azzurro"]), 4),
            "palette_giallo": round(near(PALETTE["giallo"]), 4),
            "cast_render_ok": cast_ok, "cast": CAST, "racers": RACERS,
            "expressions": EXPRESSIONS, "poses": POSES,
            "proportions": PROPORTIONS}

def main():
    ap = argparse.ArgumentParser(description="Stile AION Semplice")
    ap.add_argument("--scene", default="gara-vulcano")
    ap.add_argument("--out", default="aion-stile-semplice.mp4")
    ap.add_argument("--duration", type=float, default=12.0)
    ap.add_argument("--fps", type=int, default=30)
    ap.add_argument("--sheet")
    ap.add_argument("--qa", action="store_true")
    a = ap.parse_args()
    if a.qa:
        print(json.dumps(qa(), indent=1, ensure_ascii=False)); return
    if a.sheet:
        print(style_sheet(a.sheet)); return
    if a.scene == "astronauta-ep1":
        print(json.dumps(render_episode1(a.out, a.duration, a.fps), indent=1))
    else:
        print(json.dumps(render_video(a.out, a.duration, a.fps), indent=1))


# ---------------------------------------------------------------- serie astronauta
# "AION ORBIT — l'astronauta che si teleporta": episodi VISIVI, niente voci.
# Ogni episodio: pianeta diverso, regola assurda diversa, pantomima.
PLANETS = [
    {"id": "gelatina", "nome": "Pianeta Gelatina", "regola": "il suolo rimbalza",
     "cielo": (43, 27, 84), "suolo": (255, 92, 168), "accento": (255, 201, 40)},
    {"id": "specchio", "nome": "Pianeta Specchio", "regola": "tutto si muove al contrario",
     "cielo": (30, 60, 120), "suolo": (64, 196, 255), "accento": (255, 246, 229)},
    {"id": "calzini", "nome": "Pianeta Calzini", "regola": "piovono calzini giganti",
     "cielo": (80, 40, 140), "suolo": (124, 77, 255), "accento": (255, 92, 168)},
    {"id": "lumache", "nome": "Pianeta Lumache Turbo", "regola": "lumache velocissime",
     "cielo": (20, 90, 90), "suolo": (76, 217, 130), "accento": (255, 201, 40)},
    {"id": "gravita", "nome": "Pianeta Gravita' Pazza", "regola": "la gravita' cambia direzione",
     "cielo": (60, 30, 110), "suolo": (255, 138, 61), "accento": (64, 196, 255)},
    {"id": "bolle", "nome": "Pianeta Bolle", "regola": "tutto vive dentro bolle",
     "cielo": (40, 80, 160), "suolo": (150, 220, 255), "accento": (255, 92, 168)},
    {"id": "denti", "nome": "Pianeta Denti", "regola": "montagne che sorridono",
     "cielo": (90, 50, 130), "suolo": (255, 246, 229), "accento": (255, 82, 82)},
    {"id": "eco-visiva", "nome": "Pianeta Eco Visiva", "regola": "ogni gesto si ripete in ritardo",
     "cielo": (35, 35, 95), "suolo": (124, 77, 255), "accento": (76, 217, 130)},
    {"id": "formaggio", "nome": "Pianeta Formaggio", "regola": "topi giganti astronauti",
     "cielo": (70, 45, 100), "suolo": (255, 201, 40), "accento": (255, 138, 61)},
    {"id": "ultimo", "nome": "Pianeta Punto Interrogativo", "regola": "il teleport si rompe",
     "cielo": (25, 25, 70), "suolo": (255, 92, 168), "accento": (255, 246, 229)},
]
GAG_LIBRARY = ["arrivo teleport", "regola assurda scoperta", "escalation fisica",
               "incontro abitante", "cameo criceto/papera spaziali",
               "twist visivo", "cliffhanger teleport"]

def _astronauta(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    # zaino ossigeno
    rrect(d, [cx - 30 * u, gy - 72 * u, cx - 16 * u, gy - 34 * u], 8 * u,
          PALETTE["azzurro"], ow)
    circ(d, cx - 23 * u, gy - 62 * u, 4.5 * u, PALETTE["rosso"], ow=3)
    for s, sw in ((-1, leg), (1, -leg)):  # gambe tubo + stivali grandi
        limb(d, (cx + s * 10 * u, gy - 30 * u),
             (cx + s * 14 * u + sw * 9 * u, gy - 6 * u), 9 * u, PALETTE["bianco"])
        ell(d, [cx + s * 14 * u + sw * 9 * u - 10 * u, gy - 9 * u,
                cx + s * 14 * u + sw * 9 * u + 13 * u, gy + 1 * u],
            PALETTE["rosso"], ow)
    bh = 42 * u * sq
    rrect(d, [cx - 22 * u, gy - 30 * u - bh, cx + 22 * u, gy - 26 * u],
          17 * u, PALETTE["bianco"], ow)  # tuta
    rrect(d, [cx - 13 * u, gy - 30 * u - bh + 10 * u, cx + 13 * u,
              gy - 30 * u - bh + 30 * u], 6 * u, PALETTE["azzurro"], ow)
    for i, c in enumerate((PALETTE["rosso"], PALETTE["giallo"], PALETTE["verde"])):
        circ(d, cx + (i - 1) * 8 * u, gy - 30 * u - bh + 20 * u, 3.2 * u, c, ow=2)
    d.rectangle([cx - 22 * u, gy - 34 * u, cx + 22 * u, gy - 28 * u],
                fill=PALETTE["rosa"])  # cintura
    for s, sw in ((-1, arm), (1, -arm)):
        up = pose in ("esulta", "salto")
        hand = (cx + s * 36 * u, gy - (84 * u if up else 38 * u + sw * 8 * u))
        limb(d, (cx + s * 20 * u, gy - 62 * u), hand, 8.5 * u,
             PALETTE["bianco"], glove=True)
        if s == 1:  # telecomando teleport al polso: pulsante rosso
            circ(d, hand[0] - 8 * u, hand[1] + 6 * u, 5 * u, PALETTE["viola"], ow=3)
            circ(d, hand[0] - 8 * u, hand[1] + 6 * u, 2.6 * u, PALETTE["rosso"], ow=1)
    hy = gy - 30 * u - bh - 20 * u
    circ(d, cx, hy, 21 * u, PALETTE["pelle"], ow)          # testa
    d.pieslice([cx - 21 * u, hy - 24 * u, cx + 21 * u, hy + 6 * u], 180, 360,
               fill=PALETTE["marrone"], outline=OUTLINE, width=ow)  # capelli
    circ(d, cx + 13 * u, hy - 19 * u, 6 * u, PALETTE["marrone"], ow)  # ciuffo
    eye(d, cx - 8 * u, hy - 2 * u, 5.2 * u, look, blink, expr == "trionfo")
    eye(d, cx + 8 * u, hy - 2 * u, 5.2 * u, look, blink, expr == "trionfo")
    brows(d, cx, hy - 11 * u, 8 * u, 7 * u, expr)
    mouth(d, cx, hy + 9 * u, 12 * u, expr)
    cheek(d, cx - 15 * u, hy + 6 * u, 4 * u); cheek(d, cx + 15 * u, hy + 6 * u, 4 * u)
    # casco vetro: cerchio grande + riflesso
    d.ellipse([cx - 29 * u, hy - 29 * u, cx + 29 * u, hy + 29 * u],
              outline=PALETTE["azzurro"], width=max(5, int(3 * u)))
    d.arc([cx - 24 * u, hy - 24 * u, cx + 6 * u, hy + 4 * u], 140, 230,
          fill=PALETTE["bianco"], width=max(4, int(2.6 * u)))
    d.line([(cx + 20 * u, hy - 24 * u), (cx + 30 * u, hy - 40 * u)],
           fill=OUTLINE, width=max(4, int(2.2 * u)))       # antenna
    circ(d, cx + 31 * u, hy - 42 * u, 4.5 * u, PALETTE["giallo"], ow=3)

def _alieno(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    ell(d, [cx - 24 * u, gy - 62 * u * sq, cx + 24 * u, gy - 6 * u],
        PALETTE["verde"], ow)
    ell(d, [cx - 14 * u, gy - 40 * u, cx + 14 * u, gy - 10 * u],
        PALETTE["crema"], ow)
    for s, sw in ((-1, arm), (1, -arm)):
        up = pose in ("esulta", "salto")
        hand = (cx + s * 36 * u, gy - (76 * u if up else 30 * u + sw * 7 * u))
        limb(d, (cx + s * 20 * u, gy - 46 * u), hand, 7.5 * u,
             PALETTE["verde"], glove=True)
    for s in (-1, 1):
        ell(d, [cx + s * 12 * u - 10 * u, gy - 7 * u, cx + s * 12 * u + 11 * u,
                gy + 1 * u], PALETTE["viola"], ow)
    hy = gy - 78 * u * sq
    ell(d, [cx - 22 * u, hy - 24 * u, cx + 22 * u, hy + 22 * u],
        PALETTE["verde"], ow)
    for dx in (-13, 0, 13):  # tre occhi su antenne
        d.line([(cx + dx * u, hy - 20 * u), (cx + dx * 1.3 * u, hy - 34 * u)],
               fill=OUTLINE, width=max(4, int(2 * u)))
        eye(d, cx + dx * 1.3 * u, hy - 38 * u, 5 * u, look, blink)
    eye(d, cx - 9 * u, hy - 4 * u, 5.4 * u, look, blink, expr == "trionfo")
    eye(d, cx + 9 * u, hy - 4 * u, 5.4 * u, look, blink, expr == "trionfo")
    mouth(d, cx, hy + 9 * u, 13 * u, expr)
    cheek(d, cx - 16 * u, hy + 6 * u, 4 * u); cheek(d, cx + 16 * u, hy + 6 * u, 4 * u)

def _robot(d, cx, gy, u, sq, arm, leg, expr, flip, look, blink, ow, pose):
    for s, sw in ((-1, leg), (1, -leg)):
        limb(d, (cx + s * 10 * u, gy - 26 * u),
             (cx + s * 13 * u + sw * 7 * u, gy - 5 * u), 8 * u, PALETTE["grigio"])
        rrect(d, [cx + s * 13 * u + sw * 7 * u - 11 * u, gy - 8 * u,
                  cx + s * 13 * u + sw * 7 * u + 12 * u, gy + 1 * u],
              4 * u, PALETTE["viola"], ow)
    rrect(d, [cx - 24 * u, gy - 68 * u * sq, cx + 24 * u, gy - 24 * u],
          12 * u, PALETTE["azzurro"], ow)
    circ(d, cx, gy - 46 * u, 11 * u, PALETTE["giallo"], ow)  # cuore-lampada
    for s, sw in ((-1, arm), (1, -arm)):
        up = pose in ("esulta", "salto")
        hand = (cx + s * 38 * u, gy - (82 * u if up else 34 * u + sw * 7 * u))
        limb(d, (cx + s * 23 * u, gy - 58 * u), hand, 7.5 * u,
             PALETTE["grigio"], glove=True)
    hy = gy - 86 * u * sq
    rrect(d, [cx - 22 * u, hy - 20 * u, cx + 22 * u, hy + 20 * u], 12 * u,
          PALETTE["crema"], ow)
    for s in (-1, 1):
        circ(d, cx + s * 24 * u, hy, 6 * u, PALETTE["rosso"], ow)
    eye(d, cx - 9 * u, hy - 5 * u, 5.4 * u, look, blink, expr == "trionfo")
    eye(d, cx + 9 * u, hy - 5 * u, 5.4 * u, look, blink, expr == "trionfo")
    mouth(d, cx, hy + 8 * u, 11 * u, expr)
    d.line([(cx, hy - 20 * u), (cx, hy - 34 * u)], fill=OUTLINE,
           width=max(4, int(2.2 * u)))
    circ(d, cx, hy - 38 * u, 5 * u, PALETTE["rosa"], ow=3)

CAST.append("astronauta"); CAST.append("alieno"); CAST.append("robot")
PROPORTIONS.update({"astronauta": 2.7, "alieno": 2.0, "robot": 2.4})

def bg_space(img, planet, t=0.0, scroll=0.0):
    W, H = img.size; d = ImageDraw.Draw(img, "RGBA"); u = W / 720.0
    d.rectangle([0, 0, W, H], fill=planet["cielo"])
    rng = np.random.default_rng(11)  # stelle strato lontano
    for _ in range(130):
        x = (rng.uniform(0, W) - scroll * 0.15 * u) % W
        y = rng.uniform(0, 0.62 * H); r = rng.uniform(1.6, 4.2) * u
        tw = 0.6 + 0.4 * math.sin(t * 3 + x)
        circ(d, x, y, r * tw, PALETTE["crema"], ow=1)
    # pianeta lontano con anello + luna
    px, py = 0.78 * W, 0.16 * H
    d.ellipse([px - 120 * u, py - 26 * u, px + 120 * u, py + 26 * u],
              outline=planet["accento"], width=int(11 * u))
    circ(d, px, py, 62 * u, planet["suolo"], ow=6)
    circ(d, px - 22 * u, py - 14 * u, 13 * u, shade(planet["suolo"], 0.82), ow=3)
    circ(d, 0.14 * W, 0.11 * H, 34 * u, PALETTE["crema"], ow=5)
    circ(d, 0.14 * W - 10 * u, 0.11 * H - 8 * u, 8 * u, (225, 215, 200), ow=2)
    # nebulosa rosa/viola morbida (forme semplici)
    for i, (x, y, r, c) in enumerate([(0.2, 0.34, 130, PALETTE["rosa"]),
                                      (0.85, 0.42, 110, PALETTE["viola"]),
                                      (0.5, 0.26, 90, PALETTE["azzurro"])]):
        d.ellipse([x * W - r * u, y * H - r * 0.45 * u, x * W + r * u,
                   y * H + r * 0.45 * u], fill=c + (46,))
    # suolo pianeta: collina grande + crateri
    d.ellipse([-0.35 * W, 0.60 * H, 1.35 * W, 1.30 * H], fill=planet["suolo"],
              outline=OUTLINE, width=7)
    rng = np.random.default_rng(4)
    for _ in range(9):
        x = (rng.uniform(0, W) - scroll * 0.8 * u) % W
        y = rng.uniform(0.78, 0.97) * H; r = rng.uniform(18, 46) * u
        d.ellipse([x - r, y - r * 0.3, x + r, y + r * 0.3],
                  fill=shade(planet["suolo"], 0.85), outline=OUTLINE, width=4)

def fx_teleport(d, cx, cy, r, t, strength=1.0):
    """Spirale teleport: anelli + stelle che ruotano, niente testo."""
    for i in range(4):
        rr = r * (0.35 + i * 0.24) * strength
        a0 = (t * 540 + i * 70) % 360
        d.arc([cx - rr, cy - rr * 1.25, cx + rr, cy + rr * 1.25], a0, a0 + 230,
              fill=[PALETTE["azzurro"], PALETTE["rosa"], PALETTE["giallo"],
                    PALETTE["viola"]][i], width=max(5, int(r * 0.07)))
    fx_stars(d, cx, cy, r * 1.05, t * 1.7)

def render_episode1_frame(t, duration=30.0, W=720, H=1280):
    """Ep.1 Pianeta Gelatina: arrivo, rimbalzi, alieno+robot, cameo, twist, cliffhanger."""
    SS = 2
    img = Image.new("RGB", (W * SS, H * SS))
    planet = PLANETS[0]
    bg_space(img, planet, t, scroll=t * 40)
    d = ImageDraw.Draw(img, "RGBA"); u = W * SS / 720.0
    ground = 0.90 * H * SS
    # suolo gelatina ondulato
    pts = [(x, ground + math.sin(x * 0.012 / u + t * 6) * 10 * u)
           for x in range(0, W * SS + 20, 20)]
    d.polygon(pts + [(W * SS, H * SS), (0, H * SS)],
              fill=shade(planet["suolo"], 1.12))
    d.line(pts, fill=PALETTE["crema"], width=int(6 * u))
    cx = 0.42 * W * SS
    if t < 4:      # fluttua nello spazio, preme il pulsante
        y = 0.52 * H * SS + math.sin(t * 2.4) * 18 * u
        fx_stars(d, cx, y - 150 * u, 90 * u, t)
        draw_character(img, "astronauta", cx, y + 170 * u, 330 * u, "salto",
                       "determinato" if t > 3 else "felice", t, look=(0.5, 0.3))
        if t > 3.2:
            fx_teleport(d, cx, y, 120 * u * (t - 3.2), t)
    elif t < 6.5:  # teleport pieno
        k = (t - 4) / 2.5
        fx_teleport(d, cx, 0.55 * H * SS, 210 * u, t, strength=0.6 + k)
        if k > 0.55:
            draw_character(img, "astronauta", cx, ground - (1 - k) * 500 * u,
                           330 * u, "salto", "sorpreso", t, look=(0, 0.6))
    elif t < 14:   # atterra e rimbalza sempre piu' alto
        k = (t - 6.5) / 7.5
        bounce = abs(math.sin((t - 6.5) * 3.4)) * (60 + k * 340) * u
        expr = "sorpreso" if k < 0.4 else "spaventato" if k < 0.75 else "trionfo"
        draw_character(img, "astronauta", cx, ground - bounce, 330 * u, "salto",
                       expr, t, look=(0, 0.5))
        fx_dust(d, cx - 60 * u, ground - 6 * u, 110 * u, t, seed=2)
        if t > 10:
            draw_character(img, "alieno", 0.78 * W * SS, ground, 250 * u,
                           "esulta", "trionfo", t, phase=1.0, look=(-0.6, -0.4))
    elif t < 21:   # alieno e robot rimbalzano con lui, cameo criceto in bolla
        bounce = abs(math.sin(t * 3.4)) * 190 * u
        draw_character(img, "astronauta", cx, ground - bounce, 330 * u, "salto",
                       "trionfo", t)
        draw_character(img, "alieno", 0.76 * W * SS,
                       ground - abs(math.sin(t * 3.4 + 1.2)) * 150 * u,
                       250 * u, "salto", "trionfo", t, phase=1.0)
        draw_character(img, "robot", 0.16 * W * SS,
                       ground - abs(math.sin(t * 3.4 + 2.4)) * 110 * u,
                       240 * u, "salto", "felice", t, phase=2.0)
        bx = ((t - 14) / 7 * 1.3 - 0.15) * W * SS  # criceto spaziale in bolla
        by = 0.30 * H * SS + math.sin(t * 2) * 22 * u
        draw_character(img, "criceto", bx, by + 78 * u, 150 * u, "esulta",
                       "trionfo", t)
        d.ellipse([bx - 92 * u, by - 92 * u, bx + 92 * u, by + 92 * u],
                  outline=PALETTE["azzurro"], width=int(6 * u))
        d.arc([bx - 76 * u, by - 76 * u, bx + 10 * u, by + 6 * u], 140, 225,
              fill=PALETTE["bianco"], width=int(6 * u))
    elif t < 27:   # twist: il pianeta e' una testa gigante, occhio si apre
        k = min(1.0, (t - 21) / 2.5)
        ex, ey = 0.5 * W * SS, 0.97 * H * SS
        ell(d, [ex - 190 * u, ey - 120 * u * k, ex + 190 * u, ey + 60 * u],
            PALETTE["bianco"], ow=8)
        circ(d, ex + math.sin(t * 1.8) * 60 * u, ey - 30 * u * k, 52 * u * k,
             OUTLINE, ow=4)
        circ(d, ex + math.sin(t * 1.8) * 60 * u + 16 * u, ey - 48 * u * k,
             15 * u * k, PALETTE["bianco"], ow=1)
        draw_character(img, "astronauta", cx, ground - 210 * u, 330 * u, "salto",
                       "spaventato", t, look=(0, 0.8))
        draw_character(img, "alieno", 0.80 * W * SS, ground - 60 * u, 230 * u,
                       "esulta", "felice", t, phase=1.0)
        fx_stars(d, cx, ground - 430 * u, 80 * u, t)
    else:          # cliffhanger teleport
        k = (t - 27) / 3.0
        fx_teleport(d, cx, 0.58 * H * SS, 220 * u, t, strength=0.5 + k * 0.8)
        if k < 0.75:
            draw_character(img, "astronauta", cx, ground - 120 * u, 330 * u,
                           "esulta", "trionfo", t)
    return img.resize((W, H), Image.LANCZOS)

def _audio_space(path, duration, sr=44100):
    """Musica spaziale chiptune + SFX (teleport, boing), asciutta, NIENTE voci."""
    n = int(duration * sr); t = np.arange(n) / sr
    notes = [392, 494, 587, 784, 587, 494, 440, 587]
    music = np.zeros(n); step = 0.3
    for i in range(int(duration / step)):
        f = notes[i % len(notes)]
        s0, s1 = int(i * step * sr), int((i + 1) * step * sr)
        env = np.exp(-np.arange(s1 - s0) / sr * 5)
        music[s0:s1] += np.sin(2 * np.pi * f * t[s0:s1]) * env * 0.15
        music[s0:s1] += np.sin(2 * np.pi * f * 1.5 * t[s0:s1]) * env * 0.06
    sfx = np.zeros(n)
    def sweep(t0, dur, f0, f1, amp):
        s0, s1 = int(t0 * sr), int((t0 + dur) * sr)
        tt = np.arange(s1 - s0) / sr
        fr = f0 * (f1 / f0) ** (tt / dur)
        sfx[s0:s1] += np.sin(2 * np.pi * np.cumsum(fr) / sr) * amp * \
            np.sin(np.pi * tt / dur)
    sweep(3.2, 2.6, 300, 2400, 0.20)          # teleport andata
    sweep(27.0, 2.6, 2400, 300, 0.20)         # teleport cliffhanger
    for bt in np.arange(6.8, 21, 0.92):       # boing gelatina
        sweep(float(bt), 0.34, 520, 130, 0.16)
    sweep(21.2, 1.4, 90, 55, 0.22)            # occhio gigante
    mix = np.clip(music + sfx, -0.92, 0.92)
    fade = np.minimum(1, np.minimum(t / 0.2, (duration - t) / 0.4))
    pcm = (mix * fade * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(pcm.tobytes())

def render_episode1(out, duration=30.0, fps=30, W=720, H=1280):
    t0 = time.time(); frames = int(duration * fps)
    wav = out + ".wav"; _audio_space(wav, duration)
    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "%dx%d" % (W, H), "-r", str(fps), "-i", "-",
           "-i", wav, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
           "-c:a", "aac", "-b:a", "160k", "-shortest", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for i in range(frames):
        proc.stdin.write(render_episode1_frame(i / fps, duration, W, H).tobytes())
    proc.stdin.close(); proc.wait(); os.remove(wav)
    dt = time.time() - t0
    return {"out": out, "duration": duration, "fps": fps, "frames": frames,
            "render_s": round(dt, 1), "render_fps": round(frames / dt, 2),
            "size_mb": round(os.path.getsize(out) / 1e6, 2), "voices": "nessuna"}

if __name__ == "__main__":
    main()
