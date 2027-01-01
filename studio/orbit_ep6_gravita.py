"""AION ORBIT Ep.6 — Pianeta Gravita' Pazza (ambiente ricco multi-piano).

Hook: "Gravity keeps changing its mind... and so does the floor."
Formula bible: arrivo teleport -> regola assurda (flip su) -> escalation
(parete, zero-g, pinball) -> twist (orbita surf) -> cliffhanger
(mini-roccia clandestina in orbita attorno allo zaino). Criceto cameo
in evidenza in casco-bolla. Max 2 protagonisti, una camera move per
shot, beat temporizzati, niente voci, niente testo in scena.
Ambiente: environment_rich_25d (5 piani parallasse, materiali definiti,
prospettiva atmosferica, FG incorniciante). 60fps, gate dinamismo >=650/s.
"""
from __future__ import annotations
import math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import environment_rich_25d as env
from orbit_ep5_remake_cine import astronaut, INK, PAL

W, H, FPS, DUR = 540, 960, 60, 21.0

# ------------------------------------------------------------ gravita'
# (t_inizio, vettore) — la gravita' cambia idea ogni pochi secondi
G_SCHEDULE = [(0.0, (0, 1)), (3.0, (0, -1)), (6.2, (-1, 0)), (9.4, (0, 0)),
              (13.0, (0, 1)), (13.9, (0, -1)), (14.8, (1, 0)), (15.7, (0, 1)),
              (16.8, (0, 0)), (19.2, (0, 1))]
FLIPS = [t for t, _ in G_SCHEDULE[1:]]
LANDINGS = [1.2, 4.2, 7.4, 13.7, 14.6, 15.4, 16.3, 19.4]

def gravity(t):
    g = G_SCHEDULE[0][1]
    for t0, v in G_SCHEDULE:
        if t >= t0:
            g = v
    return g

# ------------------------------------------------------------ coreografia
# chiave: (t, x, y, rot_gradi, run, ease_verso_prossima)
ASTRO_KEYS = [
    (0.0, 270, 150, 25, 0.2, "fall"), (1.2, 270, 648, 0, 0.0, "hold"),
    (2.9, 238, 648, 0, 0.25, "fall"), (4.2, 270, 322, 180, 0.0, "run"),
    (6.1, 175, 322, 180, 1.0, "fall"), (7.4, 152, 455, 90, 0.0, "run"),
    (9.3, 152, 625, 90, 1.0, "float"), (10.8, 265, 500, 200, 0.55, "float"),
    (12.9, 330, 455, 345, 0.55, "fall"), (13.7, 398, 648, 360, 0.0, "fall"),
    (14.6, 270, 322, 540, 0.0, "fall"), (15.4, 402, 480, 630, 0.0, "fall"),
    (16.3, 270, 648, 720, 0.0, "hold"), (16.8, 270, 648, 720, 0.3, "orbit"),
    (19.1, 270, 648, 720, 0.3, "hold"), (20.1, 270, 648, 720, 0.0, "hold"),
    (21.0, 270, 648, 720, 0.0, "hold"),
]
HAM_KEYS = [  # criceto cameo in evidenza: sempre leggibile, mai extra
    (0.0, 428, 688, 0, 0.0, "hold"), (2.9, 428, 688, 0, 0.4, "fall"),
    (4.3, 398, 330, 180, 0.0, "run"), (6.1, 330, 330, 180, 0.9, "fall"),
    (7.5, 158, 300, 90, 0.0, "run"), (9.3, 158, 470, 90, 0.9, "float"),
    (11.0, 300, 610, 250, 0.6, "float"), (12.9, 215, 545, 370, 0.6, "fall"),
    (13.8, 150, 688, 360, 0.0, "fall"), (14.7, 400, 330, 540, 0.0, "fall"),
    (15.5, 402, 640, 630, 0.0, "fall"), (16.3, 140, 688, 720, 0.0, "hold"),
    (16.8, 140, 688, 720, 0.3, "orbit"), (19.1, 140, 688, 720, 0.3, "hold"),
    (19.6, 408, 672, 720, 0.8, "hold"), (21.0, 408, 672, 720, 0.4, "hold"),
]

def _ease(kind, u):
    if kind == "fall":
        return u ** 1.7
    if kind == "float":
        return u * u * (3 - 2 * u)
    if kind == "run":
        return u
    return u * u * (3 - 2 * u)

