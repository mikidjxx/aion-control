#!/usr/bin/env python3
"""TexturePBR3 AION — texture PBR procedurali originali, tileable verificate.
Genera per ogni materiale: albedo, normal (da height, Sobel con wrap),
roughness, AO, height, emissive e ORM packed (R=AO G=roughness B=metallic,
convenzione Godot/glTF metallicRoughness). Rumore periodico => seam-free
per costruzione, poi misurato dal gate. Solo numpy+Pillow, zero GPU/spesa.
"""
import json, math
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).parent
MAPS = OUT / "maps"
N = 256

def periodic_noise(n, cells, rng):
    """Value noise tileable: reticolo con wrap, interpolazione smoothstep."""
    lat = rng.random((cells, cells))
    y, x = np.mgrid[0:n, 0:n]
    fx, fy = x / n * cells, y / n * cells
    x0, y0 = np.floor(fx).astype(int), np.floor(fy).astype(int)
    tx, ty = fx - x0, fy - y0
    sx, sy = tx * tx * (3 - 2 * tx), ty * ty * (3 - 2 * ty)
    def g(i, j): return lat[j % cells, i % cells]
    return ((g(x0, y0) * (1 - sx) + g(x0 + 1, y0) * sx) * (1 - sy)
            + (g(x0, y0 + 1) * (1 - sx) + g(x0 + 1, y0 + 1) * sx) * sy)

def fbm(n, seed, octaves=(4, 8, 16, 32, 64)):
    rng = np.random.default_rng(seed)
    out, amp, tot = np.zeros((n, n)), 1.0, 0.0
    for c in octaves:
        out += amp * periodic_noise(n, c, rng); tot += amp; amp *= 0.55
    return out / tot

def norm01(a):
    lo, hi = np.percentile(a, 1), np.percentile(a, 99)
    return np.clip((a - lo) / max(hi - lo, 1e-9), 0, 1)

def strands(n, seed, vertical=True, freq=48):
    """Ciocche: sinusoide a frequenza intera (tileable) modulata da fbm."""
    y, x = np.mgrid[0:n, 0:n]
    warp = (fbm(n, seed, (4, 8)) - 0.5) * 0.9
    coord = (x if vertical else y) / n
    along = (y if vertical else x) / n
    s = 0.5 + 0.5 * np.sin(2 * math.pi * (freq * coord + warp + 0.35 * np.sin(2 * math.pi * 3 * along)))
    return s ** 1.6

def scales(n, seed):
    """Scaglie squalo: celle sfalsate periodiche."""
    y, x = np.mgrid[0:n, 0:n]
    rows, cols = 16, 16
    fy = y / n * rows
    row = np.floor(fy).astype(int)
    fx = x / n * cols + (row % 2) * 0.5
    dx = np.abs(fx - np.floor(fx) - 0.5) * 2
    cy = ((fy - 0.3 + 0.5) % 1.0) - 0.5  # distanza periodica dal centro riga
    dome = np.clip(1 - (dx ** 2 + (cy * 1.9) ** 2), 0, 1)
    return norm01(dome * 0.8 + fbm(n, seed, (32, 64)) * 0.35)

def cracks(n, seed):
    """Crepe lava: creste invertite del fbm (tileable)."""
    f = fbm(n, seed, (4, 8, 16, 32))
    ridge = 1 - np.abs(2 * f - 1)
    return norm01(np.clip((ridge - 0.82) / 0.18, 0, 1) ** 1.5)

def weave(n, freq=64):
    y, x = np.mgrid[0:n, 0:n]
    return 0.5 + 0.5 * np.sin(2 * math.pi * freq * x / n) * np.sin(2 * math.pi * freq * y / n)

