"""AION Arena City — integrazione benchmark "tipo questo video" (2027-01-01).

Tratti analizzati dal reference di Mirko (niente personaggi/IP copiati):
citta' futuristica ricca con profondita'/riflessi/vegetazione/anelli volanti,
personaggi 3D scolpiti con materiali (pelliccia/metallo/occhi glow), peso e
contatto (polvere, crepe), coreografia combattimento anticipazione-impatto-
reazione, acting facciale, camera tracking/push/ECU, interno cockpit con
schermi/pulsanti, reveal gag a tempo, colore/luce bloom/DOF.

Integrazione: cast originale dipinto Livello 2+ supersampled (mostro turchese
con corna crema, robot bianco-arancio con orecchie-antenna da criceto),
interpolazione pose (morph crossfade+warp), ambiente citta' Godot
(godot_arena_city) + pattern/layout citta' (pattern_layout_25d tema "citta"),
materiali/riflessi piazza, VFX energia/polvere/crepe/stelle, cockpit pattern,
grammatica camera, acting. Zero spese, niente voci/testo in scena.
"""
from __future__ import annotations
import math, os, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
import pattern_layout_25d as pl
from quality_finish_25d import INK, lerp

SS = 2
_CACHE = {}

MONSTER = dict(body=(62, 196, 172), deep=(34, 140, 128), dark=(20, 92, 88),
               belly=(255, 240, 205), horn=(255, 238, 200), eye=(120, 255, 90))
ROBOT = dict(armor=(248, 250, 255), shade=(198, 210, 230), dark=(52, 62, 92),
             accent=(255, 150, 55), teal=(30, 215, 205), glow=(90, 240, 255))


def _canvas(w, h):
    return Image.new("RGBA", (w * SS, h * SS), (0, 0, 0, 0))


def _down(img, w, h, seed=3):
    out = img.resize((w, h), Image.LANCZOS)
    out = qf.brush_texture(out, seed=seed, strength=8)
    return qf.rim_light(out, width=5)


