"""AION Applicazioni3D1 — wrapper motore.

3 applicazioni 3D gratuite integrate:
- meshio (MIT): I/O e conversione formati mesh (OBJ/PLY/STL/VTK...)
- fast-simplification (MIT): decimazione quadrica LOD per arena/pubblico
- potpourri3d (MIT): distanze geodetiche heat-method per skinning/shell fur
Vendor fuori repo: ~/workspace/aion-applicazioni-3d1/vendor
"""
import os, sys
sys.path.insert(0, os.path.expanduser("~/workspace/aion-applicazioni-3d1/vendor"))
import numpy as np
import meshio
import fast_simplification
import potpourri3d as pp3d

def converti_mesh(verts, faces, path_out):
    meshio.write(path_out, meshio.Mesh(np.asarray(verts, float),
                                       [("triangle", np.asarray(faces))]))
    m = meshio.read(path_out)
    return m.points, m.cells_dict["triangle"]

def lod_decima(verts, faces, target_reduction=0.9):
    v, f = fast_simplification.simplify(
        np.asarray(verts, float), np.asarray(faces),
        target_reduction=target_reduction)
    return v, f

def distanze_geodetiche(verts, faces, sorgente=0):
    solver = pp3d.MeshHeatMethodDistanceSolver(
        np.asarray(verts, float), np.asarray(faces))
    return solver.compute_distance(sorgente)