# nome: (height_fn, albedo base RGB, albedo var RGB, rough base, rough var, metallic, emissive RGB o None)
def materials():
    return {
        "basalto-arena": dict(h=lambda: norm01(fbm(N, 11) * 0.75 + fbm(N, 12, (32, 64, 128)) * 0.45),
                              base=(0.16, 0.14, 0.20), var=(0.30, 0.26, 0.38), rough=(0.82, 0.15), metal=0.0, emis=None),
        "crosta-lava": dict(h=lambda: norm01(fbm(N, 21) * 0.8 - cracks(N, 22) * 0.55),
                            base=(0.10, 0.07, 0.07), var=(0.24, 0.13, 0.10), rough=(0.9, 0.1), metal=0.0,
                            emis=((1.0, 0.32, 0.03), lambda: cracks(N, 22))),
        "pelle-squalo-aion": dict(h=lambda: scales(N, 31),
                                  base=(0.30, 0.42, 0.52), var=(0.52, 0.66, 0.74), rough=(0.34, 0.22), metal=0.0, emis=None),
        "criniera-oro": dict(h=lambda: norm01(strands(N, 41) * 0.8 + fbm(N, 42, (16, 32)) * 0.35),
                             base=(0.55, 0.34, 0.06), var=(1.0, 0.74, 0.22), rough=(0.48, 0.25), metal=0.15, emis=None),
        "pelo-gorilla": dict(h=lambda: norm01(strands(N, 51, freq=64) * 0.85 + fbm(N, 52, (8, 16)) * 0.3),
                             base=(0.05, 0.045, 0.06), var=(0.20, 0.17, 0.22), rough=(0.78, 0.18), metal=0.0, emis=None),
        "smoking-nero": dict(h=lambda: norm01(weave(N) * 0.6 + fbm(N, 61, (16, 32)) * 0.25),
                             base=(0.025, 0.025, 0.045), var=(0.09, 0.09, 0.14), rough=(0.62, 0.2), metal=0.0, emis=None),
        "acqua-turchese": dict(h=lambda: norm01(fbm(N, 71, (4, 8, 16)) * 0.7 + strands(N, 72, vertical=False, freq=10) * 0.4),
                               base=(0.02, 0.42, 0.48), var=(0.15, 0.78, 0.80), rough=(0.12, 0.18), metal=0.0, emis=None),
    }

def normal_from_height(h, strength=2.2):
    dx = (np.roll(h, -1, 1) - np.roll(h, 1, 1)) * strength
    dy = (np.roll(h, -1, 0) - np.roll(h, 1, 0)) * strength
    nz = np.ones_like(h)
    inv = 1.0 / np.sqrt(dx * dx + dy * dy + nz * nz)
    n = np.stack([-dx * inv, dy * inv, nz * inv], -1)  # OpenGL Y+
    return n

def save(arr01, path):
    Image.fromarray((np.clip(arr01, 0, 1) * 255).astype(np.uint8)).save(path)

def generate():
    MAPS.mkdir(exist_ok=True)
    registry, stats = [], {}
    for name, m in materials().items():
        h = m["h"]()
        detail = fbm(N, sum(name.encode()) * 7 % 10000, (32, 64, 128))
        t = norm01(h * 0.72 + detail * 0.38)
        base, var = np.array(m["base"]), np.array(m["var"])
        albedo = base[None, None, :] + (var - base)[None, None, :] * t[:, :, None]
        rough = np.clip(m["rough"][0] + (detail - 0.5) * 2 * m["rough"][1] - (h - 0.5) * 0.12, 0.03, 1.0)
        ao = np.clip(0.45 + 0.55 * norm01(h * 0.8 + detail * 0.2), 0, 1)
        nrm = normal_from_height(h)
        if m["emis"]:
            ecol, emask = m["emis"][0], m["emis"][1]()
            emissive = np.array(ecol)[None, None, :] * (emask ** 1.4)[:, :, None] * 2.2
        else:
            emissive = np.zeros((N, N, 3))
        orm = np.stack([ao, rough, np.full_like(rough, m["metal"])], -1)
        maps = {"albedo": albedo, "normal": nrm * 0.5 + 0.5, "roughness": rough,
                "ao": ao, "height": h, "emissive": emissive, "orm": orm}
        for kind, arr in maps.items():
            save(arr, MAPS / f"{name}_{kind}.png")
        # seam: salto attraverso il bordo vs gradiente interno medio (height+albedo)
        def seam(a):
            # salto attraverso il bordo (un passo pixel nel tiling 2x2)
            # vs gradiente interno p99: ~1 = continuo come l'interno
            jump = max(np.abs(a[:, 0] - a[:, -1]).mean(), np.abs(a[0, :] - a[-1, :]).mean())
            grad = max(np.percentile(np.abs(np.diff(a, axis=1)), 99),
                       np.percentile(np.abs(np.diff(a, axis=0)), 99))
            return float(jump / max(grad, 1e-9))
        stats[name] = dict(seam_height=seam(h), seam_albedo=seam(albedo.mean(-1)),
                           normal_len_err=float(np.abs(np.linalg.norm(nrm, axis=-1) - 1).max()),
                           rough_min=float(rough.min()), rough_max=float(rough.max()),
                           emissive_max=float(emissive.max()))
        registry.append(dict(name=name, metallic=m["metal"], roughness_base=m["rough"][0],
                             maps={k: f"maps/{name}_{k}.png" for k in maps},
                             tiling="repeat", normal_format="OpenGL Y+", orm_packing="R=AO G=roughness B=metallic"))
    (OUT / "registro-texture.json").write_text(json.dumps(registry, indent=2))
    return registry, stats

