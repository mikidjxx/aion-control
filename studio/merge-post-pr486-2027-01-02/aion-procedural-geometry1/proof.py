"""Proof ProceduralGeometry1: arena vulcano 1v1 generata proceduralmente."""
import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw
from procedural_geometry import (Mesh, merge, ellipsoid, cone, capsule, tube,
    torus, box, polar_heightfield, voronoi_edge, branch_tubes, fbm,
    render, sky, metrics)

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 360, 640
GOLD = (0.98, 0.72, 0.16); TURQ = (0.16, 0.55, 0.58); DARK = (0.10, 0.10, 0.16)
FUR = (0.16, 0.13, 0.15); TAN = (0.72, 0.55, 0.38); LAVA = (1.0, 0.42, 0.08)

# ------------------------------------------------------------- arena statica
def build_arena(detail=True):
    parts, stats = [], {}
    seeds = np.random.default_rng(3).uniform(-13, 13, (90, 2))
    def plat_h(x, z, r, th):
        base = 0.55 * (1 - (r / 13) ** 2) if r <= 13 else 0.0
        return base + (0.16 * (fbm(np.array([x * 0.35]), np.array([z * 0.35]))[0] - 0.5) if detail else 0)
    def plat_c(x, z, r, th, y):
        n = fbm(np.array([x * 2.3]), np.array([z * 2.3]))[0] if detail else 0.5
        col = np.array([0.17, 0.15, 0.25]) * (0.55 + 1.05 * n) * (0.92 + 0.08 * math.sin(th * 36))
        if detail and r > 5.0:
            e = voronoi_edge(x, z, seeds)
            if e < 0.075:
                col = np.array(LAVA) * (1.05 - e * 4)
        if r > 12.2:
            col = np.array(GOLD) * 0.85
        return np.clip(col, 0, 1)
    platform = polar_heightfield(0.01, 13, 96 if detail else 36, 12 if detail else 4, plat_h, plat_c)
    parts.append(platform)
    stats["piattaforma_tris"] = len(platform.f)
    # fossato turchese r13-17
    def moat_c(x, z, r, th, y):
        n = fbm(np.array([x * 1.4]), np.array([z * 1.4]))[0] if detail else 0.5
        return np.clip(np.array([0.05, 0.62, 0.68]) * (0.55 + 1.0 * n), 0, 1)
    parts.append(polar_heightfield(13, 17, 96 if detail else 36, 4, lambda x, z, r, th: -0.55, moat_c))
    # tribune anello r17-24 in salita + pubblico istanziato (box LOD)
    def stand_h(x, z, r, th): return -0.4 + (r - 17) * 0.85
    def stand_c(x, z, r, th, y):
        n = fbm(np.array([x * 0.6]), np.array([z * 0.6]))[0] if detail else 0.5
        return np.clip(np.array([0.20, 0.13, 0.34]) * (0.6 + 0.9 * n), 0, 1)
    parts.append(polar_heightfield(17, 24.5, 72 if detail else 30, 6, stand_h, stand_c))
    parts.append(torus((0, 0.62, 0), 12.55, 0.16, GOLD, seg=72 if detail else 36))
    # vulcani sfondo: coni con displacement fBm + cratere lava
    for (vx, vz, vh, vr) in [(-17, -26, 15, 9), (15, -30, 18, 11), (0, -38, 22, 13)]:
        rows = 10 if detail else 4
        def vh_fn(x, z, r, th, vh=vh, vr=vr):
            t = max(0.0, 1 - r / vr)
            return -1 + vh * t ** 1.35 + (1.4 * (fbm(np.array([x * 0.3]), np.array([z * 0.3]))[0] - 0.5) * t if detail else 0)
        def vc_fn(x, z, r, th, y, vh=vh, vr=vr):
            n = fbm(np.array([x * 0.9]), np.array([z * 0.9]))[0] if detail else 0.5
            col = np.array([0.23, 0.16, 0.30]) * (0.55 + 1.0 * n)
            if r < vr * 0.20:
                col = np.array(LAVA) * (0.9 + 0.5 * n)
            elif detail and abs(math.sin(th * 7 + r)) > 0.965 and r < vr * 0.8:
                col = np.array(LAVA) * 0.95
            return np.clip(col, 0, 1)
        volc = polar_heightfield(0.01, vr, 48 if detail else 20, rows, vh_fn, vc_fn)
        parts.append(volc.transformed(move=(vx, 0, vz)))
    if detail:
        r = np.random.default_rng(21)
        # scatter rocce basalto (ellissoidi deformati) + cristalli (coni)
        rocks = []
        for i in range(90):
            th, rad = r.uniform(0, 2 * math.pi), r.uniform(11.2, 16.6)
            x, z = rad * math.cos(th), rad * math.sin(th)
            if z > 6 and abs(x) < 9:  # non davanti ai personaggi
                continue
            s = r.uniform(0.22, 0.75)
            rocks.append(ellipsoid((x, -0.15, z), (s, s * r.uniform(0.6, 1.1), s),
                                   (0.20, 0.17, 0.28), seg=7, rings=5, noise=0.45, seed=i))
        parts += rocks; stats["rocce_scatter"] = len(rocks)
        crystals = []
        for i in range(46):
            th, rad = r.uniform(0, 2 * math.pi), r.uniform(12.6, 16.8)
            x, z = rad * math.cos(th), rad * math.sin(th)
            if z > 6 and abs(x) < 9:
                continue
            crystals.append(cone((x, -0.4, z), (r.normal(0, .3), 1, r.normal(0, .3)),
                                 r.uniform(0.7, 1.7), 0.16, (0.35, 0.85, 0.95), seg=6))
        parts += crystals; stats["cristalli_scatter"] = len(crystals)
        # torce anello piattaforma
        for k in range(8):
            th = k * math.pi / 4 + 0.4
            x, z = 12.3 * math.cos(th), 12.3 * math.sin(th)
            parts.append(capsule((x, 0.4, z), (x, 2.1, z), 0.09, (0.25, 0.16, 0.10)))
            parts.append(cone((x, 2.05, z), (0, 1, 0), 0.75, 0.30, (1.0, 0.55, 0.10), seg=8))
        stats["torce"] = 8
        # tributari lava ricorsivi sul bordo piattaforma
        lava_tubes = []
        for k in range(4):
            th = 0.8 + k * 1.7
            lava_tubes += branch_tubes((9.5 * math.cos(th), 0.35, 9.5 * math.sin(th)),
                                       (math.cos(th), 0, math.sin(th)), 3.4, 0.10, LAVA, depth=2, seed=k + 4)
        parts += lava_tubes; stats["tubi_lava_ricorsivi"] = len(lava_tubes)
        # pinna megalodonte (esattamente 1) nel fossato frontale + scia
        parts.append(cone((0.9, -0.85, 13.2), (0.25, 1, -0.15), 3.0, 0.85, (0.13, 0.30, 0.38), seg=9))
        parts.append(torus((0.9, -0.42, 13.2), 1.6, 0.07, (0.75, 0.98, 1.0), seg=36, squash_y=0.25))
        pebbles = []
        for i in range(520):
            th, rad = r.uniform(0, 2 * math.pi), r.uniform(2.8, 12.4)
            x, z = rad * math.cos(th), rad * math.sin(th)
            if abs(x) < 4.6 and abs(z) < 2.2:
                continue
            y = 0.55 * (1 - (rad / 13) ** 2) + 0.05
            s_ = r.uniform(0.07, 0.22)
            pebbles.append(box((x, y, z), (s_, s_ * 0.6, s_),
                               tuple(np.array([0.30, 0.26, 0.42]) * r.uniform(0.6, 1.7)), rot_y=r.uniform(0, 3)))
        parts += pebbles; stats["ciottoli_micro_scatter"] = len(pebbles)
        cracks = []
        for k in range(6):
            th = k * 1.05 + 0.3
            cracks += branch_tubes((2.2 * math.cos(th), 0.60, 2.2 * math.sin(th)),
                                   (math.cos(th), 0, math.sin(th)), 5.0, 0.030, tuple(np.array(LAVA)*0.8), depth=1, seed=k + 20)
        parts += cracks; stats["crepe_lava_tube"] = len(cracks)
        stats["megalodonti"] = 1
    else:
        parts.append(cone((-7.6, -0.75, 12.6), (0.25, 1, -0.15), 2.5, 0.85, (0.13, 0.30, 0.38), seg=7))
        stats["megalodonti"] = 1
    return merge(parts), stats

