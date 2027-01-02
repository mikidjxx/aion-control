#!/usr/bin/env python3
"""Qualita1 v005 normal/rim applicata su frame c3 pulito (arena v004, shot2 v3).
Proof compositing leggero, NON rerender: height luminanza+pattern per regione,
normal Sobel, relight key warm + rim oro Aion / rosso debole rivale.
Gate px dai box c3 reali (proiezione vertici): scala 1.618 target 1.615."""
import json
import numpy as np
from PIL import Image, ImageFilter

SRC = "/home/hatch/workspace/your_files/aion-agente1-c3-frame-shot2-v3.png"
OUT = "/home/hatch/workspace/your_files/"
BOX = {"aion": [85, 568, 251, 785], "rivale": [369, 434, 690, 785],
       "megalodonte": [7, 501, 303, 621]}

im = Image.open(SRC).convert("RGB")
a = np.asarray(im).astype(np.float32) / 255.0
h, w, _ = a.shape
lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
r, g, b = a[..., 0], a[..., 1], a[..., 2]
yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)

gold = (r > 0.40) & (g > 0.22) & (b < 0.45) & (r > b + 0.15)
teal = (g > 0.18) & (b > 0.15) & (g >= r - 0.02) & (lum > 0.08)
dark = (lum < 0.16) & (xx > 369) & (xx < 690) & (yy > 434) & (yy < 785)  # solo pelo rivale, non piattaforma

base = np.asarray(Image.fromarray((lum * 255).astype(np.uint8))
                  .filter(ImageFilter.GaussianBlur(2))).astype(np.float32) / 255.0
scales = 0.5 + 0.5 * np.sin((xx + yy) * 0.65) * np.sin((xx - yy) * 0.65)
fibres = 0.5 + 0.5 * np.sin(xx * 1.6 + 6.0 * np.sin(yy * 0.04))
stone = 0.5 + 0.5 * np.sin(xx * 0.25) * np.sin(yy * 0.22)
height = base.copy()
height[teal] += 0.05 * (scales[teal] - 0.5)
height[gold] += 0.07 * (fibres[gold] - 0.5)
height[dark] += 0.04 * (fibres[dark] - 0.5)
rest = ~(teal | gold | dark)
height[rest] += 0.02 * (stone[rest] - 0.5)

height = np.asarray(Image.fromarray((np.clip(height,0,1)*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1))).astype(np.float32)/255.0
gy, gx = np.gradient(height)
strength = np.full((h, w), 0.2, np.float32)
strength[teal] = 0.35; strength[gold] = 0.5; strength[dark] = 0.4
nx, ny = -gx * strength * 8.0, -gy * strength * 8.0
nz = np.ones_like(nx)
inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
normal = np.stack([nx * inv, ny * inv, nz * inv], -1)
Image.fromarray(((normal * 0.5 + 0.5) * 255).astype(np.uint8)).save(
    OUT + "aion-qualita1-v005-c3-normalmap.png")

key = np.array([-0.45, -0.65, 0.61], np.float32); key /= np.linalg.norm(key)
diff = np.clip(normal @ key, 0, 1)
edge = np.clip(np.sqrt(gx * gx + gy * gy) * 22.0, 0, 1)
rim_mask = edge * np.clip(1.0 - normal[..., 2], 0, 1) ** 0.5
out = a * (0.82 + 0.38 * diff[..., None])
split = 310  # tra Aion (x<=251) e rivale (x>=369)
rim_col = np.zeros_like(a)
rim_col[..., 0] = np.where(xx < split, 1.0, 0.85)
rim_col[..., 1] = np.where(xx < split, 0.72, 0.18)
rim_col[..., 2] = np.where(xx < split, 0.25, 0.12)
subj = np.zeros((h, w), bool)
for k in ("aion", "rivale"):
    x0, y0, x1, y1 = BOX[k]
    subj[max(0, y0 - 6):y1 + 6, max(0, x0 - 6):x1 + 6] = True
rim_mask = rim_mask * subj
out = np.clip(out + rim_mask[..., None] * rim_col * 0.95, 0, 1)
dopo = Image.fromarray((out * 255).astype(np.uint8))
dopo.save(OUT + "aion-qualita1-v005-c3-dopo.png")
sheet = Image.new("RGB", (w * 2 + 8, h), (10, 10, 18))
sheet.paste(im, (0, 0)); sheet.paste(dopo, (w + 8, 0))
sheet.save(OUT + "aion-qualita1-v005-c3-prima-dopo.png")

def grad_energy(arr, box):
    x0, y0, x1, y1 = box
    l = arr[y0:y1, x0:x1] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    gy2, gx2 = np.gradient(l)
    return float(np.mean(np.sqrt(gx2 ** 2 + gy2 ** 2)))

ah = BOX["aion"][3] - BOX["aion"][1]; rh = BOX["rivale"][3] - BOX["rivale"][1]
scale = rh / ah
spec = {
    "versione": "v005 normal/rim su frame c3 pulito shot2 v3 (proof compositing, non rerender)",
    "sorgente": "aion-agente1-c3-frame-shot2-v3.png 720x1280 arena v004 pulita",
    "normal_bump": {"pelle_aion": 0.35, "criniera": 0.5, "pelo_rivale": 0.4, "arena": 0.2,
                    "blender": "Bump height procedurale->Normal; Godot normal_scale stessi valori"},
    "rim_light": {"aion": "oro (1.0,0.72,0.25) fresnel pow2.5 dietro-sx",
                  "rivale": "rosso debole (0.85,0.18,0.12) lato occhio destro",
                  "key": "warm 3200K alto-sx wrap 0.35"},
    "metriche": {
        "grad_aion_prima": round(grad_energy(a, BOX["aion"]), 5),
        "grad_aion_dopo": round(grad_energy(out, BOX["aion"]), 5),
        "grad_rivale_prima": round(grad_energy(a, BOX["rivale"]), 5),
        "grad_rivale_dopo": round(grad_energy(out, BOX["rivale"]), 5),
        "rim_px_attivi": int((rim_mask > 0.25).sum()),
        "lum_prima": round(float(lum.mean()), 4),
        "lum_dopo": round(float((out @ np.array([0.2126,0.7152,0.0722],np.float32)).mean()), 4)},
    "gate_px": {"boxes": BOX, "aion_h": ah, "rivale_h": rh, "scale": round(scale, 3),
                "target": 1.615, "tol": 0.15,
                "pass": bool(abs(scale - 1.615) / 1.615 <= 0.15),
                "margine_sx": BOX["aion"][0], "margine_dx": w - BOX["rivale"][2],
                "note": "box c3 da proiezione vertici reali; normal/rim non spostano soggetti; megalodonte pinna in box, corpo occluso tribuna"},
}
json.dump(spec, open(OUT + "aion-qualita1-v005-c3-spec.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(spec["metriche"], indent=1)); print("gate", spec["gate_px"]["scale"], spec["gate_px"]["pass"])