def sphere(size, albedo, normal, rough, ao, emis, light, flat=False):
    y, x = np.mgrid[0:size, 0:size]
    u, v = (x / size) * 2 - 1, (y / size) * 2 - 1
    r2 = u * u + v * v
    inside = r2 < 1
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    geo = np.stack([u, -v, z], -1)
    # UV sferiche semplici per campionare le mappe
    uu = ((np.arctan2(u, z) / math.pi) * 0.5 + 0.5)
    vv = np.clip(v * 0.5 + 0.5, 0, 1)
    ix = (uu * (N - 1)).astype(int); iy = (vv * (N - 1)).astype(int)
    if flat:
        alb = np.tile(albedo.mean((0, 1)), (size, size, 1)); nrm = geo
        rgh = np.full((size, size), rough.mean()); aom = np.ones((size, size)); emi = np.zeros((size, size, 3))
    else:
        alb, tn = albedo[iy, ix], normal[iy, ix]
        # perturba la normale geometrica con la tangent-space (approx)
        nrm = geo + np.stack([tn[:, :, 0], tn[:, :, 1], np.zeros_like(z)], -1) * 0.55
        nrm /= np.linalg.norm(nrm, axis=-1, keepdims=True)
        rgh, aom, emi = rough[iy, ix], ao[iy, ix], emis[iy, ix]
    L = np.array(light, float); L /= np.linalg.norm(L)
    diff = np.clip((nrm * L).sum(-1), 0, 1)
    H = L + np.array([0, 0, 1.0]); H /= np.linalg.norm(H)
    spec = np.clip((nrm * H).sum(-1), 0, 1) ** (8 + (1 - rgh) * 90) * (1 - rgh) * 0.9
    fres = (1 - np.clip(geo[:, :, 2], 0, 1)) ** 3 * 0.25
    img = alb * (0.16 + 0.95 * diff[:, :, None]) * aom[:, :, None] + spec[:, :, None] + fres[:, :, None] * np.array([0.4, 0.35, 0.8]) + emi
    img = img / (img + 0.55) * 1.35  # tonemap morbido
    out = np.zeros((size, size, 3)); out[inside] = np.clip(img[inside], 0, 1)
    return out, inside

def load(name, kind):
    return np.asarray(Image.open(MAPS / f"{name}_{kind}.png"), float) / 255.0

