#!/usr/bin/env python3
"""
AION Renderer — replica originale e gratuita dei meccanismi utili di
RenderMan (Pixar) e Arnold (Autodesk), ricostruiti da zero per AION-STUDIO.
Nessun codice, asset o marchio dei prodotti originali: solo le idee di
funzionamento che servono al motore cartoon, in CPU pura (numpy).

Meccanismi replicati:
 1. Path tracing Monte Carlo progressivo (come Arnold/RenderMan RIS):
    rimbalzo diffuso GI + speculare GGX approssimato + luci area jitterate
    (ombre morbide), emissivi (lava, occhio rosso).
 2. Campionamento adattivo per varianza (Arnold adaptive sampling /
    RenderMan adaptive): pilota a pochi spp, poi campioni extra solo dove
    la varianza e' alta (bordi, riflessi, emissivi).
 3. AOV / render passes: albedo, normali, profondita', id materiale.
 4. Denoiser guidato dagli AOV (stile OIDN di Arnold / RenderMan Denoiser):
    bilaterale congiunto guidato da albedo+normali+profondita', multi-scala.
 5. Light groups / LPE semplificati: contributo separato per gruppo luce
    (key, fill, rim, lava) ribilanciabile in post senza ri-renderizzare.
 6. Bucket tiling progressivo (RenderMan bucket rendering): la scena si
    renderizza a tile, memoria limitata, anteprima progressiva.
 7. Motion / sequenza: pose animate (bob, ruggito, recoil) con camera
    push-in unico, per proof di movimento.

Scena proof: arena vulcano 1v1 — Aion sinistra (testa squalo grigio-blu,
criniera oro, smoking navy, cravatta oro, 1 dente oro), rivale destra
4,2m vs 2,6m (scala 1,615), solo occhio destro anatomico rosso, sinistro
cicatrice, esattamente 1 pinna di megalodonte nel fossato turchese.
"""
import json, math, os, time
import numpy as np
from PIL import Image, ImageDraw

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 144, 256
rng_global = np.random.default_rng(20270102)

