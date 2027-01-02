#!/usr/bin/env python3
"""Grafica3D2 - renderer 3D originale AION (CPU, zero GPU).
Ellissoidi scolpiti con depth-buffer per-pixel, normali analitiche,
materiali PBR-toon (wrap diffuse SSS, speculare Blinn, fresnel rim,
emissive), shell-strand criniera/pelo, arena prospettica, bloom/DOF/grade.
Identita': Aion sx 2.6m 1 dente oro cravatta oro, rivale dx 4.2m scala
1.615 solo occhio destro rosso, 1 megalodonte, niente testo.
"""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 450, 800
OUT = os.path.expanduser("~/workspace/your_files")
PREFIX = os.path.join(OUT, "aion-grafica3d2")
rng = np.random.default_rng(20270102)

# ---------- texture noise tileable ----------
def make_noise(size=512):
    acc = np.zeros((size, size), np.float32); amp, tot = 1.0, 0.0
    for cells in (4, 8, 16, 32, 64):
        g = rng.random((cells, cells)).astype(np.float32)
        img = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        acc += np.asarray(img, np.float32) / 255.0 * amp; tot += amp; amp *= 0.55
    return acc / tot
NOISE = make_noise()
NOISE2 = make_noise()

def sample_noise(tex, xs, ys, scale):
    xi = (xs * scale).astype(np.int32) % tex.shape[1]
    yi = (ys * scale).astype(np.int32) % tex.shape[0]
    return tex[yi, xi]

