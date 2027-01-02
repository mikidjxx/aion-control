"""Applicazioni 3D utili integrate in AION (Applicazioni3D2).

Tre applicazioni gratuite, licenza MIT, uso commerciale consentito con notice:
1. meshoptimizer - LOD/semplificazione mesh, ottimizzazione vertex-cache,
   compressione indici (meno tris = render CPU/Godot piu' leggero).
2. meshio - conversione mesh tra formati (PLY/OBJ/STL/VTK/OFF/...).
3. potpourri3d - distanze geodetiche heat-method per-parte (campo per
   shell-fur, pesi skinning, gradienti materiali su mesh primitive-composed).

Vendor fuori repo: ~/workspace/aion-applicazioni3d2/vendor
"""
import json
import os
import struct
import sys
from collections import deque

import numpy as np

_VENDOR = os.path.expanduser("~/workspace/aion-applicazioni3d2/vendor")
if os.path.isdir(_VENDOR) and _VENDOR not in sys.path:
    sys.path.insert(0, _VENDOR)

import meshio  # noqa: E402
import meshoptimizer as mo  # noqa: E402
import potpourri3d as pp3d  # noqa: E402


def load_glb_merged(path):
    """Carica un GLB e fonde tutte le primitive applicando le trasformazioni
    dei nodi (bind pose, skin ignorata). Ritorna (V float64 Nx3, F int64 Mx3)."""
    data = open(path, "rb").read()
    _magic, _ver, length = struct.unpack("<III", data[:12])
    off, gltf, binchunk = 12, None, None
    while off < length:
        clen, ctype = struct.unpack("<I4s", data[off:off + 8])
        chunk = data[off + 8:off + 8 + clen]
        if ctype == b"JSON":
            gltf = json.loads(chunk)
        elif ctype == b"BIN\x00":
            binchunk = chunk
        off += 8 + clen

    def accessor(i):
        a = gltf["accessors"][i]
        bv = gltf["bufferViews"][a["bufferView"]]
        comp = {5126: np.float32, 5123: np.uint16, 5125: np.uint32,
                5121: np.uint8}[a["componentType"]]
        ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4}[a["type"]]
        arr = np.frombuffer(binchunk, dtype=comp, count=a["count"] * ncomp,
                            offset=bv.get("byteOffset", 0) + a.get("byteOffset", 0))
        return arr.reshape(a["count"], ncomp) if ncomp > 1 else arr

    def node_matrix(node):
        if "matrix" in node:
            return np.array(node["matrix"], dtype=float).reshape(4, 4).T
        t = node.get("translation", [0, 0, 0])
        x, y, z, w = node.get("rotation", [0, 0, 0, 1])
        s = node.get("scale", [1, 1, 1])
        R = np.array([
            [1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
            [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
            [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
        M = np.eye(4)
        M[:3, :3] = R @ np.diag(s)
        M[:3, 3] = t
        return M

    verts, faces, voff = [], [], 0

    def walk(ni, parent):
        nonlocal voff
        node = gltf["nodes"][ni]
        M = parent @ node_matrix(node)
        if "mesh" in node:
            for prim in gltf["meshes"][node["mesh"]]["primitives"]:
                pos = accessor(prim["attributes"]["POSITION"]).astype(float)
                pos = (M[:3, :3] @ pos.T).T + M[:3, 3]
                idx = accessor(prim["indices"]).astype(np.int64).reshape(-1, 3)
                verts.append(pos)
                faces.append(idx + voff)
                voff += len(pos)
        for c in node.get("children", []):
            walk(c, M)

    for ni in gltf["scenes"][gltf.get("scene", 0)]["nodes"]:
        walk(ni, np.eye(4))
    return np.vstack(verts), np.vstack(faces)


def simplify_lod(V, F, ratio=0.25, target_error=0.05):
    """meshoptimizer: semplifica a circa `ratio` dei triangoli.
    Ritorna (F_lod, tris_in, tris_out). I vertici restano gli originali:
    skinning/morph/UV restano validi a ogni LOD."""
    idx = F.astype(np.uint32).ravel()
    dest = np.zeros_like(idx)
    target = max(3, int(len(idx) * ratio) // 3 * 3)
    n = mo.simplify(dest, idx, V.astype(np.float32),
                    target_index_count=target, target_error=target_error)
    return dest[:n].reshape(-1, 3).astype(np.int64), len(F), n // 3


def acmr(idx, cache_size=32):
    """Average Cache Miss Ratio simulato (FIFO) per un index buffer."""
    cache, inset, misses = deque(), set(), 0
    for i in idx:
        i = int(i)
        if i not in inset:
            misses += 1
            cache.append(i)
            inset.add(i)
            if len(cache) > cache_size:
                inset.discard(cache.popleft())
    return misses / max(1, len(idx) // 3), misses


def cache_optimize(V, F):
    """meshoptimizer: riordina i triangoli per la vertex cache GPU/CPU."""
    idx = F.astype(np.uint32).ravel()
    dest = np.zeros_like(idx)
    mo.optimize_vertex_cache(dest, idx, len(V))
    return dest.reshape(-1, 3).astype(np.int64)


def index_codec(V, F):
    """meshoptimizer: compressione index buffer. Ritorna (byte_codificati,
    byte_grezzi, insieme_triangoli_identico_dopo_decode)."""
    idx = F.astype(np.uint32).ravel()
    enc = mo.encode_index_buffer(idx, len(idx), len(V))
    dec = np.asarray(mo.decode_index_buffer(len(idx), 4, enc)).reshape(-1, 3)
    same = set(map(tuple, np.sort(F, axis=1))) == set(map(tuple, np.sort(dec, axis=1)))
    return len(enc), int(idx.nbytes), bool(same)


def convert_meshio(V, F, out_dir, formats=("ply", "obj", "stl", "vtk", "off")):
    """meshio: scrive e rilegge la mesh in ogni formato, misura fedelta'."""
    os.makedirs(out_dir, exist_ok=True)
    results = {}
    for ext in formats:
        path = os.path.join(out_dir, f"mesh.{ext}")
        meshio.write(path, meshio.Mesh(V, [("triangle", F)]))
        m = meshio.read(path)
        tris = sum(len(c.data) for c in m.cells if c.type == "triangle")
        ref = V[np.unique(F)]  # bbox dei vertici referenziati dai triangoli
        read_ref = np.vstack([m.points[c.data.reshape(-1)]
                                for c in m.cells if c.type == "triangle"])
        results[ext] = {
            "bytes": os.path.getsize(path),
            "points": int(len(m.points)),
            "triangles": int(tris),
            "bbox_err": float(max(
                np.abs(read_ref.max(0) - ref.max(0)).max(),
                np.abs(read_ref.min(0) - ref.min(0)).max())),
        }
    return results


def weld(V, F, tol=1e-3):
    """Salda vertici coincidenti (primitive-composed -> parti connesse)."""
    key = np.round(V / tol).astype(np.int64)
    _uniq, inv = np.unique(key, axis=0, return_inverse=True)
    Vw = np.zeros((int(inv.max()) + 1, 3))
    cnt = np.bincount(inv)
    for a in range(3):
        Vw[:, a] = np.bincount(inv, weights=V[:, a]) / cnt
    Fw = inv[F]
    Fw = Fw[np.all(Fw[:, [0, 1, 2]] != Fw[:, [1, 2, 0]], axis=1)]
    return Vw, Fw


def geodesic_field_per_part(V, F):
    """potpourri3d: distanza geodetica heat-method per ogni parte connessa,
    sorgente = vertice piu' alto della parte, normalizzata 0..1 per parte.
    Campo pronto per lunghezza ciocche shell-fur / falloff pesi / gradienti.
    Ritorna (distanza_per_vertice, n_parti, n_parti_ok)."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components

    rows = np.concatenate([F[:, 0], F[:, 1], F[:, 2]])
    cols = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    graph = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(V), len(V)))
    n_parts, labels = connected_components(graph, directed=False)
    dist = np.zeros(len(V))
    ok = 0
    for c in range(n_parts):
        keep = np.where(labels == c)[0]
        if len(keep) < 4:
            continue
        remap = -np.ones(len(V), dtype=int)
        remap[keep] = np.arange(len(keep))
        mask = np.all(labels[F] == c, axis=1)
        Fc, Vc = remap[F[mask]], V[keep]
        if len(Fc) < 4:
            continue
        src = int(np.argmax(Vc[:, 1]))
        dd = pp3d.MeshHeatMethodDistanceSolver(Vc, Fc).compute_distance(src)
        if np.all(np.isfinite(dd)):
            dist[keep] = dd / max(dd.max(), 1e-9)
            ok += 1
    return dist, int(n_parts), int(ok)


def simplify_lod_per_part(V, F, ratio=0.15, target_error=0.02, min_tris_keep=24):
    """meshoptimizer per-parte: semplifica ogni parte connessa separatamente.
    Su mesh primitive-composed la semplificazione globale cancella le parti
    piccole (artigli, dente oro, punte criniera) e sposta la bbox; per-parte
    la silhouette resta e le parti minuscole restano intere.
    Ritorna (F_lod, n_parti)."""
    from scipy.sparse import csr_matrix
    from scipy.sparse.csgraph import connected_components

    rows = np.concatenate([F[:, 0], F[:, 1], F[:, 2]])
    cols = np.concatenate([F[:, 1], F[:, 2], F[:, 0]])
    graph = csr_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(V), len(V)))
    n_parts, labels = connected_components(graph, directed=False)
    out = []
    for c in range(n_parts):
        keep = np.where(labels == c)[0]
        remap = -np.ones(len(V), dtype=int)
        remap[keep] = np.arange(len(keep))
        Fc = remap[F[np.all(labels[F] == c, axis=1)]]
        if len(Fc) <= min_tris_keep:
            out.append(keep[Fc])
            continue
        Fl, _tin, _tout = simplify_lod(V[keep], Fc, ratio, target_error)
        out.append(keep[Fl])
    return np.vstack(out), int(n_parts)