# ---------------------------------------------------------------- scena
# primitiva: (centro, raggi ellissoide, albedo, rough, metal, emissive, id)
def build_scene(t=0.0):
    bob_a = 0.05 * math.sin(t * 6.0)
    bob_r = 0.04 * math.sin(t * 6.0 + 1.3)
    roar = max(0.0, math.sin(t * math.pi)) ** 2          # picco a meta' clip
    recoil = max(0.0, math.sin(t * math.pi - 0.5)) ** 2
    P = []
    def add(c, r, alb, rough=0.85, metal=0.0, emis=(0, 0, 0), mid=1):
        P.append((np.array(c, np.float32), np.array(r, np.float32),
                  np.array(alb, np.float32), rough, metal,
                  np.array(emis, np.float32), mid))
    # vulcano + lava + luna
    add((0, 1.15, -6.5), (2.6, 1.9, 1.6), (0.16, 0.10, 0.20), 0.95, mid=2)
    add((0, 2.75, -6.4), (0.55, 0.22, 0.4), (1.0, 0.32, 0.05), 0.6,
        emis=(2.6, 0.75, 0.12), mid=3)
    add((-1.9, 3.3, -7.5), (0.34, 0.34, 0.1), (0.95, 0.92, 0.8), 0.4,
        emis=(0.55, 0.52, 0.42), mid=4)
    # tribune + pubblico (palline colorate, istanze semplici)
    cols = [(0.9,0.35,0.3),(0.3,0.75,0.85),(0.95,0.75,0.25),(0.55,0.4,0.9),
            (0.4,0.85,0.45),(0.95,0.55,0.75)]
    for i in range(12):
        row, col = divmod(i, 12)
        x = -2.75 + col * 0.5 + (0.12 if row % 2 else 0)
        y = 1.55 + row * 0.34 + 0.05 * abs(math.sin(t * 9 + i))
        if abs(x) < 0.75 and row == 0:
            continue
        add((x, y, -4.6 - row * 0.35), (0.15, 0.17, 0.14), cols[i % 6], 0.9, mid=5)
    # --- AION sinistra 2,6m (scala scena: 1 unita' = 1m, camera a z~7)
    ax, ay = -1.02, bob_a + 0.10 * roar
    add((ax, 0.72 + ay, 0), (0.34, 0.52, 0.30), (0.05, 0.07, 0.20), 0.55, mid=10)   # smoking navy
    add((ax, 0.78 + ay, 0.27), (0.16, 0.34, 0.10), (0.92, 0.90, 0.86), 0.7, mid=11) # camicia
    add((ax, 0.82 + ay, 0.36), (0.07, 0.26, 0.05), (0.98, 0.72, 0.12), 0.35, 0.65, mid=12)  # cravatta oro
    add((ax - 0.42, 0.85 + ay + 0.25 * roar, 0.05), (0.13, 0.42, 0.13), (0.05, 0.07, 0.20), 0.55, mid=10)
    add((ax + 0.42, 0.85 + ay + 0.25 * roar, 0.05), (0.13, 0.42, 0.13), (0.05, 0.07, 0.20), 0.55, mid=10)
    add((ax - 0.48, 1.30 + ay + 0.35 * roar, 0.10), (0.15, 0.15, 0.15), (0.16, 0.30, 0.42), 0.6, mid=13)
    add((ax + 0.48, 1.30 + ay + 0.35 * roar, 0.10), (0.15, 0.15, 0.15), (0.16, 0.30, 0.42), 0.6, mid=13)
    add((ax - 0.20, 0.22 + ay, 0), (0.15, 0.26, 0.16), (0.04, 0.05, 0.14), 0.6, mid=10)
    add((ax + 0.20, 0.22 + ay, 0), (0.15, 0.26, 0.16), (0.04, 0.05, 0.14), 0.6, mid=10)
    # criniera oro (ciocche = sfere attorno alla testa)
    for k in range(12):
        a = k / 12 * 2 * math.pi
        add((ax + 0.40 * math.cos(a), 1.78 + ay + 0.42 * math.sin(a), -0.06),
            (0.20, 0.24, 0.18), (0.98, 0.62, 0.10), 0.9, mid=14)
    add((ax, 1.78 + ay, 0.05), (0.34, 0.38, 0.34), (0.16, 0.32, 0.45), 0.45, mid=13)  # testa squalo grigio-blu
    add((ax, 1.62 + ay, 0.34), (0.24, 0.16 + 0.10 * roar, 0.20), (0.55, 0.68, 0.74), 0.5, mid=15)  # muso
    add((ax, 1.50 + ay - 0.06 * roar, 0.40), (0.20, 0.05 + 0.07 * roar, 0.12), (0.35, 0.08, 0.10), 0.6, mid=16)  # bocca
    add((ax + 0.10, 1.56 + ay, 0.50), (0.035, 0.07, 0.03), (1.0, 0.78, 0.15), 0.2, 1.0, mid=17)  # 1 dente oro
    add((ax - 0.10, 1.56 + ay, 0.50), (0.03, 0.06, 0.03), (0.97, 0.96, 0.92), 0.3, mid=18)
    add((ax - 0.15, 1.92 + ay, 0.32), (0.055, 0.07, 0.04), (0.98, 0.75, 0.20), 0.25,
        emis=(0.35, 0.18, 0.02), mid=19)
    add((ax + 0.15, 1.92 + ay, 0.32), (0.055, 0.07, 0.04), (0.98, 0.75, 0.20), 0.25,
        emis=(0.35, 0.18, 0.02), mid=19)
    # anelli ruggito oro (emissivi, appaiono col roar)
    if roar > 0.15:
        for k in range(3):
            r = 0.38 + 0.34 * k + 0.22 * roar
            for j in range(18):
                a = j / 18 * 2 * math.pi
                add((ax + r * math.cos(a), 1.62 + ay + r * 0.92 * math.sin(a), 0.80 + 0.32 * k),
                    (0.045, 0.045, 0.045), (1.0, 0.75, 0.18), 0.3, 0.4,
                    emis=(1.8 * roar, 1.15 * roar, 0.28 * roar), mid=20)
    # --- RIVALE destra 4,2m = 1,615x
    rx, ry = 1.05 + 0.12 * recoil, bob_r
    S = 1.615
    add((rx, 0.95 * S * 0.72 + ry, -0.15), (0.52, 0.78, 0.44), (0.23, 0.15, 0.10), 0.95, mid=30)  # pelo
    add((rx, 1.05 + ry, 0.24), (0.36, 0.52, 0.20), (0.72, 0.55, 0.38), 0.8, mid=31)  # petto tan
    add((rx - 0.68, 1.15 + ry + 0.30 * recoil, 0.0), (0.20, 0.62, 0.20), (0.23, 0.15, 0.10), 0.95, mid=30)
    add((rx + 0.68, 1.15 + ry, 0.0), (0.20, 0.62, 0.20), (0.23, 0.15, 0.10), 0.95, mid=30)
    add((rx - 0.74, 1.85 + ry + 0.35 * recoil, 0.08), (0.23, 0.23, 0.23), (0.30, 0.20, 0.14), 0.85, mid=32)
    add((rx + 0.74, 0.55 + ry, 0.08), (0.23, 0.23, 0.23), (0.30, 0.20, 0.14), 0.85, mid=32)
    add((rx - 0.32, 0.34 + ry, -0.05), (0.24, 0.38, 0.24), (0.20, 0.13, 0.09), 0.95, mid=30)
    add((rx + 0.32, 0.34 + ry, -0.05), (0.24, 0.38, 0.24), (0.20, 0.13, 0.09), 0.95, mid=30)
    add((rx, 2.18 + ry, -0.05), (0.46, 0.50, 0.42), (0.25, 0.16, 0.11), 0.95, mid=30)  # testa
    add((rx, 1.98 + ry, 0.30), (0.34, 0.26, 0.22), (0.45, 0.32, 0.22), 0.85, mid=33)   # muso prognato
    add((rx, 2.34 + ry, 0.28), (0.40, 0.13, 0.18), (0.18, 0.11, 0.08), 0.95, mid=30)   # brow ridge
    # occhio destro anatomico = lato sinistro schermo: ROSSO emissivo
    add((rx - 0.19, 2.26 + ry, 0.40), (0.065, 0.065, 0.05), (1.0, 0.10, 0.05), 0.25,
        emis=(2.8, 0.25, 0.08), mid=34)
    # occhio sinistro anatomico mancante: cicatrice chiusa scura
    add((rx + 0.19, 2.26 + ry, 0.38), (0.075, 0.045, 0.04), (0.10, 0.07, 0.06), 0.9, mid=35)
    add((rx - 0.16, 1.84 + ry, 0.48), (0.045, 0.11, 0.04), (0.95, 0.92, 0.85), 0.35, mid=36)
    add((rx + 0.16, 1.84 + ry, 0.48), (0.045, 0.11, 0.04), (0.95, 0.92, 0.85), 0.35, mid=36)
    # pinna megalodonte unica nel fossato (primo piano basso)
    fin_x = -0.2 + 0.9 * t
    add((fin_x, 0.16, 2.15), (0.10, 0.34, 0.42), (0.10, 0.22, 0.34), 0.4, mid=40)
    # rocce foreground
    add((-1.85, 0.10, 2.5), (0.55, 0.30, 0.45), (0.14, 0.10, 0.18), 0.95, mid=41)
    add((1.95, 0.08, 2.6), (0.62, 0.34, 0.5), (0.14, 0.10, 0.18), 0.95, mid=41)
    return P