def pose_at(keys, t):
    if t <= keys[0][0]:
        k = keys[0]; return k[1], k[2], k[3], k[4]
    for a, b in zip(keys, keys[1:]):
        if a[0] <= t < b[0]:
            u = (t - a[0]) / (b[0] - a[0])
            e = _ease(a[5], u)
            x = a[1] + (b[1] - a[1]) * e
            y = a[2] + (b[2] - a[2]) * e
            rot = a[3] + (b[3] - a[3]) * (u * u * (3 - 2 * u))
            run = a[4] + (b[4] - a[4]) * u
            if a[5] == "orbit":  # surf orbitale attorno al nucleo
                ang = -math.pi / 2 + u * math.pi * 2 * 1.15 + (0 if keys is ASTRO_KEYS else math.pi)
                x = 270 + math.cos(ang) * 205
                y = 485 + math.sin(ang) * 215
                rot = math.degrees(ang) + 90 + (720 if keys is ASTRO_KEYS else 720)
                run = 0.85
            return x, y, rot, run
    k = keys[-1]; return k[1], k[2], k[3], k[4]

def squash_at(t):
    s = 0.0
    for lt in LANDINGS:
        s += 0.38 * math.exp(-((t - lt) * 7) ** 2)
    return min(s, 0.45)

# ------------------------------------------------------------ personaggi extra
def hamster(d, x, y, s, t, run=0.0, wave=0.0):
    """Criceto Livello 2 in casco-bolla: corpo tondo, guance, denti, zaino mini."""
    bob = math.sin(t * 11) * 0.03 * s * (0.4 + run)
    leg = math.sin(t * 17) * 0.3 * run
    for side, ph in ((-1, leg), (1, -leg)):
        fx, fy = x + side * 0.2 * s + ph * s, y + 0.5 * s
        d.line([x + side * 0.14 * s, y + 0.26 * s, fx, fy], fill=INK, width=int(0.15 * s))
        d.line([x + side * 0.14 * s, y + 0.26 * s, fx, fy], fill=(255, 190, 120), width=int(0.09 * s))
        d.ellipse([fx - 0.11 * s, fy - 0.04 * s, fx + 0.14 * s, fy + 0.06 * s], fill=PAL["pink"], outline=INK, width=3)
    # zaino mini + corpo 3 toni
    d.rounded_rectangle([x - 0.46 * s, y - 0.28 * s + bob, x - 0.2 * s, y + 0.3 * s + bob], 10,
                        fill=PAL["teal"], outline=INK, width=3)
    d.ellipse([x - 0.42 * s, y - 0.42 * s + bob, x + 0.42 * s, y + 0.44 * s + bob],
              fill=(255, 190, 120), outline=INK, width=4)
    d.pieslice([x - 0.42 * s, y - 0.42 * s + bob, x + 0.42 * s, y + 0.44 * s + bob], 35, 155, fill=(232, 150, 82))
    d.ellipse([x - 0.26 * s, y + 0.02 * s + bob, x + 0.26 * s, y + 0.42 * s + bob], fill=(255, 240, 220))
    # orecchie + ciuffo
    for side in (-1, 1):
        ex = x + side * 0.3 * s
        d.ellipse([ex - 0.14 * s, y - 0.58 * s + bob, ex + 0.14 * s, y - 0.3 * s + bob],
                  fill=(255, 190, 120), outline=INK, width=3)
        d.ellipse([ex - 0.07 * s, y - 0.5 * s + bob, ex + 0.07 * s, y - 0.36 * s + bob], fill=(255, 150, 170))
    d.polygon([(x - 0.08 * s, y - 0.44 * s + bob), (x + 0.02 * s, y - 0.66 * s + bob),
               (x + 0.12 * s, y - 0.44 * s + bob)], fill=(160, 100, 55), outline=INK)
    # guance, occhi grandi, denti
    for side in (-1, 1):
        d.ellipse([x + side * 0.3 * s - 0.13 * s, y - 0.02 * s + bob,
                   x + side * 0.3 * s + 0.13 * s, y + 0.16 * s + bob], fill=(255, 170, 150, 200))
        ex = x + side * 0.16 * s
        d.ellipse([ex - 0.09 * s, y - 0.26 * s + bob, ex + 0.09 * s, y - 0.04 * s + bob],
                  fill=(255, 255, 255), outline=INK, width=3)
        d.ellipse([ex - 0.04 * s, y - 0.19 * s + bob, ex + 0.04 * s, y - 0.09 * s + bob], fill=INK)
        d.ellipse([ex - 0.015 * s, y - 0.2 * s + bob, ex + 0.025 * s, y - 0.14 * s + bob], fill=(255, 255, 255))
    d.ellipse([x - 0.045 * s, y - 0.06 * s + bob, x + 0.045 * s, y + 0.01 * s + bob], fill=(240, 110, 140), outline=INK, width=2)
    d.rounded_rectangle([x - 0.07 * s, y + 0.05 * s + bob, x + 0.07 * s, y + 0.17 * s + bob], 3,
                        fill=(255, 255, 255), outline=INK, width=2)
    d.line([x, y + 0.05 * s + bob, x, y + 0.17 * s + bob], fill=INK, width=2)
    # braccia: corsa o saluto grande
    for side in (-1, 1):
        if wave and side == 1:
            hx = x + 0.55 * s + math.sin(t * 13) * 0.12 * s
            hy = y - 0.52 * s + bob
        else:
            ph = math.sin(t * 17 + (0 if side < 0 else math.pi)) * 0.32 * run
            hx, hy = x + side * 0.48 * s + ph * s, y + 0.1 * s + bob
        d.line([x + side * 0.34 * s, y - 0.05 * s + bob, hx, hy], fill=INK, width=int(0.13 * s))
        d.line([x + side * 0.34 * s, y - 0.05 * s + bob, hx, hy], fill=(255, 190, 120), width=int(0.08 * s))
        d.ellipse([hx - 0.09 * s, hy - 0.09 * s, hx + 0.09 * s, hy + 0.09 * s], fill=(255, 255, 255), outline=INK, width=3)
    # casco-bolla vetro
    d.ellipse([x - 0.56 * s, y - 0.72 * s + bob, x + 0.56 * s, y + 0.52 * s + bob],
              outline=(170, 230, 255), width=6)
    d.arc([x - 0.5 * s, y - 0.66 * s + bob, x + 0.12 * s, y - 0.1 * s + bob], 165, 285,
          fill=(255, 255, 255), width=6)

