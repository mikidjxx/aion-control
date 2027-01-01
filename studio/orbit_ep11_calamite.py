"""AION ORBIT Ep.11 — Pianeta Calamite (premiere stagione 2).

Integra tutto: cast 3D toon Blender ibrido (cast3d_toon_25d) + painted/
pattern-layout (38256 ricette, tema calamite) + spring capelli/sciarpa/
cravatta (spring_sim_25d) + benchmark mani/materiali/portale/rack focus/
push-in ECU + camera fotografica (dutch, zoom punch, DOF) + gate
dinamismo+acting. Gag: tutto il metallo si appiccica all'astronauta, il
criceto in bolla e' immune, esita sul pulsante magnetico, inverte la
polarita' e tutto vola via. 720x1280 nativo 60fps, niente voci/testo.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
import pattern_layout_25d as pl
import benchmark_finish_25d as bf
import cast3d_toon_25d as c3
import spring_sim_25d as spring
from painted_cast_25d import CAST

W, H, FPS, DUR = 720, 1280, 60, 20.0
THEME = "calamite"
PAL = pl.palette(THEME)
PRESS_T = 14.6
POPS = [0.6, 3.4, 6.2, 9.2, 12.0, 14.6, 17.4]
LANDINGS = [1.4, 4.6, 7.4, 10.4, 15.2, 18.2]

_STRIPS, _SPR, _ROT = {}, {}, {}
_CHAINS = {}
_LAST_T = [0.0]


def strip(name):
    if name in _STRIPS:
        return _STRIPS[name]
    if name == "far":
        img = Image.new("RGBA", (2160, 820), (0, 0, 0, 0))
        for i in range(9):
            motif = ["magnet", "mountain", "gear", "magnet"][i % 4]
            spr = pl.draw_motif(motif, 470, THEME, seed=i, light="notte",
                                frame=i)
            pl.place(img, spr, 130 + i * 245, 600 - (i % 3) * 85,
                     rot=(i % 3 - 1) * 4, alpha=0.92)
        img = img.filter(ImageFilter.GaussianBlur(1.8))
    elif name == "mid":
        img = Image.new("RGBA", (2160, 740), (0, 0, 0, 0))
        motifs = ["arch", "magnet", "pedestal", "gear", "banner", "magnet",
                  "arch", "clock", "magnet"]
        for i, motif in enumerate(motifs):
            spr = pl.draw_motif(motif, 390, THEME, seed=i + 3, frame=i)
            pl.place(img, spr, 120 + i * 245, 560 - (i % 2) * 55,
                     rot=(i % 3 - 1) * 4, scale=0.76, alpha=0.95)
    elif name == "ground":
        img = bf.material_texture("metal", 2160, 580, seed=7,
                                  base=(150, 160, 195))
        tint = Image.new("RGBA", (2160, 580), PAL["deep"] + (64,))
        img.alpha_composite(tint, (0, 0))
        gd = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(21)
        for i in range(30):  # piastre metalliche con rivetti
            x, y = rng.random() * 2160, 150 + rng.random() * 390
            r = rng.uniform(40, 95)
            for dx in (-2160, 0, 2160):
                gd.rounded_rectangle([x + dx - r, y - r * 0.34,
                                      x + dx + r, y + r * 0.34], int(r * 0.3),
                                     fill=(175, 185, 215, 235),
                                     outline=PAL["dark"] + (255,), width=5)
                for rx in (-0.8, 0.8):
                    gd.ellipse([x + dx + rx * r - 6, y - 6,
                                x + dx + rx * r + 6, y + 6],
                               fill=(240, 245, 255, 255))
        mask = Image.new("L", img.size, 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, 580)] + [(x, 78 + math.sin(x / 240) * 30
                             + math.sin(x / 67) * 11)
                            for x in range(0, 2161, 60)] + [(2160, 580)]
        md.polygon(pts, fill=255)
        img.putalpha(mask)
        d = ImageDraw.Draw(img, "RGBA")
        d.line(pts[1:-1], fill=(255, 240, 220, 240), width=10)
    elif name == "fg":
        img = Image.new("RGBA", (2160, 640), (0, 0, 0, 0))
        for i in range(8):
            motif = ["magnet", "spoon", "gear", "key"][i % 4]
            spr = pl.draw_motif(motif, 540, THEME, seed=i + 9, light="notte",
                                frame=i)
            pl.place(img, spr, 80 + i * 285, 660 if i % 2 == 0 else 740,
                     rot=(i % 3 - 1) * 9, scale=0.8, alpha=0.88)
        img = img.filter(ImageFilter.GaussianBlur(6))
    elif name == "skyprops":
        img = Image.new("RGBA", (2160, 660), (0, 0, 0, 0))
        rng = np.random.default_rng(77)
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(340):
            x, y = rng.random() * 2160, rng.random() * 580
            r = 1 + rng.random() * 3
            col = [(255, 255, 255), (255, 225, 170), (170, 220, 255)][i % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (205,))
        for i in range(10):
            motif = ["key", "spoon", "star", "gear"][i % 4]
            spr = pl.draw_motif(motif, 165, THEME, seed=i, light="notte",
                                frame=i)
            pl.place(img, spr, 120 + i * 225, 140 + (i % 3) * 95,
                     rot=(i % 3 - 1) * 12, alpha=0.95)
    _STRIPS[name] = img
    return img


def blit_strip(img, name, y, offset):
    spr = strip(name)
    x = -int(offset % 720)
    img.alpha_composite(spr.crop((720 + x, 0, 1440 + x, spr.size[1])),
                        (0, y))


def sprite(name, pose, height):
    """Cast 3D toon; fallback painted se sprite 3D mancante."""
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


def paste_char(img, name, pose, cx, ground_y, height, squash=1.0, flip=False):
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
    # ombra di contatto
    sh = Image.new("RGBA", (int(spr.size[0] * 0.95), 44), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([0, 4, sh.size[0], 40], fill=(24, 16, 60, 130))
    sh = sh.filter(ImageFilter.GaussianBlur(9))
    img.alpha_composite(sh, (int(cx - sh.size[0] / 2), int(ground_y - 22)))
    img.alpha_composite(spr, (int(cx - spr.size[0] / 2),
                              int(ground_y - spr.size[1])))
    return spr.size


def prop_rot(motif, size, angle, seed=0):
    key = (motif, size, int(angle / 15) * 15, seed)
    if key not in _ROT:
        spr = pl.draw_motif(motif, size, THEME, seed=seed,
                            frame=int(abs(angle) / 45) % 8)
        _ROT[key] = spr.rotate(angle, resample=Image.BILINEAR, expand=True)
    return _ROT[key]


def chain(name, anchor, n, seg, wind=0.0):
    if name not in _CHAINS:
        _CHAINS[name] = spring.SpringChain(anchor, n=n, seg=seg, wind=wind)
    return _CHAINS[name].step(anchor, dt=1 / FPS, wind=wind)


def scroll_speed(t):
    if t < 3: return 130
    if t < 6: return 260
    if t < 9: return 420
    if t < 12: return 880          # inseguimento
    if t < PRESS_T: return 95      # esitazione ECU tenuta ma viva
    if t < 17.4: return 580        # polarita' invertita
    return 200


def scroll_at(t):
    # integrale a tratti (deterministico anche per stills)
    total, prev = 0.0, 0.0
    for edge in (3, 6, 9, 12, PRESS_T, 17.4, DUR):
        if t <= edge:
            return total + scroll_speed(prev + 0.01) * (t - prev)
        total += scroll_speed(prev + 0.01) * (edge - prev)
        prev = edge
    return total


def render_frame(t):
    if t < _LAST_T[0] - 0.01:     # stills: riavvia spring e riscalda
        _CHAINS.clear()
        steps = int(t * 30)
        for i in range(steps):
            _spring_warm(i / 30)
    _LAST_T[0] = t
    img = qf.vgradient(W, H, PAL["sky"], PAL["deep"]).convert("RGBA")
    sc = scroll_at(t)
    blit_strip(img, "skyprops", 30, sc * 0.3 + t * 26)
    # pianeta con anello calamita in cielo
    pl.place(img, pl.draw_motif("magnet", 300, THEME, seed=5, light="notte",
                                frame=int(t * 2) % 8),
             585 + math.sin(t * 0.7) * 16, 215 + math.cos(t * 0.9) * 12,
             rot=math.sin(t) * 10, alpha=0.95)
    blit_strip(img, "far", 330, sc * 0.58)
    blit_strip(img, "mid", 500, sc * 0.98)
    blit_strip(img, "ground", 745, sc * 1.38)

    bounce = abs(math.sin(t * 9.4)) * 46
    ham_x = 252 + math.sin(t * 2.1) * 88
    ham_y = 1135 - bounce
    ast_x = 548 + math.sin(t * 1.9 + 2) * 64
    ast_y = 1115 - abs(math.sin(t * 8.3 + 1)) * 38

    # oggetti metallici volanti attratti / respinti
    repel = max(0.0, min(1.0, (t - PRESS_T) / 0.5)) if t > PRESS_T else 0.0
    rng = np.random.default_rng(5)
    for i in range(24):
        motif = ["spoon", "key", "gear", "spoon"][i % 4]
        phase = (t * (0.35 + (i % 5) * 0.09) + i * 0.37) % 1.0
        sx = (i * 173 + t * (210 + (i % 4) * 110)) % 860 - 70
        sy = 240 + (i * 97) % 620 + math.sin(t * 4.2 + i) * 48
        # attrazione verso astronauta prima del pulsante
        if 3.0 < t < PRESS_T:
            u = min(1.0, (t - 3.0) / 2.2) * (0.35 + 0.65 * phase)
            sx = sx * (1 - u) + (ast_x + math.sin(i * 2.4) * 120) * u
            sy = sy * (1 - u) + (ast_y - 330 + math.cos(i * 1.9) * 150) * u
        if repel:  # polarita' invertita: volano via
            sx += (sx - 360) * repel * 1.6
            sy -= repel * (180 + (i % 5) * 70)
        spr = prop_rot(motif, 92 + (i % 3) * 26, t * (260 + i * 41) + i * 40,
                       seed=i)
        img.alpha_composite(spr, (int(sx - spr.size[0] / 2),
                                  int(sy - spr.size[1] / 2)))

    # portale arrivo / ritorno
    if t < 2.2 or t > 17.6:
        u = t / 2.2 if t < 2.2 else (DUR - t) / 2.4
        portal = bf.portal_vortex(620, t * 1.7)
        portal.putalpha(portal.split()[3].point(
            lambda a: int(a * min(1.0, u * 1.6))))
        img.alpha_composite(portal, (50, 430))

    # cameo cast 3D per beat
    if 6.0 < t < 9.2:   # Robotino appiccicato alla calamita, carota arbitro
        paste_char(img, "robotino", "wow", 104 + math.sin(t * 9) * 7,
                   1030, 440, squash=1 + math.sin(t * 11) * 0.05)
        paste_char(img, "carota", "wave" if int(t * 2) % 2 else "dance",
                   648, 1128, 420)
    if 9.2 < t < 12.0:  # alieno tirato dalle antenne nell'inseguimento
        paste_char(img, "alieno", "run" if int(t * 4) % 2 else "wow",
                   120 + math.sin(t * 3) * 26, 1085 - bounce * 0.7, 420)
    if t >= PRESS_T:    # AION applaude/danza dopo l'inversione
        paste_char(img, "aion", "dance" if int(t * 3) % 2 else "wave",
                   606, 1132, 540)

    # astronauta 3D (piu' piccolo del criceto: criceto in evidenza)
    ast_pose = ("wow" if t < 6 else "run" if t < 12 else
                "wow" if t < PRESS_T else "dance")
    if 9.2 < t < 12 and int(t * 4) % 2:
        ast_pose = "dance"
    hpts = chain("hair", (ast_x - 12, ast_y - 498), n=6, seg=14,
                 wind=-scroll_speed(t) * 0.7)
    spring.draw_strand(img, hpts, width=16, color=(91, 52, 24))
    paste_char(img, "astronauta", ast_pose, ast_x, ast_y, 500,
               squash=1 + math.sin(t * 7.2 + 1) * 0.035)
    # metallo appiccicato all'astronauta (layout che cambia)
    if 3.4 < t < PRESS_T:
        for i, motif in enumerate(("spoon", "key", "gear", "spoon", "key")):
            if t > 3.4 + i * 0.75:
                spr = prop_rot(motif, 104, i * 57 + math.sin(t * 6 + i) * 9,
                               seed=i + 2)
                img.alpha_composite(
                    spr, (int(ast_x + math.sin(i * 2.2) * 128
                              - spr.size[0] / 2),
                          int(ast_y - 430 + math.cos(i * 1.7) * 130
                              - spr.size[1] / 2)))

    # CRICETO protagonista 3D, sempre piu' grande
    if t < 3:
        ham_pose = "wave"
    elif t < 6:
        ham_pose = "dance" if int(t * 5) % 2 else "wow"
    elif t < 12:
        ham_pose = "run" if int(t * 6) % 2 else "dance"
    elif t < PRESS_T:
        ham_pose = "wow"
    else:
        ham_pose = "dance" if int(t * 3) % 2 else "wave"
    ham_h = 600 if t < 12 else 660
    pts = chain("scarf", (ham_x + 40, ham_y - ham_h * 0.52), n=8, seg=22,
                wind=-scroll_speed(t) * 1.05)
    spring.draw_ribbon(img, pts, width=42, color=(240, 80, 110),
                       pattern="stripes")
    paste_char(img, "criceto", ham_pose, ham_x, ham_y, ham_h,
               squash=1 + math.sin(t * 7.2) * 0.045)
    # mini calamita corona + cucchiaio clandestino finale
    if t > 15.4:
        spr = prop_rot("magnet", 150, math.sin(t * 5) * 12, seed=8)
        img.alpha_composite(spr, (int(ham_x - spr.size[0] / 2),
                                  int(ham_y - ham_h - 62)))
    if t > 17.8:
        spr = prop_rot("spoon", 118, 38 + math.sin(t * 7) * 8, seed=4)
        img.alpha_composite(spr, (int(ast_x + 118), int(ast_y - 470)))

    # particelle magnetiche / scintille
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(78):
        x = (i * 149 + t * (320 + (i % 5) * 130)) % 760 - 20
        y = (i * 211 + t * (150 + (i % 3) * 95)) % 1280
        r = 2 + (i % 3) * 2
        col = [(255, 235, 170), (150, 225, 255), (255, 150, 170)][i % 3]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (215,))
    if 9.2 < t < 12.0:  # speed lines inseguimento
        for i in range(12):
            y = 180 + i * 92 + math.sin(t * 13 + i) * 14
            x = (i * 211 - t * 980) % 900 - 90
            d.line([x, y, x + 150, y], fill=(255, 255, 255, 170), width=6)
    # impatti atterraggio / inversione
    for lt in LANDINGS:
        if 0 <= t - lt < 0.45:
            burst = bf.contact_burst(380, (t - lt) / 0.45,
                                     color=(255, 220, 160), seed=int(lt * 10))
            img.alpha_composite(burst, (int(ham_x - 190), int(ham_y - 200)))
    if PRESS_T <= t < PRESS_T + 0.8:
        burst = bf.contact_burst(720, (t - PRESS_T) / 0.8,
                                 color=(160, 230, 255), seed=99)
        img.alpha_composite(burst, (0, 330))

    blit_strip(img, "fg", 900, sc * 2.05)

    # ECU esitazione: pulsante magnetico + mano tremante + rack/push
    if 12.0 < t < PRESS_T + 0.35:
        u = min(1.0, (t - 12.0) / (PRESS_T - 12.0))
        ped = pl.draw_motif("pedestal", 430, THEME, seed=2, frame=1)
        img.alpha_composite(ped, (395, 760))
        btn = pl.draw_motif("button", 360, THEME, seed=1,
                            frame=int(t * 3) % 8)
        img.alpha_composite(btn, (432, 668))
        hand = bf.hand_pose("hesitate" if t < PRESS_T else "press", 330,
                            owner="criceto", phase=t * 1.4)
        hx = 468 + math.sin(t * 17) * (7 - u * 5)
        hy = 560 + u * 92
        img.alpha_composite(hand, (int(hx), int(hy)))
        img = bf.held_push_in(img, u, focal=(0.66, 0.62),
                              zoom_from=1.0, zoom_to=1.42)
        img = bf.rack_focus(img, focus=(0.66, 0.6), radius=0.36, blur=8)

    # zoom punch ai cambi beat + dutch inseguimento
    for pop in POPS:
        if 0 <= t - pop < 0.22:
            z = 1 + 0.15 * (1 - (t - pop) / 0.22)
            big = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
            img = big.crop(((big.size[0] - W) // 2, (big.size[1] - H) // 2,
                            (big.size[0] + W) // 2, (big.size[1] + H) // 2))
    if 9.2 < t < 12.0:
        img = img.rotate(2.6 * math.sin(t * 2.1), resample=Image.BILINEAR,
                         fillcolor=PAL["sky"] + (255,))
    return qf.photographic_finish(img, t=t)


def _spring_warm(t):
    sc = scroll_speed(t)
    ham_x = 252 + math.sin(t * 2.1) * 88
    ham_y = 1135 - abs(math.sin(t * 9.4)) * 46
    chain("scarf", (ham_x + 40, ham_y - 600 * 0.52), n=8, seg=22,
          wind=-sc * 1.05)
    ast_x = 548 + math.sin(t * 1.9 + 2) * 64
    ast_y = 1115 - abs(math.sin(t * 8.3 + 1)) * 38
    chain("hair", (ast_x - 12, ast_y - 498), n=6, seg=14, wind=-sc * 0.7)


# ------------------------------------------------------------------- audio
def audio(path):
    """Musica+SFX niente voci: attrazione, esitazione, inversione polarita'."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    bpm = 156
    beat = t * bpm / 60
    notes = [659.25, 783.99, 987.77, 783.99, 1174.7, 987.77, 880.0, 739.99]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.2)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.23
    mel += np.sin(4 * np.pi * np.cumsum(freq) / sr) * envv * 0.05
    bass_f = np.array([164.81, 123.47, 146.83, 110.0])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.27
    kick = np.sin(2 * np.pi * 55 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(11)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.06
    sig = mel + bass + kick + hat

    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur)
        if not m.any():
            return
        u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(
            np.linspace(f0, f1, m.sum())) / sr) * np.sin(u * np.pi) * amp

    sweep(0.2, 300, 2000, 0.9, 0.22)
    for ev in POPS:
        sweep(ev, 980, 260, 0.14, 0.28)
    for lt in LANDINGS:
        sweep(lt, 560, 150, 0.26, 0.19)
    for k in range(8):  # snap magnetici: cucchiai che si appiccicano
        sweep(3.4 + k * 0.75, 1500, 700, 0.12, 0.2)
        sweep(6.2 + k * 0.4, 1200 + k * 90, 600, 0.1, 0.12)
    sweep(9.2, 400, 1300, 2.6, 0.1)  # inseguimento
    for k in range(5):               # esitazione battito
        sweep(12.2 + k * 0.5, 180, 120, 0.18, 0.3)
        sweep(12.4 + k * 0.5, 720 + k * 170, 780 + k * 170, 0.3, 0.08)
    sweep(PRESS_T, 1500, 110, 0.75, 0.35)  # inversione polarita'
    for k, f in enumerate([739.99, 880.0, 1174.7, 1479.98, 1760.0]):
        sweep(PRESS_T + 0.35 + k * 0.22, f, f * 1.01, 0.6, 0.16)
    sweep(19.0, 2000, 280, 0.85, 0.24)
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())


def render(out_mp4):
    tmp = "/tmp/ep11calamite"
    os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
         "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
         "-preset", "fast", "-crf", "19", "-pix_fmt", "yuv420p",
         f"{tmp}/video.mp4"], stdin=subprocess.PIPE)
    thumb, prev, diffs = None, None, []
    for i in range(frames):
        img = render_frame(i / FPS)
        if i == int(15.8 * FPS):
            thumb = img.copy()
        arr = np.asarray(img)
        small = arr[::4, ::4].astype(np.float32)
        if prev is not None:
            diffs.append(np.abs(small - prev).mean())
        prev = small
        proc.stdin.write(arr.tobytes())
    proc.stdin.close(); proc.wait()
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
        times = [0.9, 2.6, 4.6, 7.4, 10.4, 13.2, 14.3, 15.8, 18.2, 19.5]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), PAL["sky"])
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep11-stills.png"
        sheet.save(out)
        print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep11-pianeta-calamite.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