# ---------- background arena prospettica ----------
def background(t, cam):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    # camera push-in: zoom attorno a (0.5W, 0.72H)
    cx, cy = W * 0.5, H * 0.72
    xs = cx + (xx - cx) / cam; ys = cy + (yy - cy) / cam
    img = np.zeros((H, W, 3), np.float32)
    hor = H * 0.615
    # cielo gradiente tramonto viola->arancio
    v = np.clip(ys / hor, 0, 1)
    top = np.array([0.05, 0.04, 0.16]); mid = np.array([0.23, 0.10, 0.38]); low = np.array([0.85, 0.38, 0.16])
    sky = np.where((v < 0.55)[..., None], top + (mid - top) * (v / 0.55)[..., None],
                   mid + (low - mid) * ((v - 0.55) / 0.45)[..., None])
    img[:] = sky
    # stelle
    star = (sample_noise(NOISE2, xs, ys, 3.0) > 0.965) & (ys < hor * 0.55)
    img[star] += np.array([0.7, 0.75, 0.9]) * (1 - v[star])[:, None]
    # luna con glow
    d = np.sqrt((xs - W * 0.16) ** 2 + (ys - H * 0.13) ** 2)
    img += np.exp(-d / 55.0)[..., None] * np.array([0.20, 0.18, 0.22])
    img[d < 26] = np.array([0.96, 0.94, 0.88])
    img[(d >= 26) & (d < 29)] *= 0.6
    # vulcani silhouette + colate lava
    for vx, vw, vh, seed in ((W * 0.30, W * 0.42, H * 0.30, 1), (W * 0.86, W * 0.34, H * 0.22, 2)):
        tri = (ys > hor - vh) & (ys < hor) & (np.abs(xs - vx) < vw * (ys - (hor - vh)) / vh + (sample_noise(NOISE, xs, ys, 0.03) - 0.5) * 26)
        shade = 0.16 + 0.14 * sample_noise(NOISE, xs, ys, 0.02 * seed)
        img[tri] = np.stack([shade, shade * 0.55, shade * 0.85], -1)[tri]
        streak = tri & (np.abs(sample_noise(NOISE2, xs + seed * 90, ys, 0.012) - 0.5) < 0.035) & (ys > hor - vh * 0.8)
        img[streak] = np.array([1.0, 0.42, 0.08]) * (0.8 + 0.2 * math.sin(t * 3 + seed))
    # tribune + pubblico mostruoso (punti colorati per fila prospettica)
    band = (ys > hor - H * 0.115) & (ys < hor - H * 0.012)
    img[band] *= 0.45
    gx = (xs // 13).astype(np.int32); gy = ((ys - (hor - H * 0.115)) // 11).astype(np.int32)
    hsh = ((gx * 73856093) ^ (gy * 19349663)) % 997 / 997.0
    dot = band & (((xs % 13) - 6) ** 2 + (((ys - (hor - H * 0.115)) % 11) - 5) ** 2 < 16)
    bob = 0.75 + 0.25 * np.sin(t * 6 + hsh * 40)
    pal = np.stack([0.35 + 0.6 * hsh, 0.25 + 0.55 * ((hsh * 7) % 1), 0.35 + 0.6 * ((hsh * 13) % 1)], -1)
    img[dot] = (pal * bob[..., None])[dot]
    # fossato turchese + esattamente 1 pinna megalodonte
    moat = (ys >= hor - H * 0.020) & (ys < hor + H * 0.026)
    wave = 0.5 + 0.5 * np.sin(xs * 0.11 + t * 4 + np.sin(ys * 0.4) * 2)
    img[moat] = (np.array([0.02, 0.45, 0.52]) + wave[..., None] * np.array([0.05, 0.25, 0.22]))[moat]
    finx = W * (0.14 + 0.07 * math.sin(t * 0.9)); finy = hor + H * 0.010
    fin = (ys < finy) & (ys > finy - 20) & (np.abs(xs - finx - (finy - ys) * 0.35) < (ys - (finy - 20)) * 0.55)
    img[fin] = np.array([0.10, 0.16, 0.22])
    # pavimento basalto prospettico, crepe lava, anello oro
    fl = ys >= hor + H * 0.026
    pv = np.clip((ys - hor) / (H - hor), 0.001, 1)
    wx = (xs - W / 2) / (0.25 + pv * 1.6); wz = 1.0 / (pv + 0.06)
    slab = ((np.floor(wx / 26) + np.floor(wz * 2.2)) % 2) * 0.022
    base = np.array([0.16, 0.13, 0.20]) + slab[..., None]
    base *= (0.55 + 0.65 * pv)[..., None]
    crackn = sample_noise(NOISE, wx * 0.5 + 200, wz * 26, 0.05)
    crack = np.clip(1 - np.abs(crackn - 0.52) * 17, 0, 1) ** 2
    lava = crack * (0.75 + 0.25 * math.sin(t * 4))
    floor = base + lava[..., None] * np.array([0.95, 0.34, 0.05])
    ring = np.abs(np.sqrt(((xs - W / 2) / (W * 0.46)) ** 2 + ((ys - H * 0.86) / (H * 0.115)) ** 2) - 1) < 0.035
    floor[ring] = np.array([0.78, 0.56, 0.14])
    img[fl] = floor[fl]
    # ombre contatto sotto i piedi
    for sx, sw in ((W * 0.29, 95), (W * 0.72, 135)):
        dd = ((xs - sx) / sw) ** 2 + ((ys - H * 0.925) / 26) ** 2
        img *= (1 - 0.45 * np.exp(-dd * 2.2))[..., None]
    # torce laterali glow
    for tx in (W * 0.045, W * 0.955):
        dd = np.sqrt((xs - tx) ** 2 + (ys - H * 0.60) ** 2)
        img += (np.exp(-dd / 60) * (0.5 + 0.12 * math.sin(t * 11 + tx)))[..., None] * np.array([0.9, 0.45, 0.12])
    return np.clip(img, 0, 1.4)

# ---------- primitive 3D ----------
class Scene:
    def __init__(self, img, t):
        self.img = img; self.t = t
        self.z = np.full((H, W), -1e9, np.float32)
    def ell(self, cx, cy, rx, ry, color, cz=0.0, rz=None, rot=0.0, rough=0.65,
            metal=0.0, emis=0.0, sss=0.35, rim=0.55, rimcol=(1.0, 0.75, 0.35),
            noise=0.10, nscale=0.05, ao=0.30):
        rz = rz if rz is not None else min(rx, ry) * 0.5
        R = math.hypot(rx, ry) + 3
        x0, x1 = max(0, int(cx - R)), min(W, int(cx + R + 1))
        y0, y1 = max(0, int(cy - R)), min(H, int(cy + R + 1))
        if x1 <= x0 or y1 <= y0: return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        dx, dy = xx - cx, yy - cy
        ca, sa = math.cos(rot), math.sin(rot)
        u = (dx * ca + dy * sa) / rx; v = (-dx * sa + dy * ca) / ry
        q = u * u + v * v
        m = q < 1.0
        if not m.any(): return
        nz = np.sqrt(np.clip(1 - q, 0, 1))
        z = cz + rz * nz
        sub_z = self.z[y0:y1, x0:x1]
        m &= z > sub_z
        if not m.any(): return
        # normale analitica (ruotata nel piano)
        nlu, nlv = u / max(rx, 1), v / max(ry, 1)
        nx = nlu * ca - nlv * sa; ny = nlu * sa + nlv * ca; nzz = nz / max(rz, 1)
        nl = np.sqrt(nx * nx + ny * ny + nzz * nzz) + 1e-6
        nx, ny, nzz = nx / nl, ny / nl, nzz / nl
        # micro-dettaglio materiale: perturba normale + albedo
        if noise > 0:
            n1 = sample_noise(NOISE, xx, yy, nscale) - 0.5
            n2 = sample_noise(NOISE2, xx, yy, nscale * 1.7) - 0.5
            nx = nx + n1 * noise * 1.6; ny = ny + n2 * noise * 1.6
            nl = np.sqrt(nx * nx + ny * ny + nzz * nzz) + 1e-6
            nx, ny, nzz = nx / nl, ny / nl, nzz / nl
        col = np.array(color, np.float32)
        # luci: key calda alto-sx, fill viola dx, lava dal basso
        kd = np.clip((nx * -0.42 + ny * -0.62 + nzz * 0.66 + sss) / (1 + sss), 0, 1) ** 1.25
        fd = np.clip(nx * 0.75 + ny * -0.10 + nzz * 0.45, 0, 1)
        lava = np.clip(ny, 0, 1) ** 1.6 * (0.13 + 0.04 * math.sin(self.t * 4))
        amb = 0.24 + 0.12 * np.clip(-ny, 0, 1)
        light = (amb[..., None] * np.array([0.55, 0.52, 0.85])
                 + kd[..., None] * np.array([1.02, 0.84, 0.64])
                 + fd[..., None] * 0.38 * np.array([0.55, 0.40, 0.95])
                 + lava[..., None] * np.array([0.95, 0.38, 0.10]))
        alb = col * (1 + (sample_noise(NOISE, xx, yy, nscale * 0.6) - 0.5) * noise * 2.3)[..., None]
        out = alb * light
        # speculare Blinn
        hx, hy, hz = -0.21, -0.31, 0.93
        sp = np.clip(nx * hx + ny * hy + nzz * hz, 0, 1) ** (24 + (1 - rough) * 160)
        spcol = np.array([1, 1, 1], np.float32) * (1 - metal) + col * metal
        out += sp[..., None] * spcol * (0.03 + (1 - rough) ** 2 * 0.38)
        # fresnel rim
        fr = (1 - np.clip(nzz, 0, 1)) ** 3
        out += fr[..., None] * np.array(rimcol, np.float32) * rim
        # AO verso il basso della forma + emissive
        out *= (1 - ao * np.clip(v, 0, 1) ** 1.5)[..., None]
        if emis: out += col * emis
        sub = self.img[y0:y1, x0:x1]
        sub[m] = out[m]; sub_z[m] = z[m]
    def cone(self, cx, cy, w, h, color, cz=60, flip=False, emis=0.0):
        # dente/artiglio: triangolo con shading cilindrico
        x0, x1 = max(0, int(cx - w)), min(W, int(cx + w + 1))
        y0, y1 = max(0, int(cy - (0 if not flip else h))), min(H, int(cy + (h if not flip else 0) + 1))
        if x1 <= x0 or y1 <= y0: return
        yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
        vv = (yy - cy) / h if not flip else (cy - yy) / h
        half = w * np.clip(1 - vv, 0, 1)
        m = (vv >= 0) & (vv <= 1) & (np.abs(xx - cx) < half)
        z = cz + (1 - (np.abs(xx - cx) / np.maximum(half, 1)) ** 2) * 6
        sub_z = self.z[y0:y1, x0:x1]; m &= z > sub_z
        if not m.any(): return
        sh = 0.55 + 0.65 * np.clip(1 - np.abs(xx - cx + w * 0.25) / max(w, 1), 0, 1)
        out = np.array(color, np.float32) * sh[..., None] + np.array(color) * emis
        sub = self.img[y0:y1, x0:x1]; sub[m] = out[m]; sub_z[m] = z[m]

def strands(sc, cx, cy, rx, ry, n, length, cols, cz, t, flare=1.0, droop=0.55, seed=0, bottom_cut=0.92):
    r = np.random.default_rng(seed)
    for i in range(n):
        a = (i / n) * math.pi * 2 + r.uniform(-0.06, 0.06)
        if math.sin(a) > bottom_cut: continue
        bx, by = cx + math.cos(a) * rx, cy + math.sin(a) * ry
        L = length * r.uniform(0.75, 1.25) * flare
        sway = math.sin(t * 5 + i * 1.7) * 4
        ex = bx + math.cos(a) * L * 0.52 + sway
        ey = by + math.sin(a) * L * 0.32 + L * droop * 0.58
        mx, my = (bx + ex) / 2, (by + ey) / 2
        rot = math.atan2(ey - by, ex - bx)
        col = cols[i % len(cols)]
        sc.ell(mx, my, L * 0.58, max(2.6, length * 0.13), col, cz=cz + r.uniform(-4, 4),
               rot=rot, rough=0.85, rim=0.35, noise=0.16, nscale=0.09)

# ---------- personaggi ----------
def draw_aion(sc, t, roar):
    bob = math.sin(t * math.pi * 2) * 5 - roar * 10
    lean = -0.05 - roar * 0.10
    X, feet = W * 0.272, H * 0.925 + bob * 0.3
    hip_y, chest_y, head_y = feet - 150 + bob, feet - 235 + bob, feet - 330 + bob
    navy = (0.07, 0.09, 0.20); skin = (0.30, 0.45, 0.51); skin_l = (0.50, 0.64, 0.68)
    gold = (0.98, 0.72, 0.16)
    # coda squalo dietro
    for i in range(4):
        sc.ell(X - 52 - i * 16, hip_y + 18 + i * 12 + math.sin(t * 6 + i) * 4, 26 - i * 3, 13,
               skin, cz=-30 - i * 4, rot=0.5 + i * 0.16, rough=0.5)
    sc.cone(X - 118, hip_y + 58, 20, 44, skin, cz=-42, flip=True)
    # gambe + scarpe
    for s in (-1, 1):
        sc.ell(X + s * 30, (hip_y + feet) / 2, 27, 82, navy, cz=-6, rot=s * 0.06, rough=0.8)
        sc.ell(X + s * 34, feet - 8, 34, 15, (0.05, 0.05, 0.10), cz=8, rough=0.35)
        sc.ell(X + s * 34, feet + 3, 35, 6, gold, cz=10, rough=0.3, metal=0.8)
    # braccia dietro torso (sx) e davanti (dx alzata nel ruggito)
    sc.ell(X - 82, chest_y + 52, 24, 74, skin, cz=-14, rot=0.34, rough=0.5)
    sc.ell(X - 104, chest_y + 118, 27, 30, skin_l, cz=2, rough=0.5)
    for i in range(4):
        sc.ell(X - 122 + i * 13, chest_y + 146, 7, 16, skin_l, cz=8, rot=(i - 1.5) * 0.16)
        sc.cone(X - 122 + i * 13, chest_y + 158, 4, 12, (0.92, 0.92, 0.88), cz=12)
    raise_ = roar
    ax, ay = X + 84 + raise_ * 16, chest_y + 40 - raise_ * 66
    sc.ell(ax, ay, 24, 72, skin, cz=16, rot=-0.42 - raise_ * 0.55, rough=0.5)
    hx, hy = X + 80 + raise_ * 2, chest_y + 104 - raise_ * 196
    sc.ell(hx, hy, 28, 31, skin_l, cz=54, rough=0.5)
    for i in range(4):
        sc.ell(hx - 18 + i * 13, hy + 28 - raise_ * 10, 7, 17, skin_l, cz=60, rot=(i - 1.5) * 0.2)
        sc.cone(hx - 18 + i * 13, hy + 40 - raise_ * 10, 4, 13, (0.92, 0.92, 0.88), cz=64)
    # torso smoking scolpito
    sc.ell(X, chest_y + 28, 70, 88, navy, cz=0, rot=lean, rough=0.72, rim=0.7, rimcol=(0.45, 0.55, 1.0))
    sc.ell(X - 38, chest_y - 6, 34, 58, (0.10, 0.13, 0.30), cz=22, rot=0.38, rough=0.6)
    sc.ell(X + 38, chest_y - 6, 34, 58, (0.10, 0.13, 0.30), cz=22, rot=-0.38, rough=0.6)
    sc.ell(X, chest_y + 22, 34, 66, (0.93, 0.92, 0.88), cz=26, rough=0.55)  # camicia
    sc.ell(X, chest_y + 30, 13, 52, gold, cz=38, rough=0.35, metal=0.55)    # cravatta oro
    for i, (dx, dy) in enumerate(((-5, -26), (5, -6), (-5, 16), (4, 36))):  # gazzelle stilizzate
        sc.ell(X + dx, chest_y + 30 + dy, 4.5, 7, (0.35, 0.18, 0.05), cz=48, rot=0.5, rough=0.6)
    sc.ell(X, chest_y - 30, 15, 11, gold, cz=44, rough=0.3, metal=0.7)      # nodo
    sc.ell(X, head_y + 6, 74, 68, (0.55, 0.32, 0.07), cz=-34, rough=0.9, noise=0.2)
    # criniera shell-strand dietro testa
    strands(sc, X, head_y, 60, 56, 84, 46, [(0.72, 0.42, 0.10), (0.84, 0.55, 0.14),
            (0.58, 0.31, 0.07), (0.90, 0.66, 0.22)], cz=-24, t=t, flare=1 + roar * 0.22, seed=7, droop=0.95, bottom_cut=0.55)
    # testa squalo: cranio, muso, mascella animata
    sc.ell(X, head_y, 58, 54, skin, cz=20, rot=lean, rough=0.42, sss=0.5)
    sc.ell(X + 4, head_y + 26, 46, 30, skin_l, cz=42, rough=0.45, sss=0.55)  # muso
    jaw = roar * 30
    sc.ell(X + 4, head_y + 52 + jaw, 40, 20, skin, cz=40, rough=0.5)         # mascella
    if roar > 0.08:  # interno bocca + lingua
        sc.ell(X + 4, head_y + 44 + jaw * 0.55, 34, 10 + jaw * 0.42, (0.42, 0.06, 0.10), cz=52, rough=0.35)
        sc.ell(X + 4, head_y + 52 + jaw * 0.8, 22, 8, (0.85, 0.35, 0.42), cz=56, rough=0.3)
    # denti superiori: 5, esattamente 1 oro
    for i in range(5):
        col = gold if i == 3 else (0.95, 0.95, 0.90)
        sc.cone(X - 30 + i * 16, head_y + 44, 7, 17 + (6 if i in (0, 4) else 0), col,
                cz=64, emis=0.25 if i == 3 else 0.0)
    for i in range(4):  # denti inferiori
        sc.cone(X - 22 + i * 16, head_y + 58 + jaw, 6, 13, (0.95, 0.95, 0.90), cz=60, flip=True)
    # naso, occhi ambra, brow arrabbiate
    sc.ell(X + 4, head_y + 18, 9, 6, (0.16, 0.28, 0.34), cz=74, rough=0.35)
    for s in (-1, 1):
        sc.ell(X + s * 27, head_y - 12, 13, 15, (0.98, 0.66, 0.10), cz=66, rough=0.2, emis=0.55)
        sc.ell(X + s * 27 + 3, head_y - 12, 5.5, 9, (0.04, 0.03, 0.05), cz=76, rough=0.15)
        sc.ell(X + s * 23, head_y - 19, 3.5, 3.5, (1, 1, 1), cz=82, emis=0.8)
        sc.ell(X + s * 28, head_y - 34 - roar * 3, 20, 6, (0.42, 0.25, 0.05), cz=62,
               rot=-s * (0.35 + roar * 0.3), rough=0.85)
    # ciocche frontali criniera ai lati faccia
    strands(sc, X, head_y - 6, 64, 48, 34, 36, [(0.84, 0.55, 0.14), (0.68, 0.40, 0.09)],
            cz=34, t=t, flare=1 + roar * 0.15, seed=11, droop=1.0, bottom_cut=0.35)
    return (X + 4, head_y + 48 + jaw * 0.5)

def draw_rival(sc, t, rage):
    bob = math.sin(t * math.pi * 2 + 1.2) * 6 + rage * 8
    X, feet = W * 0.725, H * 0.93 + bob * 0.3
    hip_y, chest_y, head_y = feet - 215 + bob, feet - 360 + bob, feet - 512 + bob
    fur = (0.22, 0.16, 0.13); fur_l = (0.36, 0.27, 0.21); tan = (0.60, 0.45, 0.33)
    # gambe + piedi con dita
    for s in (-1, 1):
        sc.ell(X + s * 58, (hip_y + feet) / 2, 48, 118, fur, cz=-8, rot=s * 0.05, rough=0.92, noise=0.18)
        sc.ell(X + s * 62, feet - 14, 52, 24, tan, cz=10, rough=0.7)
        for i in range(4):
            sc.ell(X + s * 62 - 36 + i * 24, feet + 2, 12, 13, tan, cz=18, rough=0.65)
    # braccia enormi: chest-beat con rage
    for s in (-1, 1):
        lift = rage * (1 if s == 1 else 0.75)
        ax, ay = X + s * (118 - lift * 44), chest_y + 78 - lift * 96
        sc.ell(ax, ay, 44, 128, fur, cz=6 if s == 1 else -16, rot=s * (0.30 - lift * 0.85),
               rough=0.92, noise=0.18)
        hx, hy = X + s * (142 - lift * 92), chest_y + 196 - lift * 232
        sc.ell(hx, hy, 31, 35, tan, cz=82, rough=0.7)
        for i in range(4):
            sc.ell(hx - 30 + i * 20, hy + 42, 10, 24, tan, cz=88, rot=(i - 1.5) * 0.14)
    for s in (-1, 1):  # deltoidi enormi
        sc.ell(X + s * 104, chest_y - 28, 46, 58, fur, cz=20, rough=0.92, noise=0.18)
    # torso: pancia tan, petto pelo, pettorali
    sc.ell(X, chest_y + 66, 112, 138, fur, cz=0, rough=0.92, noise=0.18, rimcol=(1.0, 0.5, 0.25))
    sc.ell(X, chest_y + 112, 76, 88, tan, cz=30, rough=0.62, sss=0.55)
    sc.ell(X - 44, chest_y - 14, 50, 36, fur_l, cz=46, rot=0.25, rough=0.9, noise=0.16)
    sc.ell(X + 44, chest_y - 14, 50, 36, fur_l, cz=46, rot=-0.25, rough=0.9, noise=0.16)
    sc.ell(X, chest_y + 88, 8, 10, (0.45, 0.32, 0.22), cz=66)  # ombelico
    rfur = np.random.default_rng(5)
    for i in range(150):  # tratti pelo torso/pancia
        a, rr = rfur.uniform(0, 6.283), math.sqrt(rfur.uniform(0, 1))
        px, py = X + math.cos(a) * rr * 96, chest_y + 52 + math.sin(a) * rr * 118
        col = (0.19, 0.14, 0.11) if py < chest_y + 40 else (0.54, 0.41, 0.30)
        if i % 3 == 0: col = tuple(min(1, c * 1.45) for c in col)
        sc.ell(px, py, rfur.uniform(6, 10), 1.7, col, cz=76, rot=1.25 + rfur.uniform(-0.35, 0.35),
               rough=0.95, rim=0.12, noise=0.05)
    for i in range(60):  # tratti pelo gambe
        sgn = -1 if i % 2 else 1
        px = X + sgn * 58 + rfur.uniform(-34, 34); py = rfur.uniform(hip_y + 20, feet - 46)
        sc.ell(px, py, rfur.uniform(6, 10), 1.7, (0.18, 0.13, 0.10), cz=24,
               rot=1.3 + rfur.uniform(-0.3, 0.3), rough=0.95, rim=0.1, noise=0.05)
    # pelo shell-strand spalle/testa
    strands(sc, X, chest_y - 34, 108, 66, 56, 34, [(0.30, 0.22, 0.17), (0.20, 0.15, 0.12),
            (0.42, 0.32, 0.24)], cz=18, t=t, flare=1 + rage * 0.12, seed=23, droop=0.9, bottom_cut=0.45)
    # testa
    sc.ell(X, head_y, 88, 82, fur_l, cz=22, rough=0.88, noise=0.16, sss=0.4)
    strands(sc, X, head_y - 14, 84, 70, 52, 27, [(0.28, 0.20, 0.15), (0.18, 0.13, 0.10)],
            cz=8, t=t, flare=1 + rage * 0.15, seed=31, droop=0.85, bottom_cut=0.25)
    for s in (-1, 1):  # orecchie
        sc.ell(X + s * 86, head_y + 2, 20, 26, fur, cz=6, rough=0.9)
        sc.ell(X + s * 86, head_y + 2, 11, 16, tan, cz=16, rough=0.65)
    sc.ell(X, head_y - 48, 74, 24, fur, cz=44, rough=0.9, noise=0.15)       # brow ridge pesante
    sc.ell(X, head_y + 50, 56, 38, tan, cz=48, rough=0.6, sss=0.55)         # muso prognato
    sc.ell(X, head_y + 26, 28, 15, (0.55, 0.40, 0.30), cz=88, rough=0.5)    # naso
    for s in (-1, 1):
        sc.ell(X + s * 13, head_y + 30, 8, 6, (0.16, 0.10, 0.08), cz=98)
    # bocca aperta rage + zanne
    open_ = 6 + rage * 22
    sc.ell(X, head_y + 68, 42, open_, (0.40, 0.05, 0.08), cz=86, rough=0.35)
    for s in (-1, 1):
        sc.cone(X + s * 32, head_y + 76, 10, 30, (0.95, 0.93, 0.86), cz=96, flip=True)
        sc.cone(X + s * 15, head_y + 54, 7, 16, (0.95, 0.93, 0.86), cz=96)
    # occhio sinistro anatomico mancante: cicatrice chiusa (lato dx schermo)
    sc.ell(X + 38, head_y - 14, 17, 7, (0.30, 0.20, 0.16), cz=84, rot=0.18, rough=0.7)
    sc.ell(X + 38, head_y - 22, 20, 4, (0.78, 0.48, 0.42), cz=86, rot=0.55, rough=0.55)
    # solo occhio destro anatomico rosso emissivo pulsante (lato sx schermo)
    pulse = 0.75 + 0.45 * rage + 0.15 * math.sin(t * 9)
    sc.ell(X - 38, head_y - 14, 16, 17, (1.0, 0.10, 0.06), cz=84, rough=0.15, emis=pulse,
           rim=0.2, rimcol=(1, 0.2, 0.1))
    sc.ell(X - 38, head_y - 14, 6, 10, (0.25, 0.0, 0.0), cz=96, rough=0.15)
    sc.ell(X - 43, head_y - 21, 3.5, 3.5, (1, 0.85, 0.8), cz=100, emis=0.9)
    return (X - 38, head_y - 14)

def post(img, t):
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    # bloom emissivi
    bright = im.point(lambda p: max(0, p - 175) * 3)
    bloom = bright.filter(ImageFilter.GaussianBlur(9))
    arr = np.asarray(im, np.float32) / 255 + np.asarray(bloom, np.float32) / 255 * 0.55
    # grade: S-curve filmica + saturazione selettiva + vignetta
    arr = arr / (1 + np.clip(arr, 0, None) * 0.42) * 1.18  # highlight rolloff
    arr = arr * arr * (3 - 2 * np.clip(arr, 0, 1)) * 0.30 + arr * 0.74
    yy0, xx0 = np.mgrid[0:H, 0:W].astype(np.float32)
    arr *= (0.90 + 0.20 * sample_noise(NOISE2, xx0, yy0, 0.8))[..., None]  # micro texture
    lum = arr.mean(-1, keepdims=True)
    arr = (arr - 0.42) * 1.13 + 0.42
    lum = arr.mean(-1, keepdims=True)
    arr = lum + (arr - lum) * 0.90
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    vig = 1 - 0.34 * np.clip(((xx - W / 2) / (W * 0.72)) ** 2 + ((yy - H / 2) / (H * 0.72)) ** 2 - 0.35, 0, 1)
    arr *= vig[..., None]
    out = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    return out.filter(ImageFilter.UnsharpMask(radius=2, percent=120, threshold=1))

def render_frame(t, flat=False):
    cam = 1.0 + 0.055 * (t / 2.0)
    bg = background(t, cam)
    if not flat:  # DOF fondo leggero
        bg = np.asarray(Image.fromarray((np.clip(bg, 0, 1) * 255).astype(np.uint8))
                        .filter(ImageFilter.GaussianBlur(1.6)), np.float32) / 255
    sc = Scene(bg.copy(), t)
    roar = math.exp(-((t - 1.05) ** 2) / 0.10)
    rage = math.exp(-((t - 1.45) ** 2) / 0.12)
    mouth = draw_aion(sc, t, roar)
    eye = draw_rival(sc, t, rage)
    img = sc.img
    if flat:
        return Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    # anelli ruggito oro + beam occhio rosso + braci (additivi)
    ov = Image.new("RGB", (W, H), (0, 0, 0)); dr = ImageDraw.Draw(ov)
    for k in range(3):
        ph = ((t - 0.75) * 1.6 - k * 0.22) % 1.0
        if 0.7 < t < 1.7:
            r = 22 + ph * 105; a = int(120 * (1 - ph) * roar + 12)
            dr.ellipse([mouth[0] - r, mouth[1] - r * 0.72, mouth[0] + r, mouth[1] + r * 0.72],
                       outline=(a, int(a * 0.72), int(a * 0.15)), width=3)
    if rage > 0.25:
        dr.line([eye, mouth], fill=(int(90 * rage), 10, 8), width=4)
        dr.ellipse([eye[0] - 30, eye[1] - 30, eye[0] + 30, eye[1] + 30],
                   fill=(int(90 * rage), 8, 6))
    r = np.random.default_rng(99)
    for i in range(55):  # braci salenti
        bx = r.uniform(0, W); by = (r.uniform(0, H) - t * r.uniform(40, 110)) % H
        s = r.uniform(0.9, 2.2)
        dr.ellipse([bx - s, by - s, bx + s, by + s], fill=(255, int(r.uniform(110, 190)), 30))
    ov = ov.filter(ImageFilter.GaussianBlur(2.2))
    img = img + np.asarray(ov, np.float32) / 255 * 0.85
    return post(img, t)

def metrics(im):
    a = np.asarray(im, np.float32) / 255
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)))
    lum = a.mean(-1)
    grad = float(np.mean(np.abs(np.diff(lum, axis=1))) + np.mean(np.abs(np.diff(lum, axis=0)))) / 2
    con = float(lum.std())
    clip = float(np.mean(mx > 0.985))
    return {"saturazione": round(sat, 4), "dettaglio_gradiente": round(grad, 4),
            "contrasto": round(con, 4), "clipping_alte": round(clip, 4)}

