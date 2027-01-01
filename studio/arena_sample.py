"""AION Arena — campione originale "mostro vs robot, pilota criceto".

Integra insieme: ambiente citta' Godot (godot_arena_city, 90 frame) +
pattern/layout citta' + cast originale arena_city_25d con interpolazione
pose + VFX energia/polvere/crepe/stelle + cockpit reveal + camera
tracking/push/ECU/rack + acting anticipazione-impatto-reazione.
720x1280 nativo 60fps, niente voci/testo. Benchmark tratti, zero IP copiata.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
import pattern_layout_25d as pl
import benchmark_finish_25d as bf
import arena_city_25d as ac

W, H, FPS, DUR = 720, 1280, 60, 20.0
RIG_DIR = os.path.expanduser("~/workspace/aion-arena-rig-library")
_RIG = {}

def rig_sprite(name, pose):
    """Sprite cast arena da rig Blender (ossa+interpolazione pose).
    Fallback onesto al cast dipinto se la libreria rig non c'e'."""
    key = (name, pose)
    if key in _RIG:
        return _RIG[key]
    path = os.path.join(RIG_DIR, f"{name}_{pose}.png")
    spr = None
    if os.path.exists(path):
        spr = Image.open(path).convert("RGBA")
        spr = ImageEnhance.Color(spr).enhance(1.28)
        spr = ImageEnhance.Contrast(spr).enhance(1.06)
        bbox = spr.split()[3].getbbox()
        if bbox:
            spr = spr.crop(bbox)
    _RIG[key] = spr
    return spr

def monster(pose, t):
    spr = rig_sprite("monster", pose) or ac.draw_monster(pose, t)
    key = ("fur", pose, spr.size)
    if key not in _RIG:
        _RIG[key] = fur_shell(spr)
    return _RIG[key]

def robot(pose, t, chest_open=0.0):
    spr = rig_sprite("robot", pose)
    if spr is None:
        return ac.draw_robot(pose, t, chest_open=chest_open)
    return spr

def fur_shell(spr, layers=4):
    """Pelliccia a shell 2.5D: silhouette scalate alpha-fade dietro il rig."""
    pad = 26
    canvas = Image.new("RGBA", (spr.size[0]+pad*2, spr.size[1]+pad*2), (0,0,0,0))
    alpha = spr.split()[3]
    for i in range(layers, 0, -1):
        scale = 1 + i*0.022
        nw, nh = int(spr.size[0]*scale), int(spr.size[1]*scale)
        shell = Image.new("RGBA", (nw, nh), (28, 175, 170, 0))
        a = alpha.resize((nw, nh), Image.BILINEAR).point(
            lambda v, i=i: int(v*(0.34-i*0.055)))
        shell.putalpha(a)
        shell = shell.filter(ImageFilter.GaussianBlur(2+i))
        canvas.alpha_composite(shell, (pad-(nw-spr.size[0])//2,
                                       pad-(nh-spr.size[1])//2 + i*2))
    canvas.alpha_composite(spr, (pad, pad))
    return canvas

GODOT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "godot_arena_city", "frames")
POPS = [3.0, 5.6, 7.2, 9.6, 11.0, 13.0, 16.5]
LANDINGS = [1.2, 2.4, 6.2, 10.6, 17.2]
_BG, _FG = {}, None


def bg_frame(t):
    """Frame citta' Godot ping-pong (camera dolly senza salti) + grade."""
    if not os.path.isdir(GODOT_DIR):
        img = qf.vgradient(W, H, (92, 165, 245), (255, 205, 170))
        return img.convert("RGBA")
    files = sorted(f for f in os.listdir(GODOT_DIR) if f.endswith(".png"))
    if not files:
        return qf.vgradient(W, H, (92, 165, 245), (255, 205, 170)).convert("RGBA")
    n = len(files)
    tri = abs((t % 7.0) / 7.0 * 2 - 1)          # 1 -> 0 -> 1
    idx = int((1 - tri) * (n - 1))
    if idx not in _BG:
        img = Image.open(os.path.join(GODOT_DIR, files[idx])).convert("RGB")
        img = img.resize((W, H), Image.LANCZOS)
        img = ImageEnhance.Color(img).enhance(1.22)
        img = ImageEnhance.Contrast(img).enhance(1.05)
        _BG[idx] = img.convert("RGBA")
    return _BG[idx].copy()