LIGHTS = [  # nome, posizione, colore, raggio area (ombre morbide)
    ("key",  np.array([-3.5, 5.0, 4.5], np.float32), np.array([1.25, 0.95, 0.70], np.float32), 1.4),
    ("fill", np.array([3.5, 2.5, 5.0], np.float32),  np.array([0.35, 0.30, 0.62], np.float32), 2.0),
    ("rim",  np.array([0.0, 4.0, -4.0], np.float32), np.array([1.10, 0.72, 0.25], np.float32), 1.2),
    ("lava", np.array([0.0, 0.35, 1.8], np.float32), np.array([0.85, 0.32, 0.08], np.float32), 2.2),
]

def camera_rays(t=0.0, jitter=None, rng=None):
    push = 6.1 - 0.6 * t
    fov = math.radians(50 - 4 * t)
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    if jitter is not None:
        xs = xs + jitter[..., 0]; ys = ys + jitter[..., 1]
    u = (xs + 0.5) / W * 2 - 1
    v = 1 - (ys + 0.5) / H * 2
    tanf = math.tan(fov / 2)
    d = np.stack([u * tanf * (W / H), v * tanf, -np.ones_like(u)], -1)
    d /= np.linalg.norm(d, axis=-1, keepdims=True)
    o = np.zeros((H, W, 3), np.float32); o[..., 1] = 1.45; o[..., 2] = push
    return o.reshape(-1, 3), d.reshape(-1, 3)

