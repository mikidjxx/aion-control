"""Wrapper AION per programmi gratuiti integrati (ProgrammiUtili1).

Programmi:
- xatlas (MIT): UV unwrap automatico per bake/materiali senza overlap.
- Manifold/manifold3d (Apache-2.0): booleani mesh watertight per forme pulite.
- Colour Science (BSD-3-Clause): conversioni colore e delta E precisi.

Installazione riproducibile fuori repo:
    python3 -m pip install --target ~/workspace/aion-programmi-utili1/vendor \
        xatlas manifold3d colour-science scipy pillow numpy
Zero spend, nessuna carta. Le licenze permettono uso commerciale con notice.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

_VENDOR = Path(os.environ.get(
    "AION_PROGRAMMI_VENDOR",
    Path.home() / "workspace" / "aion-programmi-utili1" / "vendor",
))
if _VENDOR.exists() and str(_VENDOR) not in sys.path:
    sys.path.insert(0, str(_VENDOR))

import numpy as np  # noqa: E402


def uv_unwrap(vertices, faces):
    """Restituisce (vertex_map, indices, uvs) con UV in [0,1]."""
    import xatlas

    v = np.asarray(vertices, dtype=np.float32)
    f = np.asarray(faces, dtype=np.uint32)
    if v.ndim != 2 or v.shape[1] != 3 or f.ndim != 2 or f.shape[1] != 3:
        raise ValueError("vertices Nx3 e faces Mx3 richiesti")
    vertex_map, indices, uvs = xatlas.parametrize(v, f)
    return np.asarray(vertex_map), np.asarray(indices), np.asarray(uvs, dtype=np.float64)


def boolean_solid(operation: str = "difference"):
    """Proof geometrica: cubo/sfera booleani watertight con metriche reali."""
    from manifold3d import Manifold

    cube = Manifold.cube([2.0, 2.0, 2.0], True)
    sphere = Manifold.sphere(1.2, 64)
    ops = {
        "union": cube + sphere,
        "difference": cube - sphere,
        "intersection": cube ^ sphere,
    }
    if operation not in ops:
        raise ValueError(f"operazione non supportata: {operation}")
    result = ops[operation]
    mesh = result.to_mesh()
    return {
        "operation": operation,
        "volume": float(result.volume()),
        "surface_area": float(result.surface_area()),
        "vertices": int(mesh.vert_properties.shape[0]),
        "triangles": int(mesh.tri_verts.shape[0]),
        "empty": bool(result.is_empty()),
        "mesh": mesh,
        "cube_volume": float(cube.volume()),
        "sphere_volume": float(sphere.volume()),
    }


def srgb_to_lab(rgb):
    """sRGB 0..1 -> CIE Lab con Colour Science."""
    import colour

    xyz = colour.sRGB_to_XYZ(np.asarray(rgb, dtype=np.float64))
    return np.asarray(colour.XYZ_to_Lab(xyz), dtype=np.float64)


def delta_e_2000(rgb_a, rgb_b) -> float:
    """Distanza percettiva CIEDE2000 tra due colori sRGB 0..1."""
    import colour

    return float(colour.delta_E(srgb_to_lab(rgb_a), srgb_to_lab(rgb_b), method="CIE 2000"))


REGISTRY = [
    {
        "nome": "xatlas",
        "uso_aion": "UV unwrap automatico per bake 32 materiali, lightmap e texture painting",
        "licenza": "MIT",
        "commerciale_it": "si, con notice",
        "costo": 0,
        "carta": False,
    },
    {
        "nome": "Manifold (manifold3d)",
        "uso_aion": "booleani watertight per rocce, arena, props e forme scolpite pulite",
        "licenza": "Apache-2.0",
        "commerciale_it": "si, con notice",
        "costo": 0,
        "carta": False,
    },
    {
        "nome": "Colour Science",
        "uso_aion": "colori precisi sRGB/XYZ/Lab, delta E, controllo palette e LUT",
        "licenza": "BSD-3-Clause",
        "commerciale_it": "si, con notice",
        "costo": 0,
        "carta": False,
    },
]