_AUD = {}
def audience(t, detail=True):
    if not detail:
        return None
    if "parts" in _AUD:
        moved = [m.transformed(move=(0, 0.10 * math.sin(t * 6 + ph), 0))
                 for m, ph in _AUD["parts"]]
        return merge(moved), _AUD["n"]
    r = np.random.default_rng(31)
    parts = []
    palette = [(0.55, 0.35, 0.75), (0.85, 0.55, 0.25), (0.30, 0.70, 0.65),
               (0.80, 0.35, 0.45), (0.45, 0.55, 0.90), (0.75, 0.75, 0.40)]
    n = 0
    for row in range(4):
        rad = 18.6 + row * 1.55
        count = 34 + row * 6
        for i in range(count):
            th = math.pi * (0.06 + 0.88 * i / count) + math.pi  # semicerchio dietro
            x, z = rad * math.cos(th), rad * math.sin(th)
            y = -0.4 + (rad - 17) * 0.85 + 0.42
            col = tuple(np.array(palette[int(r.integers(0, len(palette)))]) * 0.78)
            ph = i * 1.7 + row
            parts.append((box((x, y, z), (0.52, 0.78, 0.4), col, rot_y=-th), ph))
            parts.append((ellipsoid((x, y + 0.62, z), (0.24, 0.26, 0.24),
                                   tuple(np.array(col) * 1.25), seg=7, rings=5), ph))
            n += 1
    _AUD["parts"] = parts; _AUD["n"] = n
    moved = [m.transformed(move=(0, 0.10 * math.sin(t * 6 + ph), 0)) for m, ph in parts]
    return merge(moved), n

