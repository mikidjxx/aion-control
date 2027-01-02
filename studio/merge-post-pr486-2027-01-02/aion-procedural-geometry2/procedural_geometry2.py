"""AION Procedural Geometry avanzata — modulo originale, solo numpy.
Meccanismi generici (nessun codice/asset proprietario):
- value-noise fBm deterministico (hash intero, seed)
- piattaforma basalto: anelli radiali displacement + crepe Voronoi F2-F1 emissive
- cristalli: bipiramide allungata displacement, flat shading, istanze LOD
- guglie roccia: lathe a anelli con raggio noise + torsione
- arco tubo lava: sweep lungo curva con frame parallelo
- scatter deterministico (rocce/cristalli/torce) con budget istanze e LOD
- renderer software prospettico painter + fog + tonemap semplice
Invarianti arena: Aion sx 2.6m, rivale dx 4.2m (scala 1.615), 1 megalodonte.
"""
import numpy as np, hashlib, json

def hash2(x, y, seed=0):
    x=np.asarray(x,dtype=np.uint64); y=np.asarray(y,dtype=np.uint64)
    h=(x*np.uint64(374761393)+y*np.uint64(668265263)+np.uint64(seed*974634211 & 0xffffffff)) & np.uint64(0xffffffff)
    h=((h ^ (h>>np.uint64(13)))*np.uint64(1274126177)) & np.uint64(0xffffffff)
    return ((h ^ (h>>np.uint64(16))) & np.uint64(0xffff)).astype(float)/65535.0

def vnoise(x, y, seed=0):
    xi, yi = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a = hash2(xi, yi, seed)
    b = hash2(xi + 1, yi, seed)
    c = hash2(xi, yi + 1, seed)
    d = hash2(xi + 1, yi + 1, seed)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y, octaves=4, seed=0):
    s, amp, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        s = s + amp * vnoise(x * f, y * f, seed + o * 17); amp *= 0.5; f *= 2.03
    return s

def voronoi_crack(x, y, scale=0.55, seed=7):
    """F2-F1: vicino a 0 sui bordi cella = crepe."""
    px, py = x * scale, y * scale
    xi, yi = np.floor(px).astype(int), np.floor(py).astype(int)
    f1 = np.full(px.shape, 9.0); f2 = np.full(px.shape, 9.0)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            cx, cy = xi + di, yi + dj
            ox = hash2(cx, cy, seed)
            oy = hash2(cx, cy, seed + 99)
            d = np.hypot(px - (cx + ox), py - (cy + oy))
            upd = d < f1; f2 = np.where(upd, f1, np.minimum(f2, d)); f1 = np.where(upd, d, f1)
    return f2 - f1

class Mesh:
    def __init__(self): self.v = []; self.f = []; self.c = []  # verts, faces, face color rgb
    def add(self, verts, faces, color):
        base = len(self.v); self.v.extend(verts)
        for fc in faces: self.f.append([base + i for i in fc]); self.c.append(color)
    def arrays(self): return np.array(self.v, float), np.array(self.f, int), np.array(self.c, float)
    def stats(self):
        v, f, _ = self.arrays()
        return dict(vertici=len(v), triangoli=len(f),
                    bbox=[v.min(0).round(2).tolist(), v.max(0).round(2).tolist()])

def platform(mesh, R=13.0, rings=26, segs=72, detail=True):
    verts, cols = [], []
    rr = np.repeat(np.linspace(0, R, rings + 1), segs)
    aa = np.tile(2 * np.pi * np.arange(segs) / segs, rings + 1)
    xs0, zs0 = rr * np.cos(aa), rr * np.sin(aa)
    tt = rr / R
    hs = ((fbm(xs0 * .35, zs0 * .35, 4, 3) - .5) * .55 * tt
          - 0.9 * np.maximum(0.0, tt - .86) / .14) if detail else np.zeros_like(xs0)
    verts = [[float(x), float(h), float(z)] for x, h, z in zip(xs0, hs, zs0)]
    faces, fcols = [], []
    xs = np.array([v[0] for v in verts]); zs = np.array([v[2] for v in verts])
    crack = voronoi_crack(xs, zs) if detail else np.ones(len(verts))
    glow = fbm(xs * .8, zs * .8, 3, 21) if detail else np.zeros(len(verts))
    for ri in range(rings):
        for si in range(segs):
            a = ri * segs + si; b = ri * segs + (si + 1) % segs
            c = (ri + 1) * segs + si; d = (ri + 1) * segs + (si + 1) % segs
            for tri in ([a, c, b], [b, c, d]):
                faces.append(tri)
                cr = crack[tri].mean(); gl = glow[tri].mean()
                if detail and cr < 0.060:
                    fcols.append([1.0, 0.32 + 0.25 * gl, 0.05])       # crepa lava
                elif detail and cr < 0.14:
                    fcols.append([0.45, 0.16, 0.10])
                else:
                    t = 0.75 + 0.5 * gl
                    j=0.75+0.6*float(hash2(tri[0],tri[1],77)); fcols.append([0.30*t*j,0.24*t*j,0.48*t*j])  # basalto viola
    base = len(mesh.v); mesh.v.extend(verts)
    for tri, col in zip(faces, fcols):
        mesh.f.append([base + i for i in tri]); mesh.c.append(col)
    return float((crack < 0.045).mean())

