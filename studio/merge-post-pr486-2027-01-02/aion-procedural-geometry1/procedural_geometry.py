"""AION Procedural Geometry avanzata — modulo originale (numpy + Pillow).

Meccanismi generici ricostruiti originalmente, nessun codice/asset esterno:
- mesh parametriche (ellissoidi, coni, cilindri, tori, tube lungo curve)
- heightfield polare con rumore fBm deterministico (arena/vulcani)
- crepe lava da diagramma di Voronoi (F2-F1) dipinte sui vertici
- scatter deterministico con jitter (rocce, cristalli, torce, pubblico)
- LOD per istanze (stessa forma a 3 risoluzioni, conteggi misurati)
- ramo ricorsivo stile L-system per tributari di lava / fulmini
- rasterizer prospettico painter con shading Lambert + rim + nebbia
"""
from __future__ import annotations
import math
import numpy as np
from PIL import Image, ImageDraw

RNG = np.random.default_rng(20270102)

# ---------------------------------------------------------------- rumore
def _hash2(ix, iy):
    n = (ix.astype(np.uint64) * 374761393 + iy.astype(np.uint64) * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def _hash_scalar(ix, iy):
    n = (ix * 374761393 + iy * 668265263) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def value_noise(x, y):
    if np.ndim(x) == 0 or np.size(x) == 1:
        x = float(np.asarray(x).ravel()[0]); y = float(np.asarray(y).ravel()[0])
        ix, iy = math.floor(x), math.floor(y)
        fx, fy = x - ix, y - iy
        sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        a, b = _hash_scalar(ix, iy), _hash_scalar(ix + 1, iy)
        c, d = _hash_scalar(ix, iy + 1), _hash_scalar(ix + 1, iy + 1)
        return np.array([a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy])
    x = np.asarray(x, float); y = np.asarray(y, float)
    ix, iy = np.floor(x).astype(np.int64), np.floor(y).astype(np.int64)
    fx, fy = x - ix, y - iy
    sx, sy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
    a = _hash2(ix, iy); b = _hash2(ix + 1, iy)
    c = _hash2(ix, iy + 1); d = _hash2(ix + 1, iy + 1)
    return a + (b - a) * sx + (c - a) * sy + (a - b - c + d) * sx * sy

def fbm(x, y, octaves=4):
    tot, amp, freq = 0.0, 0.5, 1.0
    for _ in range(octaves):
        tot = tot + amp * value_noise(x * freq, y * freq)
        amp *= 0.5; freq *= 2.03
    return tot

# ---------------------------------------------------------------- mesh
class Mesh:
    def __init__(self, verts, faces, colors):
        self.v = np.asarray(verts, float)
        self.f = np.asarray(faces, int)
        self.c = np.asarray(colors, float)  # per-vertice RGB 0..1
    def transformed(self, scale=(1, 1, 1), rot_z=0.0, rot_x=0.0, move=(0, 0, 0)):
        v = self.v * np.asarray(scale, float)
        if rot_x:
            c, s = math.cos(rot_x), math.sin(rot_x)
            v = v @ np.array([[1, 0, 0], [0, c, -s], [0, s, c]]).T
        if rot_z:
            c, s = math.cos(rot_z), math.sin(rot_z)
            v = v @ np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]).T
        return Mesh(v + np.asarray(move, float), self.f, self.c)
    def jitter_color(self, amount, seed=7):
        r = np.random.default_rng(seed)
        c = np.clip(self.c * (1 + r.normal(0, amount, self.c.shape)), 0, 1)
        return Mesh(self.v, self.f, c)

def merge(meshes):
    vs, fs, cs, off = [], [], [], 0
    for m in meshes:
        vs.append(m.v); fs.append(m.f + off); cs.append(m.c); off += len(m.v)
    return Mesh(np.vstack(vs), np.vstack(fs), np.vstack(cs))

