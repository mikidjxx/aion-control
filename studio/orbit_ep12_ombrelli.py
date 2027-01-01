"""AION ORBIT Ep.12 — Pianeta Ombrelli (stagione 2, prova omni-reference).

Regia guidata dai meccanismi originali di omni_reference_25d: ReferencePack
con @tag (identita'/ambiente/prop/storyboard/motion/camera/audio), timeline
multi-shot una-azione-una-camera, ancore primo/ultimo frame, fisica concreta
(pioggia SOLO sotto gli ombrelli aperti, pioggia che risale nella cupola e
solleva il criceto-paracadute, ombrello-barca con galleggiamento), audio
multitrack stereo sincronizzato senza voci, clay/blockout di riferimento.

Gag: sul Pianeta Ombrelli piove solo sotto gli ombrelli aperti. L'astronauta
ne apre uno e si bagna da solo; il criceto (protagonista, sempre piu' grande)
apre il suo, la pioggia risale nella cupola e lo solleva come un paracadute,
poi naviga in un ombrello-barca, esita sul pulsante rosso del manico (ECU),
chiude tutto: pioggia finita, arcobaleno. Cliffhanger: mini ombrello aperto
clandestino sullo zaino, pioggia personale nel portale. 720x1280 60fps.
"""
from __future__ import annotations

import math
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import benchmark_finish_25d as bf
import cast3d_toon_25d as c3
import ltx_tech_25d as ltx
import omni_reference_25d as omni
import pattern_layout_25d as pl
import quality_finish_25d as qf
from painted_cast_25d import CAST

W, H, FPS, DUR = 720, 1280, 60, 20.0
THEME = "ombrelli"
PAL = pl.palette(THEME)
PRESS_T = 14.6
POPS = [0.6, 3.0, 6.0, 9.2, 12.0, PRESS_T, 17.4]
LANDINGS = [1.5, 4.4, 7.6, 10.6, 15.4, 18.4]

# ------------------------------------------------- reference pack + timeline
def build_pack():
    pack = omni.ReferencePack("omni-extended",
                              "AION ORBIT Ep.12 Pianeta Ombrelli")
    pack.add("image", "identity", "char/criceto",
             "criceto spaziale protagonista, sciarpa rosa, sempre piu' "
             "grande dell'astronauta",
             anchors=dict(palette=[[255, 205, 150], [240, 80, 110]],
                          traits=["sciarpa rosa", "guance grandi"]))
    pack.add("image", "identity", "char/astronauta",
             "astronauta tuta bianca, casco vetro, zaino azzurro, "
             "stivali rossi, pulsante teleport",
             anchors=dict(palette=[[245, 248, 255], [30, 155, 224],
                                   [230, 59, 59]],
                          traits=["casco vetro", "zaino azzurro"]))
    pack.add("image", "environment", "pattern/ombrelli/umbrella/mid",
             "pianeta di ombrelli-albero, plaza bagnata riflettente",
             anchors=dict(palette=[[255, 170, 90], [70, 210, 220]]))
    pack.add("image", "prop", "draw/prop-fx/umbrella-boat",
             "ombrello capovolto usato come barca")
    pack.add("image", "prop", "draw/prop-fx/parachute",
             "cupola ombrello-paracadute con funi")
    pack.add("image", "storyboard", "board/ep12-ombrelli",
             "beat: arrivo secco, pioggia sotto ombrello, paracadute, "
             "barca, esitazione ECU, arcobaleno, stowaway")
    pack.add("image", "style", "style/livello2-painted",
             "Livello 2+ cel shading dipinto, contorno pulito, niente testo")
    pack.add("video", "motion", "motion/rain-under-umbrella",
             "pioggia a colonna sotto la cupola, gocce che risalgono")
    pack.add("video", "camera", "camera/tracking+rack-focus",
             "tracking laterale, push-in ECU con rack focus")
    pack.add("audio", "audio", "audio/rain-sfx-plan",
             "pioggia/splash/pop sincronizzati, musica, niente voci")
    return pack


