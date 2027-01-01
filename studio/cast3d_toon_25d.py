"""Cast 3D toon ibrido: sprite Blender Cycles (cast3d_blender.py) +
compositing toon 2.5D (outline inchiostro dall'alpha, rim azzurra,
saturazione, subsurface approssimato, ombra di contatto). Il render 3D
vero porta volume/materiali/luci; il finish dipinto unifica col Livello 2+.
Sprite in ~/workspace/aion-cast3d-library (fuori repo), fallback painted cast
se mancano (motore non si ferma mai).
"""
from __future__ import annotations
import os
import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

import spring_sim_25d as spring

LIB = os.path.expanduser("~/workspace/aion-cast3d-library")
CAST3D = ["astronauta", "criceto", "alieno", "robotino", "aion", "carota"]
POSES3D = ["wave", "run", "wow", "dance"]
_CACHE = {}


def available():
    return {n: [p for p in POSES3D
                if os.path.exists(os.path.join(LIB, f"{n}_{p}.png"))]
            for n in CAST3D}


def _toon_finish(img):
    """Outline inchiostro variabile + rim + saturazione + subsurface."""
    alpha = img.split()[3]
    # outline: dilata alpha, sottrai originale
    dil = alpha.filter(ImageFilter.MaxFilter(9))
    outline = Image.new("RGBA", img.size, (28, 22, 48, 255))
    outline.putalpha(Image.fromarray(
        np.clip(np.asarray(dil, int) - np.asarray(alpha, int), 0, 255)
        .astype("uint8")))
    canvas = Image.new("RGBA", img.size, (0, 0, 0, 0))
    canvas.alpha_composite(outline)
    body = ImageEnhance.Color(img).enhance(1.22)
    body = ImageEnhance.Contrast(body).enhance(1.05)
    body = spring.subsurface_glow(body, strength=0.22, blur=7)
    canvas.alpha_composite(body)
    # rim azzurra sul lato destro del bordo
    rim_mask = np.clip(np.asarray(alpha.filter(ImageFilter.MaxFilter(5)), int)
                       - np.asarray(alpha, int), 0, 255).astype("uint8")
    rim = Image.new("RGBA", img.size, (140, 230, 255, 0))
    rim_arr = np.zeros((img.size[1], img.size[0], 4), "uint8")
    rim_arr[..., 0], rim_arr[..., 1], rim_arr[..., 2] = 140, 230, 255
    rim_arr[..., 3] = (rim_mask * 0.75).astype("uint8")
    rim = Image.fromarray(rim_arr, "RGBA")
    canvas.alpha_composite(rim)
    return canvas


def sprite3d(name, pose="wave", height=520):
    """Sprite cast 3D toon ritagliato, alto `height` px. None se manca."""
    key = (name, pose, height)
    if key in _CACHE:
        return _CACHE[key]
    path = os.path.join(LIB, f"{name}_{pose}.png")
    if not os.path.exists(path):
        return None
    img = Image.open(path).convert("RGBA")
    bbox = img.split()[3].getbbox()
    if bbox:
        pad = 14
        bbox = (max(0, bbox[0] - pad), max(0, bbox[1] - pad),
                min(img.size[0], bbox[2] + pad),
                min(img.size[1], bbox[3] + pad))
        img = img.crop(bbox)
    img = _toon_finish(img)
    w = max(2, int(img.size[0] * height / img.size[1]))
    img = img.resize((w, height), Image.LANCZOS)
    _CACHE[key] = img
    return img


def cast3d_sheet(path, cell_h=380):
    """Foglio cast 3D: 6 personaggi x pose disponibili su fondo notte."""
    cols = len(POSES3D)
    sheet = Image.new("RGB", (cols * 300, len(CAST3D) * cell_h), (34, 26, 84))
    d = ImageDraw.Draw(sheet)
    for r, name in enumerate(CAST3D):
        for c, pose in enumerate(POSES3D):
            spr = sprite3d(name, pose, height=cell_h - 36)
            if spr is None:
                continue
            x = c * 300 + (300 - spr.size[0]) // 2
            sheet.paste(spr, (x, r * cell_h + 8), spr)
        d.text((12, r * cell_h + cell_h - 28), name.upper(),
               fill=(255, 240, 200))
    sheet.save(path)
    return path


def qa():
    av = available()
    total = sum(len(v) for v in av.values())
    spr = sprite3d("criceto", "wave", height=300)
    return dict(ok=bool(total >= 6 and spr is not None
                        and spr.split()[3].getbbox()),
                sprites=total, per_char=av)