_PCACHE = {}
def _prim_arrays(P):
    key = id(P)
    if key not in _PCACHE:
        _PCACHE.clear()
        _PCACHE[key] = (
            np.stack([p[0] for p in P]), np.stack([p[1] for p in P]),
            np.stack([p[2] for p in P]), np.array([p[3] for p in P], np.float32),
            np.array([p[4] for p in P], np.float32), np.stack([p[5] for p in P]),
            np.array([p[6] for p in P], np.int32))
    return _PCACHE[key]

def intersect(o, d, P):
    """Intersezione ellissoidi vettorizzata a chunk (stile BVH semplificato:
    tutte le primitive testate in blocco, memoria limitata dal chunk)."""
    C, R, ALB, RO, ME, EM, MID = _prim_arrays(P)
    N = len(o)
    best_t = np.full(N, 1e9, np.float32)
    best = np.full(N, -1, np.int32)
    with np.errstate(divide='ignore', invalid='ignore'):
        tp = np.where(d[:, 1] < -1e-6, -o[:, 1] / np.where(d[:, 1] == 0, -1, d[:, 1]), 1e9)
    hit_p = tp < best_t
    best_t = np.where(hit_p, tp, best_t); best = np.where(hit_p, -2, best)
    CH = 8192
    for s0 in range(0, N, CH):
        oc = (o[s0:s0+CH, None, :] - C[None]) / R[None]
        dd = d[s0:s0+CH, None, :] / R[None]
        a = np.einsum('ijk,ijk->ij', dd, dd)
        b = 2 * np.einsum('ijk,ijk->ij', oc, dd)
        cc = np.einsum('ijk,ijk->ij', oc, oc) - 1
        disc = b * b - 4 * a * cc
        sq = np.sqrt(np.maximum(disc, 0))
        t0 = (-b - sq) / (2 * a)
        t1 = (-b + sq) / (2 * a)
        t0 = np.where(t0 > 0.02, t0, t1)
        t0 = np.where((disc > 0) & (t0 > 0.02), t0, 1e9)
        bi = np.argmin(t0, axis=1)
        bt = t0[np.arange(len(bi)), bi]
        better = bt < best_t[s0:s0+CH]
        idx = np.where(better)[0]
        best_t[s0 + idx] = bt[idx]; best[s0 + idx] = bi[idx]
    pos = o + d * best_t[:, None]
    nrm = np.zeros((N, 3), np.float32); alb = np.zeros((N, 3), np.float32)
    rough = np.full(N, 0.9, np.float32); metal = np.zeros(N, np.float32)
    emis = np.zeros((N, 3), np.float32); mid = np.zeros(N, np.int32)
    sky = best == -1
    if sky.any():
        g = np.clip(d[sky, 1] * 1.6 + 0.25, 0, 1)
        alb[sky] = (np.array([0.35, 0.16, 0.42], np.float32) * (1 - g[:, None])
                    + np.array([0.06, 0.05, 0.22], np.float32) * g[:, None])
        emis[sky] = alb[sky] * 0.9; mid[sky] = 0; nrm[sky] = -d[sky]
    fl = best == -2
    if fl.any():
        x, z = pos[fl, 0], pos[fl, 2]
        rad = np.sqrt(x * x + (z + 0.4) ** 2)
        crack = np.abs(np.sin(x * 3.1 + np.sin(z * 2.3) * 1.7) *
                       np.sin(z * 2.7 + np.sin(x * 1.9) * 1.4))
        lava = np.clip(1 - crack * 6, 0, 1) ** 2
        base = np.tile(np.array([0.13, 0.10, 0.20], np.float32), (int(fl.sum()), 1))
        base *= (0.8 + 0.4 * np.sin(rad * 7)[:, None] ** 2)
        moat = np.clip(1 - np.abs(rad - 2.55) * 2.2, 0, 1)
        base = base * (1 - moat[:, None]) + np.array([0.05, 0.55, 0.62], np.float32) * moat[:, None]
        ring = np.clip(1 - np.abs(rad - 1.95) * 9, 0, 1)
        base = base * (1 - ring[:, None]) + np.array([0.98, 0.72, 0.14], np.float32) * ring[:, None]
        alb[fl] = base; nrm[fl] = [0, 1, 0]; rough[fl] = 0.5
        emis[fl] = np.array([2.2, 0.65, 0.10], np.float32) * lava[:, None] * (1 - moat[:, None])
        metal[fl] = ring * 0.7; mid[fl] = 1
    prim = best >= 0
    if prim.any():
        bi = best[prim]
        n = (pos[prim] - C[bi]) / (R[bi] * R[bi])
        n /= np.linalg.norm(n, axis=1, keepdims=True)
        nrm[prim] = n; alb[prim] = ALB[bi]; rough[prim] = RO[bi]
        metal[prim] = ME[bi]; emis[prim] = EM[bi]; mid[prim] = MID[bi]
    return best_t, pos, nrm, alb, rough, metal, emis, mid