def build_timeline(pack):
    tl = omni.DirectorTimeline(pack, "omni-extended")
    tl.add(omni.Shot(0.0, 3.0, "arrivo teleport sul pianeta secco",
                     "push-in", "wide", ("criceto", "astronauta"),
                     "calm-after-rain", ("@Image1", "@Image2", "@Image3"),
                     "portale aperto, ombrelli chiusi",
                     "atterraggio asciutto, criceto saluta"))
    tl.add(omni.Shot(3.0, 6.0, "astronauta apre ombrello: piove solo su di lui",
                     "tracking-right", "medium", ("astronauta", "criceto"),
                     "rain-under-umbrella", ("@Image2", "@Video1"),
                     "ombrello chiuso in mano",
                     "colonna di pioggia sull'astronauta, criceto asciutto"))
    tl.add(omni.Shot(6.0, 9.2, "pioggia risale nella cupola: criceto paracadute",
                     "tracking-left", "wide", ("criceto", "astronauta"),
                     "parachute-lift", ("@Image1", "@Image5", "@Video1"),
                     "criceto a terra con ombrello gigante",
                     "criceto in volo sotto la cupola"))
    tl.add(omni.Shot(9.2, 12.0, "ombrelli-barca nella plaza allagata",
                     "dutch-chase", "medium", ("criceto", "astronauta"),
                     "umbrella-boat", ("@Image4", "@Video2"),
                     "scafo ombrello in acqua",
                     "criceto capitano, astronauta rema"))
    tl.add(omni.Shot(12.0, PRESS_T, "esitazione: zampa sul pulsante del manico",
                     "rack-focus", "ecu", ("criceto",),
                     "storm-gust", ("@Image1", "@Video2"),
                     "zampa tremante sopra il pulsante rosso",
                     "zampa che preme, pioggia che si ferma"))
    tl.add(omni.Shot(PRESS_T, 17.4, "chiude l'ombrello: arcobaleno e danza",
                     "pull-back", "wide", ("criceto", "astronauta"),
                     "calm-after-rain", ("@Image1", "@Image3"),
                     "ultima goccia sospesa",
                     "arcobaleno, ombrelli che si aprono a festa"))
    tl.add(omni.Shot(17.4, 20.0, "portale: mini ombrello clandestino sullo zaino",
                     "static-wide", "wide", ("astronauta", "criceto"),
                     "rain-under-umbrella", ("@Image2", "@Image1"),
                     "astronauta verso il portale asciutto",
                     "pioggia personale sullo zaino nel portale"))
    return tl


def build_audio():
    plan = omni.AudioPlan(DUR, voices_enabled=False)
    C = omni.AudioCue
    plan.add(C(0.2, "sfx", "sweep", 0.9, 300, 2000, 0.2, -0.3))
    for ev in POPS:
        plan.add(C(ev, "sfx", "pop", 0.16, 980, 260, 0.26,
                   -0.4 if ev < 10 else 0.4))
    for lt in LANDINGS:
        plan.add(C(lt, "sfx", "splash", 0.4, 900, 300, 0.22, 0.2))
    # pioggia a colonna: ambience stereo che segue la gag
    plan.add(C(3.0, "ambience", "rain", 3.0, 2400, 2400, 0.16, 0.55))
    plan.add(C(6.0, "ambience", "rain", 3.2, 2000, 2000, 0.13, -0.4))
    plan.add(C(9.2, "ambience", "rain", 2.8, 2600, 2600, 0.17, 0.0))
    plan.add(C(12.0, "ambience", "rain", 2.6, 3000, 3000, 0.15, 0.3))
    plan.add(C(17.6, "ambience", "rain", 2.2, 2400, 2400, 0.14, 0.5))
    for k in range(9):  # splash barca / pozzanghere
        plan.add(C(9.4 + k * 0.3, "sfx", "splash", 0.3, 800 + k * 60,
                   300, 0.15, -0.6 + k * 0.15))
    for k in range(5):  # battito esitazione ECU
        plan.add(C(12.2 + k * 0.5, "sfx", "heartbeat", 0.2, 180, 120,
                   0.3, 0.0))
        plan.add(C(12.45 + k * 0.5, "sfx", "chime", 0.3,
                   720 + k * 170, 780 + k * 170, 0.07, 0.35))
    plan.add(C(PRESS_T, "sfx", "sweep", 0.8, 1500, 110, 0.34, 0.0))
    for k, f in enumerate([739.99, 880.0, 1174.7, 1479.98, 1760.0]):
        plan.add(C(PRESS_T + 0.35 + k * 0.22, "sfx", "chime", 0.6,
                   f, f * 1.01, 0.15, -0.5 + k * 0.25))
    plan.add(C(19.0, "sfx", "sweep", 0.85, 2000, 280, 0.22, 0.3))
    return plan


PACK = build_pack()
TIMELINE = build_timeline(PACK)
AUDIO = build_audio()

# ------------------------------------------------------------------- sprite
_STRIPS, _SPR, _ROT, _GLOW = {}, {}, {}, {}