def _grid_mesh(rows_v, rows_c):
    """Griglia righe x colonne (con wrap sull'ultima colonna duplicata)."""
    R, C = len(rows_v), len(rows_v[0])
    v = np.array(rows_v).reshape(-1, 3); c = np.array(rows_c).reshape(-1, 3)
    f = []
    for i in range(R - 1):
        for j in range(C - 1):
            a, b = i * C + j, i * C + j + 1
            f += [[a, b, a + C], [b, b + C, a + C]]
    return Mesh(v, f, c)

def ellipsoid(center, radii, color, seg=12, rings=9, noise=0.0, seed=1):
    rows_v, rows_c = [], []
    col = np.asarray(color, float)
    for i in range(rings + 1):
        phi = math.pi * i / rings
        rv, rc = [], []
        for j in range(seg + 1):
            th = 2 * math.pi * j / seg
            d = np.array([math.sin(phi) * math.cos(th), math.cos(phi),
                          math.sin(phi) * math.sin(th)])
            n = 1.0
            if noise:
                n += noise * (fbm(np.array([d[0] * 3 + seed]), np.array([d[2] * 3 + d[1]]))[0] - 0.5) * 2
            rv.append(np.asarray(center) + d * np.asarray(radii) * n)
            shade = 0.82 + 0.36 * max(0.0, d[1])
            rc.append(np.clip(col * shade, 0, 1))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def cone(base, direction, length, radius, color, seg=10, taper_pow=1.0):
    d = np.asarray(direction, float); d /= np.linalg.norm(d)
    u = np.cross(d, [0, 0, 1.0])
    if np.linalg.norm(u) < 1e-6: u = np.cross(d, [1.0, 0, 0])
    u /= np.linalg.norm(u); w = np.cross(d, u)
    rows_v, rows_c = [], []
    for i, t in enumerate([0.0, 0.55, 1.0]):
        r = radius * (1 - t) ** taper_pow + 0.001
        cen = np.asarray(base, float) + d * length * t
        rv, rc = [], []
        for j in range(seg + 1):
            a = 2 * math.pi * j / seg
            rv.append(cen + (u * math.cos(a) + w * math.sin(a)) * r)
            rc.append(np.asarray(color) * (0.75 + 0.45 * t))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def capsule(p0, p1, radius, color, seg=9):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); d /= L
    u = np.cross(d, [0, 0, 1.0])
    if np.linalg.norm(u) < 1e-6: u = np.cross(d, [1.0, 0, 0])
    u /= np.linalg.norm(u); w = np.cross(d, u)
    rows_v, rows_c = [], []
    for t in [0.0, 0.12, 0.88, 1.0]:
        r = radius * (0.55 if t in (0.0, 1.0) else 1.0)
        cen = p0 + d * L * t
        rv, rc = [], []
        for j in range(seg + 1):
            a = 2 * math.pi * j / seg
            rv.append(cen + (u * math.cos(a) + w * math.sin(a)) * r)
            rc.append(np.asarray(color) * (0.8 + 0.25 * math.cos(a)))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def tube(points, radius, color, seg=7, taper=0.35):
    pts = [np.asarray(p, float) for p in points]
    rows_v, rows_c = [], []
    for i, p in enumerate(pts):
        d = pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)]
        d = d / (np.linalg.norm(d) + 1e-9)
        u = np.cross(d, [0, 0, 1.0])
        if np.linalg.norm(u) < 1e-6: u = np.cross(d, [1.0, 0, 0])
        u /= np.linalg.norm(u); w = np.cross(d, u)
        r = radius * (1 - taper * i / max(1, len(pts) - 1))
        rv, rc = [], []
        for j in range(seg + 1):
            a = 2 * math.pi * j / seg
            rv.append(p + (u * math.cos(a) + w * math.sin(a)) * r)
            rc.append(np.asarray(color) * (0.8 + 0.3 * i / max(1, len(pts) - 1)))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def torus(center, R, r, color, seg=48, rings=8, squash_y=0.55):
    rows_v, rows_c = [], []
    for i in range(rings + 1):
        phi = 2 * math.pi * i / rings
        rv, rc = [], []
        for j in range(seg + 1):
            th = 2 * math.pi * j / seg
            x = (R + r * math.cos(phi)) * math.cos(th)
            z = (R + r * math.cos(phi)) * math.sin(th)
            y = r * math.sin(phi) * squash_y
            rv.append(np.asarray(center) + [x, y, z])
            rc.append(np.asarray(color) * (0.75 + 0.4 * max(0.0, math.sin(phi))))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def box(center, size, color, rot_y=0.0):
    sx, sy, sz = [s / 2 for s in size]
    v = np.array([[x, y, z] for y in (-sy, sy) for z in (-sz, sz) for x in (-sx, sx)], float)
    if rot_y:
        c, s = math.cos(rot_y), math.sin(rot_y)
        v = v @ np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]]).T
    f = [[0, 1, 2], [1, 3, 2], [4, 6, 5], [5, 6, 7], [0, 4, 1], [1, 4, 5],
         [2, 3, 6], [3, 7, 6], [0, 2, 4], [2, 6, 4], [1, 5, 3], [3, 5, 7]]
    c = np.tile(np.asarray(color, float), (8, 1)) * np.linspace(0.7, 1.05, 8)[:, None]
    return Mesh(v + np.asarray(center), f, np.clip(c, 0, 1))