def mini_rock(d, x, y, s, t):
    """Clandestino: mini-roccia con occhi, orbita attorno allo zaino."""
    pts = []
    for i in range(8):
        a = i / 8 * math.pi * 2 + t * 2.2
        r = s * (0.78 + 0.22 * math.sin(i * 2.7))
        pts.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.88))
    d.polygon(pts, fill=(150, 138, 205), outline=INK, width=3)
    d.polygon([pts[0], pts[2], (x, y)], fill=(190, 180, 235))
    d.polygon([pts[4], pts[6], (x, y)], fill=(105, 92, 168))
    for side in (-1, 1):
        ex = x + side * 0.3 * s
        d.ellipse([ex - 0.2 * s, y - 0.28 * s, ex + 0.2 * s, y + 0.12 * s],
                  fill=(255, 255, 255), outline=INK, width=2)
        d.ellipse([ex - 0.08 * s, y - 0.16 * s, ex + 0.08 * s, y], fill=INK)
    d.arc([x - 0.24 * s, y + 0.08 * s, x + 0.24 * s, y + 0.42 * s], 15, 165, fill=INK, width=3)
    # cristallino in testa
    d.polygon([(x - 0.14 * s, y - 0.72 * s), (x, y - 1.15 * s), (x + 0.16 * s, y - 0.7 * s)],
              fill=PAL["orange"], outline=INK, width=2)

