"""AION Procedural Geometry avanzata — modulo originale, sola stdlib + numpy.

Generatori (meccanismi generici ricostruiti originalmente, nessun codice
copiato da Houdini/Geometry Nodes/altri):
 1. heightfield arena con profilo radiale + fbm (piattaforma/fossato/orlo)
 2. icosfera suddivisa e displaced -> rocce vulcaniche watertight
 3. colonne basaltiche esagonali (prismi) instanziate con jitter
 4. tube geometry lungo curve Catmull-Rom (fiumi di lava, anello oro)
 5. cristalli conici sfaccettati emissivi
 6. scatter Poisson-disk deterministico (rocce/cristalli/pubblico)
 7. merge con istanze, colori per faccia, flag emissivo, LOD parametrico
 8. export OBJ + ricetta seed (rigenerabile: pochi byte -> intera arena)
"""
import hashlib, json, math
import numpy as np

# ---------- rumore deterministico ----------
def _hash2(ix, iz, seed):
    n = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    n = ((n ^ (n >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((n ^ (n >> 16)) & 0xFFFF) / 65535.0

def value_noise(x, z, seed=0):
    ix, iz = math.floor(x), math.floor(z)
    fx, fz = x - ix, z - iz
    sx, sz = fx * fx * (3 - 2 * fx), fz * fz * (3 - 2 * fz)
    a = _hash2(ix, iz, seed); b = _hash2(ix + 1, iz, seed)
    c = _hash2(ix, iz + 1, seed); d = _hash2(ix + 1, iz + 1, seed)
    return a + (b - a) * sx + (c - a) * sz + (a - b - c + d) * sx * sz

def fbm(x, z, seed=0, octaves=4):
    v, amp, f = 0.0, 0.5, 1.0
    for o in range(octaves):
        v += amp * value_noise(x * f, z * f, seed + o * 101)
        amp *= 0.5; f *= 2.03
    return v  # ~0..1

class Mesh:
    def __init__(self, verts, faces, colors=None, emissive=None):
        self.verts = np.asarray(verts, dtype=np.float64).reshape(-1, 3)
        self.faces = np.asarray(faces, dtype=np.int64).reshape(-1, 3)
        n = len(self.faces)
        self.colors = (np.tile(np.array([0.5, 0.5, 0.5]), (n, 1)) if colors is None
                       else np.asarray(colors, dtype=np.float64).reshape(n, 3))
        self.emissive = np.zeros(n) if emissive is None else np.asarray(emissive, dtype=np.float64)
    @property
    def tris(self): return len(self.faces)
    def hash(self):
        return hashlib.sha256(np.round(self.verts, 4).tobytes() +
                              self.faces.tobytes()).hexdigest()[:16]
    def watertight(self):
        edges = {}
        for a, b, c in self.faces:
            for e in ((a, b), (b, c), (c, a)):
                k = (min(e), max(e)); edges[k] = edges.get(k, 0) + 1
        return all(v == 2 for v in edges.values())

def merge(parts):
    """parts: lista di (mesh, matrice 4x4 o None, colore o None, emissivo o None, jitter, rng)"""
    V, F, C, E, off = [], [], [], [], 0
    for mesh, mat, color, emis, jitter, rng in parts:
        v = mesh.verts
        if mat is not None:
            v = v @ mat[:3, :3].T + mat[:3, 3]
        V.append(v); F.append(mesh.faces + off); off += len(v)
        col = np.tile(np.array(color, dtype=float), (mesh.tris, 1)) if color is not None else mesh.colors.copy()
        if jitter and rng is not None:
            col = np.clip(col * rng.uniform(1 - jitter, 1 + jitter, (mesh.tris, 1)), 0, 1)
        C.append(col)
        E.append(np.full(mesh.tris, emis) if emis is not None else mesh.emissive.copy())
    return Mesh(np.vstack(V), np.vstack(F), np.vstack(C), np.concatenate(E))

def transform(tx=0, ty=0, tz=0, ry=0.0, sx=1.0, sy=None, sz=None):
    sy = sx if sy is None else sy; sz = sx if sz is None else sz
    c, s = math.cos(ry), math.sin(ry)
    m = np.eye(4)
    m[:3, :3] = np.array([[c * sx, 0, s * sz], [0, sy, 0], [-s * sx, 0, c * sz]])
    m[:3, 3] = [tx, ty, tz]
    return m

# ---------- 1. heightfield arena Ø42m ----------
def arena_height(x, z, seed=7):
    r = math.hypot(x, z)
    if r <= 13.0:      # piattaforma battaglia: quasi piatta, micro-rilievo
        h = 0.06 * fbm(x * 0.35, z * 0.35, seed)
    elif r <= 17.0:    # fossato
        t = (r - 13.0) / 4.0
        h = -1.5 * math.sin(math.pi * min(1.0, t * 1.15)) + 0.05 * fbm(x * 0.4, z * 0.4, seed)
    else:              # orlo esterno sale verso le tribune
        t = min(1.0, (r - 17.0) / 4.0)
        h = 2.6 * t * t + 0.55 * fbm(x * 0.22, z * 0.22, seed + 3) * t
    return h

def heightfield_arena(n=72, radius=21.0, seed=7):
    xs = np.linspace(-radius, radius, n + 1)
    verts, index = [], {}
    for j, z in enumerate(xs):
        for i, x in enumerate(xs):
            if math.hypot(x, z) <= radius * 1.02:
                index[(i, j)] = len(verts)
                verts.append([x, arena_height(x, z, seed), z])
    faces, colors, emis = [], [], []
    rng = np.random.default_rng(seed)
    for (i, j), a in list(index.items()):
        if (i + 1, j) in index and (i, j + 1) in index and (i + 1, j + 1) in index:
            b, c, d = index[(i + 1, j)], index[(i, j + 1)], index[(i + 1, j + 1)]
            cx, cz = xs[i] + radius / n, xs[j] + radius / n
            r = math.hypot(cx, cz)
            crack = fbm(cx * 0.55 + 9, cz * 0.55, seed + 21, 3)
            if r <= 13.0:
                base = np.array([0.24, 0.19, 0.38]) * (0.72 + 0.62 * fbm(cx * 1.35, cz * 1.35, seed + 31, 3))
                if abs(r - 12.55) < 0.14: base = np.array([0.85, 0.62, 0.16])  # anello oro
                e = 0.0
                if crack > 0.79:  # crepe lava emissive
                    base = np.array([1.0, 0.42, 0.08]); e = 1.0
            elif r <= 17.0:
                base = np.array([0.05, 0.16, 0.20]); e = 0.0
            else:
                base = np.array([0.28, 0.17, 0.44]) * (0.7 + 0.65 * fbm(cx * 0.9, cz * 0.9, seed + 41, 3)); e = 0.0
                if crack > 0.76: base = np.array([1.0, 0.38, 0.06]); e = 1.0
            for f in ((a, c, b), (b, c, d)):
                faces.append(f); colors.append(base); emis.append(e)
    return Mesh(verts, faces, colors, emis)

def annulus(r0, r1, y, seg=96, color=(0.05, 0.75, 0.80)):
    verts, faces, colors = [], [], []
    for i in range(seg + 1):
        a = 2 * math.pi * i / seg
        verts.append([r0 * math.cos(a), y, r0 * math.sin(a)])
        verts.append([r1 * math.cos(a), y, r1 * math.sin(a)])
    rng = np.random.default_rng(5)
    for i in range(seg):
        a, b, c, d = 2 * i, 2 * i + 1, 2 * i + 2, 2 * i + 3
        col = np.array(color) * rng.uniform(0.75, 1.15)
        for f in ((a, b, c), (b, d, c)):
            faces.append(f); colors.append(col)
    return Mesh(verts, faces, colors, np.full(len(faces), 0.25))

# ---------- 2. roccia: icosfera suddivisa displaced ----------
def displaced_icosphere(subdiv=2, seed=1, amp=0.34):
    t = (1 + math.sqrt(5)) / 2
    verts = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
             (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    verts = [tuple(np.array(v) / np.linalg.norm(v)) for v in verts]
    faces = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9),
             (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
             (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10),
             (8, 6, 7), (9, 8, 1)]
    for _ in range(subdiv):
        cache, new = {}, []
        def mid(a, b):
            k = (min(a, b), max(a, b))
            if k not in cache:
                m = (np.array(verts[a]) + np.array(verts[b])) / 2
                cache[k] = len(verts); verts.append(tuple(m / np.linalg.norm(m)))
            return cache[k]
        for a, b, c in faces:
            ab, bc, ca = mid(a, b), mid(b, c), mid(c, a)
            new += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        faces = new
    out = []
    for v in verts:
        d = 1.0 + amp * (fbm(v[0] * 1.7 + seed * 3, v[1] * 1.7 + v[2], seed, 3) - 0.5) * 2
        p = np.array(v) * d
        if p[1] < -0.55: p[1] = -0.55  # base appoggiata
        out.append(p)
    return Mesh(out, faces)

# ---------- 3/5. prismi e cristalli ----------
def prism(sides=6, radius=0.5, height=1.0, taper=0.92):
    verts = []
    for y, r in ((0, radius), (height, radius * taper)):
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append([r * math.cos(a), y, r * math.sin(a)])
    verts.append([0, 0, 0]); verts.append([0, height, 0])
    cb, ct = 2 * sides, 2 * sides + 1
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(i, sides + i, j), (j, sides + i, sides + j)]
        faces += [(cb, j, i), (ct, sides + i, sides + j)]
    return Mesh(verts, faces)

def crystal(sides=6, radius=0.35, height=1.6):
    verts = [[radius * math.cos(2 * math.pi * i / sides), 0,
              radius * math.sin(2 * math.pi * i / sides)] for i in range(sides)]
    verts.append([0, height, 0]); verts.append([0, -0.25, 0])
    faces = []
    for i in range(sides):
        j = (i + 1) % sides
        faces += [(i, sides, j), (sides + 1, i, j)]
    return Mesh(verts, faces)

def octahedron(r=0.32):
    v = [(r, 0, 0), (-r, 0, 0), (0, r * 1.25, 0), (0, -r, 0), (0, 0, r), (0, 0, -r)]
    f = [(2, 0, 4), (2, 4, 1), (2, 1, 5), (2, 5, 0),
         (3, 4, 0), (3, 1, 4), (3, 5, 1), (3, 0, 5)]
    return Mesh(v, f)

# ---------- 4. tube lungo curva ----------
def catmull(points, samples=40):
    pts = [np.array(p, dtype=float) for p in points]
    ext = [pts[0] * 2 - pts[1]] + pts + [pts[-1] * 2 - pts[-2]]
    out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        seg = max(2, samples // (len(pts) - 1))
        for k in range(seg):
            t = k / seg
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t +
                              (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t +
                              (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out

def tube(points, radius=0.16, sides=7, samples=44, taper_end=0.55):
    curve = catmull(points, samples)
    verts, faces = [], []
    up = np.array([0.0, 1.0, 0.0])
    for idx, p in enumerate(curve):
        q = curve[min(idx + 1, len(curve) - 1)] - curve[max(idx - 1, 0)]
        tan = q / (np.linalg.norm(q) + 1e-9)
        side = np.cross(up, tan)
        if np.linalg.norm(side) < 1e-4: side = np.array([1.0, 0, 0])
        side /= np.linalg.norm(side)
        norm = np.cross(tan, side)
        r = radius * (1 - (1 - taper_end) * idx / max(1, len(curve) - 1))
        for i in range(sides):
            a = 2 * math.pi * i / sides
            verts.append(p + r * (math.cos(a) * side + math.sin(a) * norm))
    for i in range(len(curve) - 1):
        for k in range(sides):
            j = (k + 1) % sides
            a, b, c, d = i * sides + k, i * sides + j, (i + 1) * sides + k, (i + 1) * sides + j
            faces += [(a, c, b), (b, c, d)]
    # tappi
    c0, c1 = len(verts), len(verts) + 1
    verts += [curve[0], curve[-1]]
    last = (len(curve) - 1) * sides
    for k in range(sides):
        j = (k + 1) % sides
        faces += [(c0, j, k), (c1, last + k, last + j)]
    return Mesh(verts, faces)

# ---------- 6. scatter Poisson-disk ----------
def poisson_annulus(n, r0, r1, min_dist, seed=3, tries=4000):
    rng = np.random.default_rng(seed)
    pts = []
    for _ in range(tries):
        if len(pts) >= n: break
        a, r = rng.uniform(0, 2 * math.pi), math.sqrt(rng.uniform(r0 * r0, r1 * r1))
        p = (r * math.cos(a), r * math.sin(a))
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= min_dist ** 2 for q in pts):
            pts.append(p)
    return pts

# ---------- vulcano displaced ----------
def volcano(radius=9.0, height=8.0, seg=42, rings=9, seed=11):
    verts, faces, colors, emis = [], [], [], []
    for ri in range(rings + 1):
        t = ri / rings
        for i in range(seg):
            a = 2 * math.pi * i / seg
            rr = radius * (1 - t) ** 0.85 + 0.9 * t
            rr *= 1 + 0.16 * (fbm(math.cos(a) * 1.6 + seed, math.sin(a) * 1.6 + t * 2, seed, 3) - 0.5) * 2
            y = height * t ** 1.25 - (1.1 if ri == rings else 0)  # cratere
            verts.append([rr * math.cos(a), y, rr * math.sin(a)])
    rng = np.random.default_rng(seed)
    for ri in range(rings):
        for i in range(seg):
            j = (i + 1) % seg
            a, b, c, d = ri * seg + i, ri * seg + j, (ri + 1) * seg + i, (ri + 1) * seg + j
            t = ri / rings
            lava = fbm(math.cos(2 * math.pi * i / seg) * 2.2 + seed, t * 3.4, seed + 5, 3)
            if t > 0.78 or lava > 0.74:
                col, e = np.array([1.0, 0.40, 0.07]), 1.0
            else:
                col, e = np.array([0.17, 0.11, 0.26]) * rng.uniform(0.7, 1.35), 0.0
            for f in ((a, c, b), (b, c, d)):
                faces.append(f); colors.append(col); emis.append(e)
    center = len(verts); verts.append([0, height - 0.55, 0])
    top = rings * seg
    for i in range(seg):
        j = (i + 1) % seg
        faces.append((top + i, center, top + j))
        colors.append(np.array([1.0, 0.45, 0.08])); emis.append(1.0)
    return Mesh(verts, faces, colors, emis)

# ---------- scena completa dalla ricetta ----------
RECIPE = {"seed": 20270102, "arena_diameter_m": 42, "platform_r": 13, "moat_r": [13, 17],
          "terrain_n": 72, "columns": 84, "rocks": 46, "crystals": 60,
          "audience": 170, "volcanoes": 3, "lava_tubes": 5}

def build_scene(lod=0):
    """lod 0 = hero, 1 = volume (terrain dimezzato, rocce subdiv-1)."""
    rng = np.random.default_rng(RECIPE["seed"])
    parts = []
    parts.append((heightfield_arena(36 if lod else 72), None, None, None, 0, None))
    parts.append((annulus(13.1, 16.9, -0.42, 64 if lod else 110), None, None, None, 0, None))
    # vulcani sfondo
    for (x, z, s, sd) in ((-19, -30, 0.95, 11), (17, -33, 1.15, 23), (-2, -42, 1.45, 37)):
        parts.append((volcano(seed=sd), transform(x, -0.5, z, rng.uniform(0, 3), s), None, None, 0, None))
    # colonne basaltiche sull'orlo
    col = prism(6, 0.55, 1.0)
    for i in range(RECIPE["columns"]):
        a = 2 * math.pi * i / RECIPE["columns"] + rng.uniform(-0.02, 0.02)
        r = rng.uniform(18.2, 20.4)
        x, z = r * math.cos(a), r * math.sin(a)
        h = rng.uniform(1.2, 4.6) * (1.25 if z < 0 else 0.75)
        parts.append((col, transform(x, arena_height(x, z) - 0.2, z, rng.uniform(0, 3),
                                     rng.uniform(0.8, 1.5), h, rng.uniform(0.8, 1.5)),
                      (0.23, 0.16, 0.38), 0.0, 0.35, rng))
    # rocce displaced scatter Poisson (fuori piattaforma centrale)
    rock = displaced_icosphere(1 if lod else 2, seed=4)
    for (x, z) in poisson_annulus(RECIPE["rocks"], 13.6, 20.6, 1.7, seed=8):
        s = rng.uniform(0.35, 1.25)
        parts.append((rock, transform(x, arena_height(x, z) + s * 0.25, z,
                                      rng.uniform(0, 6.3), s, s * rng.uniform(0.6, 1.0), s),
                      (0.26, 0.19, 0.36), 0.0, 0.4, rng))
    # cristalli emissivi
    cry = crystal()
    for (x, z) in poisson_annulus(RECIPE["crystals"], 13.8, 20.8, 1.25, seed=13):
        s = rng.uniform(0.5, 1.7)
        colr = (0.62, 0.25, 1.0) if rng.random() < 0.6 else (0.10, 0.85, 0.95)
        parts.append((cry, transform(x, arena_height(x, z), z, rng.uniform(0, 6.3), s, s * 0.72, s),
                      colr, 0.85, 0.3, rng))
    # pubblico mostruoso: octaedri instanziati su 3 gradinate posteriori
    blob = octahedron()
    palette = [(0.95, 0.45, 0.20), (0.30, 0.85, 0.55), (0.85, 0.30, 0.75),
               (0.95, 0.80, 0.25), (0.35, 0.55, 1.0), (0.95, 0.35, 0.35)]
    for i in range(RECIPE["audience"]):
        tier = i % 3
        a = -math.pi / 2 + (i / RECIPE["audience"] - 0.5) * 2.4 + rng.uniform(-0.02, 0.02)
        r = 19.4 + tier * 0.85
        x, z = r * math.cos(a), r * math.sin(a) - 2.5
        s = rng.uniform(1.1, 1.9)
        parts.append((blob, transform(x, 3.3 + tier * 1.25, z, rng.uniform(0, 6.3), s),
                      palette[i % len(palette)], 0.05, 0.35, rng))
    # fiumi di lava: tube lungo curve dalla piattaforma al fossato
    for k in range(RECIPE["lava_tubes"]):
        a0 = k * 2 * math.pi / RECIPE["lava_tubes"] + 0.5
        pts = []
        for rr in (6.5, 9.0, 11.5, 13.4, 15.2):
            a = a0 + 0.16 * math.sin(rr * 0.8 + k)
            pts.append((rr * math.cos(a), arena_height(rr * math.cos(a), rr * math.sin(a)) + 0.10,
                        rr * math.sin(a)))
        parts.append((tube(pts, 0.11, 7, 46), None, (1.0, 0.42, 0.07), 1.0, 0.25, rng))
    # anello oro tube
    ring = [(12.55 * math.cos(a), 0.16, 12.55 * math.sin(a))
            for a in np.linspace(0, 2 * math.pi, 25)]
    parts.append((tube(ring, 0.07, 6, 96, taper_end=1.0), None, (0.95, 0.72, 0.18), 0.35, 0.1, rng))
    # torce: palo + fiamma conica emissiva
    pole, flame = prism(6, 0.09, 2.2), crystal(7, 0.30, 0.95)
    for k in range(6):
        a = k * math.pi / 3 + 0.26
        x, z = 12.1 * math.cos(a), 12.1 * math.sin(a)
        parts.append((pole, transform(x, 0, z), (0.30, 0.18, 0.10), 0.0, 0.2, rng))
        parts.append((flame, transform(x, 2.15, z, rng.uniform(0, 3)), (1.0, 0.55, 0.10), 1.0, 0.2, rng))
    return merge(parts)

def export_obj(mesh, path):
    with open(path, "w") as f:
        f.write("# AION procedural geometry arena - ricetta seed %d\n" % RECIPE["seed"])
        for v in mesh.verts:
            f.write("v %.4f %.4f %.4f\n" % tuple(v))
        for a, b, c in mesh.faces:
            f.write("f %d %d %d\n" % (a + 1, b + 1, c + 1))

if __name__ == "__main__":
    m = build_scene()
    print(json.dumps({"tris": m.tris, "verts": len(m.verts), "hash": m.hash()}))