# ------------------------------------------------- heightfield + Voronoi
def polar_heightfield(r0, r1, seg, rings, height_fn, color_fn):
    rows_v, rows_c = [], []
    for i in range(rings + 1):
        r = r0 + (r1 - r0) * i / rings
        rv, rc = [], []
        for j in range(seg + 1):
            th = 2 * math.pi * j / seg
            x, z = r * math.cos(th), r * math.sin(th)
            y = height_fn(x, z, r, th)
            rv.append([x, y, z]); rc.append(color_fn(x, z, r, th, y))
        rows_v.append(rv); rows_c.append(rc)
    return _grid_mesh(rows_v, rows_c)

def voronoi_edge(x, z, seeds):
    d = np.sqrt((seeds[:, 0] - x) ** 2 + (seeds[:, 1] - z) ** 2)
    d.sort()
    return d[1] - d[0]

def branch_tubes(origin, direction, length, radius, color, depth=3, seed=5):
    """Ramo ricorsivo stile L-system: tributari lava / fulmini."""
    r = np.random.default_rng(seed)
    out = []
    def grow(p, d, L, rad, dep):
        pts = [p]
        cur, dirv = np.asarray(p, float), np.asarray(d, float)
        dirv = dirv / np.linalg.norm(dirv)
        steps = 5
        for k in range(steps):
            dirv = dirv + r.normal(0, 0.16, 3) * [1, 0.25, 1]
            dirv[1] = abs(dirv[1]) * 0.12
            dirv /= np.linalg.norm(dirv)
            cur = cur + dirv * (L / steps)
            pts.append(cur.copy())
        out.append(tube(pts, rad, color, seg=6, taper=0.55))
        if dep > 0:
            for sgn in (-1, 1):
                nd = dirv + np.array([sgn * r.uniform(0.5, 0.9), 0.05, r.uniform(-0.4, 0.4)])
                grow(pts[-2], nd, L * 0.55, rad * 0.6, dep - 1)
    grow(origin, direction, length, radius, depth)
    return out