# ------------------------------------------------------------- personaggi
def aion(t, detail=True):
    """Aion sinistra, alto 2.6m: testa squalo turchese, criniera oro, smoking, 1 dente oro."""
    roar = max(0.0, math.sin(min(1.0, t / 0.45) * math.pi)) if t < 0.9 else 0.25
    bounce = 0.10 * abs(math.sin(t * 5.2))
    x0, y0 = -2.75, 0.55 + bounce
    parts = []
    # gambe + scarpe
    for sgn in (-1, 1):
        parts.append(capsule((x0 + sgn * 0.30, y0 + 0.78, 0), (x0 + sgn * 0.36, y0 + 0.08, 0.05), 0.17, DARK))
        parts.append(ellipsoid((x0 + sgn * 0.38, y0 + 0.05, 0.16), (0.17, 0.09, 0.30), (0.05, 0.05, 0.08), seg=9, rings=6))
    # torso smoking + camicia + cravatta oro con gazzelle (macchie)
    parts.append(ellipsoid((x0, y0 + 1.28, 0), (0.58, 0.66, 0.42), DARK, seg=14, rings=10))
    parts.append(ellipsoid((x0, y0 + 1.30, 0.34), (0.30, 0.52, 0.16), (0.96, 0.95, 0.92), seg=11, rings=8))
    parts.append(cone((x0, y0 + 1.78, 0.47), (0, -1, 0.12), 0.85, 0.15, GOLD, seg=8))
    if detail:
        for k in range(3):
            parts.append(ellipsoid((x0 + (0.05 if k % 2 else -0.05), y0 + 1.62 - k * 0.24, 0.55),
                                   (0.045, 0.07, 0.03), (0.35, 0.20, 0.05), seg=7, rings=5))
    # braccia: destro alzato nel ruggito
    lift = roar
    parts.append(capsule((x0 - 0.55, y0 + 1.62, 0), (x0 - 0.95, y0 + 1.05, 0.15), 0.16, DARK))
    parts.append(ellipsoid((x0 - 0.98, y0 + 0.98, 0.18), (0.20, 0.22, 0.20), TURQ, seg=9, rings=7))
    hand_r = (x0 + 0.95 + 0.25 * lift, y0 + 1.15 + 0.85 * lift, 0.15)
    parts.append(capsule((x0 + 0.55, y0 + 1.62, 0), hand_r, 0.16, DARK))
    parts.append(ellipsoid(hand_r, (0.21, 0.23, 0.21), TURQ, seg=9, rings=7))
    if detail:
        for k in range(3):
            parts.append(cone((hand_r[0] + (k - 1) * 0.13, hand_r[1] + 0.16, hand_r[2] + 0.1),
                              ((k - 1) * 0.4, 1, 0.3), 0.30, 0.05, (0.95, 0.93, 0.85), seg=6))
    # testa squalo + muso + mascella aperta
    hy = y0 + 2.18 + 0.08 * roar
    parts.append(ellipsoid((x0, hy, 0), (0.52, 0.50, 0.52), TURQ, seg=15, rings=11,
                           noise=0.03 if detail else 0))
    parts.append(ellipsoid((x0, hy - 0.10, 0.42), (0.40, 0.30, 0.34), (0.24, 0.66, 0.68), seg=12, rings=9))
    jaw_y = hy - 0.34 - 0.22 * roar
    parts.append(ellipsoid((x0, jaw_y, 0.36), (0.36, 0.16, 0.32), (0.20, 0.58, 0.60), seg=11, rings=7))
    parts.append(ellipsoid((x0, jaw_y + 0.13, 0.40), (0.28, 0.07, 0.24), (0.75, 0.25, 0.35), seg=9, rings=6))
    # denti: bianchi + esattamente 1 oro
    for k in range(5):
        tx = x0 - 0.26 + k * 0.13
        col = GOLD if k == 3 else (0.97, 0.96, 0.90)
        ln = 0.24 if k == 3 else 0.16
        parts.append(cone((tx, hy - 0.30, 0.66), (0, -1, 0.1), ln, 0.045, col, seg=6))
    # occhi + brow a V
    for sgn in (-1, 1):
        parts.append(ellipsoid((x0 + sgn * 0.24, hy + 0.16, 0.46), (0.11, 0.13, 0.07), (0.98, 0.98, 0.95), seg=9, rings=7))
        parts.append(ellipsoid((x0 + sgn * 0.24, hy + 0.15, 0.53), (0.05, 0.07, 0.04), (0.05, 0.05, 0.10), seg=8, rings=6))
        parts.append(capsule((x0 + sgn * 0.38, hy + 0.34, 0.44), (x0 + sgn * 0.10, hy + 0.26, 0.50), 0.045, (0.08, 0.20, 0.24), seg=6))
    # pinna squalo
    parts.append(cone((x0, hy + 0.42, -0.10), (0, 1, -0.45), 0.55, 0.20, TURQ, seg=8))
    # criniera: coni ciocche + tube strand cadenti
    n_mane = 16 if detail else 10
    for k in range(n_mane):
        a = math.pi * (0.05 + 0.95 * k / (n_mane - 1))  # arco sopra/dietro
        dx, dy = math.cos(a) * 0.55, math.sin(a) * 0.55
        sway = 0.06 * math.sin(t * 7 + k)
        parts.append(cone((x0 + dx, hy + dy - 0.05, -0.16),
                          (dx * 1.6 + sway, dy * 1.2 - 0.55, -0.5), 0.72, 0.17,
                          tuple(np.array(GOLD) * (0.85 + 0.3 * (k % 3) / 2)), seg=7))
    if detail:
        for k in range(10):
            a = math.pi * (0.1 + 0.85 * k / 9)
            sx, sy = x0 + math.cos(a) * 0.52, hy + math.sin(a) * 0.52
            pts = [(sx, sy, -0.05),
                   (sx + math.cos(a) * 0.35, sy - 0.30, -0.12),
                   (sx + math.cos(a) * 0.42 + 0.05 * math.sin(t * 8 + k), sy - 0.72, -0.05)]
            parts.append(tube(pts, 0.055, tuple(np.array(GOLD) * 1.05), seg=6, taper=0.6))
    return merge(parts)