def _limb(d, pts, width, color, ink_w=7):
    """Arto spesso con giunti tondi: peso e volume, non linea sottile."""
    d.line(pts, fill=INK, width=width + ink_w * 2, joint="curve")
    d.line(pts, fill=color, width=width, joint="curve")
    for x, y in pts:
        r = width / 2
        d.ellipse([x - r, y - r, x + r, y + r], fill=color)
    # luce sul lato alto
    hi = [(x, y - width * 0.22) for x, y in pts]
    d.line(hi, fill=(255, 255, 255, 110), width=max(4, width // 4),
           joint="curve")


def _shade_ellipse(d, box, base, deep, light):
    d.ellipse(box, fill=base, outline=INK, width=9)
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    d.pieslice([x0 + w * 0.42, y0 + h * 0.1, x1 + w * 0.06, y1 - h * 0.04],
               -70, 95, fill=deep)
    # ombra morbida lato destro + luce calda lato sinistro (volume)
    d.ellipse([x0 + w * 0.58, y0 + h * 0.16, x1 - w * 0.02, y1 - h * 0.1],
              fill=deep + (120,))
    d.ellipse([x0 + w * 0.06, y0 + h * 0.3, x0 + w * 0.3, y1 - h * 0.18],
              fill=(255, 255, 255, 70))
    d.ellipse([x0 + w * 0.14, y0 + h * 0.08, x0 + w * 0.46, y0 + h * 0.34],
              fill=light + (190,))
    d.ellipse(box, outline=INK, width=9)


# ------------------------------------------------------------------ mostro
def draw_monster(pose="charge", t=0.0, w=620, h=700):
    """Mostro originale AION: turchese, pancia crema, corna crema, 2 occhi
    glow. Pose: charge/roar/swing/hit/dizzy/sit/wave (acting leggibile)."""
    key = ("monster", pose, int(t * 8) % 16, w, h)
    if key in _CACHE:
        return _CACHE[key]
    img = _canvas(w, h)
    d = ImageDraw.Draw(img, "RGBA")
    s = SS
    cx = w * s / 2
    bob = math.sin(t * 9) * 10 * s if pose == "charge" else 0
    lean = {"charge": -26, "roar": 0, "swing": 34, "hit": -44,
            "dizzy": 18, "sit": 0, "wave": 0}[pose] * s
    squash = 1.0 + (math.sin(t * 9) * 0.045 if pose == "charge" else 0)
    ground = h * s * (0.97 if pose != "sit" else 0.99)
    body_h = h * s * (0.66 if pose != "sit" else 0.56) * squash
    body_w = w * s * 0.62
    top = ground - body_h - h * s * 0.16
    bx = cx + lean * 0.4
    M = MONSTER
    # gambe/piedi con artigli (contatto e peso)
    step = math.sin(t * 9) * 46 * s if pose == "charge" else 0
    for side, dx in ((-1, -0.2), (1, 0.2)):
        fx = bx + dx * w * s + (step if side < 0 else -step)
        fy = ground - (abs(step) * 0.35 if (side < 0) == (step > 0) else 0)
        if pose == "sit":
            fx, fy = bx + side * w * s * 0.34, ground - 8 * s
        _limb(d, [(bx + dx * w * s * 0.8, ground - body_h * 0.22),
                  (fx, fy - 34 * s)], int(74 * s), M["deep"])
        d.ellipse([fx - 62 * s, fy - 44 * s, fx + 66 * s, fy],
                  fill=M["body"], outline=INK, width=8)
        for i in range(3):
            tx = fx + (i - 1) * 38 * s
            d.polygon([(tx - 13 * s, fy - 6 * s), (tx, fy + 2 * s),
                       (tx + 13 * s, fy - 6 * s)], fill=M["horn"],
                      outline=INK)
    # braccia per posa (anticipazione / impatto / reazione)
    swing = math.sin(t * 7) 
    arms = {
        "charge": [(-0.34, 0.34, -0.52, 0.62), (0.34, 0.34, 0.52, 0.5)],
        "roar": [(-0.34, 0.3, -0.56, -0.02), (0.34, 0.3, 0.56, -0.02)],
        "swing": [(-0.34, 0.34, -0.5, 0.66), (0.34, 0.3, 0.62, 0.06)],
        "hit": [(-0.34, 0.3, -0.58, 0.1), (0.34, 0.3, 0.56, 0.16)],
        "dizzy": [(-0.34, 0.36, -0.5, 0.7), (0.34, 0.36, 0.5, 0.7)],
        "sit": [(-0.34, 0.4, -0.48, 0.78), (0.34, 0.4, 0.48, 0.78)],
        "wave": [(-0.34, 0.36, -0.5, 0.68), (0.34, 0.3, 0.54, -0.04)],
    }[pose]
    for sx, sy, ex, ey in arms:
        wob = math.sin(t * 11 + sx * 9) * 8 * s if pose in ("dizzy", "wave") else 0
        p0 = (bx + sx * w * s, top + sy * body_h)
        p1 = (bx + (sx + ex) / 2 * w * s + lean * 0.3,
              top + (sy + ey) / 2 * body_h + 30 * s)
        p2 = (bx + ex * w * s + wob, top + ey * body_h)
        _limb(d, [p0, p1, p2], int(88 * s), M["body"])
        r = 52 * s  # pugno
        d.ellipse([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r],
                  fill=M["body"], outline=INK, width=8)
        for i in range(3):
            tx = p2[0] + (i - 1) * 32 * s
            d.polygon([(tx - 11 * s, p2[1] + r * 0.7), (tx, p2[1] + r + 8 * s),
                       (tx + 11 * s, p2[1] + r * 0.7)], fill=M["horn"],
                      outline=INK)
    # corpo + ciuffi pelliccia
    box = [bx - body_w / 2, top, bx + body_w / 2, top + body_h]
    _shade_ellipse(d, box, M["body"], M["deep"], (190, 255, 235))
    rng = np.random.default_rng(41)
    for i in range(46):
        a = rng.random() * math.pi * 2
        x = bx + math.cos(a) * body_w * 0.48
        y = top + body_h / 2 + math.sin(a) * body_h * 0.48
        if y > top + body_h * 0.72:
            continue
        d.polygon([(x - 12 * s, y), (x + math.cos(a) * 30 * s,
                                      y + math.sin(a) * 30 * s - 8 * s),
                   (x + 12 * s, y)], fill=M["deep"])
    for i in range(9):  # macchie
        x = bx + rng.uniform(-0.36, 0.36) * w * s
        y = top + rng.uniform(0.12, 0.6) * body_h
        r = rng.uniform(12, 30) * s
        d.ellipse([x - r, y - r * 0.7, x + r, y + r * 0.7],
                  fill=M["deep"] + (150,))
    # pancia crema
    d.ellipse([bx - body_w * 0.3, top + body_h * 0.42, bx + body_w * 0.3,
               top + body_h * 0.94], fill=M["belly"], outline=INK, width=7)
    d.ellipse([bx - body_w * 0.2, top + body_h * 0.48, bx + body_w * 0.05,
               top + body_h * 0.66], fill=(255, 255, 255, 170))
    # corna crema curve
    for side in (-1, 1):
        hx = bx + side * body_w * 0.3
        hy = top + body_h * 0.06
        d.polygon([(hx - 26 * s, hy + 30 * s),
                   (hx + side * 66 * s, hy - 92 * s),
                   (hx + 30 * s, hy + 34 * s)], fill=M["horn"], outline=INK)
        d.line([(hx - 26 * s, hy + 30 * s), (hx + side * 66 * s, hy - 92 * s),
                (hx + 30 * s, hy + 34 * s)], fill=INK, width=7, joint="curve")
    # faccia: sopracciglia, occhi glow, bocca/denti per acting
    fy = top + body_h * 0.3
    angry = pose in ("charge", "roar", "swing")
    for side in (-1, 1):
        ex = bx + side * body_w * 0.17
        if pose == "dizzy":  # occhi a spirale
            for rr in (26, 17, 8):
                d.ellipse([ex - rr * s, fy - rr * s, ex + rr * s, fy + rr * s],
                          outline=M["dark"], width=6)
        elif pose in ("sit", "wave"):  # occhi dolci chiusi a arco
            d.arc([ex - 30 * s, fy - 22 * s, ex + 30 * s, fy + 26 * s],
                  200, 340, fill=M["dark"], width=9)
        else:
            d.ellipse([ex - 34 * s, fy - 30 * s, ex + 34 * s, fy + 30 * s],
                      fill=(240, 255, 240), outline=INK, width=7)
            d.ellipse([ex - 17 * s, fy - 17 * s, ex + 17 * s, fy + 17 * s],
                      fill=M["eye"], outline=M["dark"], width=5)
            d.ellipse([ex - 7 * s, fy - 8 * s, ex + 7 * s, fy + 8 * s],
                      fill=(18, 40, 30))
            d.ellipse([ex - 12 * s, fy - 16 * s, ex - 2 * s, fy - 6 * s],
                      fill=(255, 255, 255))
        brow_y = fy - 52 * s + (14 * s if angry else 0)
        d.line([(ex - side * 38 * s, brow_y - (16 * s if angry else 0)),
                (ex + side * 38 * s, brow_y + (18 * s if angry else 0))],
               fill=M["dark"], width=13)
    my = top + body_h * 0.47
    if pose == "roar":
        d.ellipse([bx - 74 * s, my - 30 * s, bx + 74 * s, my + 78 * s],
                  fill=(110, 30, 45), outline=INK, width=8)
        d.ellipse([bx - 44 * s, my + 34 * s, bx + 44 * s, my + 74 * s],
                  fill=(245, 110, 140))
        for i in range(5):
            tx = bx + (i - 2) * 30 * s
            d.polygon([(tx - 12 * s, my - 26 * s), (tx, my + 6 * s),
                       (tx + 12 * s, my - 26 * s)], fill=(255, 255, 255),
                      outline=INK)
    elif pose in ("hit", "dizzy"):
        d.ellipse([bx - 34 * s, my - 8 * s, bx + 34 * s, my + 44 * s],
                  fill=(110, 30, 45), outline=INK, width=7)
    elif pose in ("sit", "wave"):
        d.arc([bx - 62 * s, my - 34 * s, bx + 62 * s, my + 40 * s], 15, 165,
              fill=M["dark"], width=10)
        d.polygon([(bx + 30 * s, my + 22 * s), (bx + 44 * s, my + 22 * s),
                   (bx + 37 * s, my + 44 * s)], fill=(255, 255, 255),
                  outline=INK)
    else:  # ghigno con zanne
        d.arc([bx - 70 * s, my - 40 * s, bx + 70 * s, my + 34 * s], 10, 170,
              fill=M["dark"], width=10)
        for side in (-1, 1):
            tx = bx + side * 46 * s
            d.polygon([(tx - 13 * s, my + 16 * s), (tx, my + 48 * s),
                       (tx + 13 * s, my + 16 * s)], fill=(255, 255, 255),
                      outline=INK)
    out = _down(img, w, h, seed=41)
    _CACHE[key] = out
    return out


# ------------------------------------------------------------------- robot
def draw_robot(pose="stance", t=0.0, w=560, h=700, chest_open=0.0):
    """Robot originale AION: armatura bianca/arancio, orecchie-antenna da
    criceto, visiera occhi cyan, core petto che si apre sul pilota.
    Pose: land/stance/dodge/punch/hero/wave."""
    key = ("robot", pose, int(t * 8) % 16, w, h, round(chest_open, 2))
    if key in _CACHE:
        return _CACHE[key]
    img = _canvas(w, h)
    d = ImageDraw.Draw(img, "RGBA")
    s = SS
    cx = w * s / 2
    ground = h * s * 0.98
    crouch = {"land": 0.1, "dodge": 0.07, "punch": 0.05}.get(pose, 0.0)
    top = h * s * (0.1 + crouch)
    R = ROBOT
    # gambe segmentate + piedi
    spread = {"land": 0.3, "stance": 0.24, "dodge": 0.32, "punch": 0.3,
              "hero": 0.22, "wave": 0.22}[pose]
    for side in (-1, 1):
        hip = (cx + side * w * s * 0.13, ground - h * s * 0.34)
        knee = (cx + side * w * s * (spread - 0.04), ground - h * s * 0.18)
        foot = (cx + side * w * s * spread, ground - 26 * s)
        _limb(d, [hip, knee], int(66 * s), R["armor"])
        _limb(d, [knee, foot], int(58 * s), R["shade"])
        d.ellipse([knee[0] - 30 * s, knee[1] - 30 * s, knee[0] + 30 * s,
                   knee[1] + 30 * s], fill=R["accent"], outline=INK, width=7)
        d.rounded_rectangle([foot[0] - 58 * s, ground - 52 * s,
                             foot[0] + 62 * s, ground], int(20 * s),
                            fill=R["armor"], outline=INK, width=8)
        d.rectangle([foot[0] - 58 * s, ground - 20 * s, foot[0] + 62 * s,
                     ground], fill=R["accent"])
    # braccia per posa
    punch_ext = 0.34 if pose == "punch" else 0.0
    arms = {
        "land": [(-0.26, 0.3, -0.44, 0.62), (0.26, 0.3, 0.44, 0.62)],
        "stance": [(-0.26, 0.3, -0.42, 0.52), (0.26, 0.3, 0.4, 0.44)],
        "dodge": [(-0.26, 0.3, -0.46, 0.2), (0.26, 0.3, 0.42, 0.58)],
        "punch": [(-0.26, 0.3, -0.4, 0.56), (0.26, 0.3, 0.26 + punch_ext, 0.34)],
        "hero": [(-0.26, 0.3, -0.42, 0.54), (0.26, 0.3, 0.42, 0.54)],
        "wave": [(-0.26, 0.3, -0.42, 0.54), (0.26, 0.3, 0.46, 0.02)],
    }[pose]
    fists = []
    for sx, sy, ex, ey in arms:
        p0 = (cx + sx * w * s, top + sy * h * s)
        p1 = (cx + (sx + ex) / 2 * w * s, top + (sy + ey) / 2 * h * s + 24 * s)
        p2 = (cx + ex * w * s, top + ey * h * s)
        _limb(d, [p0, p1], int(72 * s), R["armor"])
        _limb(d, [p1, p2], int(62 * s), R["shade"])
        d.ellipse([p0[0] - 44 * s, p0[1] - 44 * s, p0[0] + 44 * s,
                   p0[1] + 44 * s], fill=R["accent"], outline=INK, width=7)
        r = 50 * s
        d.rounded_rectangle([p2[0] - r, p2[1] - r, p2[0] + r, p2[1] + r],
                            int(22 * s), fill=R["armor"], outline=INK, width=8)
        for i in range(3):
            x = p2[0] + (i - 1) * 30 * s
            d.line([x, p2[1] - r + 8 * s, x, p2[1] - r * 0.3],
                   fill=R["dark"], width=6)
        fists.append(p2)
    if pose == "punch":  # energia sul pugno
        fx, fy = fists[1]
        for rr, a in ((120, 60), (88, 110), (56, 180)):
            d.ellipse([fx - rr * s, fy - rr * s, fx + rr * s, fy + rr * s],
                      fill=R["glow"] + (a,))
        d.ellipse([fx - 26 * s, fy - 26 * s, fx + 26 * s, fy + 26 * s],
                  fill=(255, 255, 255, 255))
    # torso armatura con pannelli
    torso = [cx - w * s * 0.27, top + h * s * 0.2, cx + w * s * 0.27,
             ground - h * s * 0.3]
    d.rounded_rectangle(torso, int(56 * s), fill=R["armor"], outline=INK,
                        width=9)
    d.rounded_rectangle([torso[2] - w * s * 0.13, torso[1], torso[2], torso[3]],
                        int(40 * s), fill=R["shade"])
    d.rounded_rectangle(torso, int(56 * s), outline=INK, width=9)
    d.rectangle([torso[0], torso[3] - 34 * s, torso[2], torso[3]],
                fill=R["dark"])
    for i in range(4):  # pannelli/dettagli
        x = torso[0] + (i + 0.5) * (torso[2] - torso[0]) / 4
        d.ellipse([x - 7 * s, torso[3] - 24 * s, x + 7 * s, torso[3] - 10 * s],
                  fill=R["teal"])
    # petto: core glow oppure ante aperte sul pilota criceto
    core_c = (cx, top + h * s * 0.38)
    if chest_open > 0.02:
        ow = max(w * s * 0.2 * chest_open, 42 * s)
        d.rounded_rectangle([cx - ow, core_c[1] - 92 * s, cx + ow,
                             core_c[1] + 104 * s], int(30 * s),
                            fill=(40, 48, 78), outline=INK, width=8)
        if chest_open > 0.35:  # mini pilota visibile dentro
            ham = draw_hamster_pilot(int(150 * chest_open) + 40,
                                     wink=chest_open > 0.8)
            img.alpha_composite(ham.resize((ham.size[0] * SS, ham.size[1] * SS),
                                           Image.LANCZOS),
                                (int(cx - ham.size[0] * SS / 2),
                                 int(core_c[1] - ham.size[1] * SS / 2 + 16 * s)))
            d = ImageDraw.Draw(img, "RGBA")
        for side in (-1, 1):  # ante
            x0 = cx + side * ow
            x1 = cx + side * (ow + w * s * 0.1)
            d.rounded_rectangle([min(x0, x1), core_c[1] - 92 * s,
                                 max(x0, x1), core_c[1] + 104 * s],
                                int(24 * s), fill=R["accent"], outline=INK,
                                width=7)
    else:
        pulse = 1 + math.sin(t * 6) * 0.08
        for rr, col in ((74, R["accent"]), (58, R["dark"]), (44, R["teal"])):
            r = rr * s * pulse
            d.ellipse([core_c[0] - r, core_c[1] - r, core_c[0] + r,
                       core_c[1] + r], fill=col, outline=INK, width=6)
        d.ellipse([core_c[0] - 16 * s, core_c[1] - 16 * s,
                   core_c[0] + 16 * s, core_c[1] + 16 * s],
                  fill=(255, 255, 255))
    # testa: casco, orecchie-antenna criceto, visiera occhi
    head = [cx - w * s * 0.21, top - h * s * 0.02, cx + w * s * 0.21,
            top + h * s * 0.22]
    for side in (-1, 1):  # orecchie tonde
        ex = cx + side * w * s * 0.16
        ey = top - h * s * 0.015
        d.ellipse([ex - 44 * s, ey - 58 * s, ex + 44 * s, ey + 30 * s],
                  fill=R["armor"], outline=INK, width=8)
        d.ellipse([ex - 24 * s, ey - 40 * s, ex + 24 * s, ey + 12 * s],
                  fill=(255, 170, 190), outline=INK, width=5)
        d.ellipse([ex - 8 * s, ey - 66 * s, ex + 8 * s, ey - 50 * s],
                  fill=R["glow"], outline=INK, width=4)
    d.rounded_rectangle(head, int(64 * s), fill=R["armor"], outline=INK,
                        width=9)
    d.rounded_rectangle([head[2] - w * s * 0.1, head[1], head[2], head[3]],
                        int(40 * s), fill=R["shade"])
    d.rounded_rectangle(head, int(64 * s), outline=INK, width=9)
    d.rectangle([head[0] + 14 * s, head[1] + 16 * s, head[2] - 14 * s,
                 head[1] + 44 * s], fill=R["accent"])
    visor = [cx - w * s * 0.155, top + h * s * 0.075, cx + w * s * 0.155,
             top + h * s * 0.175]
    d.rounded_rectangle(visor, int(34 * s), fill=(24, 34, 58), outline=INK,
                        width=7)
    blink = (t % 3.2) > 3.05
    for side in (-1, 1):
        ex = cx + side * w * s * 0.075
        ey = (visor[1] + visor[3]) / 2
        if blink or pose == "hero":
            d.arc([ex - 26 * s, ey - 16 * s, ex + 26 * s, ey + 20 * s],
                  200, 340, fill=R["glow"], width=10)
        else:
            d.ellipse([ex - 22 * s, ey - 26 * s, ex + 22 * s, ey + 26 * s],
                      fill=R["glow"])
            d.ellipse([ex - 8 * s, ey - 16 * s, ex + 4 * s, ey - 4 * s],
                      fill=(255, 255, 255))
    d.arc([cx - 30 * s, top + h * s * 0.17, cx + 30 * s, top + h * s * 0.225],
          15, 165, fill=R["dark"], width=7)
    out = _down(img, w, h, seed=17)
    _CACHE[key] = out
    return out


def draw_hamster_pilot(size=220, wink=False, sunglasses=False):
    """Criceto pilota originale: casco, sciarpa, guance, wink/occhiali."""
    key = ("hamster", size, wink, sunglasses)
    if key in _CACHE:
        return _CACHE[key]
    w = h = size
    img = _canvas(w, h)
    d = ImageDraw.Draw(img, "RGBA")
    s = SS
    cx, cy = w * s / 2, h * s * 0.52
    fur, cream = (245, 176, 96), (255, 240, 214)
    for side in (-1, 1):  # orecchie
        ex = cx + side * w * s * 0.3
        d.ellipse([ex - w * s * 0.13, cy - h * s * 0.42,
                   ex + w * s * 0.13, cy - h * s * 0.16],
                  fill=fur, outline=INK, width=7)
        d.ellipse([ex - w * s * 0.07, cy - h * s * 0.36,
                   ex + w * s * 0.07, cy - h * s * 0.22],
                  fill=(255, 170, 190))
    _shade_ellipse(d, [cx - w * s * 0.38, cy - h * s * 0.36,
                       cx + w * s * 0.38, cy + h * s * 0.38],
                   fur, (222, 142, 66), (255, 226, 180))
    d.ellipse([cx - w * s * 0.26, cy - h * s * 0.02, cx + w * s * 0.26,
               cy + h * s * 0.36], fill=cream)
    for side in (-1, 1):  # guance glow
        gx = cx + side * w * s * 0.27
        d.ellipse([gx - w * s * 0.09, cy + h * s * 0.08, gx + w * s * 0.09,
                   cy + h * s * 0.2], fill=(255, 150, 150, 200))
    if sunglasses:
        d.rounded_rectangle([cx - w * s * 0.34, cy - h * s * 0.16,
                             cx + w * s * 0.34, cy + h * s * 0.02],
                            int(w * s * 0.06), fill=(26, 30, 48), outline=INK,
                            width=6)
        d.polygon([(cx - w * s * 0.26, cy - h * s * 0.02),
                   (cx - w * s * 0.08, cy - h * s * 0.14),
                   (cx + w * s * 0.02, cy - h * s * 0.14),
                   (cx - w * s * 0.16, cy - h * s * 0.02)],
                  fill=(255, 255, 255, 170))
    else:
        for side in (-1, 1):
            ex = cx + side * w * s * 0.16
            ey = cy - h * s * 0.08
            if wink and side > 0:
                d.arc([ex - w * s * 0.07, ey - h * s * 0.04,
                       ex + w * s * 0.07, ey + h * s * 0.05], 200, 340,
                      fill=(40, 26, 20), width=8)
            else:
                d.ellipse([ex - w * s * 0.065, ey - h * s * 0.085,
                           ex + w * s * 0.065, ey + h * s * 0.085],
                          fill=(40, 26, 20))
                d.ellipse([ex - w * s * 0.03, ey - h * s * 0.055,
                           ex + w * s * 0.005, ey - h * s * 0.02],
                          fill=(255, 255, 255))
    d.ellipse([cx - w * s * 0.035, cy + h * s * 0.05, cx + w * s * 0.035,
               cy + h * s * 0.11], fill=(240, 110, 130), outline=INK, width=4)
    d.arc([cx - w * s * 0.11, cy + h * s * 0.08, cx + w * s * 0.11,
           cy + h * s * 0.22], 15, 165, fill=(120, 60, 40), width=7)
    d.rounded_rectangle([cx - w * s * 0.045, cy + h * s * 0.16,
                         cx + w * s * 0.045, cy + h * s * 0.24],
                        int(w * s * 0.02), fill=(255, 255, 255), outline=INK,
                        width=4)
    # casco pilota: fascia + cuffie + microfono
    d.arc([cx - w * s * 0.4, cy - h * s * 0.44, cx + w * s * 0.4,
           cy + h * s * 0.3], 180, 360, fill=(248, 250, 255), width=int(w * s * 0.09))
    d.arc([cx - w * s * 0.4, cy - h * s * 0.44, cx + w * s * 0.4,
           cy + h * s * 0.3], 180, 360, fill=INK, width=5)
    for side in (-1, 1):
        ex = cx + side * w * s * 0.39
        d.ellipse([ex - w * s * 0.075, cy - h * s * 0.1, ex + w * s * 0.075,
                   cy + h * s * 0.08], fill=(255, 150, 55), outline=INK,
                  width=6)
        d.ellipse([ex - w * s * 0.03, cy - h * s * 0.045, ex + w * s * 0.03,
                   cy + h * s * 0.025], fill=(90, 240, 255))
    d.line([(cx + w * s * 0.39, cy + h * s * 0.06),
            (cx + w * s * 0.2, cy + h * s * 0.2)], fill=(52, 62, 92), width=7)
    d.ellipse([cx + w * s * 0.16, cy + h * s * 0.17, cx + w * s * 0.23,
               cy + h * s * 0.23], fill=(52, 62, 92))
    out = _down(img, w, h, seed=23)
    _CACHE[key] = out
    return out


def morph_pose(a, b, u):
    """Interpolazione pose: crossfade + warp scala/offset (onesto, non rig)."""
    u = max(0.0, min(1.0, u))
    if u <= 0:
        return a
    if u >= 1:
        return b
    w = max(a.size[0], b.size[0])
    h = max(a.size[1], b.size[1])

    def place(img, scale, alpha):
        nw, nh = int(img.size[0] * scale), int(img.size[1] * scale)
        spr = img.resize((nw, nh), Image.BILINEAR)
        if alpha < 1:
            spr.putalpha(spr.split()[3].point(lambda v: int(v * alpha)))
        canvas = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        canvas.alpha_composite(spr, ((w - nw) // 2, h - nh))
        return canvas

    base = place(a, 1 - 0.06 * u, 1 - u * 0.4)
    base.alpha_composite(place(b, 0.94 + 0.06 * u, u))
    return base


# --------------------------------------------------------------------- VFX
def dust_puff(size=300, u=0.5, seed=0):
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(seed)
    for i in range(26):
        a = rng.random() * math.pi * 2
        dist = u * size * rng.uniform(0.12, 0.44)
        x = size / 2 + math.cos(a) * dist
        y = size * 0.72 + math.sin(a) * dist * 0.32 - u * size * 0.16
        r = size * rng.uniform(0.05, 0.13) * (0.5 + u)
        alpha = int(190 * (1 - u * 0.75))
        d.ellipse([x - r, y - r * 0.72, x + r, y + r * 0.72],
                  fill=(238, 226, 205, alpha))
    return img.filter(ImageFilter.GaussianBlur(3))


def energy_beam(w=420, h=180, u=0.5):
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cy = h / 2
    for width, alpha in ((h * 0.62, 60), (h * 0.4, 120), (h * 0.2, 210)):
        d.polygon([(0, cy - width * 0.18), (w * u, cy - width / 2),
                   (w * u, cy + width / 2), (0, cy + width * 0.18)],
                  fill=(90, 230, 255, alpha))
    d.line([(0, cy), (w * u, cy)], fill=(255, 255, 255, 255), width=7)
    return img.filter(ImageFilter.GaussianBlur(2))


def cockpit_scene(w=720, h=1280, t=0.0, sunglasses=False):
    """Interno cockpit: sedile, schermi pattern, leve/pulsanti, pilota."""
    img = qf.vgradient(w, h, (44, 54, 92), (24, 28, 56)).convert("RGBA")
    d = ImageDraw.Draw(img, "RGBA")
    # finestrone con citta' sfocata
    d.rounded_rectangle([50, 60, w - 50, 470], 90, fill=(140, 205, 250),
                        outline=(200, 215, 235), width=16)
    for i, motif in enumerate(("tower", "candy-tree", "dome", "tower")):
        spr = pl.draw_motif(motif, 300, "citta", seed=i + 2,
                            frame=int(t * 2 + i) % 8)
        spr = spr.filter(ImageFilter.GaussianBlur(3))
        img.alpha_composite(spr, (30 + i * 165, 190 - (i % 2) * 60))
    ring = pl.draw_motif("plaza-ring", 260, "citta", seed=1,
                         frame=int(t * 3) % 8)
    img.alpha_composite(ring, (430, 80))
    # ritaglia tutto fuori dal finestrone
    mask = Image.new("L", (w, h), 0)
    md = ImageDraw.Draw(mask)
    md.rounded_rectangle([50, 60, w - 50, 470], 90, fill=255)
    md.rectangle([0, 470, w, h], fill=255)
    base = qf.vgradient(w, h, (44, 54, 92), (24, 28, 56)).convert("RGBA")
    img = Image.composite(img, base, mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([50, 60, w - 50, 470], 90, outline=(200, 215, 235),
                        width=16)
    # sedile pilota
    d.rounded_rectangle([150, 520, 570, 1160], 110, fill=(240, 105, 80),
                        outline=INK, width=10)
    d.rounded_rectangle([185, 555, 535, 1125], 90, fill=(255, 140, 105))
    d.rounded_rectangle([250, 500, 470, 640], 60, fill=(255, 170, 130),
                        outline=INK, width=8)
    # pilota criceto grande, in evidenza
    ham = draw_hamster_pilot(430, wink=not sunglasses,
                             sunglasses=sunglasses)
    bob = int(math.sin(t * 5) * 8)
    img.alpha_composite(ham, (145, 540 + bob))
    # tuta/corpo sotto la testa
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([235, 905 + bob, 485, 1130], 70,
                        fill=(248, 250, 255), outline=INK, width=9)
    d.ellipse([322, 950 + bob, 398, 1026 + bob], fill=(30, 215, 205),
              outline=INK, width=7)
    d.rectangle([235, 1040 + bob, 485, 1085 + bob], fill=(255, 150, 55))
    for side in (-1, 1):  # zampe sulle leve
        px = 360 + side * 165
        py = 1010 + bob + int(math.sin(t * 6 + side) * 10)
        d.line([(360 + side * 95, 960 + bob), (px, py)], fill=(245, 176, 96),
               width=52, joint="curve")
        d.ellipse([px - 42, py - 42, px + 42, py + 42], fill=(245, 176, 96),
                  outline=INK, width=7)
    # console: schermi, pulsanti, leve
    for i, x in enumerate((18, 492)):
        scr = pl.draw_motif("screen", 215, "citta", seed=i + 4,
                            frame=int(t * 4 + i * 3) % 8)
        img.alpha_composite(scr, (x, 600))
    d = ImageDraw.Draw(img, "RGBA")
    d.rounded_rectangle([40, 1080, w - 40, 1265], 46, fill=(64, 74, 108),
                        outline=INK, width=9)
    cols = [(240, 70, 60), (255, 210, 70), (90, 230, 160), (90, 200, 255),
            (255, 130, 200)]
    for i in range(10):
        x = 95 + i * 58
        glow = 255 if int(t * 4 + i) % 3 == 0 else 190
        d.ellipse([x - 19, 1112, x + 19, 1150], fill=cols[i % 5] + (glow,),
                  outline=INK, width=5)
    for i, x in enumerate((150, 570)):
        lev = pl.draw_motif("lever", 170, "citta", seed=i,
                            frame=int(t * 3 + i * 4) % 8)
        img.alpha_composite(lev, (x - 85, 1065))
    big = pl.draw_motif("cockpit", 190, "citta", seed=7,
                        frame=int(t * 4) % 8)
    img.alpha_composite(big, (265, 1085))
    return img


def qa():
    mon = draw_monster("roar", 0.3)
    rob = draw_robot("punch", 0.3)
    ham = draw_hamster_pilot(220, sunglasses=True)
    cock = cockpit_scene(t=1.0, sunglasses=True)
    morph = morph_pose(draw_monster("charge", 0.2), draw_monster("roar", 0.2),
                       0.5)
    return dict(ok=bool(mon.split()[3].getbbox() and rob.split()[3].getbbox()
                        and ham.split()[3].getbbox()
                        and cock.size == (720, 1280)
                        and morph.split()[3].getbbox()),
                monster=mon.size, robot=rob.size, cockpit=cock.size,
                patterns=pl.stats()["total"])