def crystal(mesh, pos, h=2.2, r=0.35, tilt=0.25, seed=0, color=(0.25, 0.85, 0.9), segs=7):
    rng = np.random.default_rng(seed)
    ring = []
    for i in range(segs):
        a = 2 * np.pi * i / segs
        rr = r * (0.75 + 0.5 * rng.random())
        ring.append([rr * np.cos(a), h * (0.32 + 0.12 * rng.random()), rr * np.sin(a)])
    verts = [[0, h, 0], [0, -h * 0.18, 0]] + ring
    # tilt attorno a X poi trasla
    ct, st = np.cos(tilt), np.sin(tilt)
    verts = [[x + pos[0], y * ct - z * st + pos[1], y * st + z * ct + pos[2]] for x, y, z in verts]
    faces = []
    for i in range(segs):
        j = (i + 1) % segs
        faces.append([0, 2 + j, 2 + i]); faces.append([1, 2 + i, 2 + j])
    mesh.add(verts, faces, list(color))

def spire(mesh, pos, h=6.0, r=1.6, seed=0, rings=9, segs=11):
    tt = np.repeat(np.linspace(0, 1, rings + 1), segs)
    aa = np.tile(2 * np.pi * np.arange(segs) / segs, rings + 1) + tt * 0.7
    rad = r * (1 - tt) ** 0.75 + 0.05
    n = fbm(np.cos(aa) * 1.3 + seed, tt * 3.1, 3, seed)
    rr = rad * (0.72 + 0.62 * n)
    verts = [[float(pos[0] + q * np.cos(a)), float(pos[1] + h * t), float(pos[2] + q * np.sin(a))]
             for q, a, t in zip(rr, aa, tt)]
    faces = []
    for ri in range(rings):
        for si in range(segs):
            a = ri * segs + si; b = ri * segs + (si + 1) % segs
            c = (ri + 1) * segs + si; d = (ri + 1) * segs + (si + 1) % segs
            faces += [[a, c, b], [b, c, d]]
    base = len(mesh.v); mesh.v.extend(verts)
    for tri in faces:
        t = np.mean([verts[i][1] for i in tri]) / max(h, 1e-6)
        mesh.f.append([base + i for i in tri])
        j=0.8+0.45*float(hash2(tri[0],tri[2],55)); mesh.c.append([(0.34+0.30*t)*j,(0.20+0.14*t)*j,(0.52+0.28*t)*j])

def tube_arch(mesh, p0, p1, height=5.0, r=0.42, steps=18, segs=8):
    p0, p1 = np.array(p0, float), np.array(p1, float); verts = []
    for i in range(steps + 1):
        t = i / steps
        c = p0 * (1 - t) + p1 * t; c[1] += height * 4 * t * (1 - t)
        tang = (p1 - p0); tang[1] += height * 4 * (1 - 2 * t); tang /= np.linalg.norm(tang)
        side = np.cross(tang, [0, 0, 1]); side /= (np.linalg.norm(side) + 1e-9)
        up = np.cross(side, tang)
        for si in range(segs):
            a = 2 * np.pi * si / segs
            rr = r * (0.85 + 0.3 * hash2(i, si, 5))
            verts.append((c + rr * (np.cos(a) * side + np.sin(a) * up)).tolist())
    faces = []
    for i in range(steps):
        for si in range(segs):
            a = i * segs + si; b = i * segs + (si + 1) % segs
            c = (i + 1) * segs + si; d = (i + 1) * segs + (si + 1) % segs
            faces += [[a, c, b], [b, c, d]]
    mesh.add(verts, faces, [0.30, 0.16, 0.22])

