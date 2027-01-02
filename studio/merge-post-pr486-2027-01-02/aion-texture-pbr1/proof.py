"""Proof TexturePBR1: sfere lookdev prima (colore piatto) / dopo (mappe PBR),
video luce rotante, gate pixel vs benchmark Mecha Cat. Solo numpy/Pillow/ffmpeg."""
import json
import os
import subprocess

import numpy as np
from PIL import Image, ImageDraw

from texture_pbr import make_materials, normal_from_height, save_maps

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 540, 960
BENCH = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
SOGLIE = {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14}
LABELS = ["basalto", "lava", "pelle Aion", "criniera oro", "pelo gorilla", "acqua"]


def sample(arr, uu, vv):
    n = arr.shape[0]
    xi = (uu % 1.0 * n).astype(int) % n
    yi = (vv % 1.0 * n).astype(int) % n
    return arr[yi, xi]


def render(mats, names, light_ang, use_maps=True):
    img = np.zeros((H, W, 3))
    # fondo arena scuro viola con gradiente
    yy = np.linspace(0, 1, H)[:, None]
    img[:] = (np.array([0.05, 0.03, 0.10]) * (1 - yy[..., None])
              + np.array([0.16, 0.08, 0.22]) * yy[..., None])
    L = np.array([np.cos(light_ang) * 0.7, -0.55, 0.75])
    L /= np.linalg.norm(L)
    V = np.array([0.0, 0.0, 1.0])
    centers = [(W * 0.25, H * (0.16 + 0.30 * r)) for r in range(3)] + \
              [(W * 0.75, H * (0.16 + 0.30 * r)) for r in range(3)]
    order = [0, 2, 4, 1, 3, 5]  # sinistra basalto/pelle/pelo, destra lava/criniera/acqua
    R = 128
    for idx, (cx, cy) in enumerate(centers):
        name = names[order[idx]]
        m = mats[name]
        x0, x1 = int(cx - R), int(cx + R)
        y0, y1 = int(cy - R), int(cy + R)
        gy, gx = np.mgrid[y0:y1, x0:x1].astype(float)
        dx, dy = (gx - cx) / R, (gy - cy) / R
        r2 = dx * dx + dy * dy
        inside = r2 < 1.0
        dz = np.sqrt(np.clip(1 - r2, 0, 1))
        N = np.stack([dx, dy, dz], -1)
        if use_maps:
            uu = 0.5 + np.arctan2(dx, dz) / (2 * np.pi) * 4
            vv = 0.5 - np.arcsin(np.clip(dy, -1, 1)) / np.pi * 4
            alb = sample(m["albedo"], uu, vv)
            rough = sample(m["roughness"], uu, vv)
            ao = sample(m["ao"], uu, vv)
            emi = sample(m["emissive"], uu, vv)
            tn = sample(normal_from_height(m["height"], 2.4), uu, vv)
            # perturba la normale geometrica con la tangente approssimata
            N = N + np.stack([tn[..., 0], tn[..., 1], np.zeros_like(dz)], -1) * 0.8
            N /= np.linalg.norm(N, axis=-1, keepdims=True)
        else:
            alb = np.broadcast_to(m["albedo"].mean((0, 1)), (*dx.shape, 3)).copy()
            rough = np.full(dx.shape, float(m["roughness"].mean()))
            ao = np.ones(dx.shape)
            emi = np.zeros((*dx.shape, 3))
        ndl = np.clip(N @ L, 0, 1)
        Hv = (L + V) / np.linalg.norm(L + V)
        ndh = np.clip(N @ Hv, 0, 1)
        shin = 4 + (1 - rough) ** 2 * 220
        spec = ndh ** shin * (0.25 + 0.75 * (1 - rough))
        fres = (1 - np.clip(N @ V, 0, 1)) ** 3
        metal = m["metallic"]
        col = alb * (0.10 + 1.25 * ndl[..., None]) * ao[..., None]
        col += spec[..., None] * (np.array([1.0, 0.95, 0.85]) * (1 - metal)
                                   + alb * metal)
        col += fres[..., None] * np.array([0.35, 0.25, 0.55]) * 0.5
        col += emi
        patch = img[y0:y1, x0:x1]
        img[y0:y1, x0:x1] = np.where(inside[..., None], col, patch)
    return np.clip(img, 0, 1)