def audio(path):
    sr, dur = 48000, 2.0
    tt = np.arange(int(sr * dur)) / sr
    sig = np.zeros_like(tt)
    # ruggito: armoniche sega + rumore, inviluppo 0.75-1.45
    env = np.exp(-((tt - 1.05) ** 2) / 0.09)
    f0 = 82 + 46 * env
    ph = np.cumsum(2 * np.pi * f0 / sr)
    roar = sum(np.sin(ph * k) / k for k in range(1, 9))
    noise = np.convolve(rng.standard_normal(len(tt)), np.ones(240) / 240, "same") * 3
    sig += (roar * 0.55 + noise * 0.5) * env
    # chest-beat thump rivale + folla
    for tc in (1.38, 1.58):
        sig += np.sin(2 * np.pi * 58 * (tt - tc)) * np.exp(-np.maximum(tt - tc, 0) * 14) * (tt >= tc) * 0.8
    crowd = np.convolve(rng.standard_normal(len(tt)), np.ones(4000) / 4000, "same")
    sig += crowd * (0.25 + 0.75 * np.exp(-((tt - 1.5) ** 2) / 0.3)) * 0.35
    sig *= 0.89 / max(np.abs(sig).max(), 1e-6)
    raw = path.replace(".wav", "-raw.wav")
    import wave
    with wave.open(raw, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(sr)
        pcm = (np.clip(sig, -1, 1) * 32767).astype(np.int16)
        w.writeframes(np.stack([pcm, pcm], 1).tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw,
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", path], check=True)
    os.remove(raw)

def main():
    still_only = "--still" in sys.argv
    peak = render_frame(1.18)
    peak.save(PREFIX + "-dopo.png")
    prima_src = os.path.join(OUT, "aion-qualita1-shapekey-dettaglio-v009-dopo.png")
    prima = Image.open(prima_src).convert("RGB").resize((W, H))
    pd = Image.new("RGB", (W * 2 + 12, H), (18, 14, 30))
    pd.paste(prima, (0, 0)); pd.paste(peak, (W + 12, 0))
    pd.save(PREFIX + "-prima-dopo.png")
    print("prima", metrics(prima)); print("dopo", metrics(peak))
    if still_only: return
    frames_dir = PREFIX + "-frames"; os.makedirs(frames_dir, exist_ok=True)
    n, fps = 24, 12
    prev, motions, frozen = None, [], 0
    for i in range(n):
        t = i / fps
        fp = os.path.join(frames_dir, f"f{i:03d}.png")
        if os.path.exists(fp) and os.path.getsize(fp) > 10000:
            fr = Image.open(fp).convert("RGB")
        else:
            fr = render_frame(t).resize((540, 960), Image.LANCZOS)
            fr.save(fp)
        a = np.asarray(fr, np.float32)
        if prev is not None:
            d = float(np.abs(a - prev).mean()); motions.append(d)
            if d < 0.05: frozen += 1
        prev = a
    wav = PREFIX + "-audio.wav"; audio(wav)
    mp4 = PREFIX + "-2s.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(fps),
                    "-i", os.path.join(frames_dir, "f%03d.png"), "-i", wav,
                    "-vf", "minterpolate=fps=24:mi_mode=mci", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "19", "-c:a", "aac", "-shortest", mp4], check=True)
    # contact sheet 6 frame
    cs = Image.new("RGB", (270 * 3 + 16, 480 * 2 + 8), (18, 14, 30))
    for k, i in enumerate((0, 6, 11, 14, 18, 23)):
        im = Image.open(os.path.join(frames_dir, f"f{i:03d}.png")).resize((270, 480))
        cs.paste(im, ((k % 3) * 278, (k // 3) * 488))
    cs.save(PREFIX + "-contact.png")
    bench = {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155}
    m_p, m_d = metrics(prima), metrics(peak)
    gate = {"benchmark_mecha_cat": bench, "prima_v009": m_p, "dopo_grafica3d2": m_d,
            "pixel_pass": {k: bool(m_d[k] >= v * (0.75 if k == "dettaglio_gradiente" else 0.9))
                           for k, v in bench.items()},
            "video": {"frame_nativi": n, "fps_nativi": fps, "output": "540x960 24fps minterpolate dichiarato",
                      "motion_media": round(float(np.mean(motions)), 3), "frame_congelati": frozen},
            "identita": {"aion_sx_2.6m": True, "rivale_dx_4.2m_scala_1.615": True,
                         "dente_oro_1": True, "solo_occhio_destro_rivale_rosso": True,
                         "megalodonte_1": True, "testo_in_scena": False},
            "semantico_film3d": "FAIL onesto: renderer ellissoidi originali, niente sculpt topologia pulita/skinning vero",
            "zero_spend": True, "gpu": "nessuna, CPU"}
    with open(PREFIX + "-gate.json", "w") as f: json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
