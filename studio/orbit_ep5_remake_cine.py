"""AION ORBIT Ep.5 remake — Pianeta Lumache Turbo, toolkit fotografico.

Dinamismo prima di tutto: azioni continue, camera viva (crash zoom, whip,
tracking, orbit, dutch, shake), beat editing, speed lines, smear, impact
frame, particelle. Personaggi Livello 2 cel shading, 60fps, niente voci.
Render PIL 540x960 -> upscale 720x1280, audio sintetizzato musica+SFX.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import photography_25d as ph

W, H, FPS, DUR = 540, 960, 60, 18.0
INK = (26, 18, 44)
PAL = dict(pink=(255, 92, 168), violet=(124, 77, 255), sun=(255, 205, 40),
           azure=(64, 196, 255), teal=(38, 214, 190), orange=(255, 140, 40))

def lerp(a, b, u): return a + (b - a) * u
def clamp01(u): return max(0.0, min(1.0, u))
def smooth(u): u = clamp01(u); return u * u * (3 - 2 * u)
def bounce(u): return abs(math.sin(u * math.pi))

# ------------------------------------------------------------- personaggi
def astronaut(d, x, y, s, t, run=0.0, squash=0.0, smear=0.0, flip=1):
    """Astronauta Livello 2: forme tonde, 4 toni cel, contorno pulito."""
    sx, sy = s * (1 + squash + smear), s * (1 - squash * 0.7)
    leg = math.sin(t * 16) * 0.34 * run
    for side, ph_ in ((-1, leg), (1, -leg)):  # gambe a tubo
        fx, fy = x + side * 0.16 * sx + ph_ * sx * flip, y + 0.52 * sy
        d.line([x + side * 0.12 * sx, y + 0.22 * sy, fx, fy], fill=INK, width=int(0.17 * s))
        d.line([x + side * 0.12 * sx, y + 0.22 * sy, fx, fy], fill=(240, 244, 255), width=int(0.11 * s))
        d.ellipse([fx - 0.13 * s, fy - 0.05 * s, fx + 0.16 * s, fy + 0.06 * s], fill=PAL["pink"], outline=INK, width=3)
    arm = math.sin(t * 16 + math.pi) * 0.4 * run
    for side, ph_ in ((-1, -arm), (1, arm)):  # braccia
        hx, hy = x + side * 0.42 * sx + ph_ * sx * flip, y + 0.08 * sy - abs(ph_) * 0.2 * s
        d.line([x + side * 0.24 * sx, y - 0.18 * sy, hx, hy], fill=INK, width=int(0.15 * s))
        d.line([x + side * 0.24 * sx, y - 0.18 * sy, hx, hy], fill=(240, 244, 255), width=int(0.09 * s))
        d.ellipse([hx - 0.1 * s, hy - 0.1 * s, hx + 0.1 * s, hy + 0.1 * s], fill=(255, 255, 255), outline=INK, width=3)
    # zaino + corpo 4 toni
    d.rounded_rectangle([x - 0.34 * sx, y - 0.34 * sy, x - 0.05 * sx, y + 0.3 * sy], 14, fill=PAL["azure"], outline=INK, width=4)
    d.ellipse([x - 0.3 * sx, y - 0.42 * sy, x + 0.3 * sx, y + 0.34 * sy], fill=(248, 250, 255), outline=INK, width=5)
    d.pieslice([x - 0.3 * sx, y - 0.42 * sy, x + 0.3 * sx, y + 0.34 * sy], 40, 150, fill=(205, 218, 245))
    d.pieslice([x - 0.3 * sx, y - 0.42 * sy, x + 0.3 * sx, y + 0.34 * sy], 200, 320, fill=(255, 255, 255))
    d.rounded_rectangle([x - 0.16 * sx, y - 0.08 * sy, x + 0.16 * sx, y + 0.16 * sy], 10, fill=PAL["violet"], outline=INK, width=3)
    for i, c in enumerate([PAL["pink"], PAL["sun"], PAL["teal"]]):
        cx = x + (i - 1) * 0.1 * sx
        d.ellipse([cx - 0.035 * s, y - 0.02 * s, cx + 0.035 * s, y + 0.05 * s], fill=c, outline=INK, width=2)
    # casco vetro + faccia espressiva
    hy = y - 0.72 * sy
    d.ellipse([x - 0.34 * sx, hy - 0.34 * sy, x + 0.34 * sx, hy + 0.34 * sy], fill=(255, 214, 170), outline=INK, width=5)
    d.pieslice([x - 0.34 * sx, hy - 0.40 * sy, x + 0.34 * sx, hy + 0.05 * sy], 180, 360, fill=(70, 50, 40))
    for side in (-1, 1):
        ex = x + side * 0.13 * sx + 0.03 * s * flip
        d.ellipse([ex - 0.075 * s, hy - 0.1 * s, ex + 0.075 * s, hy + 0.08 * s], fill=(255, 255, 255), outline=INK, width=3)
        d.ellipse([ex - 0.028 * s, hy - 0.035 * s, ex + 0.028 * s, hy + 0.035 * s], fill=INK)
        d.ellipse([ex - 0.012 * s, hy - 0.04 * s, ex + 0.02 * s, hy - 0.005 * s], fill=(255, 255, 255))
    d.arc([x - 0.12 * sx, hy + 0.02 * sy, x + 0.12 * sx, hy + 0.24 * sy], 15, 165, fill=INK, width=4)
    d.ellipse([x - 0.34 * sx, hy - 0.36 * sy, x + 0.34 * sx, hy + 0.36 * sy], outline=(170, 230, 255), width=7)
    d.arc([x - 0.3 * sx, hy - 0.32 * sy, x + 0.1 * sx, hy + 0.05 * sy], 170, 290, fill=(255, 255, 255), width=6)
    # antenna con pallina rimbalzante
    ax = x + 0.24 * sx + math.sin(t * 9) * 0.05 * s
    d.line([x + 0.2 * sx, hy - 0.3 * sy, ax, hy - 0.52 * sy], fill=INK, width=4)
    d.ellipse([ax - 0.06 * s, hy - 0.58 * sy, ax + 0.06 * s, hy - 0.46 * sy], fill=PAL["sun"], outline=INK, width=3)

def snail(d, x, y, s, t, speed=1.0, flip=1):
    """Lumaca turbo con casco, guscio a spirale, scia."""
    wob = math.sin(t * 22 * speed) * 0.03 * s
    d.ellipse([x - 0.55 * s, y + 0.18 * s + wob, x + 0.55 * s, y + 0.42 * s], fill=(120, 235, 190), outline=INK, width=5)
    d.pieslice([x - 0.55 * s, y + 0.18 * s, x + 0.55 * s, y + 0.42 * s], 0, 180, fill=(70, 200, 150))
    shx, shy = x - 0.18 * s * flip, y - 0.12 * s + wob
    for r, c in [(0.42, PAL["pink"]), (0.32, PAL["violet"]), (0.22, PAL["sun"]), (0.12, PAL["azure"])]:
        d.ellipse([shx - r * s, shy - r * s, shx + r * s, shy + r * s], fill=c, outline=INK, width=4)
    hx = x + 0.42 * s * flip
    d.line([hx, y + 0.2 * s, hx + 0.08 * s * flip, y - 0.28 * s], fill=INK, width=int(0.16 * s))
    d.line([hx, y + 0.2 * s, hx + 0.08 * s * flip, y - 0.28 * s], fill=(120, 235, 190), width=int(0.1 * s))
    for side in (-1, 1):  # antenne occhi
        ex = hx + (0.08 + side * 0.09) * s * flip
        d.line([hx + 0.08 * s * flip, y - 0.28 * s, ex, y - 0.52 * s], fill=INK, width=4)
        d.ellipse([ex - 0.07 * s, y - 0.62 * s, ex + 0.07 * s, y - 0.48 * s], fill=(255, 255, 255), outline=INK, width=3)
        d.ellipse([ex - 0.03 * s, y - 0.58 * s, ex + 0.03 * s, y - 0.52 * s], fill=INK)
    d.pieslice([hx - 0.24 * s, y - 0.52 * s, hx + 0.3 * s, y - 0.02 * s], 180, 360, fill=PAL["sun"], outline=INK, width=4)
    d.rectangle([hx - 0.24 * s, y - 0.3 * s, hx + 0.3 * s, y - 0.22 * s], fill=PAL["pink"], outline=INK, width=3)
    d.arc([hx - 0.02 * s, y - 0.24 * s, hx + 0.2 * s, y - 0.02 * s], 10, 160, fill=INK, width=4)
    for i in range(3):  # fiamme turbo
        fx = x - (0.6 + i * 0.16) * s * flip
        fl = (0.22 + 0.14 * math.sin(t * 40 + i * 2)) * s
        d.polygon([(fx, y + 0.22 * s), (fx - fl * flip, y + 0.32 * s), (fx, y + 0.42 * s)],
                  fill=[PAL["azure"], PAL["sun"], PAL["orange"]][i], outline=INK)

def carrot(d, x, y, s, t):
    bob = math.sin(t * 10) * 0.06 * s
    for a in (-0.5, 0, 0.5):
        d.line([x, y - 0.3 * s + bob, x + math.sin(a + math.sin(t * 6) * 0.2) * 0.3 * s, y - 0.75 * s + bob],
               fill=(46, 190, 90), width=int(0.11 * s))
    d.polygon([(x - 0.3 * s, y - 0.32 * s + bob), (x + 0.3 * s, y - 0.32 * s + bob), (x, y + 0.62 * s + bob)],
              fill=(255, 140, 40), outline=INK)
    d.polygon([(x - 0.3 * s, y - 0.32 * s + bob), (x - 0.02 * s, y - 0.32 * s + bob), (x, y + 0.62 * s + bob)],
              fill=(255, 175, 85))
    for side in (-1, 1):
        ex = x + side * 0.12 * s
        d.ellipse([ex - 0.07 * s, y - 0.2 * s + bob, ex + 0.07 * s, y - 0.02 * s + bob], fill=(255, 255, 255), outline=INK, width=3)
        d.ellipse([ex - 0.03 * s, y - 0.15 * s + bob, ex + 0.03 * s, y - 0.06 * s + bob], fill=INK)
    d.arc([x - 0.1 * s, y - 0.05 * s + bob, x + 0.1 * s, y + 0.14 * s + bob], 15, 165, fill=INK, width=4)

# ------------------------------------------------------------- ambiente
def background(t, scroll, hue_shift=0):
    img = Image.new("RGB", (W, H), (38, 30, 92))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(28):  # cielo a bande + nebulosa in movimento
        c = (38 + i * 2, 30 + i, 92 + i * 3)
        d.rectangle([0, i * H // 28, W, (i + 1) * H // 28], fill=c)
    rng = np.random.default_rng(42)
    for i in range(90):  # stelle parallasse
        sx = (rng.random() * W - scroll * (0.15 + 0.5 * rng.random())) % W
        sy = rng.random() * H * 0.62; r = 1 + rng.random() * 2.4
        tw = 160 + int(90 * math.sin(t * 5 + i))
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(tw, tw, 255, 220))
    px, py = W * 0.8 - (scroll * 0.08) % (W * 1.4), H * 0.16  # pianeta anelli
    d.ellipse([px - 62, py - 62, px + 62, py + 62], fill=(255, 150, 190), outline=INK, width=4)
    d.pieslice([px - 62, py - 62, px + 62, py + 62], 30, 170, fill=(215, 95, 160))
    d.ellipse([px - 105, py - 18, px + 105, py + 22], outline=PAL["sun"], width=9)
    for layer, (base, col, amp, par) in enumerate([  # montagne 3 piani
            (0.52, (86, 64, 170), 90, 0.25), (0.62, (64, 140, 190), 70, 0.5), (0.72, (46, 190, 160), 48, 0.85)]):
        pts = [(0, H)]
        for x in range(0, W + 40, 40):
            pts.append((x, H * base - abs(math.sin((x + scroll * par) * 0.012 + layer * 2)) * amp))
        pts.append((W, H)); d.polygon(pts, fill=col)
    # pista con strisce che scorrono veloce = dinamismo visivo
    d.rectangle([0, H * 0.78, W, H], fill=(52, 44, 110))
    for i in range(9):
        lx = (i * 90 - scroll * 2.6) % (W + 90) - 45
        d.polygon([(lx, H * 0.9), (lx + 52, H * 0.9), (lx + 30, H), (lx - 22, H)], fill=PAL["sun"])
    d.rectangle([0, H * 0.78, W, H * 0.795], fill=PAL["pink"])
    d.rectangle([0, H * 0.965, W, H], fill=PAL["azure"])
    for i in range(14):  # folla rimbalzante
        cx = (i * 64 - scroll * 1.4) % (W + 64) - 32
        cy = H * 0.755 - abs(math.sin(t * 9 + i * 1.3)) * 16
        c = [PAL["pink"], PAL["sun"], PAL["teal"], PAL["orange"]][i % 4]
        d.ellipse([cx - 15, cy - 15, cx + 15, cy + 15], fill=c, outline=INK, width=3)
        d.ellipse([cx - 6, cy - 5, cx - 1, cy], fill=INK); d.ellipse([cx + 2, cy - 5, cx + 7, cy], fill=INK)
    return img

def particles(d, t, seed=1, n=70, kind="confetti"):
    rng = np.random.default_rng(seed)
    for i in range(n):
        sp = 140 + rng.random() * 320
        x = (rng.random() * W - t * sp) % (W + 40) - 20
        y = (rng.random() * H + t * (60 + rng.random() * 160)) % H
        c = [PAL["pink"], PAL["sun"], PAL["azure"], PAL["teal"], (255, 255, 255)][i % 5]
        if kind == "confetti":
            d.rectangle([x, y, x + 9, y + 5], fill=c)
        else:
            d.ellipse([x, y, x + 6, y + 6], fill=c + (200,))

# ------------------------------------------------------------- scena
# beat: (t0,t1,rig,shot,lens,focus)
BEATS = [
    (0.0, 2.0, "crash_zoom", "WS", "wide14", 0.45),
    (2.0, 4.0, "whip_pan", "CU", "portrait50", 0.4),
    (4.0, 7.0, "tracking", "MS", "wide24", 0.55),
    (7.0, 10.0, "orbit", "WS", "wide14", 0.5),
    (10.0, 13.0, "dutch_push", "MS", "normal35", 0.45),
    (13.0, 15.5, "tracking", "CU", "tele85", 0.5),
    (15.5, 18.0, "crane", "WS", "wide24", 0.5),
]
CAM_PATH = [0.0]

def frame(t, prev=None):
    beat = next(b for b in BEATS if b[0] <= t < b[1] or t >= DUR - 0.01)
    t0, t1, rig, shot, lens_name, focus = beat
    u = clamp01((t - t0) / (t1 - t0))
    pose = ph.rig_pose(rig, t - t0, t1 - t0)
    scroll = t * 640 + (900 * smooth(u) if rig == "whip_pan" else 0)
    img = background(t, scroll)
    d = ImageDraw.Draw(img, "RGBA")
    ground = H * 0.86
    # posizioni azione continua per beat
    run, squash, smear = 1.0, 0.0, 0.0
    if t < 2:      # teleport: cade ruotando, atterraggio squash
        ax = lerp(W * 0.2, W * 0.42, smooth(u)); ay = lerp(H * 0.12, ground - 120, u * u)
        squash = 0.35 * math.exp(-((u - 0.92) * 9) ** 2); run = 0.3
        sx_, sy_ = W * 1.25, ground - 60
        for i in range(26):  # spirale teleport
            a = t * 14 + i * 0.55; r = 26 + i * 4.5
            d.ellipse([ax + math.cos(a) * r - 5, ay - 90 + math.sin(a) * r * 0.55 - 5,
                       ax + math.cos(a) * r + 5, ay - 90 + math.sin(a) * r * 0.55 + 5], fill=PAL["azure"] + (220,))
    elif t < 4:    # lumaca sfreccia davanti alla faccia (CU), smear
        ax, ay = W * 0.38, ground - 150; run = 0.15
        sx_ = lerp(W * 1.3, -W * 0.45, u); sy_ = ground - 70; smear = 0.0
    elif t < 7:    # gara tracking: sorpassi alternati
        ax = W * (0.42 + 0.2 * math.sin(t * 2.6)); ay = ground - 120 - abs(math.sin(t * 8)) * 26
        sx_ = W * (0.42 - 0.24 * math.sin(t * 2.6)); sy_ = ground - 58 - abs(math.cos(t * 7)) * 14
    elif t < 10:   # loop-de-loop entrambi
        a = (t - 7) / 3 * math.pi * 2
        ax = W * 0.5 + math.cos(a) * W * 0.3; ay = H * 0.52 + math.sin(a) * H * 0.2
        a2 = a - 0.85
        sx_ = W * 0.5 + math.cos(a2) * W * 0.3; sy_ = H * 0.52 + math.sin(a2) * H * 0.2 + 70
        d.ellipse([W * 0.2, H * 0.32, W * 0.8, H * 0.72], outline=PAL["sun"] + (200,), width=10)
    elif t < 13:   # inseguimento dutch, carota arbitro salta, polvere
        ax = W * (0.3 + 0.35 * bounce(u * 2)); ay = ground - 120 - abs(math.sin(t * 10)) * 40
        sx_ = W * (0.72 - 0.35 * bounce(u * 2 + 0.5)); sy_ = ground - 58
        carrot(d, W * 0.5, H * 0.34 - abs(math.sin(t * 6)) * 60, 90, t)
        particles(d, t, seed=5, n=46, kind="dust")
    elif t < 15.5: # fotofinish slow-mo poi burst
        slow = smooth(u)
        ax = lerp(W * 0.18, W * 0.52, slow); ay = ground - 125
        sx_ = lerp(W * 0.3, W * 0.56, slow ** 1.25); sy_ = ground - 60
        run = 0.45 + u
        d.rectangle([W * 0.58, H * 0.3, W * 0.58 + 14, ground + 30], fill=(255, 255, 255))
        for r in range(8):
            for c_ in range(2):
                if (r + c_) % 2 == 0:
                    d.rectangle([W * 0.58 + c_ * 7, H * 0.3 + r * 22, W * 0.58 + c_ * 7 + 7, H * 0.3 + r * 22 + 22], fill=INK)
    else:          # podio confetti, mini lumaca clandestina, teleport via
        ax, ay = W * 0.5, ground - 190 - abs(math.sin(t * 7)) * 30; run = 0.2
        sx_, sy_ = W * 0.78, ground - 58
        d.rectangle([W * 0.34, ground - 78, W * 0.66, ground + 26], fill=PAL["sun"], outline=INK, width=5)
        particles(d, t, seed=9, n=110)
        if t > 17.1:
            a = (t - 17.1) * 16
            for i in range(20):
                ang = a + i * 0.6; r = 20 + i * 5
                d.ellipse([ax + math.cos(ang) * r - 5, ay - 80 + math.sin(ang) * r * 0.6 - 5,
                           ax + math.cos(ang) * r + 5, ay - 80 + math.sin(ang) * r * 0.6 + 5], fill=PAL["pink"] + (230,))
    particles(d, t, seed=11, n=55)
    # ombre contatto, speed lines, personaggi grandi
    for (cx, cy, s) in [(ax, ground + 34, 120), (sx_, ground + 34, 95)]:
        d.ellipse([cx - s * 0.55, cy - 12, cx + s * 0.55, cy + 12], fill=(20, 14, 50, 120))
    astronaut(d, ax, ay, 185 if shot != "CU" else 250, t, run=run, squash=squash, smear=smear)
    snail(d, sx_, sy_ + 26, 175 if shot != "CU" else 235, t, speed=1.4)
    if t >= 15.5:  # mini lumaca sullo zaino
        snail(d, ax - 78, ay - 118, 52, t, speed=2.0)
    # camera: zoom/pan/rot/shake reali sul frame
    zoom = pose["zoom"] * ph.SHOT_SCALE[shot] / 1.35 * (1 + 0.07 * math.sin(t * 5.2))
    CAM_PATH[0] += abs(pose["x"]) + abs(pose["zoom"] - 1) * 0.4 + abs(pose["rot"]) * 0.02
    if zoom != 1.0 or pose["x"] or pose["y"] or pose["rot"] or pose["shake"]:
        rng = np.random.default_rng(int(t * FPS))
        shx = rng.normal(0, pose["shake"] * W); shy = rng.normal(0, pose["shake"] * H)
        cw, ch = int(W / zoom), int(H / zoom)
        cx = int(W / 2 + pose["x"] * W + shx); cy = int(H / 2 + pose["y"] * H + shy)
        box = (max(0, min(W - cw, cx - cw // 2)), max(0, min(H - ch, cy - ch // 2)))
        img = img.crop((box[0], box[1], box[0] + cw, box[1] + ch)).resize((W, H), Image.LANCZOS)
        if pose["rot"]:
            img = img.rotate(pose["rot"], resample=Image.BICUBIC, fillcolor=(38, 30, 92))
    # fotografia: DOF rack, film, flare, vignetta, CA, cartoon Livello2
    lens = ph.LENSES[lens_name]
    img = ph.dof_blur(img, focus=focus + 0.12 * math.sin(t * 1.7), strength=lens.dof_strength * 0.55)
    img = ph.cartoonize(img, "livello2_cel", seed=int(t * FPS))
    if 2 <= t < 15.5:
        img = Image.alpha_composite(img.convert("RGBA"),
              ph.speed_lines((W, H), sx_, sy_ - 40, n=26, seed=int(t * 12), alpha=130)).convert("RGB")
    img = ph.apply_film(img, "technicolor", exposure_ev=0.06 * math.sin(t * 2.2),
                        wb_k=5600 if t < 10 else 4600, seed=int(t * FPS))
    if t < 2 or t > 15.5:
        img = ph.lens_flare(img, 0.8, 0.16, 0.4)
    img = ph.vignette(img, lens.vignette)
    img = ph.chromatic_aberration(img, 1)
    if abs(t - 15.45) < 1 / FPS:  # impact frame fotofinish
        img = ph.impact_frame(img)
    if prev is not None:  # motion blur otturatore 180
        img = Image.blend(prev, img, 0.88)
    return img

def audio(path):
    sr = 44100; n = int(sr * DUR); t = np.arange(n) / sr
    bpm = 150; beat = t * bpm / 60
    notes = [523.25, 587.33, 659.25, 783.99, 880.0, 783.99, 659.25, 587.33]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx] * (1 + 0.5 * ((beat // 8) % 2))
    env = np.exp(-((beat * 2) % 1) * 4)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * env * 0.32
    bass_f = np.array([130.81, 98.0, 110.0, 146.83])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.3
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-(beat % 1) * 9) * 0.55
    rng = np.random.default_rng(3)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.08
    sig = mel + bass + kick + hat
    for when, f0, f1, dur, amp in [(0.4, 300, 1400, 0.7, 0.25), (2.6, 1800, 300, 0.5, 0.2),
                                    (8.5, 400, 1600, 1.2, 0.18), (15.45, 900, 2400, 0.35, 0.3),
                                    (16.2, 660, 1320, 0.8, 0.2), (17.4, 1400, 250, 0.55, 0.25)]:
        m = (t >= when) & (t < when + dur); u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / sr) * np.sin(u * np.pi) * amp
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())

def render(out_mp4):
    tmp = "/tmp/ep5cine"; os.makedirs(tmp, exist_ok=True)
    prev = None; frames = int(FPS * DUR)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-vf", "scale=720:1280:flags=lanczos,unsharp=5:5:0.6",
                             "-c:v", "libx264", "-preset", "medium", "-crf", "19",
                             "-pix_fmt", "yuv420p", f"{tmp}/video.mp4"], stdin=subprocess.PIPE)
    thumb = None
    for i in range(frames):
        img = frame(i / FPS, prev); prev = img
        if i == int(5.0 * FPS): thumb = img.copy()
        proc.stdin.write(np.asarray(img).tobytes())
    proc.stdin.close(); proc.wait()
    audio(f"{tmp}/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4", "-i", f"{tmp}/audio.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", out_mp4], check=True)
    return thumb

def comparison_sheet(path):
    base = frame(6.2)
    methods = [("Originale flat", lambda im: im),
               ("Livello2 cel 4 toni", lambda im: ph.cartoonize(im, "livello2_cel")),
               ("Cel + ink forte", lambda im: ph.cartoonize(im, "cel_ink_forte")),
               ("Fumetto retino", lambda im: ph.cartoonize(im, "fumetto_retino")),
               ("Incisione hatch", lambda im: ph.cartoonize(im, "incisione")),
               ("Poster pop", lambda im: ph.cartoonize(im, "poster_pop")),
               ("Flat + rim", lambda im: ph.cartoonize(im, "flat_rim")),
               ("Technicolor+grana", lambda im: ph.apply_film(ph.cartoonize(im, "livello2_cel"), "technicolor", seed=4)),
               ("Pellicola35 halation", lambda im: ph.apply_film(ph.cartoonize(im, "livello2_cel"), "pellicola35", seed=4))]
    cols, rows, tw, th = 3, 3, 360, 640
    sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (24, 18, 48))
    d = ImageDraw.Draw(sheet)
    for i, (name, fn) in enumerate(methods):
        x, y = (i % cols) * tw, (i // cols) * (th + 34)
        sheet.paste(fn(base.copy()).resize((tw, th)), (x, y + 34))
        d.text((x + 12, y + 10), name, fill=(255, 255, 255))
    sheet.save(path)
    return [m[0] for m in methods]

if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
        "~/workspace/your_files/aion-orbit-ep5-lumache-turbo-remake-cine.mp4")
    thumb = render(out)
    base = out.rsplit(".mp4", 1)[0]
    thumb.resize((720, 1280)).save(base + ".thumb.png")
    print("rendered", out, "camera_path", round(CAM_PATH[0], 1))