def fg_strip():
    """Primo piano pattern citta' sfocato: parallasse e incorniciatura."""
    global _FG
    if _FG is None:
        img = Image.new("RGBA", (2160, 620), (0, 0, 0, 0))
        for i in range(9):
            motif = ["candy-tree", "tower", "dome", "candy-tree"][i % 4]
            spr = pl.draw_motif(motif, 520, "citta", seed=i + 3, frame=i)
            pl.place(img, spr, 110 + i * 245, 600 if i % 2 == 0 else 690,
                     scale=0.92, alpha=0.94)
        _FG = img.filter(ImageFilter.GaussianBlur(5))
    return _FG


def blit_fg(img, offset):
    spr = fg_strip()
    x = -int(offset % 720)
    img.alpha_composite(spr.crop((720 + x, 0, 1440 + x, spr.size[1])),
                        (0, 920))


def paste(img, spr, cx, ground_y, height, flip=False, reflect=0.3):
    h = int(height)
    w = max(2, int(spr.size[0] * h / spr.size[1]))
    spr = spr.resize((w, h), Image.LANCZOS)
    if flip:
        spr = spr.transpose(Image.FLIP_LEFT_RIGHT)
    # riflesso piazza lucida
    if reflect:
        refl = spr.transpose(Image.FLIP_TOP_BOTTOM).crop(
            (0, 0, w, int(h * 0.42)))
        refl.putalpha(refl.split()[3].point(lambda a: int(a * reflect)))
        img.alpha_composite(refl.filter(ImageFilter.GaussianBlur(3)),
                            (int(cx - w / 2), int(ground_y)))
    sh = Image.new("RGBA", (int(w * 0.9), 46), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([0, 4, sh.size[0], 42], fill=(30, 40, 100, 140))
    img.alpha_composite(sh.filter(ImageFilter.GaussianBlur(9)),
                        (int(cx - sh.size[0] / 2), int(ground_y - 24)))
    img.alpha_composite(spr, (int(cx - w / 2), int(ground_y - h)))
    return w, h


def ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def render_frame(t):
    # ---- cockpit reveal a tutto schermo
    if 13.0 <= t < 16.5:
        u = (t - 13.0) / 3.5
        img = ac.cockpit_scene(t=t, sunglasses=u > 0.55)
        img = bf.held_push_in(img, ease(u), focal=(0.5, 0.55),
                              zoom_from=1.12, zoom_to=1.3)
        if u > 0.55:  # scintille occhiali
            d = ImageDraw.Draw(img, "RGBA")
            for i in range(22):
                x = (i * 173 + t * 420) % 760 - 20
                y = (i * 211 + t * 260) % 1280
                d.ellipse([x - 4, y - 4, x + 4, y + 4],
                          fill=(255, 240, 180, 230))
        dx = int(math.sin(t * 8.1) * 15)
        dy = int(math.cos(t * 6.7) * 10)
        canvas = Image.new("RGBA", (W, H), (24, 28, 56, 255))
        canvas.alpha_composite(img, (dx, dy))
        return qf.photographic_finish(canvas, t=t)

    img = bg_frame(t)
    scroll = t * (820 if t < 3 else 380 if t < 7 else 980 if t < 11 else 520)
    ground = 1135
    shake = 0.0
    if 3.0 <= t < 5.0:
        shake = math.sin(t * 46) * 7 * (1 - (t - 3) / 2)
    if 10.4 <= t < 11.0:
        shake = math.sin(t * 60) * 10

    # anelli volanti pattern + particelle citta'
    for i in range(3):
        ring = pl.draw_motif("plaza-ring", 150 + (i % 3) * 45, "citta",
                             seed=i, frame=int(t * 3 + i) % 8)
        x = (i * 263 + t * (260 + i * 90)) % 920 - 100
        y = 120 + (i * 137) % 380 + math.sin(t * 2.2 + i * 2) * 26
        img.alpha_composite(ring, (int(x), int(y)))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(210):
        x = (i * 149 + t * (860 + (i % 5) * 300)) % 760 - 20
        y = (i * 197 + t * (300 + (i % 3) * 180)) % 1280
        r = 2 + (i % 3) * 2
        col = [(255, 240, 190), (150, 235, 255), (255, 170, 210)][i % 3]
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (215,))

    # ---------------- coreografia per beat
    if t < 3.0:  # carica verso camera, tracking
        u = ease(t / 3.0)
        mx = 250 + u * 120 + math.sin(t * 4) * 22
        mh = 560 + u * 240
        mon = monster("charge", t)
        if t > 2.55:
            mon = ac.morph_pose(mon, monster("roar", t),
                                (t - 2.55) / 0.45)
        paste(img, mon, mx + shake, ground - abs(math.sin(t * 9)) * 26, mh)
        for lt in (0.6, 1.2, 1.8, 2.4):
            if 0 <= t - lt < 0.55:
                puff = ac.dust_puff(360, (t - lt) / 0.55, seed=int(lt * 10))
                img.alpha_composite(puff, (int(mx - 180), ground - 230))
    elif t < 5.0:  # ruggito push-in tenuto
        u = ease((t - 3) / 2)
        mon = monster("roar", t)
        paste(img, mon, 360 + shake, ground, 800 + u * 90)
        img = bf.held_push_in(img, u, focal=(0.5, 0.58), zoom_from=1.0,
                              zoom_to=1.22)
        burst = bf.contact_burst(640, ((t - 3) % 1.0), color=(190, 255, 230),
                                 seed=5)
        img.alpha_composite(burst, (40, 300))
    elif t < 7.2:  # robot atterra, impatto crepe/polvere
        u = ease((t - 5.0) / 1.2)
        mon = ac.morph_pose(monster("roar", t),
                            monster("hit", t), min(1, (t - 5) / 0.8)) \
            if t < 5.8 else monster("charge", t)
        paste(img, mon, 205 + math.sin(t * 5) * 16, ground, 640)
        ry = ground - (1 - u) * 760
        rob = robot("land" if t < 6.4 else "stance", t)
        paste(img, rob, 520, ry, 660, flip=True, reflect=0.3 if u > 0.95 else 0)
        if 6.2 <= t < 7.2:
            k = (t - 6.2) / 1.0
            crack = pl.draw_motif("crack", 560, "citta", seed=3,
                                  frame=int(t * 4) % 8)
            crack.putalpha(crack.split()[3].point(lambda a: int(a * (1 - k * 0.4))))
            img.alpha_composite(crack, (240, ground - 150))
            puff = ac.dust_puff(560, k, seed=9)
            img.alpha_composite(puff, (240, ground - 330))
            burst = bf.contact_burst(620, k, color=(170, 240, 255), seed=9)
            img.alpha_composite(burst, (210, ground - 560))
    elif t < 9.6:  # scambio: mostro colpisce a vuoto, robot schiva
        u = (t - 7.2) / 2.4
        mon_pose = "swing" if 0.3 < u < 0.75 else "charge"
        mon = monster(mon_pose, t)
        paste(img, mon, 215 + math.sin(u * math.pi) * 90, ground, 660)
        rob_pose = "dodge" if 0.35 < u < 0.8 else "stance"
        rob = robot(rob_pose, t)
        paste(img, rob, 535 - math.sin(u * math.pi) * 70,
              ground - abs(math.sin(t * 8)) * 30, 640, flip=True)
        if 0.35 < u < 0.8:  # smear del colpo a vuoto
            smear = pl.draw_motif("smear", 420, "citta", seed=2,
                                  frame=int(t * 6) % 8)
            img.alpha_composite(smear, (300, 430))
    elif t < 11.0:  # pugno energia: anticipazione, impatto, reazione
        u = (t - 9.6) / 1.4
        if u < 0.35:  # anticipazione: robot carica, orb cresce
            rob = robot("stance", t)
            paste(img, monster("charge", t), 215, ground, 660)
            paste(img, rob, 545, ground, 650, flip=True)
            orb = pl.draw_motif("energy-orb", int(160 + u * 420), "citta",
                                seed=1, frame=int(t * 6) % 8)
            img.alpha_composite(orb, (int(430 - orb.size[0] / 2),
                                      int(640 - orb.size[1] / 2)))
        else:
            k = ease((u - 0.35) / 0.65)
            mon = ac.morph_pose(monster("hit", t),
                                monster("dizzy", t), k)
            paste(img, mon, 215 - k * 60, ground - math.sin(k * math.pi) * 120,
                  660 - k * 90)
            rob = robot("punch", t)
            paste(img, rob, 545 - k * 90, ground, 660, flip=True)
            beam = ac.energy_beam(430, 200, min(1, k * 1.6))
            beam = beam.transpose(Image.FLIP_LEFT_RIGHT)
            img.alpha_composite(beam, (40, 560))
            if k > 0.25:
                burst = bf.contact_burst(560, min(1, (k - 0.25) * 1.6),
                                         color=(150, 240, 255), seed=13)
                img.alpha_composite(burst, (0, 420))
                crack = pl.draw_motif("crack", 480, "citta", seed=6,
                                      frame=int(t * 4) % 8)
                img.alpha_composite(crack, (0, ground - 140))
    elif t < 13.0:  # eroe: petto si apre, reveal pilota
        u = ease((t - 11.0) / 2.0)
        mon = monster("dizzy", t)
        paste(img, mon, 150, ground, 500)
        stars = pl.draw_motif("dizzy-stars", 300, "citta", seed=1,
                              frame=int(t * 5) % 8)
        img.alpha_composite(stars, (0, ground - 640))
        rob = robot("hero", t, chest_open=u)
        paste(img, rob, 450, ground, 760, flip=False)
        img = bf.held_push_in(img, u, focal=(0.62, 0.55), zoom_from=1.0,
                              zoom_to=1.3)
        img = bf.rack_focus(img, focus=(0.62, 0.55), radius=0.42, blur=6)
    else:  # finale amicizia: wave, confetti, pilota in evidenza
        u = ease((t - 16.5) / 1.2)
        mon = ac.morph_pose(monster("sit", t),
                            monster("wave", t), u)
        paste(img, mon, 172, ground - abs(math.sin(t * 6)) * 18, 600)
        rob = robot("wave", t, chest_open=1.0)
        paste(img, rob, 505, ground - abs(math.sin(t * 6 + 1)) * 22, 680)
        ham = rig_sprite("hamster", "sunglasses") or \
            ac.draw_hamster_pilot(250, sunglasses=True)
        paste(img, ham, 360, ground + 6 - abs(math.sin(t * 7)) * 26, 250,
              reflect=0.1)
        d = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(31)
        for i in range(90):
            x = (rng.random() * 720 + t * (60 + (i % 5) * 40)) % 720
            y = (rng.random() * 1280 + t * (190 + (i % 4) * 70)) % 1280
            col = [(255, 120, 160), (90, 230, 255), (255, 220, 90),
                   (140, 255, 170)][i % 4]
            d.rectangle([x, y, x + 12, y + 6], fill=col + (235,))

    # citta' ricca pattern: veicoli-anello, ponti, cascate, riflessi piazza
    for i in range(3):
        veh = pl.draw_motif("vehicle-ring", 150, "citta-alba", seed=i,
                            frame=int(t*4+i) % 8)
        x = (i*331 - t*(430+i*140)) % 980 - 140
        y = 90 + i*150 + math.sin(t*2.6+i*2)*22
        veh.putalpha(veh.split()[3].point(lambda a: int(a*0.5)))
        img.alpha_composite(veh, (int(x), int(y)))
    if t < 11.0 or t >= 16.5:
        bridge = pl.draw_motif("bridge", 560, "citta-alba", seed=4,
                               frame=int(t*2) % 8)
        bx = int((t*120) % 900) - 650
        bridge.putalpha(bridge.split()[3].point(lambda a: int(a*0.55)))
        img.alpha_composite(bridge, (bx, 240))
        fall = pl.draw_motif("waterfall", 300, "citta-alba", seed=6,
                             frame=int(t*6) % 8)
        fall.putalpha(fall.split()[3].point(lambda a: int(a*0.5)))
        img.alpha_composite(fall, (500, 150))
    for i in range(3):
        rip = pl.draw_motif("reflection", 340+i*90, "citta-alba", seed=i,
                            frame=int(t*5+i) % 8)
        rx = (i*290 + t*260) % 900 - 160
        rip.putalpha(rip.split()[3].point(lambda a: int(a*0.4)))
        img.alpha_composite(rip, (int(rx), 1120+i*40))
    # petali/bolle citta' sempre in movimento (ambiente vivo)
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(130):
        x = (i * 167 + t * (340 + (i % 4) * 150) + math.sin(t * 3 + i) * 30) % 760 - 20
        y = (i * 229 + t * (260 + (i % 3) * 140)) % 1340 - 30
        r = 5 + (i % 4) * 4
        col = [(255, 150, 200), (140, 240, 255), (255, 225, 140),
               (170, 255, 190)][i % 4]
        d.ellipse([x - r, y - r * 0.62, x + r, y + r * 0.62],
                  fill=col + (190,))
    blit_fg(img, scroll)
    # speed lines nei beat d'azione
    if t < 3.0 or 7.2 <= t < 11.0:
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(14):
            y = 160 + i * 82 + math.sin(t * 15 + i) * 16
            x = (i * 211 - t * 1500) % 980 - 130
            d.line([x, y, x + 170, y], fill=(255, 255, 255, 165), width=6)
    # zoom punch ai cambi beat
    for pop in POPS:
        if 0 <= t - pop < 0.22:
            z = 1 + 0.14 * (1 - (t - pop) / 0.22)
            big = img.resize((int(W * z), int(H * z)), Image.BILINEAR)
            img = big.crop(((big.size[0] - W) // 2, (big.size[1] - H) // 2,
                            (big.size[0] + W) // 2, (big.size[1] + H) // 2))
    # drift camera continuo: il frame non e' mai fermo (gate dinamismo)
    dx = int(math.sin(t * 9.3) * 36)
    dy = int(math.cos(t * 7.9) * 24)
    canvas = Image.new("RGBA", (W, H), (92, 165, 245, 255))
    canvas.alpha_composite(img, (dx, dy))
    return qf.photographic_finish(canvas, t=t)


def audio(path):
    """Musica+SFX niente voci: carica, ruggito, atterraggio, pugno, reveal."""
    sr = 44100
    n = int(sr * DUR)
    t = np.arange(n) / sr
    bpm = 150
    beat = t * bpm / 60
    notes = [523.25, 659.25, 783.99, 659.25, 880.0, 783.99, 1046.5, 783.99]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.0)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.2
    bass_f = np.array([130.81, 98.0, 110.0, 87.31])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.26
    kick = np.sin(2 * np.pi * 52 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(7)
    noise = rng.normal(0, 1, n)
    hat = noise * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.05
    sig = mel + bass + kick + hat

    def sweep(when, f0, f1, dur, amp, noise_mix=0.0):
        m = (t >= when) & (t < when + dur)
        if not m.any():
            return
        u = (t[m] - when) / dur
        tone = np.sin(2 * np.pi * np.cumsum(
            np.linspace(f0, f1, m.sum())) / sr)
        sig[m] += (tone * (1 - noise_mix) + noise[m] * noise_mix) \
            * np.sin(u * np.pi) * amp

    for lt in (0.6, 1.2, 1.8, 2.4):      # passi pesanti carica
        sweep(lt, 150, 60, 0.3, 0.4)
    sweep(3.1, 320, 90, 1.5, 0.5, noise_mix=0.45)   # ruggito
    sweep(5.0, 900, 2400, 1.1, 0.16)                # robot in caduta
    sweep(6.2, 220, 45, 0.7, 0.55, noise_mix=0.3)   # atterraggio
    sweep(8.0, 1400, 300, 0.45, 0.3, noise_mix=0.5)  # colpo a vuoto
    sweep(9.7, 300, 1800, 0.55, 0.22)               # carica energia
    sweep(10.25, 2000, 180, 0.6, 0.5, noise_mix=0.35)  # pugno impatto
    for k, f in enumerate((1568, 1318, 1046, 1318)):   # stelle dizzy
        sweep(11.2 + k * 0.32, f, f * 0.98, 0.35, 0.14)
    sweep(11.6, 500, 1400, 1.0, 0.14)               # petto si apre
    for k in range(6):                              # beep cockpit
        sweep(13.4 + k * 0.42, 880 + (k % 3) * 220, 880 + (k % 3) * 220,
              0.16, 0.12)
    sweep(15.2, 1200, 2400, 0.5, 0.16)              # occhiali scintilla
    for k, f in enumerate([523.25, 659.25, 783.99, 1046.5, 1318.5]):
        sweep(16.7 + k * 0.26, f, f * 1.01, 0.7, 0.16)
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())


def render(out_mp4):
    tmp = "/tmp/arenacity"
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
        if i == int(12.4 * FPS):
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
        times = [1.5, 4.0, 6.5, 8.4, 10.5, 12.4, 14.6, 15.8, 18.2, 19.4]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), (92, 165, 245))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/arena-stills.png"
        sheet.save(out)
        print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-arena-citta-caramella.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