def strip(name):
    if name in _STRIPS:
        return _STRIPS[name]
    if name == "far":
        img = Image.new("RGBA", (2160, 820), (0, 0, 0, 0))
        for i in range(9):
            motif = ["umbrella", "storm-cloud", "mountain", "umbrella"][i % 4]
            spr = pl.draw_motif(motif, 470, THEME, seed=i, light="tramonto",
                                frame=i)
            pl.place(img, spr, 130 + i * 245, 610 - (i % 3) * 90,
                     rot=(i % 3 - 1) * 4, alpha=0.92)
        img = img.filter(ImageFilter.GaussianBlur(1.8))
    elif name == "mid":
        img = Image.new("RGBA", (2160, 740), (0, 0, 0, 0))
        motifs = ["arch", "umbrella", "pedestal", "rainbow", "umbrella",
                  "banner", "umbrella", "arch", "umbrella"]
        for i, motif in enumerate(motifs):
            spr = pl.draw_motif(motif, 390, THEME, seed=i + 3, frame=i)
            pl.place(img, spr, 120 + i * 245, 565 - (i % 2) * 55,
                     rot=(i % 3 - 1) * 4, scale=0.78, alpha=0.96)
    elif name == "ground":
        img = bf.material_texture("stone", 2160, 580, seed=12,
                                  base=(120, 165, 205))
        tint = Image.new("RGBA", (2160, 580), (40, 90, 160, 70))
        img.alpha_composite(tint, (0, 0))
        gd = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(31)
        for i in range(26):  # pozzanghere riflettenti nella plaza
            x, y = rng.random() * 2160, 170 + rng.random() * 380
            r = rng.uniform(55, 130)
            for dx in (-2160, 0, 2160):
                gd.ellipse([x + dx - r, y - r * 0.3, x + dx + r,
                            y + r * 0.3], fill=(150, 220, 255, 215),
                           outline=(240, 250, 255, 235), width=4)
                gd.ellipse([x + dx - r * 0.55, y - r * 0.16,
                            x + dx + r * 0.1, y + r * 0.05],
                           fill=(255, 255, 255, 120))
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, 580)] + [(x, 78 + math.sin(x / 240) * 30
                             + math.sin(x / 67) * 11)
                            for x in range(0, 2161, 60)] + [(2160, 580)]
        md.polygon(pts, fill=255)
        img.putalpha(mask)
        ImageDraw.Draw(img, "RGBA").line(pts[1:-1],
                                         fill=(255, 240, 220, 240), width=10)
    elif name == "fg":
        img = Image.new("RGBA", (2160, 640), (0, 0, 0, 0))
        for i in range(8):
            motif = ["umbrella", "raindrop", "puddle", "umbrella"][i % 4]
            spr = pl.draw_motif(motif, 540, THEME, seed=i + 9,
                                light="tramonto", frame=i)
            pl.place(img, spr, 80 + i * 285, 660 if i % 2 == 0 else 740,
                     rot=(i % 3 - 1) * 9, scale=0.8, alpha=0.88)
        img = img.filter(ImageFilter.GaussianBlur(6))
    elif name == "skyprops":
        img = Image.new("RGBA", (2160, 660), (0, 0, 0, 0))
        rng = np.random.default_rng(97)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(190):
            x, y = rng.random() * 2160, rng.random() * 580
            r = 1 + rng.random() * 3
            col = [(255, 255, 255), (255, 225, 170), (170, 220, 255)][i % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (205,))
        for i in range(10):
            motif = ["raindrop", "umbrella", "cloud", "star"][i % 4]
            spr = pl.draw_motif(motif, 118, THEME, seed=i, light="tramonto",
                                frame=i)
            pl.place(img, spr, 120 + i * 225, 140 + (i % 3) * 95,
                     rot=(i % 3 - 1) * 12, alpha=0.8)
    _STRIPS[name] = img
    return img


def blit_strip(img, name, y, offset):
    spr = strip(name)
    x = -int(offset % 720)
    img.alpha_composite(spr.crop((720 + x, 0, 1440 + x, spr.size[1])),
                        (0, y))


def sprite(name, pose, height):
    height = int(round(height / 20) * 20)
    key = (name, pose, height)
    if key not in _SPR:
        spr = c3.sprite3d(name, pose, height=height)
        if spr is None:
            expr = {"wave": 0, "run": 2, "wow": 1, "dance": 3}[pose]
            spr = CAST[name](3, expr, 1.0)
            spr = spr.resize((int(spr.size[0] * height / spr.size[1]),
                              height), Image.LANCZOS)
        _SPR[key] = spr
    return _SPR[key]