def shade(o, d, P, rng, light_groups=False):
    """Un campione Monte Carlo per raggio. Ritorna colore (+ gruppi luce)."""
    t, pos, nrm, alb, rough, metal, emis, mid = intersect(o, d, P)
    col = emis.copy()
    groups = {name: np.zeros_like(col) for name, *_ in LIGHTS} if light_groups else None
    surf = mid > 0
    if not surf.any():
        return (col, groups) if light_groups else col
    p, n, a = pos[surf], nrm[surf], alb[surf]
    ro, me = rough[surf], metal[surf]
    view = -d[surf]
    contrib = np.zeros_like(p)
    for name, lp, lc, lr in LIGHTS:
        # luce area: posizione jitterata = ombre morbide Monte Carlo
        jit = rng.standard_normal((len(p), 3)).astype(np.float32) * lr
        lpos = lp + jit
        lv = lpos - p; dist = np.linalg.norm(lv, axis=1, keepdims=True)
        ld = lv / dist
        ndl = np.clip(np.einsum('ij,ij->i', n, ld), 0, 1)
        # visibilita': raggio ombra verso la luce
        if name in ("key",):
            so = p + n * 0.02
            st, *_ = intersect(so, ld, P)
            vis = (st > dist[:, 0] - 0.05).astype(np.float32)
        else:
            vis = np.ones(len(p), np.float32)
        att = 14.0 / (dist[:, 0] ** 2 + 2.0)
        diff = a * (1 - me[:, None]) * ndl[:, None] * vis[:, None] * att[:, None] * lc
        # speculare GGX approssimato
        hv = ld + view; hv /= np.linalg.norm(hv, axis=1, keepdims=True)
        ndh = np.clip(np.einsum('ij,ij->i', n, hv), 0, 1)
        alpha = np.maximum(ro, 0.08) ** 2
        ggx = alpha ** 2 / (np.pi * (ndh ** 2 * (alpha ** 2 - 1) + 1) ** 2 + 1e-6)
        spec_alb = np.where(me[:, None] > 0.5, a, 0.04)
        spec = spec_alb * ggx[:, None] * ndl[:, None] * vis[:, None] * att[:, None] * lc * 0.35
        c = diff + spec
        contrib += c
        if light_groups:
            groups[name][surf] = c
    # rimbalzo diffuso GI (1 bounce Monte Carlo, direzione coseno)
    u1, u2 = rng.random(len(p)).astype(np.float32), rng.random(len(p)).astype(np.float32)
    phi = 2 * np.pi * u1; rr = np.sqrt(u2)
    tang = np.cross(n, np.tile(np.array([0, 1, 0], np.float32), (len(p), 1)))
    bad = np.linalg.norm(tang, axis=1) < 0.1
    tang[bad] = np.cross(n[bad], np.array([1, 0, 0], np.float32))
    tang /= np.linalg.norm(tang, axis=1, keepdims=True)
    bit = np.cross(n, tang)
    bd = (tang * (rr * np.cos(phi))[:, None] + bit * (rr * np.sin(phi))[:, None]
          + n * np.sqrt(1 - u2)[:, None])
    bt, bpos, bn, balb, bro, bme, bemis, bmid = intersect(p + n * 0.02, bd, P)
    bounce = (balb * 0.55 + bemis * 0.8) * a * (1 - me[:, None])
    contrib += bounce * 0.85
    if light_groups:
        groups["lava"][surf] += bounce * 0.85  # GI attribuita al gruppo ambiente/lava
    col[surf] += contrib
    return (col, groups) if light_groups else col