# ------------------------------------------------------------ oggetti fluttuanti (fisica)
def simulate_props(n=40, seed=5):
    """Pre-simula oggetti con la stessa gravita' dei flip: rimbalzi, spin."""
    rng = np.random.default_rng(seed)
    pos = np.column_stack([rng.uniform(50, W - 50, n), rng.uniform(90, H - 160, n)])
    vel = rng.normal(0, 26, (n, 2))
    kinds = [i % 3 for i in range(n)]  # 0 roccia 1 cristallo 2 bullone metallo
    sizes = rng.uniform(9, 24, n)
    spin = rng.uniform(-2.4, 2.4, n)
    frames = int(FPS * DUR)
    traj = np.zeros((frames, n, 3))
    dt = 1 / FPS
    for f in range(frames):
        t = f / FPS
        gx, gy = gravity(t)
        vel[:, 0] += gx * 840 * dt
        vel[:, 1] += gy * 840 * dt
        if gx == 0 and gy == 0:
            vel *= 0.995
            vel += rng.normal(0, 2.2, (n, 2))  # deriva zero-g
        vel *= 0.998
        pos += vel * dt
        for axis, (lo, hi) in enumerate([(36, W - 36), (70, H - 90)]):
            below, above = pos[:, axis] < lo, pos[:, axis] > hi
            pos[below, axis] = lo; vel[below, axis] = abs(vel[below, axis]) * 0.62
            pos[above, axis] = hi; vel[above, axis] = -abs(vel[above, axis]) * 0.62
        traj[f, :, :2] = pos
        traj[f, :, 2] = spin * t
    return traj, kinds, sizes

PROPS, PROP_KINDS, PROP_SIZES = simulate_props()

def draw_props(d, t):
    f = min(int(t * FPS), len(PROPS) - 1)
    for i in range(PROPS.shape[1]):
        x, y, ang = PROPS[f, i]
        s = PROP_SIZES[i]; kind = PROP_KINDS[i]
        if kind == 0:
            pts = [(x + math.cos(ang + j * 1.26) * s * (0.75 + 0.25 * math.sin(j * 3.1)),
                    y + math.sin(ang + j * 1.26) * s * 0.82) for j in range(5)]
            d.polygon(pts, fill=(128, 112, 190), outline=INK, width=2)
            d.polygon([pts[0], pts[1], (x, y)], fill=(175, 162, 225))
        elif kind == 1:
            tip = (x + math.cos(ang) * s * 1.5, y + math.sin(ang) * s * 1.5)
            l = (x + math.cos(ang + 2.4) * s * 0.55, y + math.sin(ang + 2.4) * s * 0.55)
            r = (x + math.cos(ang - 2.4) * s * 0.55, y + math.sin(ang - 2.4) * s * 0.55)
            d.polygon([l, tip, (x, y)], fill=(255, 190, 110), outline=INK, width=2)
            d.polygon([r, tip, (x, y)], fill=(235, 105, 55), outline=INK, width=2)
        else:
            pts = [(x + math.cos(ang + j * math.pi / 3) * s * 0.8,
                    y + math.sin(ang + j * math.pi / 3) * s * 0.8) for j in range(6)]
            d.polygon(pts, fill=(165, 190, 220), outline=INK, width=2)
            d.ellipse([x - s * 0.3, y - s * 0.3, x + s * 0.3, y + s * 0.3],
                      fill=(90, 115, 150), outline=INK, width=2)

# ------------------------------------------------------------ scena
_LAYERS = {}
def layers():
    if not _LAYERS:
        _LAYERS["sky"] = env.sky_layer(W + 160, H + 160)
        _LAYERS["planet"] = env.planet_layer(W + 160, H + 160)
        _LAYERS["far"] = env.far_layer(W, H)
        _LAYERS["mid"] = env.mid_layer(W, H)
        _LAYERS["fg"] = env.foreground_layer(W, H)
    return _LAYERS

# isole principali (piano azione): pavimento, soffitto, pareti cristallo
MAIN_ISLANDS = [
    dict(cx=270, cy=742, w=405, h=185, seed=101, metal=True, crystals=4),
    dict(cx=270, cy=228, w=380, h=165, seed=102, flip=True, metal=True, crystals=3),
    dict(cx=66, cy=545, w=210, h=105, seed=103, crystals=4),
    dict(cx=474, cy=545, w=210, h=105, seed=104, crystals=4),
    dict(cx=428, cy=782, w=190, h=92, seed=105, crystals=2),
    dict(cx=140, cy=782, w=180, h=88, seed=106, crystals=2),
]

def _paste_parallax(base, layer, ox, oy):
    base.alpha_composite(layer, (int(ox), int(oy)))

_CACHE = {}
def _rays_cache():
    if "rays" not in _CACHE:
        _CACHE["rays"] = [env.god_rays(W, H, i / 6) for i in range(36)]
    return _CACHE["rays"]
