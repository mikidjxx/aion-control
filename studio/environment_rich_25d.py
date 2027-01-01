"""Ambiente ricco multi-piano riusabile (salto qualita' post-Ep5).

Ep5: cielo piatto + colline blob + pista. Qui: profondita' reale con
parallasse a 5 piani, prospettiva atmosferica (piani lontani velati),
materiali definiti (roccia sfaccettata a 3 toni cel, cristallo con
faccette e glow, metallo con rivetti e luci pratiche), foreground che
incornicia sfocato, raggi di luce, nebulosa, pianeta con anelli + luna.
Ogni layer e' pre-renderizzato una volta e ricomposto con offset di
parallasse: costo per frame basso, riusabile per ogni pianeta ORBIT.
"""
from __future__ import annotations
import json, math, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

INK = (24, 16, 46)


def _lerp_c(a, b, u):
    return tuple(int(a[i] + (b[i] - a[i]) * u) for i in range(3))


def sky_layer(W, H, deep=(34, 22, 92), horizon=(24, 120, 150), seed=7):
    """Gradiente verticale + nebulosa a blob morbidi + stelle 2 profondita'."""
    img = Image.new("RGB", (W, H), deep)
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):
        u = y / H
        c = _lerp_c(deep, horizon, u ** 1.6 * 0.85)
        d.line([(0, y), (W, y)], fill=c)
    neb = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    nd = ImageDraw.Draw(neb)
    rng = np.random.default_rng(seed)
    for (cx, cy, r, col) in [(0.18, 0.2, 0.42, (255, 92, 168, 46)),
                             (0.85, 0.38, 0.38, (255, 140, 60, 40)),
                             (0.55, 0.72, 0.45, (64, 196, 255, 36)),
                             (0.1, 0.85, 0.34, (124, 77, 255, 44))]:
        nd.ellipse([W * (cx - r), H * (cy - r * 0.7), W * (cx + r), H * (cy + r * 0.7)], fill=col)
    img = Image.alpha_composite(img.convert("RGBA"),
                                neb.filter(ImageFilter.GaussianBlur(46))).convert("RGB")
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(190):  # stelle: piccole fredde + poche grandi con croce
        x, y = rng.random() * W, rng.random() * H
        r = 0.7 + rng.random() ** 2 * 2.2
        warm = rng.random() < 0.25
        col = (255, 226, 170) if warm else (205, 230, 255)
        a = int(120 + rng.random() * 135)
        d.ellipse([x - r, y - r, x + r, y + r], fill=col + (a,))
        if r > 2.3:
            d.line([x - r * 3.2, y, x + r * 3.2, y], fill=col + (70,), width=1)
            d.line([x, y - r * 3.2, x, y + r * 3.2], fill=col + (70,), width=1)
    return img


