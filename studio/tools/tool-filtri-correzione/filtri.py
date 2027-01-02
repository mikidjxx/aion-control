#!/usr/bin/env python3
"""AION tool filtri/correzione colore — 3 tool gratuiti, licenze commerciali.

1. FFmpeg filter chain (LGPL/GPL, uso commerciale consentito con obblighi
   di licenza sulla distribuzione del binario): eq, vibrance, colorbalance,
   curves, colortemperature, hqdn3d, unsharp, vignette, lut3d.
2. OpenCV 4.10 (Apache-2.0): white-balance gray-world, CLAHE su canale L,
   gamma, denoise bilaterale, unsharp mask.
3. Pillow (HPND, commerciale libero): LUT 3D .cube originale AION +
   ImageEnhance colore/contrasto/nitidezza.

Nessuno spend, nessuna carta, nessun servizio esterno. CPU leggera.
"""
import sys, subprocess
sys.path.insert(0, "/home/hatch/workspace/aion-tool-install/vendor")
import numpy as np
import cv2
from PIL import Image, ImageEnhance, ImageFilter

# ---------- Tool 1: FFmpeg ----------
PRESET_FFMPEG = {
    # preset cartoon film-3D: colori vivi, ombre calde, dettaglio, vignetta leggera
    "aion_film": ("hqdn3d=1.2:1.2:4:4,eq=contrast=1.12:brightness=0.015:saturation=1.28:gamma=0.98,"
                  "vibrance=intensity=0.35,colorbalance=rs=0.06:gs=0.01:bs=-0.05:rh=0.04:bh=-0.03,"
                  "curves=master='0/0.03 0.25/0.23 0.75/0.79 1/0.99',unsharp=5:5:0.55:5:5:0.0,vignette=PI/5.2"),
    "arena_calda": ("eq=contrast=1.10:saturation=1.20,colortemperature=temperature=5200,"
                    "colorbalance=rs=0.08:bs=-0.07,unsharp=5:5:0.5,vignette=PI/5"),
    "notte_fredda": ("eq=contrast=1.14:saturation=1.10:brightness=-0.02,colortemperature=temperature=7800,"
                     "colorbalance=bs=0.08:rs=-0.04,hqdn3d=1.5:1.5:5:5,vignette=PI/4.6"),
    "cartoon_vivido": ("eq=contrast=1.08:saturation=1.45,vibrance=intensity=0.5,"
                       "unsharp=5:5:0.7,vignette=PI/6"),
}

def ffmpeg_chain(preset="aion_film", lut_cube=None):
    chain = PRESET_FFMPEG[preset]
    if lut_cube:
        chain = f"lut3d=file='{lut_cube}':interp=tetrahedral," + chain
    return chain

def applica_video_ffmpeg(inp, out, preset="aion_film", lut_cube=None):
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", inp,
           "-vf", ffmpeg_chain(preset, lut_cube),
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-c:a", "copy", out]
    subprocess.run(cmd, check=True)
    return out

# ---------- Tool 2: OpenCV correzione immagine ----------
def correzione_opencv(rgb, clahe_clip=1.4, gamma=0.97, wb_strength=0.30):
    """rgb uint8 HxWx3 -> corretto: WB gray-world parziale, CLAHE L, gamma,
    denoise bilaterale leggero, unsharp. Identita' preservata (no hue shift)."""
    img = rgb.astype(np.float32)
    # white balance gray-world parziale (non distrugge palette arena)
    means = img.reshape(-1, 3).mean(axis=0)
    gray = means.mean()
    gains = 1.0 + wb_strength * (gray / np.maximum(means, 1e-6) - 1.0)
    img = np.clip(img * gains, 0, 255).astype(np.uint8)
    # CLAHE solo luminosita' Lab
    lab = cv2.cvtColor(img, cv2.COLOR_RGB2LAB)
    l, a, b = cv2.split(lab)
    l = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(8, 8)).apply(l)
    img = cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2RGB)
    # gamma
    lut = np.array([min(255, int(255 * (i / 255.0) ** gamma)) for i in range(256)], np.uint8)
    img = lut[img]
    # denoise + unsharp
    smooth = cv2.bilateralFilter(img, 5, 28, 28)
    blur = cv2.GaussianBlur(smooth, (0, 0), 2.0)
    img = cv2.addWeighted(smooth, 1.30, blur, -0.30, 0)
    return np.clip(img, 0, 255).astype(np.uint8)

# ---------- Tool 3: Pillow LUT .cube originale + enhance ----------
def genera_lut_cube(path, size=17):
    """LUT AION originale: S-curve morbida, ombre calde, alte luci oro,
    neri sollevati 0.03, saturazione +18% protetta sulle alte luci."""
    lines = [f'TITLE "AION film look"', f"LUT_3D_SIZE {size}", "DOMAIN_MIN 0 0 0", "DOMAIN_MAX 1 1 1"]
    for bi in range(size):
        for gi in range(size):
            for ri in range(size):
                r, g, b = ri / (size - 1), gi / (size - 1), bi / (size - 1)
                # S-curve + lift
                def scurve(x): return 0.03 + 0.96 * (x + 0.14 * np.sin((x - 0.5) * np.pi))
                r, g, b = scurve(r), scurve(g), scurve(b)
                # saturazione
                lum = 0.2126 * r + 0.7152 * g + 0.0722 * b
                sat = 1.18
                r, g, b = lum + (r - lum) * sat, lum + (g - lum) * sat, lum + (b - lum) * sat
                # ombre calde / alte luci oro (split tone leggero, via ciano)
                shadow = max(0.0, 1.0 - lum * 2.2); high = max(0.0, lum * 2.2 - 1.2)
                r += 0.028 * shadow + 0.030 * high
                b -= 0.030 * shadow + 0.026 * high
                g += 0.006 * high
                lines.append(f"{np.clip(r,0,1):.6f} {np.clip(g,0,1):.6f} {np.clip(b,0,1):.6f}")
    open(path, "w").write("\n".join(lines) + "\n")
    return path

def enhance_pillow(im, colore=1.18, contrasto=1.04, nitidezza=1.15):
    im = ImageEnhance.Color(im).enhance(colore)
    im = ImageEnhance.Contrast(im).enhance(contrasto)
    im = im.filter(ImageFilter.UnsharpMask(radius=2, percent=85, threshold=2))
    return ImageEnhance.Sharpness(im).enhance(nitidezza)

def metriche(rgb):
    f = rgb.astype(np.float32) / 255.0
    hsv = cv2.cvtColor(rgb, cv2.COLOR_RGB2HSV).astype(np.float32)
    gray = cv2.cvtColor(rgb, cv2.COLOR_RGB2GRAY).astype(np.float32) / 255.0
    gx = np.abs(np.diff(gray, axis=1)).mean(); gy = np.abs(np.diff(gray, axis=0)).mean()
    return {
        "saturazione": round(float(hsv[..., 1].mean() / 255.0), 4),
        "contrasto_std": round(float(gray.std()), 4),
        "luminanza_media": round(float(gray.mean()), 4),
        "dettaglio_gradiente": round(float((gx + gy) / 2), 4),
        "clipping_pct": round(float(((f <= 0.004) | (f >= 0.996)).mean() * 100), 2),
        "clipping_alte_pct": round(float((f >= 0.996).mean() * 100), 2),
    }
