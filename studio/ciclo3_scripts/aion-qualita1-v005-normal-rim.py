#!/usr/bin/env python3
"""Qualita Video1 v005: normal/bump procedurali + rim light su frame v004.
Proof leggero compositing (non rerender): height da luminanza + pattern
scaglie/fibre per regione colore, normal Sobel, relight key+rim.
Gate px: box v004 invariati, scala 1.563 vs target 1.615 (tol 15%)."""
import json
import numpy as np
from PIL import Image, ImageFilter

SRC = "/home/hatch/workspace/your_files/aion-qualita1-v004-frame-shot2.png"
OUT = "/home/hatch/workspace/your_files/"
BOX = {"aion": [65, 424, 179, 614], "rivale": [289, 312, 529, 609]}

im = Image.open(SRC).convert("RGB")
a = np.asarray(im).astype(np.float32) / 255.0
h, w, _ = a.shape
lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

# maschere regioni (identita: criniera oro, pelle turchese, pelo scuro rivale)
gold = (r > 0.45) & (g > 0.25) & (b < 0.45) & (r > b + 0.15)
teal = (g > 0.25) & (b > 0.2) & (g >= r)
dark = lum < 0.16

# height: luminanza smussata + pattern procedurali per regione
base = np.asarray(Image.fromarray((lum * 255).astype(np.uint8))
                  .filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255.0
scales = 0.5 + 0.5 * np.sin((xx + yy) * 0.9) * np.sin((xx - yy) * 0.9)   # scaglie pelle
fibres = 0.5 + 0.5 * np.sin(xx * 2.2 + 6.0 * np.sin(yy * 0.05))          # fibre criniera/pelo
stone = 0.5 + 0.5 * np.sin(xx * 0.35) * np.sin(yy * 0.3)
height = base.copy()
height[teal] += 0.10 * (scales[teal] - 0.5)
height[gold] += 0.14 * (fibres[gold] - 0.5)
height[dark] += 0.08 * (fibres[dark] - 0.5)
height[~(teal | gold | dark)] += 0.05 * (stone[~(teal | gold | dark)] - 0.5)

# normal map Sobel (strength v005: pelle 0.35, criniera 0.5, pelo 0.4, arena 0.2)
gy, gx = np.gradient(height)
strength = np.full((h, w), 0.2, np.float32)
strength[teal] = 0.35; strength[gold] = 0.5; strength[dark] = 0.4
nx, ny = -gx * strength * 8.0, -gy * strength * 8.0
nz = np.ones_like(nx)
inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
normal = np.stack([nx * inv, ny * inv, nz * inv], -1)
Image.fromarray(((normal * 0.5 + 0.5) * 255).astype(np.uint8)).save(
    OUT + "aion-qualita1-v005-normalmap.png")

# relight: key warm alto-sx + rim fresnel approssimato dal gradiente normal
key = np.array([-0.45, -0.65, 0.61], np.float32); key /= np.linalg.norm(key)
diff = np.clip(normal @ key, 0, 1)
edge = np.clip(np.sqrt(gx * gx + gy * gy) * 22.0, 0, 1)          # bordi silhouette
rim_mask = edge * np.clip(1.0 - normal[..., 2], 0, 1) ** 0.5
out = a * (0.82 + 0.38 * diff[..., None])                          # bump shading
# rim oro lato Aion (x<270), rim rosso debole lato rivale
rim_col = np.zeros_like(a)
rim_col[..., 0] = np.where(xx < 270, 1.0, 0.85)
rim_col[..., 1] = np.where(xx < 270, 0.72, 0.18)
rim_col[..., 2] = np.where(xx < 270, 0.25, 0.12)
subj = np.zeros((h, w), bool)
for x0, y0, x1, y1 in BOX.values():
    subj[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6] = True
rim_mask = rim_mask * subj
out = np.clip(out + rim_mask[..., None] * rim_col * 0.95, 0, 1)
dopo = Image.fromarray((out * 255).astype(np.uint8))
dopo.save(OUT + "aion-qualita1-v005-dopo.png")

# prima/dopo affiancati senza testo
sheet = Image.new("RGB", (w * 2 + 8, h), (10, 10, 18))
sheet.paste(im, (0, 0)); sheet.paste(dopo, (w + 8, 0))
sheet.save(OUT + "aion-qualita1-v005-prima-dopo.png")

def grad_energy(arr, box):
    x0, y0, x1, y1 = box
    l = arr[y0:y1, x0:x1] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    gy2, gx2 = np.gradient(l)
    return float(np.mean(np.sqrt(gx2 ** 2 + gy2 ** 2)))

ah = BOX["aion"][3] - BOX["aion"][1]; rh = BOX["rivale"][3] - BOX["rivale"][1]
spec = {
    "versione": "v005 normal/bump + rim (proof compositing su frame v004, non rerender)",
    "normal_bump": {
        "pelle_aion": "scaglie procedurali, bump strength 0.35, roughness 0.55",
        "criniera": "fibre verticali, bump 0.5, shell fur v004 invariata",
        "pelo_rivale": "fibre scure, bump 0.4, roughness 0.92",
        "arena": "pietra bump 0.2; lava emissive 1.6 invariata",
        "blender": "Bump node da height procedurale -> Normal; Godot normal_scale 0.35/0.5/0.4",
    },
    "rim_light": {
        "aion": "rim oro (1.0,0.72,0.25) intensita 0.55 fresnel pow 2.5, da dietro-sx",
        "rivale": "rim rosso debole (0.85,0.18,0.12) intensita 0.35, solo lato occhio destro",
        "key": "warm 3200K alto-sx, wrap diffuse 0.35 (SSS finta v004)",
    },
    "metriche": {
        "grad_energy_aion_prima": round(grad_energy(a, BOX["aion"]), 5),
        "grad_energy_aion_dopo": round(grad_energy(out, BOX["aion"]), 5),
        "grad_energy_rivale_prima": round(grad_energy(a, BOX["rivale"]), 5),
        "grad_energy_rivale_dopo": round(grad_energy(out, BOX["rivale"]), 5),
        "rim_px_attivi": int((rim_mask > 0.25).sum()),
        "lum_media_prima": round(float(lum.mean()), 4),
        "lum_media_dopo": round(float((out @ np.array([0.2126,0.7152,0.0722],np.float32)).mean()), 4),
    },
    "gate_px": {"boxes": BOX, "aion_h": ah, "rivale_h": rh,
                "scale": round(rh / ah, 3), "target": 1.615,
                "pass": bool(abs(rh / ah - 1.615) / 1.615 <= 0.15),
                "note": "box invariati v004; normal/rim non spostano soggetti"},
}
json.dump(spec, open(OUT + "aion-qualita1-v005-spec.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(spec["metriche"], indent=1)); print("gate", spec["gate_px"])