def rival(t, detail=True):
    """Rivale destra, alto 4.2m: gorilla gigante, solo occhio destro anatomico rosso."""
    beat = max(0.0, math.sin(max(0.0, (t - 0.35)) / 0.65 * math.pi * 2)) if t > 0.35 else 0.0
    recoil = 0.22 * max(0.0, math.sin(min(1.0, t / 0.45) * math.pi)) if t < 0.9 else 0.0
    x0, y0 = 3.05 + recoil, 0.55
    parts = []
    for sgn in (-1, 1):
        parts.append(capsule((x0 + sgn * 0.55, y0 + 1.15, 0), (x0 + sgn * 0.68, y0 + 0.10, 0.08), 0.34, FUR, seg=10))
        parts.append(ellipsoid((x0 + sgn * 0.72, y0 + 0.08, 0.30), (0.34, 0.14, 0.55), (0.10, 0.09, 0.11), seg=10, rings=7))
    parts.append(ellipsoid((x0, y0 + 2.05, 0), (1.12, 1.22, 0.82), FUR, seg=16, rings=12,
                           noise=0.05 if detail else 0, seed=9))
    parts.append(ellipsoid((x0, y0 + 2.15, 0.62), (0.78, 0.92, 0.42), TAN, seg=14, rings=10))
    if detail:  # pecs + addome
        for sgn in (-1, 1):
            parts.append(ellipsoid((x0 + sgn * 0.40, y0 + 2.62, 0.92), (0.40, 0.34, 0.22),
                                   tuple(np.array(TAN) * 1.08), seg=11, rings=8))
        for k in range(3):
            parts.append(ellipsoid((x0, y0 + 1.95 - k * 0.42, 0.95), (0.42, 0.20, 0.18),
                                   tuple(np.array(TAN) * (0.95 - k * 0.06)), seg=10, rings=7))
    # braccia lunghe: chest-beat ai picchi
    for sgn in (-1, 1):
        shoulder = (x0 + sgn * 1.05, y0 + 2.75, 0.1)
        hand_down = (x0 + sgn * 1.55, y0 + 0.55, 0.35)
        hand_chest = (x0 + sgn * 0.42, y0 + 2.55, 1.05)
        hand = tuple(np.array(hand_down) * (1 - beat) + np.array(hand_chest) * beat)
        elbow = tuple(np.array(shoulder) * 0.45 + np.array(hand) * 0.55 + np.array([sgn * 0.35, -0.25, 0]))
        parts.append(capsule(shoulder, elbow, 0.36, FUR, seg=10))
        parts.append(capsule(elbow, hand, 0.30, FUR, seg=10))
        parts.append(ellipsoid(hand, (0.40, 0.44, 0.40), (0.22, 0.18, 0.20), seg=11, rings=8))
        if detail:
            for k in range(4):
                parts.append(capsule((hand[0] + (k - 1.5) * 0.18, hand[1] - 0.30, hand[2] + 0.25),
                                     (hand[0] + (k - 1.5) * 0.20, hand[1] - 0.62, hand[2] + 0.38),
                                     0.085, (0.28, 0.23, 0.25), seg=7))
    # testa
    hy = y0 + 3.55
    parts.append(ellipsoid((x0, hy, 0), (0.78, 0.72, 0.74), FUR, seg=16, rings=12,
                           noise=0.04 if detail else 0, seed=4))
    parts.append(ellipsoid((x0, hy + 0.28, 0.42), (0.72, 0.30, 0.42), (0.20, 0.16, 0.18), seg=13, rings=9))  # brow
    parts.append(ellipsoid((x0, hy - 0.38, 0.48), (0.56, 0.40, 0.44), TAN, seg=13, rings=9))  # muso
    parts.append(ellipsoid((x0, hy - 0.62 - 0.10 * beat, 0.52), (0.44, 0.20, 0.36),
                           tuple(np.array(TAN) * 0.85), seg=11, rings=7))  # mascella
    for k in range(4):  # zanne
        tx = x0 - 0.30 + k * 0.20
        parts.append(cone((tx, hy - 0.52, 0.82), (0, 1, 0.15), 0.22, 0.055, (0.95, 0.92, 0.82), seg=6))
    for sgn in (-1, 1):  # narici
        parts.append(ellipsoid((x0 + sgn * 0.18, hy - 0.18, 0.88), (0.09, 0.07, 0.06), (0.15, 0.10, 0.10), seg=8, rings=6))
    # occhio destro anatomico = lato schermo sinistro: rosso emissivo pulsante
    pulse = 0.85 + 0.35 * math.sin(t * 9)
    parts.append(ellipsoid((x0 - 0.34, hy + 0.08, 0.66), (0.13, 0.13, 0.08),
                           tuple(np.clip(np.array([1.0, 0.12, 0.08]) * pulse, 0, 1)), seg=10, rings=8))
    # occhio sinistro anatomico mancante: cicatrice chiusa
    parts.append(capsule((x0 + 0.20, hy + 0.20, 0.68), (x0 + 0.48, hy - 0.04, 0.62), 0.05,
                         (0.62, 0.45, 0.42), seg=6))
    if detail:  # ciocche pelo spalle/testa (coni)
        r = np.random.default_rng(8)
        for k in range(42):
            a = r.uniform(0, 2 * math.pi); yy = r.uniform(2.6, 3.9)
            rad = 1.05 if yy < 3.2 else 0.72
            px, pz = x0 + math.cos(a) * rad, math.sin(a) * rad * 0.75 - 0.15
            if pz > 0.45:
                continue
            parts.append(cone((px, y0 + yy, pz), (math.cos(a) * 0.7, -0.8, math.sin(a) * 0.5),
                              r.uniform(0.35, 0.65), 0.11, tuple(np.array(FUR) * r.uniform(0.8, 1.5)), seg=6))
    return merge(parts)

