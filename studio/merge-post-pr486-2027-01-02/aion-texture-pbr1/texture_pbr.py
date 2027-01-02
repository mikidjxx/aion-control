"""Texture PBR procedurali tileable per AION — codice originale, solo numpy/Pillow.

Ogni materiale genera mappe 256x256 perfettamente tileable (rumore periodico
a frequenze intere + voronoi con wrap): albedo, normal (da height, Sobel con
wrap), roughness, AO, emissive e ORM packed (R=AO, G=roughness, B=metallic,
convenzione glTF). Nessun asset esterno, nessuna GPU, zero spend.
"""
import hashlib
import json
import os

import numpy as np
from PIL import Image

SIZE = 256
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "maps")


def _grid(n=SIZE):
    y, x = np.mgrid[0:n, 0:n].astype(np.float64)
    return x / n, y / n  # u, v in [0,1)


def periodic_fbm(u, v, octaves=5, base=4, seed=0, aniso=(1.0, 1.0)):
    """Fbm tileable: somma di sinusoidi a frequenze intere (periodo 1)."""
    rng = np.random.default_rng(seed)
    total, amp, norm = np.zeros_like(u), 1.0, 0.0
    for o in range(octaves):
        f = base * (2 ** o)
        for _ in range(6):
            fx = int(round(rng.normal(0, f * aniso[0])))
            fy = int(round(rng.normal(0, f * aniso[1])))
            if fx == 0 and fy == 0:
                fx = f
            ph = rng.uniform(0, 2 * np.pi)
            total += amp * np.sin(2 * np.pi * (fx * u + fy * v) + ph)
        norm += amp * 6
        amp *= 0.55
    return total / norm  # circa [-1,1]


def periodic_voronoi(u, v, cells=10, seed=0):
    """Distanza F1/F2 a punti jitterati con wrap: tileable."""
    rng = np.random.default_rng(seed)
    px = (np.arange(cells)[None, :] + rng.uniform(0.15, 0.85, (cells, cells))) / cells
    py = (np.arange(cells)[:, None] + rng.uniform(0.15, 0.85, (cells, cells))) / cells
    pts = np.stack([px.ravel(), py.ravel()], 1)
    d1 = np.full(u.shape, 9.0)
    d2 = np.full(u.shape, 9.0)
    for cx, cy in pts:
        dx = np.abs(u - cx); dx = np.minimum(dx, 1 - dx)
        dy = np.abs(v - cy); dy = np.minimum(dy, 1 - dy)
        d = np.sqrt(dx * dx + dy * dy)
        closer = d < d1
        d2 = np.where(closer, d1, np.minimum(d2, d))
        d1 = np.minimum(d1, d)
    return d1, d2