def metrics(img):
    mx, mn = img.max(2), img.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = img.mean(2)
    det = float((np.abs(np.diff(gray, axis=1)).mean()
                 + np.abs(np.diff(gray, axis=0)).mean()) / 2)
    con = float(gray.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(con, 4)}


def main():
    mats = make_materials()
    manifest = save_maps(mats)
    names = list(mats.keys())
    before = render(mats, names, 0.6, use_maps=False)
    after = render(mats, names, 0.6, use_maps=True)
    mb, ma = metrics(before), metrics(after)

    sheet = Image.new("RGB", (W * 2, H + 46), (12, 8, 24))
    sheet.paste(Image.fromarray((before * 255).astype(np.uint8)), (0, 46))
    sheet.paste(Image.fromarray((after * 255).astype(np.uint8)), (W, 46))
    d = ImageDraw.Draw(sheet)
    d.text((18, 14), "PRIMA colore piatto", fill=(255, 220, 120))
    d.text((W + 18, 14), "DOPO texture PBR tileable (albedo/normal/rough/AO/emissive)",
           fill=(255, 220, 120))
    for i, lab in enumerate(LABELS):
        col, row = (0, i) if i < 3 else (1, i - 3)
        x = col * W // 2 + (W // 2 if col else 0)
        # etichette sotto ogni sfera nella meta' DOPO
        cx = W + (W * 0.25 if i % 2 == 0 else W * 0.75)
        cy = 46 + H * (0.16 + 0.30 * (i // 2)) + 112
        d.text((cx - 40, cy), lab, fill=(230, 225, 255))
    sheet.save(os.path.join(HERE, "prima-dopo.png"))

    # video luce rotante 2s, 24 frame nativi 12fps -> 24fps duplicazione dichiarata
    frames_dir = os.path.join(HERE, "_frames")
    os.makedirs(frames_dir, exist_ok=True)
    for i in range(24):
        fr = render(mats, names, 0.6 + i / 24 * 2.4, use_maps=True)
        Image.fromarray((fr * 255).astype(np.uint8)).save(
            os.path.join(frames_dir, f"f{i:03d}.png"))
    subprocess.run(["ffmpeg", "-y", "-framerate", "12", "-i",
                    os.path.join(frames_dir, "f%03d.png"),
                    "-vf", "fps=24,format=yuv420p", "-c:v", "libx264",
                    "-crf", "20", os.path.join(HERE, "proof-2s.mp4")],
                   check=True, capture_output=True)
    for f in os.listdir(frames_dir):
        os.remove(os.path.join(frames_dir, f))
    os.rmdir(frames_dir)

    seam_max = max(e["seam_ratio"] for e in manifest.values())
    gate = {
        "materiali": names,
        "mappe_per_materiale": 6,
        "dimensione_mappe": "256x256 tileable",
        "seam_ratio_max": round(seam_max, 3),
        "prima": mb, "dopo": ma, "benchmark_mecha_cat": BENCH, "soglie_monitor": SOGLIE,
        "pixel_pass_soglie_monitor": all(ma[k] >= SOGLIE[k] for k in SOGLIE),
        "pixel_pass_benchmark_pieno": all(ma[k] >= BENCH[k] for k in BENCH),
        "monitor_film3d": "FAIL (lookdev sfere, non corpi sculpt/strand in scena)",
        "video": "2.0s 540x960, 24 frame nativi 12fps, output 24fps duplicazione dichiarata",
    }
    with open(os.path.join(HERE, "gate.json"), "w") as f:
        json.dump(gate, f, indent=1, ensure_ascii=False)
    print(json.dumps(gate, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