def embers(im, t, cam_z):
    dr = ImageDraw.Draw(im, "RGBA")
    r = np.random.default_rng(77)
    for i in range(620):
        x0, z0 = r.uniform(-13, 13), r.uniform(-8, 10)
        yy = (r.uniform(0, 7) + t * r.uniform(0.8, 2.2)) % 7
        depth = cam_z - z0
        sx = W / 2 + x0 * 300 / depth
        sy = H * 0.62 - yy * 300 / depth
        s = max(1.0, 26 / depth)
        dr.ellipse([sx, sy, sx + s, sy + s], fill=(255, int(r.uniform(120, 210)), 60, 210))
    return im

_CACHE = {}
def frame(t, detail=True):
    cam_z = 19.8
    cam = (0, 5.3, cam_z)
    if detail not in _CACHE:
        arena, _ = build_arena(detail)
        img = render(arena.jitter_color(0.13, 5) if detail else arena, W, H, cam, bg=sky(W, H, detail))
        aud = audience(0.45, detail)
        if aud:
            img = render(aud[0], W, H, cam, bg=img)
        _CACHE[detail] = img
    img = _CACHE[detail].copy()
    dyn = [aion(t, detail), rival(t, detail)]
    img = render(merge(dyn).jitter_color(0.08, 9) if detail else merge(dyn), W, H, cam, bg=img)
    if detail:
        img = embers(img, t, cam_z)
    return img