def _vig():
    if "vig" not in _CACHE:
        yy, xx = np.mgrid[0:H, 0:W]
        v = 1 - 0.34 * (((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2)
        _CACHE["vig"] = np.clip(v, 0.55, 1).astype(np.float32)
    return _CACHE["vig"]

def render_frame(t):
    L = layers()
    # camera: pan lento + segue astronauta, zoom a respiro/punch sui flip
    ax, ay, arot, arun = pose_at(ASTRO_KEYS, t)
    hx, hy, hrot, hrun = pose_at(HAM_KEYS, t)
    pan_x = math.sin(t * 2.15) * 46 - (ax - W / 2) * 0.14
    pan_y = math.cos(t * 1.75) * 34 - (ay - H / 2) * 0.1
    warn = any(0 <= f - t < 0.38 for f in FLIPS)
    rng = np.random.default_rng(int(t * FPS) + 999)
    shake = 5.5 if warn else (7.0 if any(abs(t - lt) < 0.09 for lt in LANDINGS) else 2.3)
    pan_x += rng.normal(0, shake); pan_y += rng.normal(0, shake)

    img = Image.new("RGBA", (W, H), (34, 22, 92, 255))
    _paste_parallax(img, L["sky"].convert("RGBA"), -80 + pan_x * 0.12, -80 + pan_y * 0.12)
    _paste_parallax(img, L["planet"], -80 + pan_x * 0.2, -80 + pan_y * 0.2)
    _paste_parallax(img, L["far"], -80 + pan_x * 0.38, -80 + pan_y * 0.38)
    _paste_parallax(img, L["mid"], -80 + pan_x * 0.62, -80 + pan_y * 0.62)
    img.alpha_composite(_rays_cache()[int(t * 6) % 36], (0, 0))

    d = ImageDraw.Draw(img, "RGBA")
    # nucleo gravita' centrale: anello pulsante (twist orbitale)
    pulse = 1 + 0.1 * math.sin(t * 4.2)
    core_a = 70 if t < 16.8 else 190
    ring_col = (150, 116, 96) if t < 16.8 else (255, 190, 90)
    for r in (64, 46, 30):
        d.ellipse([270 - r * pulse, 485 - r * pulse, 270 + r * pulse, 485 + r * pulse],
                  outline=ring_col, width=3)
    d.ellipse([270 - 17, 485 - 17, 270 + 17, 485 + 17],
              fill=(255, 214, 120) if t >= 16.8 else (176, 150, 110), outline=INK, width=3)
    # isole principali con parallasse pieno
    for idx_i, spec in enumerate(MAIN_ISLANDS):
        s = dict(spec)
        s["cx"] += pan_x + math.sin(t * 1.7 + idx_i * 1.9) * 5
        s["cy"] += pan_y + math.sin(t * 2.1 + idx_i * 2.6) * 7  # isole galleggianti
        env.rock_island(d, **s)
    # ombre di contatto sulle superfici (secondo orientamento)
    for (cx, cy, rot, sc) in [(ax, ay, arot, 150), (hx, hy, hrot, 104)]:
        gx, gy = gravity(t)
        if gx or gy:
            sx, sy = cx + pan_x + gx * sc * 0.62, cy + pan_y + gy * sc * 0.62
            d.ellipse([sx - sc * 0.42, sy - 11, sx + sc * 0.42, sy + 11], fill=(28, 20, 64))
    draw_props(d, t)
    # polvere luminosa in primo piano
    rng2 = np.random.default_rng(77)
    for i in range(90):
        sp = 70 + rng2.random() * 170
        x = (rng2.random() * W + t * sp * (0.4 + gravity(t)[0])) % W
        y = (rng2.random() * H + t * sp * (0.25 + gravity(t)[1] * 0.8)) % H
        r = 1.2 + rng2.random() * 2.6
        d.ellipse([x - r, y - r, x + r, y + r], fill=(214, 205, 190))

    # personaggi su layer propri, ruotati secondo la gravita'
    def place(draw_fn, cx, cy, rot, size, scale=1.0, **kw):
        layer = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
        ld = ImageDraw.Draw(layer, "RGBA")
        draw_fn(ld, 210, 210, size, t, **kw)
        if scale != 1.0:
            ns = max(24, int(420 * scale))
            layer = layer.resize((ns, ns), Image.LANCZOS)
            canvas = Image.new("RGBA", (420, 420), (0, 0, 0, 0))
            canvas.alpha_composite(layer, ((420 - ns) // 2, (420 - ns) // 2))
            layer = canvas
        layer = layer.rotate(-rot, resample=Image.BICUBIC, center=(210, 210))
        img.alpha_composite(layer, (int(cx + pan_x - 210), int(cy + pan_y - 210)))

    wave = 1.0 if (t < 2.9 or t > 19.4) else 0.0
    ham_scale = 142 if t > 19.4 else 126  # cameo finale in evidenza
    place(hamster, hx, hy + math.sin(t * 7.3) * 6, hrot, ham_scale, run=max(hrun, 0.45), wave=wave)
    shrink = 1.0
    if t > 20.15:  # teleport out
        shrink = max(0.08, 1 - (t - 20.15) / 0.8)
    place(astronaut, ax, ay, arot, 186, scale=shrink, run=max(arun, 0.5), squash=squash_at(t) + 0.05 * math.sin(t * 8.1))
    # mini-roccia: prima fluttua, poi orbita lo zaino (clandestino)
    if t > 16.3:
        oa = t * 4.6
        rx = ax + math.cos(oa) * 108 * shrink - 30
        ry = ay - 42 + math.sin(oa) * 62 * shrink
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([ax + pan_x - 138, ay + pan_y - 104, ax + pan_x + 78, ay + pan_y + 20],
                  outline=(210, 180, 120), width=2)
        mini_rock(d, rx + pan_x, ry + pan_y, 30 * shrink, t)
    # spirali teleport arrivo/uscita
    d = ImageDraw.Draw(img, "RGBA")
    if t < 1.25 or t > 19.9:
        cx, cy = ax + pan_x, ay + pan_y - 40
        for i in range(30):
            a = t * 13 + i * 0.52; r = 22 + i * 5.2
            col = PAL["azure"] if t < 1.25 else PAL["pink"]
            d.ellipse([cx + math.cos(a) * r - 5, cy + math.sin(a) * r * 0.6 - 5,
                       cx + math.cos(a) * r + 5, cy + math.sin(a) * r * 0.6 + 5],
                      fill=col + (225,))
    # speed lines radiali durante cadute/pinball
    falling = any(f + 0.05 < t < f + 1.3 for f in FLIPS) or t < 1.2 or 16.8 < t < 19.2
    if falling:
        for i in range(30):
            a = rng.random() * math.pi * 2
            r0 = 190 + rng.random() * 130; r1 = r0 + 60 + rng.random() * 90
            cx, cy = W / 2, H / 2
            d.line([cx + math.cos(a) * r0, cy + math.sin(a) * r0,
                    cx + math.cos(a) * r1, cy + math.sin(a) * r1],
                   fill=(185, 200, 235), width=2)
    # scie di gravita': vento visibile nella direzione del flip, sempre vivo
    gx, gy = gravity(t)
    if gx == 0 and gy == 0:
        gx, gy = 0.7, 0.7
    rng3 = np.random.default_rng(1234)
    for i in range(64):
        bx, by = rng3.random() * (W + 160), rng3.random() * (H + 160)
        sp = 420 + rng3.random() * 420
        x = (bx + gx * t * sp) % (W + 160) - 80
        y = (by + gy * t * sp) % (H + 160) - 80
        ln = 26 + rng3.random() * 46
        col = [(190, 220, 255), (255, 214, 140), (170, 255, 230)][i % 3]
        d.line([x, y, x - gx * ln, y - gy * ln], fill=col, width=3)
    # foreground incorniciante (parallasse inversa)
    _paste_parallax(img, L["fg"], -100 - pan_x * 1.5, -100 - pan_y * 1.5)

    # camera zoom punch + dutch roll sui flip
    zoom = 1.1 + 0.11 * math.sin(t * 2.35)
    for f in FLIPS:
        zoom += 0.1 * math.exp(-((t - f - 0.25) * 3.2) ** 2)
    if 9.4 < t < 13.0:
        zoom += 0.07 * math.sin((t - 9.4) / 3.6 * math.pi)  # push zero-g
    cw, ch = int(W / zoom), int(H / zoom)
    box = ((W - cw) // 2, (H - ch) // 2)
    img = img.crop((box[0], box[1], box[0] + cw, box[1] + ch)).resize((W, H), Image.LANCZOS)
    roll = 6.5 * math.sin(t * 1.8) + sum(13 * math.exp(-((t - f - 0.45) * 2.6) ** 2) * (1 if i % 2 == 0 else -1)
               for i, f in enumerate(FLIPS))
    if abs(roll) > 0.4:
        img = img.rotate(roll, resample=Image.BICUBIC, fillcolor=(34, 22, 92, 255))
    # finishing: vignetta + grana leggera
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    arr *= _vig()[..., None]
    arr += np.random.default_rng(int(t * FPS)).normal(0, 3.2, arr.shape)
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))

# ------------------------------------------------------------ audio
def audio(path):
    sr = 44100; n = int(sr * DUR); t = np.arange(n) / sr
    bpm = 140; beat = t * bpm / 60
    notes = [440.0, 523.25, 659.25, 587.33, 783.99, 659.25, 523.25, 587.33]
    idx = (beat * 2).astype(int) % len(notes)
    freq = np.array(notes)[idx] * (1 + 0.5 * ((beat // 8) % 2))
    envv = np.exp(-((beat * 2) % 1) * 4)
    mel = np.sin(2 * np.pi * np.cumsum(freq) / sr) * envv * 0.3
    bass_f = np.array([110.0, 87.31, 130.81, 98.0])[(beat // 2).astype(int) % 4]
    bass = np.sin(2 * np.pi * np.cumsum(bass_f) / sr) * 0.28
    kick = np.sin(2 * np.pi * 52 * t) * np.exp(-(beat % 1) * 9) * 0.52
    rng = np.random.default_rng(4)
    hat = rng.normal(0, 1, n) * np.exp(-((beat * 2 + 0.5) % 1) * 18) * 0.07
    sig = mel + bass + kick + hat
    def sweep(when, f0, f1, dur, amp):
        m = (t >= when) & (t < when + dur); u = (t[m] - when) / dur
        sig[m] += np.sin(2 * np.pi * np.cumsum(np.linspace(f0, f1, m.sum())) / sr) * np.sin(u * np.pi) * amp
    sweep(0.25, 320, 1500, 0.8, 0.24)          # teleport arrivo
    for i, f in enumerate(FLIPS):               # whoosh flip alternati su/giu'
        sweep(f, 1600 if i % 2 == 0 else 350, 320 if i % 2 == 0 else 1650, 0.55, 0.2)
    for lt in LANDINGS:                          # boing atterraggi
        sweep(lt, 520, 150, 0.28, 0.22)
    sweep(10.2, 700, 1400, 1.6, 0.12)            # zero-g sparkle
    sweep(16.9, 520, 1560, 1.8, 0.16)            # twist orbitale
    sweep(20.15, 1500, 260, 0.8, 0.26)           # teleport via
    sig = np.clip(sig, -0.92, 0.92)
    import wave
    with wave.open(path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())

def render(out_mp4):
    tmp = "/tmp/ep6gravita"; os.makedirs(tmp, exist_ok=True)
    frames = int(FPS * DUR)
    proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                             "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                             "-vf", "scale=720:1280:flags=lanczos,unsharp=5:5:0.6",
                             "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                             "-pix_fmt", "yuv420p", f"{tmp}/video.mp4"], stdin=subprocess.PIPE)
    thumb = None
    for i in range(frames):
        img = render_frame(i / FPS)
        if i == int(17.6 * FPS):
            thumb = img.copy()
        proc.stdin.write(np.asarray(img).tobytes())
    proc.stdin.close(); proc.wait()
    audio(f"{tmp}/audio.wav")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", f"{tmp}/video.mp4", "-i", f"{tmp}/audio.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "copy", "-c:a", "aac",
                    "-b:a", "160k", "-shortest", out_mp4], check=True)
    return thumb

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "stills":
        times = [0.7, 1.6, 3.6, 5.2, 8.0, 11.2, 14.2, 16.4, 17.8, 20.0]
        sheet = Image.new("RGB", (5 * 270, 2 * 480), (20, 14, 44))
        for i, tt in enumerate(times):
            sheet.paste(render_frame(tt).resize((270, 480)), ((i % 5) * 270, (i // 5) * 480))
        out = sys.argv[2] if len(sys.argv) > 2 else "/tmp/ep6-stills.png"
        sheet.save(out); print("stills", out)
    else:
        out = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser(
            "~/workspace/your_files/aion-orbit-ep6-pianeta-gravita-pazza.mp4")
        thumb = render(out)
        thumb.resize((720, 1280)).save(out.rsplit(".mp4", 1)[0] + ".thumb.png")
        print("rendered", out)
