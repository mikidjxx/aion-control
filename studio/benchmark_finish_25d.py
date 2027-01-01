"""Benchmark finish AION (tratti reference "deve fare tipo queste").

Tratti tecnici tradotti in strumenti originali del motore, senza copiare
personaggi/IP del reference: mani con dita articolate che recitano
(esitazione, indicare, premere), materiali definiti pietra/sabbia/tessuto,
portale vortice VFX, rack focus, push-in tenuto, particelle di contatto.
Tutto procedurale Livello 2+, zero spese, riusabile da ogni episodio.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
from quality_finish_25d import INK, lerp

HAND_POSES = ["reach", "hesitate", "point", "press", "wave", "thumbs",
              "open", "fist"]
MATERIALS = ["stone", "sand", "fabric", "metal"]
_CACHE = {}

_SKIN = {"criceto": (255, 205, 150), "astronauta": (245, 248, 255),
         "aion": (150, 200, 235), "alieno": (150, 235, 170)}


def _finger(d, x, y, angle, length, width, curl, skin, ink_w):
    """Dito articolato: 3 falangi con nocche, unghia e ombra morbida."""
    pts = [(x, y)]
    a = angle
    seg = length / 3.0
    for i in range(3):
        a += curl * (0.55 + 0.3 * i)
        pts.append((pts[-1][0] + math.sin(a) * seg,
                    pts[-1][1] - math.cos(a) * seg))
    for i in range(3):
        w = width * (1.0 - 0.16 * i)
        d.line([pts[i], pts[i + 1]], fill=INK, width=int(w * 1.45))
        d.line([pts[i], pts[i + 1]],
               fill=lerp(skin, (255, 240, 220), 0.12 * i), width=int(w))
        kx, ky = pts[i + 1]
        d.ellipse([kx - w * 0.3, ky - w * 0.3, kx + w * 0.3,
                   ky + w * 0.3], fill=lerp(skin, (230, 160, 130), 0.18))
    tx, ty = pts[-1]
    d.ellipse([tx - width * 0.34, ty - width * 0.5, tx + width * 0.34,
               ty + width * 0.1], fill=(255, 238, 228), outline=INK,
              width=max(2, ink_w - 2))
    return pts[-1]


def hand_pose(pose="reach", size=260, owner="criceto", phase=0.0):
    """Mano recitante con dita articolate. phase 0..1 anima il gesto.

    reach: dita tese verso l'obiettivo; hesitate: tremolio + dita che si
    arricciano a meta' (esitazione ECU pulsante); point: indice teso;
    press: indice che scende; wave: palmo aperto oscillante; thumbs: ok.
    """
    key = ("hand", pose, size, owner, round(phase, 2))
    if key in _CACHE:
        return _CACHE[key]
    if len(_CACHE) > 600:
        _CACHE.clear()
    s = size * 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    skin = _SKIN.get(owner, (255, 215, 180))
    ink_w = max(3, int(s * 0.02))
    cx, cy = s * 0.5, s * 0.62
    tremble = math.sin(phase * math.pi * 14) * s * 0.012 \
        if pose == "hesitate" else 0.0
    cx += tremble
    # polso + palmo con gradiente/ombra
    d.rounded_rectangle([cx - s * 0.13, cy + s * 0.1, cx + s * 0.13,
                         cy + s * 0.42], int(s * 0.07),
                        fill=lerp(skin, (210, 150, 115), 0.3), outline=INK,
                        width=ink_w)
    palm = [cx - s * 0.19, cy - s * 0.16, cx + s * 0.19, cy + s * 0.2]
    d.ellipse(palm, fill=skin, outline=INK, width=ink_w)
    d.ellipse([palm[0] + s * 0.05, palm[1] + s * 0.04,
               palm[0] + s * 0.2, palm[1] + s * 0.18],
              fill=(255, 255, 255, 80))
    # linee del palmo
    d.arc([cx - s * 0.13, cy - s * 0.05, cx + s * 0.1, cy + s * 0.14],
          20, 160, fill=lerp(skin, (190, 120, 90), 0.6), width=ink_w)
    curls = {
        "reach": [0.12, 0.06, 0.1, 0.2], "open": [0.05] * 4,
        "wave": [0.08, 0.04, 0.06, 0.12],
        "hesitate": [0.55 + 0.3 * phase, 0.45 + 0.35 * phase,
                     0.6 + 0.3 * phase, 0.8],
        "point": [0.05, 1.15, 1.3, 1.45],
        "press": [0.25 + 0.5 * phase, 1.1, 1.25, 1.4],
        "thumbs": [1.2, 1.3, 1.4, 1.5], "fist": [1.35] * 4,
    }[pose]
    spread = 0.34 if pose in ("open", "wave") else 0.26
    for i in range(4):
        fx = cx + (i - 1.5) * s * 0.105
        fy = cy - s * 0.13 + abs(i - 1.5) * s * 0.018
        ang = (i - 1.5) * spread
        ln = s * (0.34 - abs(i - 1.5) * 0.035)
        if pose == "press" and i == 0:
            ln *= 1.0 - 0.22 * phase
        _finger(d, fx, fy, ang, ln, s * 0.09, curls[i], skin, ink_w)
    # pollice laterale articolato
    thumb_curl = 0.25 if pose in ("open", "wave", "reach", "hesitate") \
        else 0.9
    if pose == "thumbs":
        _finger(d, cx - s * 0.16, cy + s * 0.02, -0.35, s * 0.34,
                s * 0.085, 0.08, skin, ink_w)
    else:
        _finger(d, cx - s * 0.17, cy + s * 0.06, -0.95, s * 0.26,
                s * 0.08, thumb_curl, skin, ink_w)
    out = img.resize((size, size), Image.LANCZOS)
    out = qf.rim_light(qf.brush_texture(out, seed=31, strength=8), width=4)
    _CACHE[key] = out
    return out


# --------------------------------------------------------------- materiali
def material_texture(kind="stone", w=720, h=420, seed=0,
                     base=(168, 150, 190)):
    """Texture materiale definita: pietra sfaccettata, sabbia, tessuto."""
    key = ("mat", kind, w, h, seed, base)
    if key in _CACHE:
        return _CACHE[key].copy()
    rng = np.random.default_rng(seed * 733 + len(kind))
    img = Image.new("RGBA", (w, h), base + (255,))
    d = ImageDraw.Draw(img, "RGBA")
    dark = lerp(base, (40, 30, 70), 0.45)
    light = lerp(base, (255, 250, 240), 0.45)
    if kind == "stone":
        for _ in range(46):  # faccette poligonali con luce per faccia
            x, y = rng.random() * w, rng.random() * h
            r = rng.uniform(38, 120)
            n = int(rng.integers(5, 8))
            pts = [(x + math.cos(a) * r * rng.uniform(0.6, 1.1),
                    y + math.sin(a) * r * 0.7 * rng.uniform(0.6, 1.1))
                   for a in np.linspace(0, 2 * math.pi, n, endpoint=False)]
            tone = lerp(base, light if rng.random() > 0.5 else dark,
                        float(rng.uniform(0.1, 0.5)))
            d.polygon(pts, fill=tone + (255,), outline=dark + (170,))
        for _ in range(26):  # crepe ramificate
            x, y = rng.random() * w, rng.random() * h
            for _ in range(5):
                nx, ny = x + rng.uniform(-46, 46), y + rng.uniform(8, 42)
                d.line([x, y, nx, ny], fill=dark + (200,), width=3)
                x, y = nx, ny
        for _ in range(900):  # grana minerale
            x, y = rng.random() * w, rng.random() * h
            c = light if rng.random() > 0.5 else dark
            d.ellipse([x, y, x + 3, y + 3], fill=c + (150,))
    elif kind == "sand":
        for band in range(9):  # dune ondulate con cresta luminosa
            y0 = h * band / 9
            pts = [(x, y0 + math.sin(x / 130 + band * 1.7 + seed) * 16)
                   for x in range(0, w + 1, 16)]
            d.line(pts, fill=dark + (120,), width=7)
            d.line([(x, y - 5) for x, y in pts], fill=light + (190,),
                   width=4)
        for _ in range(2600):  # granelli
            x, y = rng.random() * w, rng.random() * h
            c = [(255, 240, 200), (230, 190, 130), (190, 145, 95)][
                int(rng.integers(0, 3))]
            r = rng.uniform(1, 3.4)
            d.ellipse([x - r, y - r, x + r, y + r], fill=c + (210,))
    elif kind == "fabric":
        step = 9  # trama ordito/trama
        for x in range(0, w, step):
            d.line([x, 0, x, h], fill=dark + (70,), width=3)
        for y in range(0, h, step):
            d.line([0, y, w, y], fill=light + (60,), width=3)
        for i in range(6):  # pieghe morbide
            x = w * (i + 0.5) / 6
            d.line([x, 0, x + math.sin(seed + i) * 30, h],
                   fill=dark + (110,), width=16)
            d.line([x + 14, 0, x + 14 + math.sin(seed + i) * 30, h],
                   fill=light + (110,), width=9)
        for x in range(18, w, 44):  # cuciture
            d.line([x, 12, x + 22, 12], fill=(255, 255, 255, 220), width=4)
            d.line([x, h - 14, x + 22, h - 14],
                   fill=(255, 255, 255, 220), width=4)
    else:  # metal
        for y in range(0, h, 4):
            tone = lerp(base, light, 0.5 + 0.5 * math.sin(y / 26 + seed))
            d.line([0, y, w, y], fill=tone + (255,), width=4)
        for _ in range(60):
            x, y = rng.random() * w, rng.random() * h
            d.line([x, y, x + rng.uniform(30, 130), y],
                   fill=(255, 255, 255, 130), width=2)
        for x in range(30, w, 90):
            for y in (26, h - 26):
                d.ellipse([x - 8, y - 8, x + 8, y + 8], fill=dark + (255,),
                          outline=light + (255,), width=3)
    img = qf.brush_texture(img, seed=seed + 3, strength=9)
    _CACHE[key] = img
    return img.copy()


def overlay_material(img, kind, alpha=0.35, seed=0, base=(168, 150, 190)):
    """Applica il materiale sopra una plate esistente (superficie definita)."""
    tex = material_texture(kind, img.size[0], img.size[1], seed, base)
    return Image.blend(img.convert("RGBA"), tex, alpha)


# ------------------------------------------------------------------- VFX
def portal_vortex(size=520, t=0.0, colors=((38, 198, 255), (255, 92, 168),
                                             (255, 220, 90))):
    """Portale vortice: bracci a spirale, anello glow, particelle orbitanti."""
    s = size
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    glow = qf.radial_glow(s, colors[0], alpha=120)
    img.alpha_composite(glow, (0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx = cy = s / 2
    for arm in range(3):
        col = colors[arm % len(colors)]
        pts = []
        for i in range(90):
            u = i / 89
            a = t * 3.2 + arm * 2.1 + u * 5.6
            r = s * (0.05 + 0.42 * u)
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r * 0.92))
        for i in range(len(pts) - 1):
            wdt = max(2, int(s * 0.035 * (1 - i / len(pts)) + 2))
            d.line([pts[i], pts[i + 1]], fill=col + (235,), width=wdt)
    for ring, col in [(0.47, colors[0]), (0.42, colors[1])]:
        r = s * ring
        d.ellipse([cx - r, cy - r * 0.92, cx + r, cy + r * 0.92],
                  outline=col + (240,), width=max(3, int(s * 0.016)))
    rng = np.random.default_rng(7)
    for i in range(70):
        a = t * (2 + rng.random() * 2) + rng.random() * 6.28
        r = s * rng.uniform(0.18, 0.5)
        x, y = cx + math.cos(a) * r, cy + math.sin(a) * r * 0.92
        rr = rng.uniform(2, 6)
        d.ellipse([x - rr, y - rr, x + rr, y + rr],
                  fill=colors[i % len(colors)] + (230,))
    d.ellipse([cx - s * 0.07, cy - s * 0.07, cx + s * 0.07, cy + s * 0.07],
              fill=(255, 255, 255, 245))
    return img.filter(ImageFilter.GaussianBlur(0.6))


def contact_burst(size=360, t=0.0, color=(255, 226, 170), seed=0):
    """Particelle di contatto: polvere/sabbia che schizza all'atterraggio."""
    img = Image.new("RGBA", (size, size // 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(seed * 31 + 5)
    cx, cy = size / 2, size * 0.42
    for i in range(64):
        a = rng.uniform(math.pi * 1.05, math.pi * 1.95)
        sp = rng.uniform(0.25, 1.0)
        x = cx + math.cos(a) * sp * size * 0.46 * min(1, t * 2.2)
        y = cy + math.sin(a) * sp * size * 0.3 * min(1, t * 2.2) \
            + t * t * size * 0.16
        r = rng.uniform(2, 7) * (1 - t * 0.4)
        d.ellipse([x - r, y - r, x + r, y + r],
                  fill=color + (int(230 * max(0, 1 - t)),))
    return img


# ----------------------------------------------------------------- camera
def rack_focus(img, focus=(0.5, 0.5), radius=0.34, blur=7):
    """Rack focus: nitido attorno al punto fuoco, sfocato fuori (DOF)."""
    w, h = img.size
    blurred = img.filter(ImageFilter.GaussianBlur(blur))
    yy, xx = np.mgrid[0:h, 0:w]
    dist = np.sqrt(((xx / w - focus[0]) * 1.4) ** 2
                   + ((yy / h - focus[1])) ** 2)
    mask = np.clip((dist - radius) / 0.22, 0, 1)
    mask = (mask * mask * (3 - 2 * mask) * 255).astype(np.uint8)
    return Image.composite(blurred, img, Image.fromarray(mask))


def held_push_in(img, u, focal=(0.5, 0.5), zoom_from=1.0, zoom_to=1.8):
    """Push-in tenuto: zoom lento smoothstep verso il focale, senza tagli."""
    w, h = img.size
    u = max(0.0, min(1.0, u))
    u = u * u * (3 - 2 * u)
    zoom = zoom_from + (zoom_to - zoom_from) * u
    cw, ch = int(w / zoom), int(h / zoom)
    fx, fy = focal[0] * w, focal[1] * h
    x0 = int(min(max(fx - cw / 2, 0), w - cw))
    y0 = int(min(max(fy - ch / 2, 0), h - ch))
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h),
                                                        Image.BILINEAR)


def qa():
    checks = dict(
        hand_poses={p: hand_pose(p, 160).split()[3].getbbox() is not None
                    for p in HAND_POSES},
        materials={m: material_texture(m, 240, 160).size == (240, 160)
                   for m in MATERIALS},
        portal=portal_vortex(240, 0.4).split()[3].getbbox() is not None,
        rack_focus=rack_focus(Image.new("RGBA", (180, 320), (90, 60, 160, 255)),
                              ).size == (180, 320),
        push_in=held_push_in(Image.new("RGBA", (180, 320), (90, 60, 160, 255)),
                             0.5).size == (180, 320),
    )
    checks["ok"] = bool(all(checks["hand_poses"].values())
                        and all(checks["materials"].values())
                        and checks["portal"] and checks["rack_focus"]
                        and checks["push_in"])
    return checks


if __name__ == "__main__":
    import json
    print(json.dumps(qa(), indent=1))