def proof(registry, frames=24):
    names = [r["name"] for r in registry]
    size, cols = 150, 4
    rows = math.ceil(len(names) / cols)
    W, H = cols * size, rows * size + 34
    font = ImageFont.load_default()
    frame_imgs = []
    for f in range(frames):
        ang = -0.9 + 1.8 * f / max(frames - 1, 1)
        light = (math.sin(ang), 0.55, math.cos(ang) + 0.4)
        canvas = np.zeros((H, W, 3)); canvas[:] = (0.05, 0.04, 0.10)
        for i, name in enumerate(names):
            alb, nrm = load(name, "albedo"), load(name, "normal") * 2 - 1
            rgh, ao, emi = load(name, "roughness"), load(name, "ao"), load(name, "emissive")
            sph, inside = sphere(size, alb, nrm, rgh, ao, emi, light)
            r, c = divmod(i, cols)
            tile = canvas[r * size:(r + 1) * size, c * size:(c + 1) * size]
            tile[inside] = sph[inside]
        im = Image.fromarray((canvas * 255).astype(np.uint8))
        d = ImageDraw.Draw(im)
        for i, name in enumerate(names):
            r, c = divmod(i, cols)
            d.text((c * size + 6, r * size + size - 14), name, fill=(255, 220, 120), font=font)
        d.text((8, H - 26), "TexturePBR3 AION - albedo/normal/rough/AO/height/emissive/ORM tileable", fill=(255, 255, 255), font=font)
        frame_imgs.append(im)
    # prima/dopo: flat vs texturizzato, luce fissa
    W2, H2 = cols * size, rows * size * 2 + 34
    canvas = np.zeros((H2, W2, 3)); canvas[:] = (0.05, 0.04, 0.10)
    for half, flat in enumerate((True, False)):
        for i, name in enumerate(names):
            alb, nrm = load(name, "albedo"), load(name, "normal") * 2 - 1
            rgh, ao, emi = load(name, "roughness"), load(name, "ao"), load(name, "emissive")
            sph, inside = sphere(size, alb, nrm, rgh, ao, emi, (-0.5, 0.55, 1.0), flat=flat)
            r, c = divmod(i, cols); y0 = half * rows * size + r * size
            tile = canvas[y0:y0 + size, c * size:(c + 1) * size]; tile[inside] = sph[inside]
    im = Image.fromarray((canvas * 255).astype(np.uint8)); d = ImageDraw.Draw(im)
    d.text((8, 6), "PRIMA flat", fill=(255, 255, 255), font=font)
    d.text((8, rows * size + 6), "DOPO texture PBR tileable", fill=(255, 220, 120), font=font)
    for i, name in enumerate(names):
        r, c = divmod(i, cols)
        d.text((c * size + 6, rows * size + r * size + size - 14), name, fill=(255, 220, 120), font=font)
    im.save(OUT / "prima-dopo.png")
    return frame_imgs, canvas

def metrics(canvas):
    a = canvas
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(-1)
    detail = float(np.abs(np.diff(gray, axis=1)).mean())
    contrast = float(gray.std())
    return sat, detail, contrast

if __name__ == "__main__":
    registry, stats = generate()
    frames, canvas = proof(registry)
    for i, im in enumerate(frames):
        im.save(f"/tmp/texpbr3_{i:03d}.png")
    sat, det, con = metrics(canvas[canvas.shape[0] // 2:])
    sat0, det0, con0 = metrics(canvas[:canvas.shape[0] // 2])
    seam_max = max(max(s["seam_height"], s["seam_albedo"]) for s in stats.values())
    gate = {
        "materiali": len(registry), "mappe_per_materiale": 7, "risoluzione": N,
        "seam_ratio_max": round(seam_max, 3),
        "normal_len_err_max": max(s["normal_len_err"] for s in stats.values()),
        "prima": dict(saturazione=round(sat0, 4), dettaglio=round(det0, 4), contrasto=round(con0, 4)),
        "dopo": dict(saturazione=round(sat, 4), dettaglio=round(det, 4), contrasto=round(con, 4)),
        "benchmark_mecha_cat": dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155),
        "soglie_monitor": dict(saturazione=0.30, dettaglio=0.025, contrasto=0.14),
        "stats": stats,
    }
    gate["gate_pixel_pass"] = bool(sat >= 0.30 and det >= 0.025 and con >= 0.14)
    gate["gate_tileable_pass"] = bool(seam_max < 1.5)
    gate["gate_pass"] = bool(gate["gate_pixel_pass"] and gate["gate_tileable_pass"])
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2))
    print(json.dumps({k: gate[k] for k in ("materiali", "seam_ratio_max", "prima", "dopo", "gate_pixel_pass", "gate_tileable_pass", "gate_pass")}, indent=2))