def paste_char(img, name, pose, cx, ground_y, height, squash=1.0,
               flip=False, shadow=True):
    spr = sprite(name, pose, height)
    if flip:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    if abs(squash - 1) > 0.01:
        q = round(squash, 2)
        key = (name, pose, height, q, flip)
        if key not in _SPR:
            _SPR[key] = spr.resize((spr.size[0], int(spr.size[1] * q)),
                                   Image.BILINEAR)
        spr = _SPR[key]
    if shadow:
        sh = Image.new("RGBA", (int(spr.size[0] * 0.95), 44), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([0, 4, sh.size[0], 40],
                                   fill=(20, 40, 90, 135))
        sh = sh.filter(ImageFilter.GaussianBlur(9))
        img.alpha_composite(sh, (int(cx - sh.size[0] / 2),
                                 int(ground_y - 22)))
    img.alpha_composite(spr, (int(cx - spr.size[0] / 2),
                              int(ground_y - spr.size[1])))
    return spr.size


def prop_rot(motif, size, angle, seed=0, theme=THEME):
    key = (motif, size, int(angle / 12) * 12, seed, theme)
    if key not in _ROT:
        spr = pl.draw_motif(motif, size, theme, seed=seed,
                            frame=int(abs(angle) / 45) % 8)
        _ROT[key] = spr.rotate(angle, resample=Image.BILINEAR, expand=True)
    return _ROT[key]


def place_prop(img, motif, size, cx, cy, angle=0.0, seed=0, alpha=1.0):
    spr = prop_rot(motif, size, angle, seed=seed)
    if alpha < 1.0:
        spr = spr.copy()
        spr.putalpha(spr.split()[3].point(lambda a: int(a * alpha)))
    img.alpha_composite(spr, (int(cx - spr.size[0] / 2),
                              int(cy - spr.size[1] / 2)))


# ------------------------------------------------------------- pioggia/fisica
def rain_column(img, cx, top_y, ground_y, half_w, t, intensity=1.0,
                upward=False, seed=0):
    """Colonna di pioggia SOLO sotto la cupola: streak + splash + gocce su."""
    if intensity <= 0.02:
        return
    d = ImageDraw.Draw(img, "RGBA")
    span = max(60.0, ground_y - top_y)
    n = int(62 * intensity)
    for i in range(n):
        x = cx + ((i * 67 + seed * 31) % 100 / 100 - 0.5) * 2 * half_w
        speed = 860 + (i % 5) * 170
        phase = ((t * speed + i * 173) % span)
        y = top_y + phase
        ln = 34 + (i % 3) * 14
        col = (165, 228, 255, int(205 * intensity))
        d.line([x, y, x - 7, y + ln], fill=col, width=4)
        if upward and i % 2 == 0:  # gocce che risalgono nella cupola
            uy = ground_y - ((t * 430 + i * 211) % span)
            d.ellipse([x - 5, uy - 8, x + 5, uy + 8],
                      fill=(190, 240, 255, int(220 * intensity)))
    for i in range(7):  # splash crown alla base, layout che cambia
        x = cx + ((i * 53 + seed * 17) % 100 / 100 - 0.5) * 2 * half_w
        ph = (t * 2.4 + i * 0.37) % 1.0
        r = 12 + ph * 42
        d.ellipse([x - r, ground_y - r * 0.32, x + r, ground_y + r * 0.32],
                  outline=(220, 245, 255, int(210 * (1 - ph) * intensity)),
                  width=4)
        if ph < 0.4:
            place_prop(img, "splash-crown", 92, x, ground_y - 26,
                       angle=math.sin(t * 9 + i) * 8, seed=i, alpha=0.9)


def scroll_speed(t):
    shot = TIMELINE.shot_at(t)
    wind = omni.physics(shot.physics).wind[0]
    base = {"wide": 350, "medium": 520, "closeup": 180, "ecu": 120}[shot.scale]
    if 9.2 <= t < 12.0:
        base = 1020          # inseguimento barca
    if 6.0 <= t < 9.2:
        base = 860           # volo paracadute
    return base + abs(wind) * 0.85


def scroll_at(t):
    total, prev = 0.0, 0.0
    edges = [s.t1 for s in TIMELINE.shots]
    for edge in edges:
        if t <= edge:
            return total + scroll_speed(prev + 0.01) * (t - prev)
        total += scroll_speed(prev + 0.01) * (edge - prev)
        prev = edge
    return total


def sky_colors(t):
    """Cielo: sole -> tempesta -> arcobaleno (layout luce che cambia)."""
    sunny = ((86, 168, 245), (255, 196, 150))
    storm = ((38, 48, 112), (110, 90, 150))
    clear = ((96, 190, 250), (255, 220, 180))
    if t < 9.2:
        u = max(0.0, (t - 6.0) / 3.2) * 0.45
        a, b = sunny, storm
    elif t < PRESS_T:
        u = min(1.0, (t - 9.2) / 2.0)
        a, b = sunny, storm
    else:
        u = min(1.0, (t - PRESS_T) / 1.2)
        a, b = storm, clear
    return tuple(tuple(int(a[i][j] + (b[i][j] - a[i][j]) * u)
                       for j in range(3)) for i in range(2))


def lerp(a, b, u):
    return a + (b - a) * u


def seg_u(t, t0, t1):
    return min(1.0, max(0.0, (t - t0) / (t1 - t0)))


# ------------------------------------------------------------------- frame
def render_frame(t):
    cam = TIMELINE.camera_at(t)
    shot = cam["shot"]
    phys = omni.physics(shot.physics)
    top, horizon = sky_colors(t)
    img = qf.vgradient(W, H, top, horizon).convert("RGBA")
    sc = scroll_at(t)
    blit_strip(img, "skyprops", 30, sc * 0.3 + t * 30)
    # pianeta-ombrello in cielo + arcobaleno dopo la chiusura
    place_prop(img, "umbrella", 300, 585 + math.sin(t * 0.7) * 16,
               215 + math.cos(t * 0.9) * 12, angle=math.sin(t) * 10, seed=5)
    if t > PRESS_T:
        u = min(1.0, (t - PRESS_T) / 0.9)
        place_prop(img, "rainbow", int(560 * u) + 60, 360, 405,
                   angle=math.sin(t * 1.3) * 2, seed=3, alpha=0.95)
    if 9.2 < t < PRESS_T + 0.4:  # nube tempesta che insegue
        cx = 430 + math.sin(t * 1.7) * 120
        place_prop(img, "storm-cloud", 430, cx, 300 + math.sin(t * 2.3) * 22,
                   angle=math.sin(t * 2) * 4, seed=2)
        rain_column(img, cx, 420, 1080, 150, t, intensity=0.55, seed=7)
    blit_strip(img, "far", 330, sc * 0.58)
    blit_strip(img, "mid", 500, sc * 0.98)
    blit_strip(img, "ground", 745, sc * 1.38)

    # ombrelli-albero che si aprono a festa dopo PRESS_T (pop layout)
    if t > PRESS_T:
        for i in range(6):
            x = 70 + i * 118 + math.sin(t * 3 + i) * 8
            pop = 1 + 0.16 * ltx.beat_accent(t) + 0.22 * math.sin(min(1.0, (t - PRESS_T - i * 0.12)
                                          / 0.5) * math.pi) \
                if t > PRESS_T + i * 0.12 else 1.0
            place_prop(img, "umbrella", int(190 * pop), x,
                       760 - (i % 2) * 46, angle=math.sin(t * 4 + i) * 9,
                       seed=i + 1)

    bounce = abs(math.sin(t * 10.8)) * 58
    # posizioni eroi per beat (interpolate, mai pop)
    if t < 3:
        ham_x, ham_y = 235 + math.sin(t * 2.1) * 60, 1135 - bounce
        ast_x, ast_y = 592 + math.sin(t * 1.9 + 2) * 40, 1115 - bounce * 0.8
    elif t < 6:
        ham_x, ham_y = 218 + math.sin(t * 2.4) * 62, 1135 - bounce
        ast_x, ast_y = 520 + math.sin(t * 1.7) * 46, 1115 - bounce * 0.55
    elif t < 9.2:  # volo paracadute: sale, attraversa, scende
        u = seg_u(t, 6.0, 9.2)
        ham_x = lerp(240, 470, u) + math.sin(t * 2.2) * 42
        ham_y = 1135 - math.sin(u * math.pi) * 232 - bounce * 0.3
        ast_x, ast_y = 300 + math.sin(t * 2.6) * 90, 1125 - bounce
    elif t < 12:  # barca: galleggiamento buoyancy + beccheggio
        bob = math.sin(t * 5.2) * 20 * phys.buoyancy
        ham_x, ham_y = 330 + math.sin(t * 1.8) * 56, 1065 + bob
        ast_x, ast_y = 592 + math.sin(t * 2.1) * 34, 1095 - bob * 0.7
    elif t < PRESS_T:
        ham_x, ham_y = 215 + math.sin(t * 1.4) * 22, 1135 - bounce * 0.35
        ast_x, ast_y = 560 + math.sin(t * 1.6) * 30, 1115 - bounce * 0.4
    else:
        ham_x, ham_y = 222 + math.sin(t * 2.1) * 52, 1135 - bounce
        ast_x = 548 + math.sin(t * 1.9 + 2) * 58
        if t > 17.4:  # verso il portale
            ast_x = lerp(ast_x, 505, seg_u(t, 17.4, 19.6))
        ast_y = 1115 - abs(math.sin(t * 8.3 + 1)) * 38

    # cameo per beat (background, max 2 protagonisti attivi)
    if 3.0 < t < 6.0:  # alieno con mini ombrello: pioggia personale
        ax = 96 + math.sin(t * 3) * 18
        paste_char(img, "alieno", "wow", ax, 1045, 400)
        place_prop(img, "umbrella", 300, ax + 26, 640,
                   angle=math.sin(t * 5) * 7, seed=6)
        rain_column(img, ax + 26, 700, 1045, 105, t, intensity=0.8, seed=3)
    if 6.0 < t < 9.2:  # robotino in barca sotto, carota arbitro
        paste_char(img, "robotino", "wave", 622, 1035, 400,
                   squash=1 + math.sin(t * 8) * 0.05)
        place_prop(img, "umbrella-boat", 340, 622, 960,
                   angle=math.sin(t * 5) * 5, seed=4)
        paste_char(img, "carota", "dance" if int(t * 3) % 2 else "wave",
                   96, 1128, 400)
    if 9.2 < t < 12.0:  # alieno insegue in barca, robotino rema dietro
        paste_char(img, "alieno", "run" if int(t * 4) % 2 else "wow",
                   104 + math.sin(t * 3.4) * 22, 1015, 390)
        place_prop(img, "umbrella-boat", 320, 104, 945,
                   angle=math.sin(t * 6) * 6, seed=8)
    if t >= PRESS_T:  # AION danza sotto l'arcobaleno
        paste_char(img, "aion", "dance" if int(t * 3) % 2 else "wave",
                   648, 1132, 450)

    # portale arrivo / ritorno
    if t < 2.2 or t > 17.6:
        u = t / 2.2 if t < 2.2 else (DUR - t) / 2.4
        portal = bf.portal_vortex(620, t * 1.7)
        portal.putalpha(portal.split()[3].point(
            lambda a: int(a * min(1.0, u * 1.6))))
        img.alpha_composite(portal, (50, 430))

    # ---- astronauta + suo ombrello (pioggia solo su di lui da 3s)
    ast_pose = ("wow" if t < 3 else "wow" if t < 6 else
                "run" if t < 9.2 else "run" if t < 12 else
                "wow" if t < PRESS_T else "dance")
    if 9.2 < t < 12 and int(t * 4) % 2:
        ast_pose = "dance"
    paste_char(img, "astronauta", ast_pose, ast_x, ast_y, 500,
               squash=1 + math.sin(t * 7.2 + 1) * 0.035)
    if 3.0 <= t < PRESS_T:
        open_u = min(1.0, (t - 3.0) / 0.45)
        size = int(430 * (0.25 + 0.75 * open_u))
        ux, uy = ast_x + 30, ast_y - 498
        place_prop(img, "umbrella", size, ux, uy,
                   angle=math.sin(t * 4.6) * 8, seed=1)
        rain_column(img, ux, uy + 60, ast_y + 6, size * 0.4, t,
                    intensity=open_u, upward=(t >= 6.0), seed=1)
    if 9.2 <= t < 12.0:  # scafo barca astronauta + remo carota
        place_prop(img, "umbrella-boat", 410, ast_x, ast_y - 108,
                   angle=math.sin(t * 5.2 + 1) * 5, seed=2)
        place_prop(img, "carota", 1, 0, -999) if False else None
        d = ImageDraw.Draw(img, "RGBA")
        rx = ast_x + 120 + math.sin(t * 6.4) * 36
        d.line([ast_x + 60, ast_y - 260, rx, ast_y - 40],
               fill=(160, 110, 60, 255), width=14)
        d.ellipse([rx - 26, ast_y - 70, rx + 26, ast_y - 6],
                  fill=(255, 140, 50, 255), outline=(60, 40, 30, 255),
                  width=4)
    if t > 17.4:  # stowaway: mini ombrello aperto sullo zaino
        ux, uy = ast_x + 118, ast_y - 520
        place_prop(img, "umbrella", 250, ux, uy,
                   angle=22 + math.sin(t * 6) * 8, seed=9)
        rain_column(img, ux, uy + 44, ast_y, 92, t, intensity=0.95, seed=9)

    # ---- CRICETO protagonista, sempre piu' grande dell'astronauta
    if t < 3:
        ham_pose = "wave"
    elif t < 6:
        ham_pose = "dance" if int(t * 5) % 2 else "wow"
    elif t < 9.2:
        ham_pose = "wow" if int(t * 3) % 2 else "dance"
    elif t < 12:
        ham_pose = "wave" if int(t * 3) % 2 else "dance"
    elif t < PRESS_T:
        ham_pose = "wow"
    else:
        ham_pose = "dance" if int(t * 3) % 2 else "wave"
    ham_h = 620 if t < 12 else 680
    # sciarpa analitica (vento dalla fisica dello shot, stateless)
    wind = phys.wind[0]
    pts = []
    for i in range(8):
        pts.append((ham_x + 105 + i * (13 + abs(wind) * 0.025)
                    + math.sin(t * 7 - i * 0.9) * 10 * (i / 7),
                    ham_y - ham_h * 0.4 + i * 24
                    + math.cos(t * 6 - i) * 9 * (i / 7)))
    glow_key = (ham_pose, ham_h)
    if glow_key not in _GLOW:
        matte, _ = ltx.alpha_matte(sprite("criceto", ham_pose, ham_h))
        g = Image.new("RGBA", matte.size, (255, 222, 150, 0))
        g.putalpha(matte.split()[3].point(lambda a: int(a * 0.42)))
        _GLOW[glow_key] = g.filter(ImageFilter.GaussianBlur(16))
    glow = _GLOW[glow_key]
    img.alpha_composite(glow, (int(ham_x - glow.size[0] / 2),
                               int(ham_y - glow.size[1])))
    paste_char(img, "criceto", ham_pose, ham_x, ham_y, ham_h,
               squash=1 + math.sin(t * 7.2) * 0.04
               + ltx.beat_accent(t) * 0.022,
               shadow=not (6.0 <= t < 9.2))
    d = ImageDraw.Draw(img, "RGBA")  # sciarpa sopra, svolazza nel vento
    for i in range(len(pts) - 1):
        col = (240, 80, 110) if i % 3 else (255, 150, 180)
        d.line([pts[i], pts[i + 1]], fill=col + (255,), width=30 - i * 3)
    if 6.0 <= t < 9.2:  # cupola paracadute + funi + pioggia che risale
        open_u = min(1.0, (t - 6.0) / 0.5)
        size = int(580 * (0.3 + 0.7 * open_u))
        ux, uy = ham_x, ham_y - ham_h - 58
        d = ImageDraw.Draw(img, "RGBA")
        for fx in (-0.44, -0.16, 0.16, 0.44):
            d.line([ux + fx * size, uy + size * 0.02, ham_x + fx * 230,
                    ham_y - ham_h * 0.62], fill=(50, 40, 70, 255), width=5)
        place_prop(img, "umbrella", size, ux, uy,
                   angle=math.sin(t * 2.6) * 7, seed=0)
        rain_column(img, ux, uy + 40, ham_y + 10, size * 0.42, t,
                    intensity=0.95, upward=True, seed=5)
        # ombra a terra lontana = altezza leggibile
        sh = Image.new("RGBA", (300, 52), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([0, 4, 300, 48], fill=(20, 40, 90, 90))
        img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(10)),
                            (int(ham_x - 150), 1120))
    if 9.2 <= t < 12.0:  # barca capitano + bandiera + onde
        place_prop(img, "umbrella-boat", 530, ham_x - 152, ham_y - 128,
                   angle=math.sin(t * 5.2) * 5, seed=3)
        for i in range(6):
            x = (i * 173 - t * 620) % 860 - 70
            place_prop(img, "wave", 210, x, 1165 + (i % 2) * 44,
                       angle=math.sin(t * 6 + i) * 6, seed=i, alpha=0.92)
    if t > 15.4:  # corona ombrello dopo l'arcobaleno
        place_prop(img, "umbrella", 165, ham_x,
                   ham_y - ham_h - 92 + math.sin(t * 5) * 10,
                   angle=math.sin(t * 5) * 12, seed=8)

    # props volanti: gocce/ombrellini nel vento (layout che cambia)
    for i in range(17):
        motif = ["raindrop", "umbrella", "wind-swirl", "raindrop"][i % 4]
        sx = (i * 173 + t * (380 + (i % 4) * 180) + wind * t * 0.55) % 880 - 80
        sy = 220 + (i * 97) % 640 + math.sin(t * 4.2 + i) * 48
        place_prop(img, motif, 62 + (i % 3) * 20, sx, sy,
                   angle=t * (140 + i * 23) + i * 40, seed=i, alpha=0.82)

    # particelle goccia + speed lines inseguimento
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(92):
        x = (i * 149 + t * (520 + (i % 5) * 200)) % 780 - 30
        y = (i * 211 + t * (420 + (i % 3) * 180)) % 1280
        r = 2 + (i % 3) * 2
        col = [(190, 240, 255), (255, 235, 170), (255, 170, 200)][i % 3]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (215,))
        d.line([x, y, x - 6, y + 22], fill=(170, 230, 255, 150), width=3)
    if 9.2 < t < 12.0 or 6.0 < t < 9.2:
        for i in range(8):
            y = 180 + i * 128 + math.sin(t * 13 + i) * 14
            x = (i * 211 - t * 1020) % 900 - 90
            d.line([x, y, x + 130, y], fill=(255, 255, 255, 120), width=5)
    for lt in LANDINGS:
        if 0 <= t - lt < 0.45:
            burst = bf.contact_burst(380, (t - lt) / 0.45,
                                     color=(170, 230, 255), seed=int(lt * 10))
            img.alpha_composite(burst, (int(ham_x - 190), int(ham_y - 200)))
    if PRESS_T <= t < PRESS_T + 0.8:
        burst = bf.contact_burst(720, (t - PRESS_T) / 0.8,
                                 color=(255, 220, 160), seed=99)
        img.alpha_composite(burst, (0, 330))

    blit_strip(img, "fg", 900, sc * 2.05)

    # ECU esitazione: pulsante sul manico + zampa tremante + rack/push
    if 12.0 < t < PRESS_T + 0.35:
        u = min(1.0, (t - 12.0) / (PRESS_T - 12.0))
        ped = pl.draw_motif("pedestal", 430, THEME, seed=2, frame=1)
        img.alpha_composite(ped, (395, 760))
        place_prop(img, "umbrella", 380, 612, 640,
                   angle=math.sin(t * 3.4) * 5, seed=7)
        rain_column(img, 612, 720, 1120, 140, t, intensity=0.9, seed=11)
        btn = pl.draw_motif("button", 340, THEME, seed=1,
                            frame=int(t * 3) % 8)
        img.alpha_composite(btn, (442, 668))
        hand = bf.hand_pose("hesitate" if t < PRESS_T else "press", 330,
                            owner="criceto", phase=t * 1.4)
        hx = 468 + math.sin(t * 17) * (7 - u * 5)
        hy = 560 + u * 92
        img.alpha_composite(hand, (int(hx), int(hy)))
        img = bf.held_push_in(img, u, focal=(0.66, 0.62),
                              zoom_from=1.0, zoom_to=1.42)
        img = bf.rack_focus(img, focus=(0.66, 0.6), radius=0.36, blur=8)

    # camera dalla timeline: zoom/pan dello shot (una mossa per shot)
    zoom = cam["zoom"] * (1.0 + 0.022 * math.sin(t * 3.1))
    for pop in POPS:  # zoom punch ai cambi beat
        if 0 <= t - pop < 0.22:
            zoom *= 1 + 0.15 * (1 - (t - pop) / 0.22)
    if abs(zoom - 1.0) > 0.01 or abs(cam["pan"]) > 0.01:
        big = img.resize((int(W * zoom), int(H * zoom)), Image.BILINEAR)
        cx = (big.size[0] - W) // 2 + int(cam["pan"] * W * 0.45)
        cy = (big.size[1] - H) // 2
        cx = min(max(cx, 0), big.size[0] - W)
        cy = min(max(cy, 0), big.size[1] - H)
        img = big.crop((cx, cy, cx + W, cy + H))
    if 9.2 < t < 12.0:
        img = img.rotate(2.6 * math.sin(t * 2.1), resample=Image.BILINEAR,
                         fillcolor=top + (255,))
    return ltx.finishing_chain(qf.photographic_finish(img, t=t))