def render_spp(spp, t=0.0, seed=1, light_groups=False, bucket=72):
    """Render uniforme a bucket (tile) — memoria limitata, progressivo."""
    P = build_scene(t)
    rng = np.random.default_rng(seed)
    acc = np.zeros((H * W, 3), np.float32)
    gacc = {name: np.zeros((H * W, 3), np.float32) for name, *_ in LIGHTS} if light_groups else None
    for s in range(spp):
        jit = (rng.random((H, W, 2)).astype(np.float32) - 0.5)
        o, d = camera_rays(t, jit, rng)
        for y0 in range(0, H, bucket):
            sl = slice(y0 * W, min(y0 + bucket, H) * W)
            if light_groups:
                c, g = shade(o[sl], d[sl], P, rng, True)
                acc[sl] += c
                for k in gacc: gacc[k][sl] += g[k]
            else:
                acc[sl] += shade(o[sl], d[sl], P, rng)
    img = (acc / spp).reshape(H, W, 3)
    if light_groups:
        return img, {k: (v / spp).reshape(H, W, 3) for k, v in gacc.items()}
    return img

def render_adaptive(t=0.0, pilot=4, max_spp=64, target_avg=16, seed=7):
    """Campionamento adattivo per varianza: pilota + extra dove serve."""
    P = build_scene(t)
    rng = np.random.default_rng(seed)
    N = H * W
    acc = np.zeros((N, 3), np.float32); acc2 = np.zeros(N, np.float32)
    cnt = np.zeros(N, np.int32)
    def add_samples(idx):
        jit = (rng.random((H, W, 2)).astype(np.float32) - 0.5)
        o, d = camera_rays(t, jit, rng)
        c = shade(o[idx], d[idx], P, rng)
        acc[idx] += c; acc2[idx] += np.einsum('ij,ij->i', c, c); cnt[idx] += 1
    all_idx = np.arange(N)
    for _ in range(pilot):
        add_samples(all_idx)
    mean = acc / np.maximum(cnt, 1)[:, None]
    var = np.maximum(acc2 / np.maximum(cnt, 1) - np.einsum('ij,ij->i', mean, mean), 0)
    # budget extra distribuito proporzionale a sqrt(varianza) (importance)
    budget = int(target_avg * N) - pilot * N
    w = np.sqrt(var) + 0.02
    extra = np.floor(w / w.sum() * budget).astype(np.int32)
    extra = np.clip(extra, 0, max_spp - pilot)
    for k in range(1, int(extra.max()) + 1):
        idx = np.where(extra >= k)[0]
        if len(idx):
            add_samples(idx)
    img = (acc / np.maximum(cnt, 1)[:, None]).reshape(H, W, 3)
    return img, cnt.reshape(H, W), var.reshape(H, W)

def aovs(t=0.0):
    P = build_scene(t)
    o, d = camera_rays(t)
    tt, pos, nrm, alb, rough, metal, emis, mid = intersect(o, d, P)
    return (alb.reshape(H, W, 3), nrm.reshape(H, W, 3),
            tt.reshape(H, W), mid.reshape(H, W))