def scatter(mesh, n=90, seed=42, lod=0):
    """Istanze deterministiche sull'anello arena; lod alto = meno segmenti/istanze."""
    rng = np.random.default_rng(seed); placed = 0
    for i in range(n):
        a = rng.uniform(0, 2 * np.pi); r = rng.uniform(10.5, 15.5)
        x, z = r * np.cos(a), r * np.sin(a)
        if z > 6 and abs(x) < 9: continue  # libera la vista camera
        kind = i % 3
        if kind == 0:
            crystal(mesh, [x, -0.4, z], h=rng.uniform(1.2, 3.0), r=rng.uniform(.22, .45),
                    tilt=rng.uniform(-.4, .4), seed=seed + i,
                    color=(0.25, 0.85, 0.9) if i % 6 else (0.95, 0.65, 0.15),
                    segs=7 if lod == 0 else 5)
        elif kind == 1:
            spire(mesh, [x, -0.6, z], h=rng.uniform(2.0, 5.5), r=rng.uniform(.7, 1.4),
                  seed=seed + i, rings=7 if lod == 0 else 4, segs=9 if lod == 0 else 6)
        else:
            crystal(mesh, [x, -0.3, z], h=rng.uniform(.7, 1.4), r=rng.uniform(.3, .55),
                    tilt=rng.uniform(-.2, .2), seed=seed + i, color=(0.55, 0.3, 0.85),
                    segs=6 if lod == 0 else 5)
        placed += 1
    return placed

def build_scene(detail=True, lod=0):
    m = Mesh(); crack_cov = platform(m, detail=detail,
                                        rings=40 if detail else 4, segs=110 if detail else 18)
    if detail:
        for i, (x, z, h) in enumerate([(-16, -14, 11), (15, -16, 13), (-20, -6, 8), (20, -5, 9), (0, -22, 15)]):
            spire(m, [x, -1, z], h=h, r=3.2, seed=100 + i, rings=11, segs=13)
        tube_arch(m, [-13.5, 0, -9], [13.5, 0, -9], height=6.5, r=0.5)
        n_inst = scatter(m, n=90 if lod == 0 else 45, lod=lod)
        rng = np.random.default_rng(123)
        for i in range(24 if lod == 0 else 10):  # foreground laterale, profondita' vera
            side = -1 if i % 2 == 0 else 1
            crystal(m, [side * rng.uniform(5.5, 10.5), -0.5, rng.uniform(4.0, 9.5)],
                    h=rng.uniform(1.0, 2.6), r=rng.uniform(.25, .5),
                    tilt=rng.uniform(-.35, .35), seed=500 + i,
                    color=(0.25, 0.85, 0.9) if i % 3 else (0.95, 0.65, 0.15), segs=7)
        n_inst += 24 if lod == 0 else 10
    else:
        for x, z in [(-16, -14), (15, -16), (0, -22)]:
            spire(m, [x, -1, z], h=10, r=3.2, seed=1, rings=2, segs=6)
        n_inst = 0
    return m, crack_cov, n_inst