def normal_from_height(h, strength=2.0):
    gx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    gy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    n = np.stack([-gx, gy, np.ones_like(h)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    return n  # [-1,1]


def _lerp(a, b, t):
    a = np.array(a, float); b = np.array(b, float)
    return a + (b - a) * t[..., None]


def _clip01(x):
    return np.clip(x, 0.0, 1.0)


def make_materials():
    u, v = _grid()
    mats = {}

    # --- Basalto arena: lastre voronoi + grana ---
    d1, d2 = periodic_voronoi(u, v, 7, seed=11)
    edge = _clip01((d2 - d1) * 14)
    grain = periodic_fbm(u, v, 5, 6, seed=12)
    h = edge * 0.7 + grain * 0.3
    alb = _lerp((0.10, 0.09, 0.13), (0.32, 0.29, 0.38), _clip01(0.5 + grain * 0.8))
    alb *= (0.45 + 0.55 * edge)[..., None]
    mats["basalto_arena"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.85 - edge * 0.15 + grain * 0.1), metallic=0.0,
        ao=_clip01(0.35 + 0.65 * edge), emissive=np.zeros((*u.shape, 3)))

    # --- Lava nelle crepe: ridged noise emissivo ---
    r = 1 - np.abs(periodic_fbm(u, v, 5, 5, seed=21))
    crack = _clip01((r - 0.84) * 8) ** 1.5
    rock = periodic_fbm(u, v, 5, 8, seed=22)
    h = (1 - crack) * 0.6 + rock * 0.25
    alb = _lerp((0.05, 0.04, 0.05), (0.22, 0.16, 0.15), _clip01(0.5 + rock))
    alb = alb * (1 - crack[..., None]) + np.array([0.75, 0.28, 0.04]) * crack[..., None]
    emi = (np.array([1.0, 0.42, 0.06]) * (crack ** 1.4)[..., None] * 1.5)
    mats["lava_crepe"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.9 - crack * 0.55), metallic=0.0,
        ao=_clip01(0.4 + 0.6 * (1 - crack)), emissive=emi)

    # --- Pelle squalo Aion: scaglie voronoi fini, grigio-blu via ciano ---
    d1, d2 = periodic_voronoi(u, v, 22, seed=31)
    scale = _clip01((d2 - d1) * 26)
    tone = periodic_fbm(u, v, 4, 3, seed=32)
    h = scale * 0.55 + tone * 0.2
    alb = _lerp((0.16, 0.24, 0.34), (0.42, 0.55, 0.68), _clip01(0.5 + tone * 0.9))
    alb *= (0.7 + 0.3 * scale)[..., None]
    mats["pelle_squalo_aion"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.42 - scale * 0.12 + tone * 0.08), metallic=0.0,
        ao=_clip01(0.55 + 0.45 * scale), emissive=np.zeros((*u.shape, 3)))

    # --- Criniera oro: ciocche anisotrope ---
    strand = periodic_fbm(u, v, 5, 10, seed=41, aniso=(0.25, 3.0))
    wave = 0.5 + 0.5 * np.sin(2 * np.pi * (3 * u + strand * 1.6))
    h = wave * 0.6 + strand * 0.35
    alb = _lerp((0.45, 0.26, 0.04), (1.0, 0.78, 0.25), _clip01(wave * 0.8 + strand * 0.3))
    mats["criniera_oro"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.55 - wave * 0.2), metallic=0.35,
        ao=_clip01(0.45 + 0.55 * wave), emissive=np.zeros((*u.shape, 3)))

    # --- Pelo gorilla rivale: ciocche scure carbone ---
    strand = periodic_fbm(u, v, 5, 12, seed=51, aniso=(0.3, 3.2))
    wave = 0.5 + 0.5 * np.sin(2 * np.pi * (4 * u + strand * 1.8))
    h = wave * 0.65 + strand * 0.3
    alb = _lerp((0.03, 0.03, 0.04), (0.20, 0.18, 0.20), _clip01(wave * 0.85 + strand * 0.25))
    mats["pelo_gorilla"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.8 - wave * 0.15), metallic=0.0,
        ao=_clip01(0.4 + 0.6 * wave), emissive=np.zeros((*u.shape, 3)))

    # --- Acqua turchese fossato: onde incrociate ---
    w1 = periodic_fbm(u, v, 4, 7, seed=61)
    w2 = periodic_fbm(u, v, 4, 11, seed=62)
    h = w1 * 0.6 + w2 * 0.4
    foam = _clip01((w1 + w2 - 0.55) * 3)
    alb = _lerp((0.02, 0.35, 0.42), (0.10, 0.75, 0.78), _clip01(0.5 + w1 * 0.9))
    alb = alb * (1 - foam[..., None] * 0.7) + np.array([0.9, 1.0, 1.0]) * foam[..., None] * 0.7
    mats["acqua_turchese"] = dict(height=h, albedo=alb,
        roughness=_clip01(0.12 + foam * 0.35), metallic=0.0,
        ao=np.ones_like(u) * 0.95, emissive=np.zeros((*u.shape, 3)))

    return mats


def save_maps(mats, out=OUT):
    os.makedirs(out, exist_ok=True)
    manifest = {}
    for name, m in mats.items():
        n = normal_from_height(m["height"], strength=2.2)
        maps = {
            "albedo": _clip01(m["albedo"]),
            "normal": n * 0.5 + 0.5,
            "roughness": np.repeat(m["roughness"][..., None], 3, 2),
            "ao": np.repeat(m["ao"][..., None], 3, 2),
            "emissive": _clip01(m["emissive"]),
            "orm": np.stack([m["ao"], m["roughness"],
                             np.full_like(m["ao"], m["metallic"])], -1),
        }
        entry = {"metallic": m["metallic"], "maps": {}}
        for kind, arr in maps.items():
            path = os.path.join(out, f"{name}_{kind}.png")
            Image.fromarray((arr * 255).astype(np.uint8)).save(path)
            entry["maps"][kind] = {
                "file": f"maps/{name}_{kind}.png",
                "sha256": hashlib.sha256(open(path, "rb").read()).hexdigest()[:16],
            }
        # seam: gradiente attraverso il bordo vs gradiente interno medio
        h = m["height"]
        seam = np.abs(h[:, 0] - h[:, -1]).mean()
        inner = np.abs(np.diff(h, axis=1)).mean()
        entry["seam_ratio"] = float(seam / max(inner, 1e-9))
        entry["roughness_mean"] = float(m["roughness"].mean())
        entry["emissive_max"] = float(m["emissive"].max())
        manifest[name] = entry
    with open(os.path.join(os.path.dirname(out), "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=1)
    return manifest


if __name__ == "__main__":
    man = save_maps(make_materials())
    for k, e in man.items():
        print(k, "seam_ratio", round(e["seam_ratio"], 3),
              "rough", round(e["roughness_mean"], 3), "emi_max", round(e["emissive_max"], 2))