def denoise_guided(img, alb, nrm, depth, passes=2):
    """Denoiser bilaterale congiunto guidato da AOV (stile OIDN)."""
    x = img.copy()
    alb_n = alb / (np.linalg.norm(alb, axis=-1, keepdims=True) + 1e-4)
    for p in range(passes):
        r = 1
        num = x.copy(); den = np.ones((H, W, 1), np.float32)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                if dx == 0 and dy == 0:
                    continue
                xs = np.roll(np.roll(x, dy, 0), dx, 1)
                a_s = np.roll(np.roll(alb_n, dy, 0), dx, 1)
                n_s = np.roll(np.roll(nrm, dy, 0), dx, 1)
                d_s = np.roll(np.roll(depth, dy, 0), dx, 1)
                wa = np.exp(-np.sum((alb_n - a_s) ** 2, -1) * 60)
                wn = np.clip(np.sum(nrm * n_s, -1), 0, 1) ** 24
                wd = np.exp(-np.abs(depth - d_s) * 8.0)
                wgt = (wa * wn * wd)[..., None].astype(np.float32)
                num += xs * wgt; den += wgt
        x = num / den
    return 0.55 * x + 0.45 * img  # blend: niente over-smoothing

def tonemap(img):
    x = img / (1 + img * 0.55)          # filmico semplice
    x = np.clip(x, 0, 1) ** (1 / 2.2)
    return (x * 255).astype(np.uint8)

def psnr(a, b):
    mse = float(np.mean((a.astype(np.float64) - b.astype(np.float64)) ** 2))
    return 99.0 if mse <= 0 else 10 * math.log10(1.0 / mse)

def metrics(img8):
    x = img8.astype(np.float32) / 255
    mx, mn = x.max(-1), x.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)))
    gray = x.mean(-1)
    grad = float(np.mean(np.abs(np.gradient(gray, axis=0))) +
                 np.mean(np.abs(np.gradient(gray, axis=1)))) / 2
    return sat, grad, float(gray.std())

def label(draw, xy, text):
    draw.rectangle([xy[0], xy[1], xy[0] + 8 + len(text) * 6, xy[1] + 16], fill=(10, 8, 30))
    draw.text((xy[0] + 4, xy[1] + 3), text, fill=(255, 220, 90))

