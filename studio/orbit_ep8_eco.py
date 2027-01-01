"""AION ORBIT Ep.8 — Pianeta Eco Visiva (cast dipinto + ambiente Godot).

Hook: "Everything you do echoes back... five times."
Formula: teleport nel tunnel di anelli -> saluto che si ripete a cascata
-> corsa con scia di eco arcobaleno -> coro di copie che ballano (carota
arbitro) -> criceto insegue il suo eco -> surf sull'onda sonora con eco
surfisti -> twist: gli eco si ricompongono, mini-eco clandestino sullo
zaino, teleport cliffhanger. Max 2 protagonisti attivi, niente voci,
niente testo in scena, criceto in evidenza.
Qualita': ambiente scolpito Godot 4.8 (studio/godot_echo_env, 90 frame
720x1280, dolly+orbit, ombre/nebbia/materiali emissivi) nel percorso di
render; cast dipinto Livello 2+ completo (painted_cast_25d: astronauta,
criceto, alieno, Robotino, AION, carota x 4 espressioni); eco visiva =
copie ritardate tinte con pose reali t-delay. Nativo 720x1280 60fps.
Gate dinamismo > 853/s (record Ep.7), frozen 0.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
from quality_finish_25d import INK, lerp
from painted_cast_25d import CAST

W, H, FPS, DUR = 720, 1280, 60, 20.0
PAL = dict(pink=(255, 92, 168), violet=(124, 77, 255), azure=(38, 198, 255),
           teal=(0, 216, 178), sun=(255, 209, 46), orange=(255, 140, 40),
           mint=(120, 245, 205), cream=(255, 250, 238))
ECHO_HUES = [(38, 198, 255), (0, 216, 178), (120, 245, 205),
             (255, 209, 46), (255, 92, 168)]
CLAPS = [8.4, 9.3, 10.2, 11.1]
LANDINGS = [1.6, 4.6, 7.8, 13.4, 16.8]

# ------------------------------------------------------------ fondo Godot
_GODOT = None

def godot_frames():
    global _GODOT
    if _GODOT is None:
        d = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                         "godot_echo_env", "frames")
        files = sorted(f for f in os.listdir(d) if f.endswith(".png"))[:90]
        _GODOT = [Image.open(os.path.join(d, f)).convert("RGB") for f in files]
    return _GODOT


_STARS = None
def stars_layer():
    global _STARS
    if _STARS is None:
        rng = np.random.default_rng(88)
        img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        for i in range(240):
            x, y = rng.random() * W, rng.random() * H * 0.62
            r = 1 + rng.random() * 2.6
            c = [(255, 255, 255), (170, 240, 255), (255, 220, 190)][i % 3]
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (int(90 + rng.random() * 150),))
        _STARS = img
    return _STARS


_FG = None
def fg_layer():
    """Cristalli primo piano sfocati che incorniciano (DOF)."""
    global _FG
    if _FG is None:
        img = Image.new("RGBA", (W + 240, H + 200), (0, 0, 0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        rng = np.random.default_rng(9)
        for side in (-1, 1):
            for i in range(7):
                bx = (60 if side < 0 else W + 180) + side * rng.random() * 90
                by = H + 200
                hh = 260 + rng.random() * 420
                w_ = 46 + rng.random() * 60
                d.polygon([(bx - w_, by), (bx + side * w_ * 0.4, by - hh), (bx + w_, by)],
                          fill=(30, 16, 84, 235))
                d.polygon([(bx - w_ * 0.3, by), (bx + side * w_ * 0.4, by - hh), (bx + w_ * 0.4, by)],
                          fill=(64, 40, 150, 200))
        _FG = img.filter(ImageFilter.GaussianBlur(7))
    return _FG


# ------------------------------------------------------------ pose/beat
def hero_pose(t):
    """(x, y, rot, expr, scale) astronauta per beat."""
    if t < 2.0:      # arrivo teleport: cade ruotando, atterra squash
        u = min(1, t / 1.6)
        return 360 + math.sin(u * 9) * 40 * (1 - u), 240 + 560 * u * u, \
            math.sin(u * 12) * 26 * (1 - u), 1 if t < 1.6 else 0, 0.72 + 0.28 * u
    if t < 5.0:      # saluto a cascata: salta e saluta sul posto
        b = abs(math.sin((t - 2) * 3.4))
        return 330 + math.sin((t - 2) * 1.7) * 46, 800 - b * 120, \
            math.sin((t - 2) * 3.4) * 7, 3 if b > 0.82 else 0, 1.0
    if t < 8.0:      # corsa attraverso gli anelli (avanti/indietro a S)
        u = (t - 5) / 3
        return 360 + math.sin(u * math.pi * 2.2) * 215, \
            790 - abs(math.sin((t - 5) * 5.2)) * 95, \
            math.cos(u * math.pi * 2.2) * 13, 2, 1.02
    if t < 11.4:     # coro eco: ballo sul beat, clap
        b = abs(math.sin((t - 8) * 4.4))
        return 360 + math.sin((t - 8) * 2.2) * 70, 800 - b * 135, \
            math.sin((t - 8) * 4.4) * 10, 3 if b > 0.8 else 0, 1.0
    if t < 14.0:     # guarda criceto che insegue eco: gira in tondo stupito
        return 300 + math.sin((t - 11.4) * 2.6) * 95, \
            760 - abs(math.sin((t - 11.4) * 3.6)) * 80, \
            math.sin((t - 11.4) * 2.6) * 16, 1, 0.98
    if t < 17.0:     # surf onda sonora
        u = (t - 14) / 3
        return 150 + u * 420, 700 + math.sin(u * math.pi * 3.2) * 150 - u * 60, \
            math.cos(u * math.pi * 3.2) * 24, 3, 1.04
    # finale: eco si ricompongono, saluto, shrink teleport
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9) / 1.0)
    b = abs(math.sin((t - 17) * 3.8))
    return 360 + math.sin((t - 17) * 2) * 40, 800 - b * 110 * shrink, \
        math.sin((t - 17) * 3.8) * 8, 3 if b > 0.8 else 0, shrink


def ham_pose(t):
    if t < 2.0:
        u = min(1, max(0, (t - 0.35) / 1.5))
        return 540 - 60 * u, 300 + 590 * u * u, math.sin(u * 14) * 30 * (1 - u), 1, 0.8 + 0.35 * u
    if t < 5.0:      # salti enormi in evidenza primo piano
        b = abs(math.sin((t - 2) * 4.6 + 1))
        return 520 + math.sin((t - 2) * 2.3) * 70, 920 - b * 210, \
            math.sin((t - 2) * 4.6) * 14, 3 if b > 0.75 else 0, 1.18
    if t < 8.0:      # corsa avanti a tutti, loop
        u = (t - 5) / 3
        return 360 + math.sin(u * math.pi * 2.2 + 0.9) * 255, \
            900 - abs(math.sin((t - 5) * 6.4)) * 120, \
            math.cos(u * math.pi * 2.2 + 0.9) * 18, 2, 1.2
    if t < 11.4:     # ballo coro primo piano
        b = abs(math.sin((t - 8) * 5.2 + 0.6))
        return 505 + math.sin((t - 8) * 2.6) * 65, 925 - b * 185, \
            math.sin((t - 8) * 5.2) * 15, 3, 1.22
    if t < 14.0:     # insegue il suo eco in cerchio
        a = (t - 11.4) / 2.6 * math.pi * 4
        return 420 + math.cos(a) * 205, 855 + math.sin(a) * 105 - abs(math.sin(a * 2)) * 55, \
            math.sin(a) * 22, 2, 1.16
    if t < 17.0:     # surf davanti, piu' grande
        u = (t - 14) / 3
        return 110 + u * 500, 860 + math.sin(u * math.pi * 3.2 + 0.7) * 165 - u * 70, \
            math.cos(u * math.pi * 3.2 + 0.7) * 28, 3, 1.26
    shrink = 1.0 if t < 18.9 else max(0.05, 1 - (t - 18.9) / 1.0)
    b = abs(math.sin((t - 17) * 4.6))
    return 520 + math.sin((t - 17) * 2.4) * 55, 920 - b * 170 * shrink, \
        math.sin((t - 17) * 4.6) * 13, 3, 1.2 * shrink


_GHOST = {}
def ghost(sprite, hue, alpha):
    key = (id(sprite), hue, alpha)
    if key in _GHOST:
        return _GHOST[key]
    arr = np.asarray(sprite).astype(np.float32)
    tint = np.array(hue, np.float32)
    arr[..., :3] = arr[..., :3] * 0.35 + tint * 0.65
    arr[..., 3] *= alpha
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if len(_GHOST) > 400:
        _GHOST.clear()
    _GHOST[key] = out
    return out


def place(img, sprite, cx, cy, rot, scale=1.0, hue=None, alpha=1.0):
    sp = sprite
    if hue is not None:
        sp = ghost(sp, hue, alpha)
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(12, int(sp.size[0] * scale)),
                        max(12, int(sp.size[1] * scale))), Image.LANCZOS)
    if abs(rot) > 0.4:
        sp = sp.rotate(-rot, resample=Image.BILINEAR, expand=True)
    img.alpha_composite(sp, (int(cx - sp.size[0] / 2), int(cy - sp.size[1] / 2)))


def sprite_at(name, t, expr):
    phase = int(t * 9) % 12
    sq = int(round(math.sin(t * 7.5) * 1.4))
    return CAST[name](phase, expr, sq)


def echo_strength(t):
    """Eco forti nei beat saluto/corsa/coro/surf, si spengono nel finale."""
    if t < 1.8:
        return min(1, t / 1.8)
    if t > 17.2:
        return max(0, 1 - (t - 17.2) / 1.4)
    return 1.0


def render_frame(t):
    frames = godot_frames()
    # dolly Godot in ping-pong lento + parallasse 2D opposta
    u = (t / DUR * 2.2) % 1.0
    tri = u * 2 if u < 0.5 else 2 - u * 2
    bg = frames[min(89, int(tri * 89))].copy()
    # cielo: gradiente profondo in alto per dare aria alle stelle
    grad = np.zeros((H, W, 3), np.float32)
    top = np.clip(1 - np.linspace(0, 1, H)[:, None] * 2.4, 0, 1)
    grad[..., 0] = 14 * top; grad[..., 1] = 8 * top; grad[..., 2] = 52 * top
    img = Image.fromarray(np.clip(np.asarray(bg, np.float32) * (1 - top[..., None] * 0.55)
                                  + grad, 0, 255).astype(np.uint8)).convert("RGBA")
    pan_x = math.sin(t * 1.35) * 27
    img.alpha_composite(stars_layer(), (int(pan_x * 0.6), int(math.cos(t * 0.7) * 8)))
    d = ImageDraw.Draw(img, "RGBA")
    # onde eco concentriche 2D dai clap e dagli atterraggi
    for ev in CLAPS + LANDINGS:
        dt = t - ev
        if 0 < dt < 1.15:
            for k in range(3):
                r = 60 + (dt - k * 0.14) * 520
                if r > 30:
                    a = int(190 * max(0, 1 - dt / 1.15) * (1 - k * 0.25))
                    col = ECHO_HUES[(k + int(ev * 2)) % 5]
                    d.ellipse([360 - r, 800 - r * 0.42, 360 + r, 800 + r * 0.42],
                              outline=col + (a,), width=7 - k)
    # onda sonora surf 14-17
    if 13.7 < t < 17.3:
        fade = min(1, (t - 13.7) / 0.4, (17.3 - t) / 0.4)
        for band in range(4):
            pts = []
            for xi in range(-20, W + 21, 14):
                yy = 905 + math.sin(xi / 95 - t * 7 + band * 0.55) * (52 - band * 9) \
                    + band * 26
                pts.append((xi, yy))
            col = ECHO_HUES[band % 5]
            d.line(pts, fill=col + (int(215 * fade * (1 - band * 0.18)),), width=13 - band * 2)
    es = echo_strength(t)
    # coro di copie 8-11.4: griglia ballante alieno/robotino/carota + eco eroi
    if 7.8 < t < 11.6:
        fade = min(1, (t - 7.8) / 0.5, (11.6 - t) / 0.5)
        cast_bg = ["alieno", "robotino", "carota", "alieno", "robotino", "carota"]
        for i, name in enumerate(cast_bg):
            cx = 105 + (i % 3) * 255 + math.sin(t * 3.1 + i * 1.9) * 26
            cy = 470 + (i // 3) * 300 - abs(math.sin(t * 4.4 + i * 0.8)) * 85
            place(img, sprite_at(name, t + i * 0.31, 3 if i % 2 else 0), cx, cy,
                  math.sin(t * 4.4 + i) * 9, scale=0.84,
                  hue=ECHO_HUES[i % 5] if i % 2 else None,
                  alpha=0.55 * fade if i % 2 else fade)
    # AION cameo applaude 11.4-14 (con eco applausi)
    if 11.2 < t < 14.2:
        fade = min(1, (t - 11.2) / 0.4, (14.2 - t) / 0.4)
        for k in range(3, 0, -1):
            tt = t - k * 0.16
            place(img, sprite_at("aion", tt, 3), 150 + math.sin(tt * 5) * 14,
                  560 - abs(math.sin(tt * 5)) * 46, math.sin(tt * 5) * 8,
                  scale=0.98, hue=ECHO_HUES[k % 5], alpha=0.3 * fade)
        place(img, sprite_at("aion", t, 3), 150 + math.sin(t * 5) * 14,
              560 - abs(math.sin(t * 5)) * 46, math.sin(t * 5) * 8, scale=0.98)
    # ombre di contatto morbide
    for pose_fn in (hero_pose, ham_pose):
        px, py, _, _, psc = pose_fn(t)
        qf.soft_shadow(img, [px - 105 * psc, py + 168 * psc, px + 105 * psc, py + 205 * psc],
                       alpha=105, blur=15)
    # ECO VISIVA: copie ritardate con pose reali t-delay (lontane -> vicine)
    if es > 0.02:
        for k in range(5, 0, -1):
            delay = k * 0.13
            tt = t - delay
            if tt < 0:
                continue
            hx, hy, hr, he, hs = hero_pose(tt)
            place(img, sprite_at("astronauta", tt, he), hx + pan_x * 0.3, hy, hr,
                  scale=hs * (1 - k * 0.035), hue=ECHO_HUES[k - 1],
                  alpha=es * (0.58 - k * 0.075))
            mx, my, mr, me, ms = ham_pose(tt)
            place(img, sprite_at("criceto", tt, me), mx + pan_x * 0.3, my, mr,
                  scale=ms * (1 - k * 0.035), hue=ECHO_HUES[(k + 2) % 5],
                  alpha=es * (0.62 - k * 0.08))
    # protagonisti
    hx, hy, hr, he, hs = hero_pose(t)
    mx, my, mr, me, ms = ham_pose(t)
    place(img, sprite_at("astronauta", t, he), hx, hy, hr, scale=hs * 1.16)
    place(img, sprite_at("criceto", t, me), mx, my, mr, scale=ms * 1.14)
    # mini-eco clandestino: salta sullo zaino nel finale
    if t > 17.3:
        u2 = min(1, (t - 17.3) / 1.1)
        ex = 650 - 235 * u2 + math.sin(u2 * math.pi) * -36
        ey = 980 - 300 * u2 - math.sin(u2 * math.pi) * 150
        shrink = hs
        place(img, sprite_at("astronauta", t + 2, 3), ex, ey, math.sin(t * 9) * 16,
              scale=0.34 * shrink, hue=PAL["pink"], alpha=0.92)
    d = ImageDraw.Draw(img, "RGBA")
    # particelle eco: anellini e scintille in movimento continuo
    rng = np.random.default_rng(2028)
    for i in range(175):
        sp = 170 + rng.random() * 430
        x = (rng.random() * (W + 140) - t * sp * 0.55) % (W + 140) - 70
        y = (rng.random() * H - t * sp * 0.3) % H
        r = 2 + rng.random() * 6
        col = ECHO_HUES[i % 5]
        if i % 3 == 0:
            d.ellipse([x - r * 1.7, y - r * 1.7, x + r * 1.7, y + r * 1.7],
                      outline=col + (150,), width=2)
        else:
            d.ellipse([x - r, y - r, x + r, y + r], fill=col + (175,))
    if t > 16.6:  # coriandoli twist
        for i in range(70):
            x = (i * 89 + t * 150) % W
            y = (i * 137 + t * 360) % H
            col = [PAL["pink"], PAL["azure"], PAL["sun"], PAL["teal"]][i % 4]
            d.rectangle([x, y, x + 13, y + 7], fill=col + (228,))
    # speed lines nei tratti veloci
    if 5 < t < 8 or 14 < t < 17:
        for i in range(24):
            y = rng.random() * H; x = rng.random() * W
            ln = 80 + rng.random() * 140
            d.line([x, y, x + ln, y], fill=(220, 245, 255, 100), width=3)
    # spirali teleport arrivo/uscita
    if t < 1.7 or t > 18.8:
        cx, cy = hx, hy - 60
        for i in range(22):
            a = t * 13 + i * 0.5; r = 28 + i * 7.5
            col = PAL["azure"] if t < 1.7 else PAL["pink"]
            d.ellipse([cx + math.cos(a) * r - 7, cy + math.sin(a) * r * 0.62 - 7,
                       cx + math.cos(a) * r + 7, cy + math.sin(a) * r * 0.62 + 7],
                      fill=col + (230,))
    # FG cristalli sfocati, parallasse inversa
    img.alpha_composite(fg_layer(), (int(-120 - pan_x * 1.7), int(-100 - math.cos(t * 0.9) * 14)))
    # camera: zoom punch sui clap/atterraggi + respiro continuo + dutch
    zoom = 1.1 + 0.09 * math.sin(t * 3.1)
    for ev in CLAPS + LANDINGS:
        zoom += 0.085 * math.exp(-((t - ev - 0.12) * 3.6) ** 2)
    # grammatica inquadrature (benchmark film): wide -> medium -> ECU
    focal_x, focal_y = W / 2, H / 2
    for t0, t1, z, fx, fy in [(8.2, 9.1, 1.38, 430, 760),      # medium coro
                              (11.0, 11.7, 1.95, 505, 880),     # ECU faccia criceto
                              (16.7, 17.5, 1.8, 360, 900)]:     # ECU pulsante rosso
        if t0 < t < t1:
            u2 = min(1, (t - t0) / 0.28, (t1 - t) / 0.28)
            zoom = zoom * (1 - u2) + z * u2
            focal_x = focal_x * (1 - u2) + fx * u2
            focal_y = focal_y * (1 - u2) + fy * u2
    if 16.7 < t < 17.6:  # pulsante teleport rosso, gag escalation (prop nostro)
        d = ImageDraw.Draw(img, "RGBA")
        press = max(0.0, math.sin((t - 16.7) / 0.9 * math.pi))
        qf.soft_shadow(img, [250, 1010, 470, 1065], alpha=130, blur=12)
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle([255, 905, 465, 1045], 34, fill=(42, 40, 58, 255),
                            outline=INK, width=7)
        d.rounded_rectangle([275, 922, 445, 975], 24, fill=(86, 82, 116, 255))
        by = 905 - int(press * 16)
        img.alpha_composite(qf.radial_glow(300, (255, 60, 80), int(120 + press * 110)),
                            (210, by - 120))
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([292, by - 58, 428, by + 58], fill=(232, 40, 62, 255),
                  outline=INK, width=7)
        d.ellipse([318, by - 44, 378, by - 8], fill=(255, 190, 198, 235))
        d.ellipse([300, 985, 330, 1015], fill=(38, 198, 255, 255), outline=INK, width=4)
    cw, ch = int(W / zoom), int(H / zoom)
    cx0 = int(min(max(focal_x - cw / 2, 0), W - cw))
    cy0 = int(min(max(focal_y - ch / 2, 0), H - ch))
    img = img.crop((cx0, cy0, cx0 + cw, cy0 + ch)).resize((W, H), Image.BILINEAR)
    roll = 2.3 * math.sin(t * 1.7)
    if abs(roll) > 0.4:
        img = img.rotate(roll, resample=Image.BILINEAR, fillcolor=(24, 14, 72, 255))
    return qf.photographic_finish(img, t=t)


# ------------------------------------------------------------ audio eco
def audio(path):
    """Musica+SFX niente voci; eco audio pulito a cascata (tema episodio)."""
    sr = 44100; n = int(sr * DUR); t = np.arange(n) / sr
    bpm = 148; beat = t * bpm / 60
    notes = [587.33, 739.99, 880.0, 739.99, 987.77, 880.0, 739.99, 659.25]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx]
    envv = np.exp(-((beat * 2) % 1) * 4.4)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.25
    mel += np.sin(4 * np.pi * np.cumsum(freq) / sr) * envv * 0.06
    bass_f = np.array([146.83, 110.0, 123.47, 164.81])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.26
    kick = np.sin(2 * np.pi * 54 * t) * np.exp(-(beat % 1) * 9) * 0.5
    rng = np.random.default_rng(8)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.06
    sig = mel + bass + kick + hat
    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur); u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / sr) \
            * np.sin(u * np.pi) * amp
    def clap(when, amp=0.3):
        m = (t >= when) & (t < when + 0.16); u = t[m] - when
        sig[m] += rng.normal(0, 1, m.sum()) * np.exp(-u * 34) * amp
    sweep(0.2, 340, 1700, 0.85, 0.22)                    # teleport arrivo
    for k in range(5):                                   # saluto eco a cascata
        sweep(2.3 + k * 0.42, 700 + k * 130, 1150 + k * 130, 0.3, 0.16 - k * 0.022)
    for lt in LANDINGS:
        sweep(lt, 560, 150, 0.26, 0.19)                  # boing
    for c in CLAPS:                                      # clap + eco clap
        clap(c)
        for k in range(1, 4):
            clap(c + k * 0.21, 0.3 * (0.55 ** k))
    sweep(11.6, 900, 1500, 2.2, 0.09)                    # inseguimento eco
    sweep(14.1, 420, 1050, 2.8, 0.1)                     # onda surf
    for k, f in enumerate([1174.7, 1479.98, 1760.0, 2349.3]):
        sweep(16.8 + k * 0.22, f, f * 1.5, 0.4, 0.12)    # scintille twist
    sweep(19.0, 1700, 260, 0.85, 0.24)                   # teleport via
    # eco audio globale pulito: 3 ripetizioni ritardate attenuate
    dry = sig.copy()
    for delay_s, gain in [(0.21, 0.32), (0.42, 0.18), (0.63, 0.1)]:
        dly = int(delay_s * sr)
        sig[dly:] += dry[:-dly] * gain
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())


def render(out_mp4):
    tmp = "/tmp/ep8eco"; os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
                             "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
                             "-i", "-", "-c:v", "libx264", "-preset", "fast",
                             "-crf", "19", "-pix_fmt", "yuv420p", f"{tmp}/video.mp4"],
                            stdin=subprocess.PIPE)
    thumb = None; prev = None; diffs = []
    for i in range(frames):
        img = render_frame(i / FPS)
        if i == int(9.8 * FPS):
            thumb = img.copy()
        arr = np.asarray(img)
        small = arr[::4, ::4].astype(np.float32)
        if prev is not None:
            diffs.append(np.abs(small - prev).mean())
        prev = small
        proc.stdin.write(arr.tobytes())
    proc.stdin.close(); proc.wait()
    audio(f"{tmp}/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4",
                    "-i", f"{tmp}/audio.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:v", "copy", "-c:a", "aac", "-b:a", "160k", "-shortest", out_mp4],
                   check=True)
    dyn = float(np.mean(diffs) * FPS)
    frozen = float(np.mean(np.array(diffs) < 0.35) * 100)
    print(f"dinamismo {dyn:.0f}/s frozen {frozen:.2f}%")
    return thumb, dyn, frozen


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [0.9, 2.8, 4.2, 6.4, 9.8, 12.6, 15.4, 16.6, 18.2, 19.5]
        sheet = Image.new("RGB", (5 * 288, 2 * 512), (22, 14, 48))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((288, 512)),
                        ((i % 5) * 288, (i // 5) * 512))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep8-stills.png"
        sheet.save(out); print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep8-pianeta-eco-visiva.mp4")
        thumb, dyn, frozen = render(out)
        thumb.save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out, f"dyn={dyn:.0f}/s frozen={frozen:.2f}%")