def render(mesh, W=360, H=640, t=0.0, cam_y=7.5, cam_z=19.0):
    v, f, c = mesh.arrays()
    # camera: guarda verso -z, leggera orbita/push-in con t
    ang = 0.06 * np.sin(t * 2 * np.pi)
    ca, sa = np.cos(ang), np.sin(ang)
    x = v[:, 0] * ca - (v[:, 2]) * sa; z = v[:, 0] * sa + v[:, 2] * ca
    zz = np.maximum(cam_z - z, 1.0)
    th = 0.38
    yv = (v[:, 1] - cam_y) * np.cos(th) + zz * np.sin(th)
    fl = H * 1.05
    sx = W / 2 + x / zz * fl; sy = H * 0.62 - yv / zz * fl
    img = np.zeros((H, W, 3))
    # cielo gradiente viola->blu + aurora
    yy = np.linspace(0, 1, H)[:, None]
    img[:] = (np.array([0.05, 0.03, 0.16]) * (1 - yy) + np.array([0.16, 0.05, 0.28]) * yy)[:, :, None].transpose(0, 2, 1) if False else \
             ((np.array([0.05, 0.03, 0.16])[None, None, :] * (1 - yy[:, :, None])) +
              (np.array([0.20, 0.06, 0.32])[None, None, :] * yy[:, :, None]))
    aur = np.exp(-((yy - 0.16 - 0.03 * np.sin(np.linspace(0, 6, W)[None, :] + t * 6)) ** 2) / 0.004)
    img[:, :, 1] += aur * 0.16; img[:, :, 2] += aur * 0.08
    # fossato turchese (banda ellittica prospettica semplificata)
    Y, X = np.mgrid[0:H, 0:W]
    ell = ((X - W / 2) / (W * 0.66)) ** 2 + ((Y - H * 0.74) / (H * 0.21)) ** 2
    water = (ell < 1.30) & (ell > 0.52) & (Y > H * 0.52)
    sparkle = (hash2(X // 3, Y // 3, 31) > 0.985) & water
    img[water] = [0.02, 0.45, 0.52]; img[sparkle] = [0.6, 0.95, 0.95]
    # triangoli painter per profondita' media
    depth = zz[f].mean(1); order = np.argsort(-depth)
    light = np.array([-0.45, 0.8, 0.4]); light /= np.linalg.norm(light)
    tri_v = v[f]
    nrm = np.cross(tri_v[:, 1] - tri_v[:, 0], tri_v[:, 2] - tri_v[:, 0])
    nl = np.linalg.norm(nrm, axis=1, keepdims=True); nrm = nrm / np.maximum(nl, 1e-9)
    diff = np.clip(np.abs(nrm @ light), 0, 1)
    fog = np.clip((depth - 18) / 45, 0, 0.75)
    for idx in order:
        pts = np.stack([sx[f[idx]], sy[f[idx]]], 1)
        if pts[:, 0].max() < 0 or pts[:, 0].min() >= W or pts[:, 1].max() < 0 or pts[:, 1].min() >= H:
            continue
        minx, maxx = int(max(0, pts[:, 0].min())), int(min(W - 1, pts[:, 0].max()))
        miny, maxy = int(max(0, pts[:, 1].min())), int(min(H - 1, pts[:, 1].max()))
        gy, gx = np.mgrid[miny:maxy + 1, minx:maxx + 1]
        (x0, y0), (x1, y1), (x2, y2) = pts
        den = (y1 - y2) * (x0 - x2) + (x2 - x1) * (y0 - y2)
        if abs(den) < 1e-9: continue
        a = ((y1 - y2) * (gx - x2) + (x2 - x1) * (gy - y2)) / den
        b = ((y2 - y0) * (gx - x2) + (x0 - x2) * (gy - y2)) / den
        inside = (a >= 0) & (b >= 0) & (a + b <= 1)
        if not inside.any(): continue
        col = c[idx] * (0.55 + 0.95 * diff[idx])
        col = col * (1 - fog[idx]) + np.array([0.14, 0.06, 0.26]) * fog[idx]
        sub = img[miny:maxy + 1, minx:maxx + 1]
        sub[inside] = col
    # personaggi: sagome capsule stilizzate (scala vera 2.6 vs 4.2)
    def figure(cx_world, h_m, body, head, mane=None):
        zzc = cam_z - 2.0
        cx = W / 2 + cx_world / zzc * fl
        yv0 = (0 - cam_y) * np.cos(0.38) + zzc * np.sin(0.38)
        base = H * 0.62 - yv0 / zzc * fl
        ph = h_m / zzc * fl; pw = ph * 0.34
        Yg, Xg = np.mgrid[0:H, 0:W]
        body_m = ((Xg - cx) / (pw / 2)) ** 2 + ((Yg - (base - ph * 0.42)) / (ph * 0.42)) ** 2 < 1
        img[body_m] = body
        if mane:
            mane_m = ((Xg - cx) / (pw * 0.62)) ** 2 + ((Yg - (base - ph * 0.86)) / (ph * 0.20)) ** 2 < 1
            img[mane_m] = mane
        head_m = ((Xg - cx) / (pw * 0.36)) ** 2 + ((Yg - (base - ph * 0.86)) / (ph * 0.15)) ** 2 < 1
        img[head_m] = head
        return cx, base, ph, pw
    cx, base, ph, pw = figure(-2.2, 2.6, [0.10, 0.10, 0.22], [0.30, 0.62, 0.70], mane=[0.95, 0.70, 0.12])
    img[int(base - ph * 0.80):int(base - ph * 0.76), int(cx + pw * 0.10):int(cx + pw * 0.20)] = [1.0, 0.8, 0.1]  # dente oro
    cx2, base2, ph2, pw2 = figure(2.4, 4.2, [0.22, 0.17, 0.15], [0.30, 0.24, 0.20])
    img[int(base2 - ph2 * 0.88):int(base2 - ph2 * 0.855), int(cx2 + pw2 * 0.08):int(cx2 + pw2 * 0.18)] = [1.0, 0.08, 0.05]  # occhio dx rosso
    # pinna megalodonte (1) nel fossato, si muove con t
    fx = int(W * (0.5 + 0.30 * np.sin(t * 2 * np.pi))); fy = int(H * 0.80)
    for dy in range(26):
        wdt = int(16 * (1 - dy / 26))
        img[fy - dy, max(0, fx - wdt):fx + wdt] = [0.10, 0.22, 0.30]
    # braci
    rng = np.random.default_rng(9)
    bx = (rng.random(140) * W).astype(int)
    by = ((rng.random(140) + t * 0.25) % 1.0 * H).astype(int)
    img[by, bx] = [1.0, 0.55, 0.15]
    return np.clip(img, 0, 1)

def metrics(img):
    mx, mn = img.max(2), img.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    g = np.abs(np.diff(img.mean(2), axis=0)).mean() + np.abs(np.diff(img.mean(2), axis=1)).mean()
    return dict(saturazione=round(sat, 4), dettaglio=round(float(g / 2), 4),
                contrasto=round(float(img.std()), 4))

def scene_hash(mesh):
    v, f, c = mesh.arrays()
    return hashlib.sha256(np.round(v, 4).tobytes() + f.tobytes()).hexdigest()[:16]
