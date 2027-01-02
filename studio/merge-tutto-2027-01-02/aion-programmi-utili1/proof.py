#!/usr/bin/env python3
"""Proof ProgrammiUtili1: xatlas + Manifold + Colour Science dentro AION."""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from programmi_utili import REGISTRY, boolean_solid, delta_e_2000, srgb_to_lab, uv_unwrap

OUT = Path(__file__).resolve().parent


def font(size=28, bold=False):
    names = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ]
    for name in names:
        if Path(name).exists():
            return ImageFont.truetype(name, size)
    return ImageFont.load_default()


def arena_mesh():
    """Mesh arena stilizzata: piattaforma + cono vulcano, input UV/boolean proof."""
    verts, faces = [], []
    # piattaforma cilindrica 24 lati
    n = 24
    for y in (0.0, 0.35):
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append([math.cos(a) * 2.2, y, math.sin(a) * 2.2])
    for i in range(n):
        j = (i + 1) % n
        faces += [[i, j, n + j], [i, n + j, n + i]]
    center = len(verts); verts.append([0, 0.36, 0])
    for i in range(n):
        faces.append([center, n + i, n + (i + 1) % n])
    # cono vulcano
    base = len(verts)
    for i in range(n):
        a = 2 * math.pi * i / n
        verts.append([math.cos(a) * 1.15, 0.35, math.sin(a) * 1.15])
    apex = len(verts); verts.append([0, 1.65, 0])
    for i in range(n):
        faces.append([base + i, base + (i + 1) % n, apex])
    return np.array(verts, dtype=np.float32), np.array(faces, dtype=np.uint32)


def main():
    verts, faces = arena_mesh()
    vertex_map, indices, uvs = uv_unwrap(verts, faces)
    uv_min, uv_max = uvs.min(axis=0), uvs.max(axis=0)
    uv_area = 0.0
    for tri in indices:
        p = uvs[tri]
        a, b = p[1] - p[0], p[2] - p[0]
        uv_area += abs(a[0] * b[1] - a[1] * b[0]) / 2

    solids = {op: boolean_solid(op) for op in ("union", "difference", "intersection")}
    diff = solids["difference"]
    # identita volumi: union + intersection = cubo + sfera
    volume_identity_error = abs(
        solids["union"]["volume"] + solids["intersection"]["volume"]
        - diff["cube_volume"] - diff["sphere_volume"]
    )

    palette = {
        "oro_criniera": [1.0, 0.62, 0.08],
        "rosso_occhio": [0.95, 0.08, 0.05],
        "blu_squalo": [0.10, 0.28, 0.42],
        "turchese_fossato": [0.05, 0.75, 0.72],
        "viola_notte": [0.16, 0.08, 0.35],
    }
    labs = {k: srgb_to_lab(v).round(3).tolist() for k, v in palette.items()}
    delta_same = delta_e_2000(palette["oro_criniera"], palette["oro_criniera"])
    delta_oro_rosso = delta_e_2000(palette["oro_criniera"], palette["rosso_occhio"])
    delta_blu_turchese = delta_e_2000(palette["blu_squalo"], palette["turchese_fossato"])

    gate = {
        "programmi": REGISTRY,
        "zero_spend": True,
        "carta": False,
        "xatlas": {
            "input_vertices": int(len(verts)),
            "input_triangles": int(len(faces)),
            "output_vertices": int(len(uvs)),
            "uv_min": uv_min.round(6).tolist(),
            "uv_max": uv_max.round(6).tolist(),
            "uv_area": round(float(uv_area), 6),
            "uv_in_0_1": bool((uvs >= -1e-6).all() and (uvs <= 1 + 1e-6).all()),
        },
        "manifold": {
            op: {k: v for k, v in data.items() if k != "mesh"}
            for op, data in solids.items()
        },
        "volume_identity_error": float(volume_identity_error),
        "colour": {
            "palette_lab": labs,
            "delta_e_same": delta_same,
            "delta_e_oro_rosso": delta_oro_rosso,
            "delta_e_blu_turchese": delta_blu_turchese,
        },
    }
    checks = [
        gate["xatlas"]["uv_in_0_1"],
        gate["xatlas"]["uv_area"] > 0.05,
        all(not solids[op]["empty"] and solids[op]["volume"] > 0 for op in solids),
        volume_identity_error < 1e-5,
        delta_same < 1e-9,
        delta_oro_rosso > 20,
        all(p["costo"] == 0 and not p["carta"] for p in REGISTRY),
    ]
    gate["checks_pass"] = f"{sum(checks)}/{len(checks)}"
    gate["gate"] = "PASS" if all(checks) else "FAIL"
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False), encoding="utf-8")

    # Prima/dopo visivo: UV assenti/primitive -> atlas + booleani + palette Lab.
    img = Image.new("RGB", (1440, 810), (18, 12, 38))
    d = ImageDraw.Draw(img)
    d.text((40, 28), "PRIMA: senza UV, overlap", font=font(28, True), fill=(255, 235, 190))
    d.text((760, 28), "DOPO: xatlas + Manifold + Colour", font=font(28, True), fill=(255, 210, 80))
    # prima: cubo/sfera piatti
    d.rectangle([90, 150, 470, 530], fill=(92, 70, 150), outline=(255, 255, 255), width=3)
    d.ellipse([300, 220, 650, 570], fill=(150, 80, 70), outline=(255, 255, 255), width=3)
    d.text((90, 590), "overlap non risolto\nUV assenti / bake impossibile", font=font(27), fill=(230, 230, 255))
    # dopo UV atlas
    ox, oy, scale = 760, 120, 300
    d.rectangle([ox, oy, ox + scale, oy + scale], outline=(120, 230, 255), width=3)
    for tri in indices:
        pts = [(ox + float(uvs[i][0]) * scale, oy + (1 - float(uvs[i][1])) * scale) for i in tri]
        d.polygon(pts, fill=(38, 120, 150), outline=(180, 245, 255))
    d.text((760, 440), f"UV atlas {len(uvs)} vertici\narea {uv_area:.3f}", font=font(24), fill=(220, 250, 255))
    # boolean mesh projection
    mesh = diff["mesh"]
    vp = np.asarray(mesh.vert_properties)[:, :2]
    tri = np.asarray(mesh.tri_verts)
    bx, by, bs = 1120, 120, 62
    for t in tri[::7]:
        pts = [(bx + float(vp[i][0]) * bs, by + 150 - float(vp[i][1]) * bs) for i in t]
        d.polygon(pts, fill=(190, 95, 45), outline=(255, 190, 90))
    d.text((1110, 440), f"boolean watertight\nvol {diff['volume']:.3f}, tri {diff['triangles']}", font=font(23), fill=(255, 230, 190))
    # palette
    x = 760
    for name, rgb in palette.items():
        color = tuple(int(c * 255) for c in rgb)
        d.rounded_rectangle([x, 560, x + 105, 650], radius=14, fill=color, outline=(255, 255, 255), width=2)
        d.text((x, 660), name.split("_")[0], font=font(21), fill=(255, 255, 255))
        x += 125
    d.text((760, 715), f"deltaE oro/rosso {delta_oro_rosso:.1f}  blu/turchese {delta_blu_turchese:.1f}", font=font(25), fill=(255, 235, 190))
    img.save(OUT / "prima-dopo.png")
    print(json.dumps({"gate": gate["gate"], "checks": gate["checks_pass"],
                      "uv_area": gate["xatlas"]["uv_area"],
                      "difference_volume": diff["volume"],
                      "delta_e_oro_rosso": delta_oro_rosso}, indent=2))


if __name__ == "__main__":
    main()