# ---------------------------------------------------------------- render
def render(mesh, W, H, cam, look=(0, 2.0, 0), fov=52.0, bg=None, outline=False):
    img = bg.copy() if bg is not None else Image.new("RGB", (W, H), (16, 10, 38))
    dr = ImageDraw.Draw(img, "RGBA")
    cam = np.asarray(cam, float); look = np.asarray(look, float)
    fwd = look - cam; fwd /= np.linalg.norm(fwd)
    right = np.cross(fwd, [0, 1, 0]); right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    rel = mesh.v - cam
    cx, cy, cz = rel @ right, rel @ up, rel @ fwd
    focal = (H / 2) / math.tan(math.radians(fov / 2))
    ok = cz > 0.5
    sx = W / 2 + cx * focal / np.maximum(cz, 0.5)
    sy = H / 2 - cy * focal / np.maximum(cz, 0.5)
    f = mesh.f
    tri = mesh.v[f]
    n = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    nl = np.linalg.norm(n, axis=1, keepdims=True) + 1e-9
    n = n / nl
    light = np.array([-0.45, 0.8, 0.55]); light /= np.linalg.norm(light)
    diff = np.abs(n @ light)  # double-sided: heightfield e coni aperti
    rim = (1 - np.abs(n @ fwd)) ** 2
    base = mesh.c[f].mean(axis=1)
    depth = cz[f].mean(axis=1)
    fog = np.clip((depth - 26) / 55, 0, 0.55)[:, None]
    col = base * (0.34 + 0.78 * diff)[:, None] + np.array([0.30, 0.18, 0.55]) * rim[:, None] * 0.35
    col = col * (1 - fog) + np.array([0.10, 0.07, 0.24]) * fog
    col = np.clip(col, 0, 1)
    order = np.argsort(-depth)
    pts = np.stack([sx, sy], axis=1)
    valid = ok[f].all(axis=1)
    for idx in order:
        if not valid[idx]:
            continue
        p = pts[f[idx]]
        if p[:, 0].max() < -20 or p[:, 0].min() > W + 20 or p[:, 1].max() < -20 or p[:, 1].min() > H + 20:
            continue
        c = tuple((col[idx] * 255).astype(int))
        dr.polygon([tuple(p[0]), tuple(p[1]), tuple(p[2])], fill=c,
                   outline=tuple((col[idx] * 140).astype(int)) if outline else None)
    return img

def sky(W, H, detail=True):
    y = np.linspace(0, 1, H)[:, None]
    top = np.array([14, 8, 44]); mid = np.array([52, 22, 92]); low = np.array([118, 48, 84])
    img = np.where(y < 0.55, top + (mid - top) * (y / 0.55),
                   mid + (low - mid) * ((y - 0.55) / 0.45))
    img = np.repeat(img[:, None, :], W, axis=1).astype(np.uint8)
    im = Image.fromarray(img); dr = ImageDraw.Draw(im, "RGBA")
    if detail:
        r = np.random.default_rng(11)
        for _ in range(260):
            x, yy = r.uniform(0, W), r.uniform(0, H * 0.5)
            s = r.uniform(0.6, 2.0)
            dr.ellipse([x, yy, x + s, yy + s], fill=(255, 255, 240, int(r.uniform(90, 230))))
        for k in range(3):  # aurora
            pts = [(x, H * (0.10 + 0.05 * k) + 26 * math.sin(x / 90 + k * 2)) for x in range(0, W, 12)]
            dr.line(pts, fill=(60, 255, 205, 34 - k * 8), width=9 - k * 2)
        mx, my = W * 0.80, H * 0.13
        dr.ellipse([mx - 34, my - 34, mx + 34, my + 34], fill=(245, 238, 210, 255))
        dr.ellipse([mx - 12, my - 8, mx + 4, my + 8], fill=(215, 205, 180, 255))
        dr.ellipse([mx + 8, my + 10, mx + 20, my + 22], fill=(220, 210, 188, 255))
    return im

def metrics(im):
    a = np.asarray(im.convert("RGB"), float) / 255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    lum = a @ [0.299, 0.587, 0.114]
    gy, gx = np.gradient(lum)
    detail = float(np.sqrt(gx ** 2 + gy ** 2).mean())
    contrast = float(lum.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(detail, 4),
            "contrasto": round(contrast, 4)}