def planet_layer(W, H):
    """Pianeta con anelli sfaccettato + luna piccola, su trasparente."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    px, py, pr = W * 0.87, H * 0.4, 56
    # anello dietro
    d.ellipse([px - pr * 1.85, py - pr * 0.34, px + pr * 1.85, py + pr * 0.34],
              outline=(255, 205, 90, 200), width=13)
    d.ellipse([px - pr * 1.6, py - pr * 0.27, px + pr * 1.6, py + pr * 0.27],
              outline=(255, 150, 90, 150), width=6)
    # corpo: bande cel + terminatore
    d.ellipse([px - pr, py - pr, px + pr, py + pr], fill=(255, 138, 178, 255), outline=INK + (255,), width=4)
    for i, (yy, col) in enumerate([(-0.55, (255, 178, 205)), (-0.2, (255, 110, 165)),
                                   (0.18, (255, 196, 150)), (0.52, (240, 100, 160))]):
        d.chord([px - pr, py - pr, px + pr, py + pr], 0, 180, fill=col + (255,))
        d.rectangle([px - pr, py + yy * pr, px + pr, py + (yy + 0.16) * pr], fill=col + (0,))
    # bande ritagliate sul cerchio
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).ellipse([px - pr, py - pr, px + pr, py + pr], fill=255)
    bands = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = ImageDraw.Draw(bands)
    for yy, col in [(-0.62, (255, 190, 215)), (-0.28, (255, 105, 160)),
                    (0.08, (255, 205, 160)), (0.42, (238, 95, 158)), (0.72, (255, 170, 200))]:
        bd.rectangle([px - pr, py + yy * pr, px + pr, py + (yy + 0.17) * pr], fill=col + (255,))
    img.paste(Image.composite(bands, Image.new("RGBA", (W, H), (0, 0, 0, 0)), mask), (0, 0), mask)
    d = ImageDraw.Draw(img, "RGBA")
    d.pieslice([px - pr, py - pr, px + pr, py + pr], 35, 165, fill=(120, 40, 110, 110))  # ombra
    d.arc([px - pr, py - pr, px + pr, py + pr], 195, 320, fill=(255, 255, 255, 220), width=5)  # rim
    d.ellipse([px - pr, py - pr, px + pr, py + pr], outline=INK + (255,), width=4)
    # anello davanti (meta' bassa)
    d.arc([px - pr * 1.85, py - pr * 0.34, px + pr * 1.85, py + pr * 0.34], 8, 172,
          fill=(255, 214, 110, 235), width=13)
    d.arc([px - pr * 1.6, py - pr * 0.27, px + pr * 1.6, py + pr * 0.27], 8, 172,
          fill=(255, 160, 100, 200), width=6)
    # luna con crateri
    mx, my, mr = W * 0.1, H * 0.63, 28
    d.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=(198, 225, 245, 255), outline=INK + (255,), width=3)
    d.pieslice([mx - mr, my - mr, mx + mr, my + mr], 30, 160, fill=(140, 175, 215, 255))
    for (ox, oy, r) in [(-0.3, -0.2, 0.22), (0.25, 0.3, 0.16), (0.1, -0.45, 0.12)]:
        d.ellipse([mx + ox * mr - r * mr, my + oy * mr - r * mr,
                   mx + ox * mr + r * mr, my + oy * mr + r * mr],
                  fill=(150, 185, 220, 255), outline=(110, 145, 190, 255), width=2)
    return img


def rock_island(d, cx, cy, w, h, seed=0, flip=False, haze=0.0,
                rock=(130, 114, 192), top=(99, 102, 241), crystal=(255, 140, 60),
                moss=(64, 230, 190), metal=False, crystals=3):
    """Isola rocciosa: plateau, ventre sfaccettato 3 toni, crepe, cristalli,
    muschio luminoso sul bordo, eventuale piattaforma metallica con luci.
    flip=True: isola a soffitto (plateau sotto). haze: velo atmosferico 0..1."""
    rng = np.random.default_rng(seed)
    sgn = -1 if flip else 1
    def P(x, y):  # y locale: 0 plateau, positivo verso il ventre
        return (cx + x, cy + sgn * y)
    def C(col, a=255):
        fog = (86, 110, 190)
        return _lerp_c(col, fog, haze) + (a,)
    dark = _lerp_c(rock, (20, 14, 50), 0.34)
    mid = rock
    lite = _lerp_c(rock, (255, 255, 255), 0.28)
    # ventre: poligono a punta con jitter
    pts = []
    n = 9
    for i in range(n + 1):
        u = i / n
        x = -w / 2 + u * w
        depth = h * math.sin(math.pi * (0.12 + 0.76 * u)) ** 0.8
        pts.append(P(x + rng.normal(0, w * 0.012), depth * (0.85 + rng.random() * 0.3)))
    tip = P(rng.normal(0, w * 0.05), h * 1.12)
    body = [P(-w / 2, 0)] + pts[1:-1] + [P(w / 2, 0), tip]
    d.polygon(body, fill=C(mid), outline=C(INK) if haze < 0.5 else C(mid))
    # faccette: triangoli dal bordo al ventre, toni alternati
    for i in range(len(pts) - 1):
        col = [dark, lite, mid, dark, lite][i % 5]
        d.polygon([pts[i], pts[i + 1], tip], fill=C(col, 235))
    # crepe
    for _ in range(4):
        x0 = rng.uniform(-w * 0.38, w * 0.38); y0 = rng.uniform(h * 0.1, h * 0.4)
        x1, y1 = x0 + rng.normal(0, 14), y0 + h * rng.uniform(0.2, 0.45)
        d.line([P(x0, y0), P((x0 + x1) / 2 + rng.normal(0, 8), (y0 + y1) / 2), P(x1, y1)],
               fill=C(dark, 200), width=2)
    # plateau: superficie definita con bordo luce + macchie
    band = 15 * sgn
    d.ellipse([cx - w * 0.48, cy - 20 + band, cx + w * 0.48, cy + 20 + band],
              fill=C(_lerp_c(top, (16, 12, 52), 0.45)))
    d.ellipse([cx - w * 0.48, cy - 20, cx + w * 0.48, cy + 20], fill=C(top),
              outline=C(INK) if haze < 0.5 else C(top), width=3)
    d.ellipse([cx - w * 0.36, cy - 17, cx + w * 0.3, cy + 13], fill=C(_lerp_c(top, (255, 255, 255), 0.22), 220))
    for _ in range(7):  # sassi sul plateau
        x = rng.uniform(-w * 0.42, w * 0.42); r = rng.uniform(3, 8)
        d.ellipse([cx + x - r, cy - r * 0.6 - 2, cx + x + r, cy + r * 0.6 - 2], fill=C(lite), outline=C(INK), width=1)
    # muschio luminoso sul bordo
    for i in range(11):
        x = -w / 2 + (i + rng.random() * 0.6) * w / 11
        r = rng.uniform(4, 9)
        d.ellipse([cx + x - r, cy + sgn * 8 - r * 0.6, cx + x + r, cy + sgn * 8 + r * 0.6], fill=C(moss, 210))
    # cristalli sfaccettati con glow
    for i in range(crystals):
        x = rng.uniform(-w * 0.4, w * 0.4)
        ch = rng.uniform(h * 0.3, h * 0.62); cw = ch * 0.46
        lean = rng.uniform(-0.25, 0.25)
        base_y = -4
        tip_c = P(x + lean * ch, base_y - ch)
        left = P(x - cw / 2, base_y); right = P(x + cw / 2, base_y)
        midp = P(x + lean * ch * 0.4, base_y - ch * 0.45)
        d.polygon([left, tip_c, midp], fill=C(_lerp_c(crystal, (255, 255, 255), 0.35)))
        d.polygon([right, tip_c, midp], fill=C(_lerp_c(crystal, (90, 20, 60), 0.3)))
        d.line([left, tip_c, right], fill=C(INK), width=2)
    if metal:  # piattaforma metallica: piastra, rivetti, striscia luci
        mw, mh = w * 0.52, 20
        x0, y0 = cx - mw / 2, cy - mh if sgn > 0 else cy
        d.rounded_rectangle([x0, y0, x0 + mw, y0 + mh], 6, fill=C((150, 175, 205)),
                            outline=C(INK), width=3)
        d.rectangle([x0 + 4, y0 + 3, x0 + mw - 4, y0 + 8], fill=C((215, 235, 250), 230))
        for i in range(6):
            rx = x0 + 12 + i * (mw - 24) / 5
            d.ellipse([rx - 3, y0 + mh - 8, rx + 3, y0 + mh - 2], fill=C((70, 90, 120)), outline=C(INK), width=1)
        for i in range(4):
            lx = x0 + 16 + i * (mw - 32) / 3
            d.ellipse([lx - 5, y0 + mh - 4, lx + 5, y0 + mh + 6], fill=C((80, 240, 255), 90))
            d.ellipse([lx - 2.5, y0 + mh - 2, lx + 2.5, y0 + mh + 3], fill=C((190, 250, 255)))
    return (cx, cy)


def far_layer(W, H, seed=11):
    """Isole lontane velate (prospettiva atmosferica) + arco di rocce."""
    img = Image.new("RGBA", (W + 160, H + 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(seed)
    for i in range(6):
        cx = 60 + rng.random() * W; cy = 90 + rng.random() * H * 0.85
        w = rng.uniform(70, 150); h = w * rng.uniform(0.4, 0.62)
        rock_island(d, cx, cy, w, h, seed=seed + i, flip=rng.random() < 0.35,
                    haze=0.72, crystals=1)
    return img.filter(ImageFilter.GaussianBlur(1.6))


def mid_layer(W, H, seed=23):
    """Isole di mezzo: piu' definite, ancora velate, alcune con metallo."""
    img = Image.new("RGBA", (W + 160, H + 160), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    specs = [(0.02, 0.46, 170, False, 0.42), (0.98, 0.55, 190, False, 0.42),
             (0.06, 0.08, 160, True, 0.46), (0.96, 0.12, 150, True, 0.46)]
    for i, (ux, uy, w, flip, haze) in enumerate(specs):
        rock_island(d, 80 + ux * W, 80 + uy * H, w, w * 0.52, seed=seed + i,
                    flip=flip, haze=haze, metal=(i % 2 == 0), crystals=2)
    return img


def foreground_layer(W, H, seed=31):
    """Rocce scure sfocate che incorniciano (profondita' FG)."""
    img = Image.new("RGBA", (W + 200, H + 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    rng = np.random.default_rng(seed)
    dark = (26, 18, 58, 255); rim = (120, 140, 230, 255)
    corners = [(-30, -20, 190, 300), (W + 30, 60, 170, 360),
               (-40, H + 40, 230, 300), (W + 50, H - 60, 200, 340)]
    for (cx, cy, w, h) in corners:
        pts = []
        for i in range(9):
            a = i / 8 * math.pi * 2
            r = 0.72 + rng.random() * 0.4
            pts.append((100 + cx + math.cos(a) * w * 0.5 * r,
                        100 + cy + math.sin(a) * h * 0.5 * r))
        d.polygon(pts, fill=dark)
        d.line(pts[:4], fill=rim, width=5)  # rim light sul bordo interno
    # cristallo FG basso-sinistra
    bx, by = 60, H + 130
    d.polygon([(bx, by), (bx + 34, by - 190), (bx + 66, by)], fill=(200, 90, 40, 255))
    d.polygon([(bx + 30, by), (bx + 34, by - 190), (bx + 66, by)], fill=(150, 55, 60, 255))
    return img.filter(ImageFilter.GaussianBlur(5))


def god_rays(W, H, t, strength=26):
    """Raggi volumetrici diagonali che respirano lentamente."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    for i in range(5):
        x = W * (0.05 + i * 0.24) + math.sin(t * 0.35 + i * 1.7) * 26
        a = int(strength * (0.6 + 0.4 * math.sin(t * 0.5 + i * 2.1)))
        d.polygon([(x, -40), (x + 54, -40), (x - W * 0.34, H + 40), (x - W * 0.34 - 90, H + 40)],
                  fill=(255, 226, 160, max(0, a)))
    return img.filter(ImageFilter.GaussianBlur(14))


NEW_ASSETS = [
    {"id": "env/gravita-pazza-ricco", "kind": "environment", "name": "Gravita Pazza ricco",
     "style": "livello2-cel", "tags": "gravita pazza ambiente isole roccia cristallo metallo parallasse orbit",
     "recipe": "environment_rich_25d: sky+planet+far/mid/fg, haze, god rays"},
    {"id": "env/gravita-pazza-ricco/layer/far", "kind": "bg-layer", "name": "Gravita Pazza · far",
     "style": "livello2-cel", "tags": "gravita sfondo far parallasse nebbia", "parent": "env/gravita-pazza-ricco"},
    {"id": "env/gravita-pazza-ricco/layer/mid", "kind": "bg-layer", "name": "Gravita Pazza · mid",
     "style": "livello2-cel", "tags": "gravita sfondo mid parallasse isole", "parent": "env/gravita-pazza-ricco"},
    {"id": "env/gravita-pazza-ricco/layer/fg", "kind": "bg-layer", "name": "Gravita Pazza · fg",
     "style": "livello2-cel", "tags": "gravita foreground cornice sfocato", "parent": "env/gravita-pazza-ricco"},
    {"id": "prop/roccia-orbitante", "kind": "prop", "name": "Mini roccia orbitante",
     "style": "livello2-cel", "tags": "roccia mini clandestino orbita zaino gravita",
     "recipe": "sasso sfaccettato con occhi, orbita ellittica attorno allo zaino"},
    {"id": "prop/cristallo-gravita", "kind": "prop", "name": "Cristallo gravita",
     "style": "livello2-cel", "tags": "cristallo arancione glow faccette gravita",
     "recipe": "shard 2 faccette cel + glow radiale"},
    {"id": "prop/piattaforma-metallica", "kind": "prop", "name": "Piattaforma metallica",
     "style": "livello2-cel", "tags": "metallo piattaforma rivetti luci ciano",
     "recipe": "piastra cel, rivetti, striscia luci pratiche"},
    {"id": "char/criceto-bolla", "kind": "character", "name": "Criceto in bolla",
     "style": "livello2-cel", "tags": "criceto bolla casco vetro cameo gravita",
     "recipe": "criceto Livello2 in casco-bolla, zaino mini, guanti"},
    {"id": "gag-beat/flip-gravita", "kind": "gag-beat", "name": "Flip gravita",
     "style": "livello2-cel", "tags": "gravita flip caduta soffitto parete pinball",
     "recipe": "avviso shake, caduta accelerata, atterraggio squash, camera dutch"},
]


def register_assets(manifest_path=None):
    """Fa crescere la libreria continua con gli asset nuovi (idempotente)."""
    if manifest_path is None:
        manifest_path = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "asset_library", "manifest.json")
    with open(manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    have = {a["id"] for a in manifest["assets"]}
    added = [a for a in NEW_ASSETS if a["id"] not in have]
    manifest["assets"].extend(added)
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    return len(added), len(manifest["assets"])