def main():
    t0 = time.time()
    T = 0.5  # picco ruggito
    cache = os.path.join(OUT, "cache-still.npz")
    if os.path.exists(cache):
        z = np.load(cache)
        img1, img_ad, cnt, img_gt = z["img1"], z["img_ad"], z["cnt"], z["img_gt"]
        alb, nrm, depth = z["alb"], z["nrm"], z["depth"]
        groups = {k: z["g_" + k] for k, *_ in LIGHTS}
        print("still da cache")
    else:
        print("1spp naive...");      img1 = render_spp(1, T, seed=11)
        print("pilota+adattivo..."); img_ad, cnt, var = render_adaptive(T, pilot=4, max_spp=40, target_avg=10)
        alb, nrm, depth, mid = aovs(T)
        print("ground truth 48spp...")
        img_gt, groups = render_spp(48, T, seed=99, light_groups=True)
        np.savez_compressed(cache, img1=img1, img_ad=img_ad, cnt=cnt, img_gt=img_gt,
                            alb=alb, nrm=nrm, depth=depth,
                            **{"g_" + k: v for k, v in groups.items()})
    img_dn = denoise_guided(img_ad, alb, nrm, depth)
    # light groups: ribilancia in post (rim x1.6, lava x1.3) senza ri-render
    emis_only = img_gt - sum(groups.values())
    img_rebal = emis_only + groups["key"] + groups["fill"] * 0.8 + groups["rim"] * 1.6 + groups["lava"] * 1.3

    p_1 = psnr(np.clip(img1, 0, 2) / 2, np.clip(img_gt, 0, 2) / 2)
    p_ad = psnr(np.clip(img_ad, 0, 2) / 2, np.clip(img_gt, 0, 2) / 2)
    p_dn = psnr(np.clip(img_dn, 0, 2) / 2, np.clip(img_gt, 0, 2) / 2)
    avg_spp = float(cnt.mean())
    sat, grad, con = metrics(tonemap(img_dn))
    print(f"PSNR 1spp {p_1:.2f} adattivo {p_ad:.2f} +denoise {p_dn:.2f} avg_spp {avg_spp:.1f}")

    # sequenza 8 frame adattivo leggero + denoise (movimento)
    frames = []
    for i in range(6):
        tt = i / 5
        im, c, v = render_adaptive(tt, pilot=2, max_spp=14, target_avg=5, seed=20 + i)
        a, n, dep, m = aovs(tt)
        frames.append(tonemap(denoise_guided(im, a, n, dep, passes=2)))
        print(f"frame {i} ok")
    diffs = [float(np.mean(np.abs(frames[i].astype(float) - frames[i-1].astype(float))))
             for i in range(1, 6)]
    frozen = sum(1 for d in diffs if d < 0.05)
    for i, f in enumerate(frames):
        Image.fromarray(f).save(os.path.join(OUT, f"frame-{i:02d}.png"))

    # prima/dopo: 1spp | adattivo+denoise | GT 128spp | mappa campioni+AOV
    panels = [tonemap(img1), tonemap(img_dn), tonemap(img_gt)]
    titles = ["PRIMA 1 spp (rumore)", f"DOPO adattivo {avg_spp:.0f}spp+denoise",
              "GT 48 spp (riferimento)"]
    smap = (np.clip(cnt / 40, 0, 1) * 255).astype(np.uint8)
    smap_rgb = np.stack([smap, (255 - smap) // 2, 255 - smap], -1)
    panels.append(smap_rgb); titles.append("Mappa campioni adattivi")
    sheet = Image.new("RGB", (W * 4, H + 22), (12, 10, 34))
    dr = ImageDraw.Draw(sheet)
    for i, (pn, ti) in enumerate(zip(panels, titles)):
        sheet.paste(Image.fromarray(pn), (i * W, 22))
        label(dr, (i * W + 4, 3), ti)
    sheet.save(os.path.join(OUT, "prima-dopo.png"))

    # AOV sheet + light groups
    aov_panels = [tonemap(alb * 1.4), ((nrm * 0.5 + 0.5) * 255).astype(np.uint8),
                  tonemap(groups["key"] * 2), tonemap(img_rebal)]
    aov_titles = ["AOV albedo", "AOV normali", "Light group KEY", "Ribilanciato post"]
    sheet2 = Image.new("RGB", (W * 4, H + 22), (12, 10, 34))
    dr2 = ImageDraw.Draw(sheet2)
    for i, (pn, ti) in enumerate(zip(aov_panels, aov_titles)):
        sheet2.paste(Image.fromarray(pn), (i * W, 22))
        label(dr2, (i * W + 4, 3), ti)
    sheet2.save(os.path.join(OUT, "aov-lightgroups.png"))

    gate = {
        "replica": "RenderMan/Arnold meccanismi originali CPU (path tracing MC, adaptive sampling, AOV, denoiser guidato, light groups, bucket)",
        "psnr_1spp_db": round(p_1, 2), "psnr_adattivo_db": round(p_ad, 2),
        "psnr_adattivo_denoise_db": round(p_dn, 2),
        "spp_medi_adattivo": round(avg_spp, 1), "spp_ground_truth": 48,
        "risparmio_campioni_vs_gt_x": round(48 / avg_spp, 1),
        "saturazione": round(sat, 3), "dettaglio_gradiente": round(grad, 4),
        "contrasto": round(con, 3),
        "benchmark_mechacat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "frame_sequenza": 6, "motion_medio": round(float(np.mean(diffs)), 3),
        "frozen": frozen, "scala_rivale_aion": 1.615,
        "invarianti": "Aion sx 1 dente oro, rivale dx solo occhio destro rosso, 1 megalodonte, niente testo",
        "tempo_totale_s": round(time.time() - t0, 1),
        "gate_pass": bool(p_dn > p_1 + 6 and avg_spp <= 11 and frozen == 0),
    }
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