# ---------------------------------------------------------------- clay/board
def clay_sheet():
    actors = {
        TIMELINE.shots[0].action: [
            dict(x=0.35, y=0.88, size=0.48, shade=205),
            dict(x=0.76, y=0.87, size=0.39, shade=225)],
        TIMELINE.shots[2].action: [
            dict(x=0.5, y=0.55, size=0.48, shade=205, prop="umbrella"),
            dict(x=0.42, y=0.88, size=0.39, shade=225)],
        TIMELINE.shots[3].action: [
            dict(x=0.46, y=0.83, size=0.48, shade=205),
            dict(x=0.82, y=0.86, size=0.39, shade=225)],
        TIMELINE.shots[4].action: [
            dict(x=0.35, y=0.88, size=0.53, shade=205, prop="umbrella")],
    }
    spec = omni.blockout_spec(TIMELINE, actors)
    sheet = Image.new("RGB", (4 * 360, 640), (148, 150, 158))
    picks = [spec[0], spec[2], spec[3], spec[4]]
    for i, s in enumerate(picks):
        sheet.paste(omni.render_clay_frame(s), (i * 360, 0))
    return sheet, spec


# ------------------------------------------------------------------- render
def _render_chunk(args):
    i0, i1, seg_path = args
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p", seg_path],
        stdin=subprocess.PIPE)
    prev, diffs = None, []
    for i in range(i0, i1):
        img = render_frame(i / FPS)
        arr = np.asarray(img)
        small = arr[::4, ::4].astype(np.float32)
        if prev is not None:
            diffs.append(float(np.abs(small - prev).mean()))
        prev = small
        proc.stdin.write(arr.tobytes())
    proc.stdin.close()
    proc.wait()
    return seg_path, diffs


