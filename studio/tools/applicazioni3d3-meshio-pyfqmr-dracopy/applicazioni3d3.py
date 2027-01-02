"""Applicazioni 3D integrate in AION (Applicazioni3D3).

Pipeline originale AION sopra tre librerie gratuite:
- meshio (MIT): I/O e conversione formati mesh (OBJ/PLY/STL/VTK...)
- pyfqmr (MIT): riduzione quadrica per LOD arena/personaggi
- DracoPy (Apache-2.0): compressione geometria per distribuzione GLB/web

Vendor fuori repo: ~/workspace/aion-applicazioni3d3/vendor
Uso: PYTHONPATH=~/workspace/aion-applicazioni3d3/vendor python3 proof.py
"""
import numpy as np


def converti_mesh(vertices, faces, path_out):
    """Scrive la mesh nel formato dedotto dall'estensione e la rilegge (roundtrip)."""
    import meshio
    mesh = meshio.Mesh(points=np.asarray(vertices, dtype=np.float64),
                       cells=[("triangle", np.asarray(faces, dtype=np.int64))])
    meshio.write(str(path_out), mesh)
    back = meshio.read(str(path_out))
    tris = None
    for block in back.cells:
        if block.type == "triangle":
            tris = block.data
            break
    return back.points, tris


def lod_quadrico(vertices, faces, target_triangles, aggressiveness=7):
    """LOD con riduzione quadrica pyfqmr, bordi preservati."""
    import pyfqmr
    s = pyfqmr.Simplify()
    s.setMesh(np.asarray(vertices, dtype=np.float64),
              np.asarray(faces, dtype=np.int32))
    s.simplify_mesh(target_count=int(target_triangles),
                    aggressiveness=aggressiveness,
                    preserve_border=True, verbose=False)
    v, f, _normals = s.getMesh()
    return np.asarray(v), np.asarray(f)


def draco_roundtrip(vertices, faces, quantization_bits=14):
    """Comprime con Draco e decomprime; ritorna (bytes, vertici, facce)."""
    import DracoPy
    blob = DracoPy.encode(np.asarray(vertices, dtype=np.float32),
                          np.asarray(faces, dtype=np.uint32),
                          quantization_bits=quantization_bits)
    dec = DracoPy.decode(blob)
    return blob, np.asarray(dec.points), np.asarray(dec.faces)


def volume_mesh(vertices, faces):
    v = np.asarray(vertices, dtype=np.float64)
    f = np.asarray(faces)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return abs(float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0))
