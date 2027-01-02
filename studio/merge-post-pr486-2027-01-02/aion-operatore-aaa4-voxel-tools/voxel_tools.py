"""AION Voxel Tools — meccanismi voxel originali, sola stdlib+numpy.

Ispirato per ruolo ai Voxel Tools (mondi scavabili/distruttibili, repo AAA
segnalata da Mirko): mondo sparso a chunk, pennelli SDF add/subtract,
face culling, greedy meshing delle facce superiori, remesh solo dei chunk
sporchi, ricetta seed rigenerabile. Nessun codice esterno copiato.
Licenze di riferimento per integrazioni future: Godot Voxel Tools (MIT),
OpenVDB (MPL-2.0), MagicaVoxel (formato .vox pubblico) — qui solo meccanismi.
"""
import hashlib, json, math
from collections import defaultdict

CHUNK = 8
MATERIALI = {  # id: (nome, colore base RGB, emissive 0..1)
    1: ("basalto", (74, 62, 96), 0.0),
    2: ("roccia", (122, 84, 62), 0.0),
    3: ("lava", (255, 96, 24), 1.0),
    4: ("acqua-turchese", (32, 196, 196), 0.15),
    5: ("anello-oro", (240, 178, 44), 0.35),
    6: ("cenere", (150, 138, 150), 0.0),
    7: ("cristallo", (150, 90, 255), 0.6),
}

def _hash3(x, y, z, seed=7):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + seed * 974634) & 0xFFFFFFFF
    h = (h ^ (h >> 13)) * 1274126177 & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0

class VoxelWorld:
    """Mondo voxel sparso: dict (x,y,z)->materiale, chunk 8^3 con dirty set."""
    def __init__(self):
        self.vox = {}
        self.dirty = set()
        self.remesh_count = 0

    @staticmethod
    def chunk_of(x, y, z):
        return (x // CHUNK, y // CHUNK, z // CHUNK)

    def set(self, x, y, z, mat):
        if mat:
            self.vox[(x, y, z)] = mat
        else:
            self.vox.pop((x, y, z), None)
        self.dirty.add(self.chunk_of(x, y, z))

    def get(self, x, y, z):
        return self.vox.get((x, y, z), 0)

    def brush_sphere(self, cx, cy, cz, r, mat):
        """Pennello SDF sferico: mat>0 aggiunge, mat=0 scava. Ritorna voxel toccati."""
        n = 0
        r2 = r * r
        for x in range(int(cx - r), int(cx + r) + 1):
            for y in range(int(cy - r), int(cy + r) + 1):
                for z in range(int(cz - r), int(cz + r) + 1):
                    if (x - cx) ** 2 + (y - cy) ** 2 + (z - cz) ** 2 <= r2:
                        if self.get(x, y, z) != mat:
                            self.set(x, y, z, mat); n += 1
        return n

    def exposed_faces(self, chunks=None):
        """Face culling: solo facce verso aria. Ritorna lista (x,y,z,dir,mat)."""
        dirs = [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]
        faces = []
        for (x, y, z), m in self.vox.items():
            if chunks is not None and self.chunk_of(x, y, z) not in chunks:
                continue
            for d, (dx, dy, dz) in enumerate(dirs):
                if not self.get(x + dx, y + dy, z + dz):
                    faces.append((x, y, z, d, m))
        return faces

    def greedy_top_quads(self):
        """Greedy meshing facce superiori: fonde run contigui stesso materiale."""
        rows = defaultdict(list)
        for (x, y, z), m in self.vox.items():
            if not self.get(x, y + 1, z):
                rows[(z, y, m)].append(x)
        quads = 0; top_faces = 0
        for xs in rows.values():
            xs.sort(); top_faces += len(xs); quads += 1
            for a, b in zip(xs, xs[1:]):
                if b != a + 1:
                    quads += 1
        return top_faces, quads

    def remesh_dirty(self):
        """Rimesha solo i chunk sporchi: il cuore del risparmio voxel."""
        faces = self.exposed_faces(self.dirty)
        n_chunks = len(self.dirty)
        self.remesh_count += n_chunks
        self.dirty.clear()
        return n_chunks, len(faces)

    def recipe(self, seed):
        return {"seed": seed, "voxel": len(self.vox), "chunk": CHUNK,
                "hash": hashlib.sha256(json.dumps(sorted(
                    [list(k) + [v] for k, v in self.vox.items()])).encode()).hexdigest()[:16]}

def build_arena(seed=20270102):
    """Arena vulcano 1v1 voxel: piattaforma Ø26 celle, fossato, vulcano dietro."""
    w = VoxelWorld()
    for x in range(-24, 25):
        for z in range(-18, 27):
            r = math.hypot(x, z * 1.25)
            n = _hash3(x, 0, z, seed)
            if r <= 13:      # piattaforma battaglia
                h = 3
                mat = 1
                if abs(r - 12.2) < 0.8: mat = 5            # anello oro
                elif n > 0.93: mat = 3                     # crepe lava
                elif n > 0.82: mat = 6                     # cenere
            elif r <= 17:    # fossato turchese
                h, mat = 1, 4
            else:            # roccia esterna, vulcano verso il fondo (z<0)
                h = 2 + int(max(0, (-z - 8)) * 0.55 + max(0, z - 17) * 0.45 + n * 2.2)
                mat = 3 if (z < -13 and abs(x) < 4 and n > 0.45) else 2
                if n > 0.965: mat = 7                      # cristalli
            for y in range(h):
                w.set(x, y, z, mat if y == h - 1 else (2 if mat != 4 else 4))
    w.dirty.clear()
    return w