def render(out_mp4, workers=3):
    tmp = "/tmp/ep12ombrelli"
    os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    bounds = [round(i * frames / workers) for i in range(workers + 1)]
    jobs = [(bounds[i], bounds[i + 1], f"{tmp}/seg{i}.mp4")
            for i in range(workers)]
    if workers > 1:
        import multiprocessing as mp
        with mp.Pool(workers) as pool:
            results = pool.map(_render_chunk, jobs)
    else:
        results = [_render_chunk(j) for j in jobs]
    diffs = [d for _, ds in results for d in ds]
    with open(f"{tmp}/concat.txt", "w") as f:
        for seg, _ in results:
            f.write(f"file '{seg}'\n")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat",
                    "-safe", "0", "-i", f"{tmp}/concat.txt", "-c", "copy",
                    f"{tmp}/video.mp4"], check=True)
    AUDIO.synth_stereo(f"{tmp}/audio.wav",
                       music_notes=[659.25, 783.99, 987.77, 1174.7,
                                    987.77, 880.0, 1046.5, 783.99],
                       bpm=152, seed=12)
    subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4",
         "-i", f"{tmp}/audio.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out_mp4],
        check=True)
    dyn = float(np.mean(diffs) * FPS)
    frozen = float(np.mean(np.array(diffs) < 0.35) * 100)
    print(f"dinamismo {dyn:.0f}/s frozen {frozen:.2f}%")
    return dyn, frozen


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [0.9, 2.6, 4.6, 7.4, 8.4, 10.6, 13.2, 14.3, 15.8, 19.4]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), PAL["sky"])
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep12-stills.png"
        sheet.save(out)
        print("stills", out)
    elif len(sys.argv) > 1 and sys.argv[1] == "package":
        outdir = sys.argv[2]
        print(omni.export_manual_package(
            PACK, TIMELINE, outdir, audio=AUDIO,
            style_note="AION ORBIT Ep.12 Umbrella Planet, Level 2+ painted "
                       "cel shading, hamster hero bigger than astronaut, "
                       "no voices, no text, 9:16"))
        print(omni.qa_pack(PACK, TIMELINE, AUDIO)["ok"],
              AUDIO.sync_report(TIMELINE))
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep12-pianeta-ombrelli.mp4")
        dyn, frozen = render(out)
        render_frame(7.6).save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