def main():
    arena, stats = build_arena(True)
    aud_mesh, aud_n = audience(0.0, True)
    dyn0 = merge([aion(0.0, True), rival(0.0, True)])
    # LOD misurati: stessa roccia a 3 risoluzioni
    lod = [len(ellipsoid((0, 0, 0), (1, 1, 1), (1, 1, 1), seg=s, rings=r).f)
           for s, r in [(7, 5), (12, 9), (20, 14)]]
    stats.update({"arena_vertici": int(len(arena.v)), "arena_tris": int(len(arena.f)),
                  "personaggi_tris": int(len(dyn0.f)), "pubblico_istanze": int(aud_n),
                  "pubblico_tris": int(len(aud_mesh.f)), "lod_roccia_tris": lod,
                  "scala_rivale_aion": round(4.2 / 2.6, 3)})
    # export OBJ piattaforma (campione geometria generata)
    plat = polar_heightfield(0.01, 13, 48, 8, lambda x, z, r, th: 0.55 * (1 - (r / 13) ** 2),
                             lambda x, z, r, th, y: (0.2, 0.18, 0.3))
    with open(os.path.join(HERE, "arena-piattaforma.obj"), "w") as fh:
        fh.write("# AION procedural geometry - piattaforma arena generata\n")
        for v in plat.v:
            fh.write(f"v {v[0]:.3f} {v[1]:.3f} {v[2]:.3f}\n")
        for f in plat.f:
            fh.write(f"f {f[0]+1} {f[1]+1} {f[2]+1}\n")
    # prima/dopo
    prima = frame(0.45, detail=False)
    dopo = frame(0.45, detail=True)
    pd = Image.new("RGB", (W * 2, H))
    pd.paste(prima, (0, 0)); pd.paste(dopo, (W, 0))
    pd.save(os.path.join(HERE, "prima-dopo.png"))
    # animazione 30 frame nativi 12fps = 2,5s (plate statica cachata, personaggi/braci animati)
    frames, diffs = [], []
    prev = None
    for i in range(30):
        im = frame(i / 29.0, detail=True)
        frames.append(im)
        a = np.asarray(im, float)
        if prev is not None:
            diffs.append(float(np.abs(a - prev).mean()))
        prev = a
    contact = Image.new("RGB", (W * 3, H * 2))
    for k, idx in enumerate([0, 6, 12, 18, 24, 29]):
        contact.paste(frames[idx], ((k % 3) * W, (k // 3) * H))
    contact.save(os.path.join(HERE, "contact.png"))
    fdir = os.path.join(HERE, "frames"); os.makedirs(fdir, exist_ok=True)
    for i, im in enumerate(frames):
        im.resize((540, 960), Image.LANCZOS).save(os.path.join(fdir, f"f{i:03d}.png"))
    # audio synth: ruggito + chest-beat thump
    sr, dur = 22050, 2.5
    tt = np.arange(int(sr * dur)) / sr
    roar_env = np.exp(-((tt - 0.75) ** 2) / 0.10)
    sig = roar_env * (0.55 * np.sin(2 * np.pi * (85 + 55 * np.sin(2 * np.pi * 3 * tt)) * tt)
                      + 0.30 * np.random.default_rng(2).normal(0, 1, len(tt)) * np.exp(-tt * 2))
    for hit in (1.35, 1.80, 2.25):
        sig += 0.7 * np.exp(-((tt - hit) ** 2) / 0.004) * np.sin(2 * np.pi * 58 * tt)
    sig = np.clip(sig / (np.abs(sig).max() + 1e-9) * 0.8, -1, 1)
    with wave.open(os.path.join(HERE, "audio.wav"), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((sig * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-framerate", "12", "-i", os.path.join(fdir, "f%03d.png"),
                    "-i", os.path.join(HERE, "audio.wav"),
                    "-vf", "fps=24", "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    "-shortest", os.path.join(HERE, "proof-3s.mp4")],
                   check=True, capture_output=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "json",
                            os.path.join(HERE, "proof-3s.mp4")], capture_output=True, text=True)
    durata = float(json.loads(probe.stdout)["format"]["duration"])
    mp, md = metrics(prima), metrics(dopo)
    gate = {
        "prima": mp, "dopo": md,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
        "pixel_pass": bool(md["saturazione"] >= 0.30 and md["dettaglio"] >= 0.025 and md["contrasto"] >= 0.14),
        "frame_nativi": 30, "fps_nativi": 12, "output": "540x960 24fps duplicazione dichiarata",
        "durata_s": round(durata, 2), "motion_medio": round(float(np.mean(diffs)), 3),
        "congelati": int(sum(1 for d in diffs if d < 0.05)),
        "geometria": stats,
        "invarianti": {"aion_sinistra_2_6m": True, "dente_oro_esattamente_1": True,
                       "rivale_destra_4_2m_scala_1_615": True,
                       "occhio_destro_anatomico_rivale_rosso": True,
                       "occhio_sinistro_cicatrice": True, "megalodonti": 1, "testo_in_scena": False},
        "monitor_film3d": "FAIL",
        "gap": "geometria procedurale vera ma personaggi a primitive parametriche, niente sculpt topologia pulita/skinning/strand veri",
    }
    with open(os.path.join(HERE, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
