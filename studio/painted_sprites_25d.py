"""Sprite dipinti dettagliati sui rig esistenti del motore 2.5D AION.

Milestone 2: i pupazzi geometrici di arena_25d (stesse silhouette, stessi rig,
stesse pose) ricevono un livello "pittura" procedurale zero-chiavi:

- model sheet per personaggio (palette, materiale, capelli/pelliccia/armatura,
  firma visiva, seme fisso): la stessa scheda guida ogni scena, quindi il
  personaggio resta riconoscibile e coerente tra episodi;
- shading a gradiente direzionale (luce calda in alto a sinistra, ombra
  fredda in basso a destra), ambient occlusion sui bordi e in basso;
- pennellate di texture deterministiche (cache per personaggio/dimensione:
  niente "bollitura" tra frame), diverse per materiale: pelliccia, scaglie,
  armatura lucida, stoffa, pelle;
- rim light doppia (calda + fredda), specular sulle parti lucide;
- dettaglio viso/materiale ancorato al rig: iride colorata, ciglia,
  sopracciglia, blush a gradiente, lentiggini/cicatrici, ciocche di capelli,
  rivetti e graffi sull'armatura, ciuffi di pelliccia, file di scaglie;
- set di espressioni (neutro/grinta/colpito/vittoria/ko/sorpresa);
- compositing su plate ambiente con la suite Photoshop-equivalente
  (cleanup, match light, ombra di contatto, grading del plate);
- sprite pack generati dall'asset factory (pose + espressioni + model sheet
  JSON/PNG + manifest con hash).

Stili: "geometrico" (originale, nessuna pittura), "dipinto",
"dipinto_premium" (piu' pennellate, rim e saturazione). Nessuna IA esterna,
nessuna chiave, nessuna spesa: solo Pillow + numpy. I percorsi manuali
(es. ridipingere una scheda in un editor esterno e reimportarla come plate/
sprite) restano documentati in docs/sprite-dipinti.md, mai automatizzati.
"""
import hashlib
import json
import math
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

INK = (27, 19, 51)
SPRITE_STYLES = ("geometrico", "dipinto", "dipinto_premium", "rubber-hose")
EXPRESSIONS = ("neutro", "grinta", "colpito", "vittoria", "ko", "sorpresa")
_EXPRESSION_MOOD = {"neutro": "pronto", "grinta": "attacco", "colpito": "colpito",
                    "vittoria": "vittoria", "ko": "ko", "sorpresa": "pronto"}
_EXPRESSION_SWING = {"neutro": 0.35, "grinta": 0.85, "colpito": 0.2,
                     "vittoria": 0.35, "ko": 0.1, "sorpresa": 0.3}

# Model sheet: una scheda per personaggio, riusata in ogni scena/pack.
# palette/materiale/firma sono il contratto di coerenza; seed_offset fissa le
# pennellate (stesse pennellate a ogni frame e in ogni episodio).
# paint_sprite non cambia la silhouette; il dettaglio puo' aggiungere ciuffi.
MODEL_SHEETS = {
    "cavernicolo": {"kind": "umano", "material": "pelliccia", "hair": "selvaggi",
                    "hair_color": (62, 42, 28), "iris": (90, 55, 25),
                    "rim": (255, 196, 110), "shadow_tint": (70, 40, 90),
                    "signature": "pelliccia maculata, collana di denti, fascia arancio",
                    "detail": "lentiggini", "seed_offset": 11},
    "guerriero": {"kind": "umano", "material": "stoffa", "hair": "corti",
                  "hair_color": (52, 40, 34), "iris": (60, 90, 160),
                  "rim": (255, 220, 140), "shadow_tint": (40, 50, 110),
                  "signature": "fascia rossa, mantello, spada",
                  "detail": "cicatrice", "seed_offset": 23},
    "cavaliere": {"kind": "umano", "material": "armatura", "hair": "elmo",
                  "hair_color": (205, 215, 228), "iris": (70, 120, 200),
                  "rim": (200, 235, 255), "shadow_tint": (45, 55, 120),
                  "signature": "elmo con cresta rossa, corazza con stemma, lancia",
                  "detail": "rivetti", "seed_offset": 37},
    "arciere": {"kind": "umano", "material": "stoffa", "hair": "cappuccio",
                "hair_color": (46, 120, 78), "iris": (60, 140, 80),
                "rim": (210, 255, 190), "shadow_tint": (35, 80, 80),
                "signature": "cappuccio verde con piuma, arco",
                "detail": "lentiggini", "seed_offset": 41},
    "mago": {"kind": "umano", "material": "stoffa", "hair": "barba",
             "hair_color": (245, 245, 250), "iris": (130, 90, 220),
             "rim": (170, 235, 255), "shadow_tint": (60, 40, 130),
             "signature": "cappello a punta con stella, barba bianca, bastone gemma",
             "detail": "stelle", "seed_offset": 53},
    "gorilla": {"kind": "mostro", "material": "pelliccia", "hair": "cresta",
                "hair_color": (74, 64, 84), "iris": (255, 110, 180),
                "rim": (255, 170, 210), "shadow_tint": (55, 35, 95),
                "signature": "cresta rosa, muso chiaro, spalle pelose",
                "detail": "ciuffi", "seed_offset": 67},
    "tigre": {"kind": "mostro", "material": "pelliccia", "hair": "orecchie",
              "hair_color": (245, 150, 50), "iris": (40, 160, 90),
              "rim": (255, 214, 140), "shadow_tint": (90, 45, 80),
              "signature": "strisce nere, muso crema, coda ad arco",
              "detail": "strisce", "seed_offset": 71},
    "bufalo": {"kind": "mostro", "material": "pelliccia", "hair": "corna",
               "hair_color": (120, 82, 58), "iris": (80, 50, 30),
               "rim": (255, 226, 170), "shadow_tint": (70, 45, 90),
               "signature": "corna enormi, anello d'oro al naso",
               "detail": "ciuffi", "seed_offset": 83},
    "orco": {"kind": "mostro", "material": "pelle", "hair": "corti",
             "hair_color": (52, 40, 34), "iris": (200, 60, 50),
             "rim": (200, 255, 170), "shadow_tint": (40, 90, 70),
             "signature": "pelle verde, orecchie a punta, zanne",
             "detail": "cicatrice", "seed_offset": 97},
    "drago": {"kind": "mostro", "material": "scaglie", "hair": "cresta",
              "hair_color": (255, 110, 70), "iris": (255, 170, 40),
              "rim": (255, 190, 120), "shadow_tint": (35, 80, 110),
              "signature": "ali arancio, corna, pancia a scaglie dorate",
              "detail": "scaglie", "seed_offset": 103},
}

# Ancore del rig in coordinate canoniche dello sprite (come arena_25d).
_RIG = {
    "umano": {"size": (420, 560), "center": (210, 275), "unit": 0.86,
              "head": (210, 192), "face": (216, 188), "face_unit": 0.86,
              "torso": (210, 295)},
    "mostro": {"size": (540, 620), "center": (270, 300), "unit": 0.88,
               "head": (270, 179), "face": (263, 172), "face_unit": 1.04,
               "torso": (270, 318)},
}

_stroke_cache = {}
_plate_cache = {}
_geom_cache = {}
_stroke_arr_cache = {}


def validate_sprite_style(style):
    style = str(style or "geometrico").strip().lower()
    if style not in SPRITE_STYLES:
        raise ValueError("sprite_style non valido: " + style +
                         " (usa " + ", ".join(SPRITE_STYLES) + ")")
    return style


def model_sheet(fid):
    """Scheda personaggio completa (palette dal cast arena + pittura)."""
    import arena_25d
    if fid not in MODEL_SHEETS:
        raise ValueError("personaggio senza model sheet: " + str(fid))
    sheet = dict(MODEL_SHEETS[fid])
    table = arena_25d.HUMANS if sheet["kind"] == "umano" else arena_25d.MONSTERS
    info = table[fid]
    sheet.update({"id": fid, "name": info["name"],
                  "palette": {k: list(v) for k, v in info.items()
                              if isinstance(v, tuple)},
                  "expressions": list(EXPRESSIONS),
                  "poses": ["pronto", "attacco", "colpito", "vittoria", "ko"],
                  "rig_anchors": {k: list(v) if isinstance(v, tuple) else v
                                  for k, v in _RIG[sheet["kind"]].items()},
                  "consistency": "stessa scheda, stesso seme pennellate, "
                                 "stessa palette in ogni scena"})
    return sheet


def _shift(mask, dx, dy):
    """Maschera L spostata senza wrap-around ai bordi."""
    out = Image.new("L", mask.size, 0)
    out.paste(mask, (dx, dy))
    return out


def _stroke_layer(fid, size, style):
    """Pennellate bianco/nero deterministiche, in cache: identiche a ogni
    frame (coerenza), ritagliate poi sulla silhouette corrente."""
    key = (fid, size, style)
    if key in _stroke_cache:
        return _stroke_cache[key]
    sheet = MODEL_SHEETS[fid]
    rng = random.Random(9000 + sheet["seed_offset"] * 131)
    w, h = size
    layer = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer, "RGBA")
    premium = style == "dipinto_premium"
    n = int((1500 if premium else 950) * (w * h) / (460 * 590))
    mat = sheet["material"]
    for _ in range(n):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        if mat == "pelliccia":      # tratti lunghi, quasi verticali
            ang = math.radians(rng.uniform(65, 115))
            ln = rng.uniform(14, 34) * w / 460
        elif mat == "armatura":     # sheen orizzontale lucido
            ang = math.radians(rng.uniform(-18, 18))
            ln = rng.uniform(18, 44) * w / 460
        elif mat == "scaglie":      # archi corti in file
            ang = math.radians(rng.uniform(15, 55))
            ln = rng.uniform(10, 22) * w / 460
        else:                       # stoffa/pelle: diagonali morbide
            ang = math.radians(rng.uniform(25, 70))
            ln = rng.uniform(12, 28) * w / 460
        light = rng.random() < 0.52
        alpha = rng.randint(16, 44 if premium else 36)
        col = (255, 248, 235, alpha) if light else (24, 16, 54, alpha)
        mx, my = x + math.cos(ang) * ln / 2, y + math.sin(ang) * ln / 2
        d.line([(x, y), (mx, my + rng.uniform(-3, 3)),
                (x + math.cos(ang) * ln, y + math.sin(ang) * ln)],
               fill=col, width=max(1, int(rng.uniform(1.6, 3.6) * w / 460)))
    if len(_stroke_cache) > 24:
        _stroke_cache.clear()
    _stroke_cache[key] = layer
    return layer


def paint_sprite(sprite, fid, style="dipinto", _half=False):
    """Livelli di pittura su uno sprite RGBA del rig. La silhouette (alpha)
    non cambia mai: cambia solo la luce dentro la forma."""
    style = validate_sprite_style(style)
    if style in ("geometrico", "rubber-hose") or fid not in MODEL_SHEETS:
        return sprite
    sheet = MODEL_SHEETS[fid]
    premium = style == "dipinto_premium"
    img = sprite.convert("RGBA")
    if not _half and max(img.size) > 380:
        # Pittura a meta' risoluzione + upscale: piu' morbida/pittorica e
        # ~4x piu' veloce; il dettaglio viso resta a piena risoluzione.
        small = img.resize((img.width // 2, img.height // 2), Image.LANCZOS)
        painted_small = paint_sprite(small, fid, style, _half=True)
        up = painted_small.resize(img.size, Image.LANCZOS)
        blended = Image.blend(img, up, 0.92)
        blended.putalpha(img.split()[3])
        return blended
    w, h = img.size
    arr = np.asarray(img).astype(np.float32)
    rgb, alpha = arr[..., :3], arr[..., 3:4] / 255.0
    # 1) Saturazione pittorica (l'inchiostro scuro resta quasi fermo).
    gray = rgb.sum(axis=2, keepdims=True) / 3.0
    rgb = gray + (rgb - gray) * (1.30 if premium else 1.20)
    # 2) Gradiente direzionale: luce calda alto-sinistra, ombra fredda basso-destra.
    geom = _geom_cache.get((w, h))
    if geom is None:
        xn = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
        yn = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        geom = ((1 - xn) * 0.55 + (1 - yn) * 0.45, yn, yn ** 3)
        if len(_geom_cache) > 12:
            _geom_cache.clear()
        _geom_cache[(w, h)] = geom
    light, yn, yn3 = geom
    rgb *= (0.86 + (0.30 if premium else 0.24) * light)
    rgb += (light - 0.5) * np.array([26, 10, -20], dtype=np.float32)
    # 3) Ambient occlusion: bordi interni e parte bassa piu' profondi.
    alpha_img = img.split()[3]
    small = alpha_img.resize((max(8, w // 2), max(8, h // 2)), Image.BILINEAR)
    inner = np.asarray(small.filter(
        ImageFilter.GaussianBlur(max(1.0, w / 110))).resize(
        (w, h), Image.BILINEAR)).astype(np.float32) / 255.0
    edge = np.clip(alpha[..., 0] - inner, 0, 1)[..., None]
    # Volume: il centro delle forme (alpha "profonda") prende piu' luce,
    # i bordi cadono in ombra: lettura quasi 3D senza mesh.
    rgb *= (0.80 + (0.34 if premium else 0.28) * inner[..., None])
    rgb *= (1 - (0.34 if premium else 0.26) * edge)
    rgb += edge * np.array(sheet["shadow_tint"], dtype=np.float32) * 0.16
    rgb *= (1 - 0.16 * yn3)
    # 4) Pennellate di texture ritagliate sulla silhouette.
    skey = (fid, (w, h), style)
    strokes = _stroke_arr_cache.get(skey)
    if strokes is None:
        strokes = np.asarray(_stroke_layer(fid, (w, h), style)).astype(np.float32)
        if len(_stroke_arr_cache) > 24:
            _stroke_arr_cache.clear()
        _stroke_arr_cache[skey] = strokes
    sa = (strokes[..., 3:4] / 255.0) * alpha
    rgb = rgb * (1 - sa) + strokes[..., :3] * sa
    # 5) Specular sulle zone gia' luminose (armatura, gemme, occhi).
    lum = rgb.sum(axis=2, keepdims=True) / 3.0
    spec = np.clip((lum - 185) / 70, 0, 1) * (1 - yn) * alpha
    rgb += spec * (46 if premium else 34)
    packed = np.empty((h, w, 4), dtype=np.uint8)
    packed[..., :3] = np.clip(rgb, 0, 255)
    packed[..., 3] = arr[..., 3]
    out = Image.fromarray(packed, "RGBA")
    # 6) Rim light doppia: calda dal lato luce, fredda dal lato opposto.
    step = max(2, w // 130)
    warm_mask = ImageChops.subtract(alpha_img, _shift(alpha_img, step, step))
    cool_mask = ImageChops.subtract(alpha_img, _shift(alpha_img, -step, -step))
    for mask, color, strength in ((warm_mask, sheet["rim"], 205 if premium else 165),
                                  (cool_mask, (150, 190, 255), 105 if premium else 80)):
        rim = Image.new("RGBA", (w, h), color + (0,))
        rim.putalpha(mask.point(lambda a, s=strength: a * s // 255))
        out = Image.alpha_composite(out, rim)
    out.putalpha(alpha_img)  # silhouette intatta, garantita
    return out


def _bounce(kind, mood, t, unit):
    if mood not in ("pronto", "vittoria"):
        return 0.0
    freq = 5.2 if kind == "umano" else 4.2
    amp = 7 if kind == "umano" else 6
    return abs(math.sin(t * freq)) * amp * unit


def detail_overlay(sprite, fid, mood="pronto", t=0.8, expression=None, facing=1):
    """Dettaglio ancorato al rig: viso (iride, ciglia, blush, segni) e
    materiale (capelli/armatura/pelliccia/scaglie)."""
    if fid not in MODEL_SHEETS:
        return sprite
    import arena_25d
    sheet = MODEL_SHEETS[fid]
    kind = sheet["kind"]
    rig = _RIG[kind]
    img = sprite.convert("RGBA")
    w, h = img.size
    u = w / rig["size"][0]
    unit = rig["unit"] * u
    bounce = _bounce(kind, mood, t, unit)
    fx = rig["face"][0] * u + (facing - (1 if kind == "umano" else -1)) * 6 * unit
    fy = rig["face"][1] * u - bounce
    s = rig["face_unit"] * u
    hx, hy = rig["head"][0] * u, rig["head"][1] * u - bounce
    tx, ty = rig["torso"][0] * u, rig["torso"][1] * u - bounce
    d = ImageDraw.Draw(img, "RGBA")
    expr = expression or {"pronto": "neutro", "attacco": "grinta",
                          "colpito": "colpito", "vittoria": "vittoria",
                          "ko": "ko"}.get(mood, "neutro")
    # --- Viso ---
    if expr != "ko":
        for side in (-1, 1):
            ex, ey = fx + side * 17 * s, fy
            # iride colorata + pupilla + doppio riflesso
            d.ellipse([ex - 6.4 * s, ey - 7.6 * s, ex + 6.4 * s, ey + 7.6 * s],
                      fill=sheet["iris"] + (255,))
            d.ellipse([ex - 3.2 * s, ey - 4.4 * s, ex + 3.2 * s, ey + 4.4 * s],
                      fill=INK + (255,))
            d.ellipse([ex - 2.4 * s, ey - 5.4 * s, ex + 0.6 * s, ey - 2.4 * s],
                      fill=(255, 255, 255, 255))
            d.ellipse([ex + 1.8 * s, ey + 2.2 * s, ex + 3.6 * s, ey + 4.0 * s],
                      fill=(255, 255, 255, 190))
            # ciglia sul bordo esterno superiore
            for i in range(3):
                a = math.radians(-115 + i * 32) if side < 0 else math.radians(-65 - i * 32)
                x0, y0 = ex + math.cos(a) * 8.6 * s, ey + math.sin(a) * 10.4 * s
                d.line([(x0, y0), (x0 + math.cos(a) * 5.2 * s,
                                   y0 + math.sin(a) * 5.2 * s)],
                       fill=INK + (255,), width=max(1, int(2.2 * s)))
            # sopracciglio spesso e affusolato (forma per espressione)
            lift = {"sorpresa": -7, "vittoria": -4, "grinta": 5,
                    "colpito": 3}.get(expr, 0) * s
            inner = lift + (7 * s if expr == "grinta" else 0)
            d.polygon([(ex - 12 * s, fy - 19 * s + (inner if side < 0 else lift)),
                       (ex + 12 * s, fy - 21 * s + (lift if side < 0 else inner)),
                       (ex + 11 * s, fy - 15.5 * s + (lift if side < 0 else inner)),
                       (ex - 11 * s, fy - 14 * s + (inner if side < 0 else lift))],
                      fill=sheet["hair_color"] + (255,))
            # blush a gradiente
            for r, a in ((11, 42), (8, 58), (5, 76)):
                d.ellipse([fx + side * 30 * s - r * s, fy + 13 * s - r * 0.62 * s,
                           fx + side * 30 * s + r * s, fy + 13 * s + r * 0.62 * s],
                          fill=(255, 120, 125, a))
    if sheet["detail"] == "lentiggini":
        rng = random.Random(sheet["seed_offset"])
        for _ in range(14):
            x = fx + rng.uniform(-24, 24) * s
            y = fy + rng.uniform(8, 17) * s
            d.ellipse([x - 1.5 * s, y - 1.5 * s, x + 1.5 * s, y + 1.5 * s],
                      fill=(150, 90, 55, 170))
    if sheet["detail"] == "cicatrice":
        d.line([(fx + 24 * s, fy - 2 * s), (fx + 31 * s, fy + 13 * s)],
               fill=(235, 190, 170, 230), width=max(1, int(2.6 * s)))
    if expr == "sorpresa":  # bocca a O sopra quella neutra
        info = (arena_25d.HUMANS if kind == "umano" else arena_25d.MONSTERS)[fid]
        skin = info.get("skin", info.get("belly"))
        d.ellipse([fx - 15 * s, fy + 15 * s, fx + 15 * s, fy + 36 * s],
                  fill=skin + (255,))
        d.ellipse([fx - 8 * s, fy + 17 * s, fx + 8 * s, fy + 34 * s],
                  fill=(120, 45, 45, 255), outline=INK + (255,),
                  width=max(1, int(2.6 * s)))
        d.ellipse([fx - 5 * s, fy + 27 * s, fx + 5 * s, fy + 34 * s],
                  fill=(240, 120, 135, 255))
    if expr == "ko":  # linguetta fuori, classico cartoon
        d.polygon([(fx - 6 * s, fy + 22 * s), (fx + 9 * s, fy + 22 * s),
                   (fx + 13 * s, fy + 38 * s), (fx - 2 * s, fy + 38 * s)],
                  fill=(245, 130, 150, 255), outline=INK + (255,),
                  width=max(1, int(2 * s)))
    # --- Materiale / firma ---
    rng = random.Random(400 + sheet["seed_offset"])
    if sheet["material"] == "armatura":
        for dx, dy in ((-34, -52), (34, -52), (-30, 44), (30, 44), (0, -58)):
            x, y = tx + dx * unit, ty + dy * unit
            d.ellipse([x - 4.4 * unit, y - 4.4 * unit, x + 4.4 * unit, y + 4.4 * unit],
                      fill=(255, 214, 90, 255), outline=INK + (255,),
                      width=max(1, int(1.8 * unit)))
            d.ellipse([x - 2 * unit, y - 2.6 * unit, x + 0.4 * unit, y - 0.2 * unit],
                      fill=(255, 255, 255, 255))
        for _ in range(7):  # graffi lucidi sulla corazza
            x = tx + rng.uniform(-38, 38) * unit
            y = ty + rng.uniform(-46, 40) * unit
            d.line([(x, y), (x + rng.uniform(10, 26) * unit, y + rng.uniform(-5, 5) * unit)],
                   fill=(255, 255, 255, 150), width=max(1, int(2 * unit)))
        # riflesso diagonale sull'elmo
        d.arc([hx - 40 * unit, hy - 52 * unit, hx + 40 * unit, hy + 28 * unit],
              195, 285, fill=(255, 255, 255, 190), width=max(2, int(6 * unit)))
    elif sheet["material"] == "pelliccia":
        for _ in range(34):  # ciuffi dentro il bordo di spalle/testa
            a = rng.uniform(math.pi * 0.95, math.pi * 2.05)
            rx = (78 if kind == "mostro" else 40) * unit
            ry = (88 if kind == "mostro" else 52) * unit
            cx0, cy0 = (tx, ty - 6 * unit) if kind == "mostro" else (hx, hy)
            x, y = cx0 + math.cos(a) * rx * rng.uniform(0.68, 0.9), \
                cy0 + math.sin(a) * ry * rng.uniform(0.68, 0.9)
            ln = rng.uniform(9, 17) * unit
            d.line([(x, y), (x + math.cos(a) * ln * 0.5, y + math.sin(a) * ln)],
                   fill=sheet["hair_color"] + (150,),
                   width=max(1, int(3.4 * unit)))
    elif sheet["material"] == "scaglie":
        for row in range(5):
            for col in range(5):
                x = tx + (col - 2) * 30 * unit + (15 * unit if row % 2 else 0)
                y = ty + (-62 + row * 34) * unit
                d.arc([x - 16 * unit, y - 12 * unit, x + 16 * unit, y + 14 * unit],
                      15, 165, fill=(255, 240, 190, 105),
                      width=max(1, int(3.2 * unit)))
    else:  # stoffa: pieghe morbide sul torso
        for dx in (-30, -14, 14, 30):
            d.line([(tx + dx * unit, ty - 44 * unit),
                    (tx + dx * 0.8 * unit, ty + 52 * unit)],
                   fill=(20, 14, 50, 84), width=max(1, int(4.4 * unit)))
            d.line([(tx + (dx + 5) * unit, ty - 44 * unit),
                    (tx + (dx * 0.8 + 5) * unit, ty + 52 * unit)],
                   fill=(255, 250, 235, 66), width=max(1, int(3 * unit)))
    # Ciocche di capelli sulla fronte (dove la scheda le prevede).
    if sheet["hair"] in ("selvaggi", "corti", "cresta") and kind == "umano":
        for i in range(9):
            a = math.pi * (1.08 + i * 0.105)
            x, y = hx + math.cos(a) * 38 * unit, hy + math.sin(a) * 40 * unit
            d.line([(x, y), (x + math.cos(a) * 15 * unit,
                             y + math.sin(a) * 15 * unit - 8 * unit)],
                   fill=sheet["hair_color"] + (235,),
                   width=max(1, int(4.6 * unit)))
    return img


def apply_painted(sprite, fid, mood="pronto", t=0.8, style="dipinto",
                  expression=None, facing=1):
    """Pittura + dettaglio in un passaggio (geometrico = invariato)."""
    style = validate_sprite_style(style)
    if style == "geometrico":
        return sprite
    painted = paint_sprite(sprite, fid, style)
    return detail_overlay(painted, fid, mood, t, expression, facing)


def render_painted_sprite(fid, mood="pronto", swing=0.35, t=0.8,
                          style="dipinto", expression=None, scale=1.0):
    """Sprite completo dal rig arena, dipinto secondo la model sheet."""
    import arena_25d
    sheet = MODEL_SHEETS[fid]
    kind = sheet["kind"]
    if expression:
        mood = _EXPRESSION_MOOD[expression]
        swing = _EXPRESSION_SWING[expression]
    w, h = _RIG[kind]["size"]
    w, h = int(w * scale), int(h * scale)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = _RIG[kind]["center"][0] * scale, _RIG[kind]["center"][1] * scale
    unit = _RIG[kind]["unit"] * scale
    if kind == "umano":
        arena_25d.draw_human(d, fid, cx, cy, unit, t, mood, swing, facing=1)
        facing = 1
    else:
        arena_25d.draw_monster(d, fid, cx, cy, unit, t, mood, swing, facing=-1)
        facing = -1
    return apply_painted(img, fid, mood, t, style, expression, facing)


# --- Plate ambiente: cleanup/compositing Photoshop-equivalente ----------------

def paint_plate(plate, seed=7, style="dipinto"):
    """Plate ambiente dipinto: velo caldo, pennellate sparse, grana e
    vignetta in cache (stesso plate in ogni frame della scena)."""
    style = validate_sprite_style(style)
    img = plate.convert("RGBA")
    if style == "geometrico":
        return img
    key = (img.size, seed, style)
    if key not in _plate_cache:
        w, h = img.size
        rng = random.Random(seed * 17 + 5)
        over = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        d = ImageDraw.Draw(over, "RGBA")
        for _ in range(340):  # pennellate ambiente, piu' rade del personaggio
            x, y = rng.uniform(0, w), rng.uniform(0, h)
            ln = rng.uniform(16, 46)
            light = rng.random() < 0.5
            d.line([(x, y), (x + ln, y + rng.uniform(-7, 7))],
                   fill=(255, 240, 210, 8) if light else (30, 22, 70, 8),
                   width=max(2, int(rng.uniform(3, 7))))
        arr = np.asarray(over).astype(np.float32)
        yn = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
        xn = np.linspace(0, 1, w, dtype=np.float32)[None, :, None]
        vig = np.clip(((xn - 0.5) ** 2 + (yn - 0.46) ** 2) * 1.5 - 0.32, 0, 1)
        arr[..., :3] = np.where(vig > 0, 24, arr[..., :3])
        arr[..., 3:4] = np.maximum(arr[..., 3:4], vig * 105)
        grain = np.random.default_rng(seed).uniform(-7, 7, (h, w, 1))
        arr[..., :3] = np.clip(arr[..., :3] + grain, 0, 255)
        if len(_plate_cache) > 8:
            _plate_cache.clear()
        _plate_cache[key] = Image.fromarray(arr.astype(np.uint8), "RGBA")
    return Image.alpha_composite(img, _plate_cache[key])


def composite_on_plate(sprite, plate, pos=(0, 0), scale=1.0, seed=7,
                       style="dipinto"):
    """Personaggio dipinto su plate: cleanup sprite, grading plate,
    match light e ombra di contatto (suite Photoshop-equivalente)."""
    import photoshop_25d as ps
    clean, _info = ps.cleanup_sheet(sprite.convert("RGBA"))
    clean = ps.refine_alpha(clean, contrast=1.25)
    graded = ps.director_grade_plate(paint_plate(plate, seed, style).convert("RGB"),
                                     preset="arena")
    return ps.composite_over_plate(clean, graded, pos=pos, scale=scale,
                                   shadow=True, reflect=False, match=True)


# --- Asset factory: sprite pack dipinti ---------------------------------------

def model_sheet_image(fid, style="dipinto", cell=300):
    """Scheda visiva: pose in alto, espressioni in basso, etichette."""
    import photoshop_25d as ps
    poses = ["pronto", "attacco", "vittoria"]
    cols = max(len(poses), len(EXPRESSIONS))
    sheet_img = Image.new("RGBA", (cols * cell, cell * 2 + 92), (246, 240, 228, 255))
    d = ImageDraw.Draw(sheet_img, "RGBA")
    font, _ = ps.find_font(30)
    small, _ = ps.find_font(22)
    info = model_sheet(fid)
    d.text((18, 12), info["name"].upper() + " - MODEL SHEET (" + style + ")",
           font=font, fill=INK + (255,))
    d.text((18, 52), info["signature"] + " | materiale: " + info["material"],
           font=small, fill=(90, 75, 90, 255))
    for row, items in enumerate((poses, list(EXPRESSIONS))):
        for col, name in enumerate(items):
            if row == 0:
                spr = render_painted_sprite(fid, mood=name, style=style)
            else:
                spr = render_painted_sprite(fid, style=style, expression=name)
            spr.thumbnail((cell - 16, cell - 44), Image.LANCZOS)
            x = col * cell + (cell - spr.width) // 2
            y = 92 + row * cell + (cell - 44 - spr.height)
            sheet_img.paste(spr, (x, y), spr)
            tw = d.textlength(name, font=small)
            d.text((col * cell + (cell - tw) / 2, 92 + row * cell + cell - 36),
                   name, font=small, fill=INK + (255,))
    return sheet_img


def make_sprite_pack(out_dir, seed=7, style="dipinto", characters=None):
    """Pack riusabile: sprite pose, espressioni, model sheet JSON/PNG,
    manifest con hash e contratto di coerenza. Zero chiavi."""
    style = validate_sprite_style(style)
    out = Path(out_dir)
    for sub in ("sprites", "expressions", "model-sheets"):
        (out / sub).mkdir(parents=True, exist_ok=True)
    chars = list(characters or MODEL_SHEETS)
    manifest = {"engine": "aion-25d-autonomo", "pack": "painted-sprites",
                "seed": seed, "sprite_style": style, "external_services": [],
                "assets": [], "model_sheets": []}

    def save(img, rel, kind, meta=None):
        path = out / rel
        img.save(path)
        manifest["assets"].append({
            "file": rel, "kind": kind, "size": list(img.size),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest()[:16],
            **(meta or {})})

    for fid in chars:
        sheet = model_sheet(fid)
        (out / "model-sheets" / (fid + ".json")).write_text(
            json.dumps(sheet, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["model_sheets"].append(sheet)
        save(model_sheet_image(fid, style), "model-sheets/" + fid + ".png",
             "model_sheet", {"id": fid})
        for pose in ("pronto", "attacco", "colpito", "vittoria", "ko"):
            save(render_painted_sprite(fid, mood=pose, style=style),
                 "sprites/" + fid + "-" + pose + ".png", "fighter",
                 {"id": fid, "pose": pose, "style": style})
        for expr in EXPRESSIONS:
            save(render_painted_sprite(fid, style=style, expression=expr),
                 "expressions/" + fid + "-" + expr + ".png", "expression",
                 {"id": fid, "expression": expr, "style": style})
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def palette_signature(sprite, top=5):
    """Colori dominanti (quantizzati) per verificare la coerenza tra scene."""
    img = sprite.convert("RGBA")
    arr = np.asarray(img).reshape(-1, 4)
    arr = arr[arr[:, 3] > 200][:, :3]
    if len(arr) == 0:
        return []
    q = (arr // 32 * 32 + 16)
    keys, counts = np.unique(q, axis=0, return_counts=True)
    order = np.argsort(-counts)[:top]
    return [tuple(int(c) for c in keys[i]) for i in order]


def before_after_sheet(fid, style="dipinto_premium", cell=420):
    """Prima/dopo dello stesso rig: geometrico vs dipinto, stessa posa."""
    import photoshop_25d as ps
    before = render_painted_sprite(fid, mood="attacco", swing=0.7,
                                   style="geometrico")
    after = render_painted_sprite(fid, mood="attacco", swing=0.7, style=style)
    sheet = Image.new("RGBA", (cell * 2, cell + 64), (246, 240, 228, 255))
    d = ImageDraw.Draw(sheet, "RGBA")
    font, _ = ps.find_font(28)
    for col, (img, label) in enumerate(((before, "PRIMA - geometrico"),
                                        (after, "DOPO - " + style))):
        spr = img.copy()
        spr.thumbnail((cell - 20, cell - 20), Image.LANCZOS)
        sheet.paste(spr, (col * cell + (cell - spr.width) // 2,
                          56 + (cell - spr.height) // 2), spr)
        tw = d.textlength(label, font=font)
        d.text((col * cell + (cell - tw) / 2, 14), label, font=font,
               fill=INK + (255,))
    return sheet


def capabilities():
    return {"sprite_styles": list(SPRITE_STYLES),
            "expressions": list(EXPRESSIONS),
            "characters": list(MODEL_SHEETS),
            "layers": ["gradiente direzionale", "ambient occlusion",
                       "pennellate texture per materiale", "rim light doppia",
                       "specular", "dettaglio viso ancorato al rig",
                       "dettaglio materiale (armatura/pelliccia/scaglie/stoffa)"],
            "external_services": [], "keys_required": False,
            "manual_path": "scheda ridipinta a mano in editor esterno -> "
                           "reimport come sprite/plate (docs/sprite-dipinti.md)"}


# --- Fuel inputs: schede/keyframe/plate da API gratuite o combo manuali -------
# Il motore accetta "carburante" esterno SOLO come file gia' generati
# (API immagine gratuite con quota, combo manuali OpenArt/ChatGPT/Claude,
# editor esterni): qui vengono ingeriti, cachati con provenienza e usati
# come sprite/plate; se mancano o sono illeggibili si ricade sul procedurale.
# Nessuna generazione automatica, nessuna chiave, nessuna spesa da qui.

FUEL_KINDS = ("character_sheet", "keyframe", "plate", "sprite")
_fuel_cache = {}


def ingest_fuel(path, kind, source="manuale", cache_dir=None):
    """Ingerisce un fuel input: copia in cache + provenienza (fonte, hash).
    Ritorna dict con ok=False e motivo se il file non e' utilizzabile."""
    if kind not in FUEL_KINDS:
        raise ValueError("fuel kind non valido: " + str(kind))
    src = Path(path) if path else None
    if not src or not src.exists():
        return {"ok": False, "kind": kind, "source": source,
                "reason": "file assente: fallback procedurale"}
    try:
        img = Image.open(src)
        img.verify()
        img = Image.open(src).convert("RGBA")
    except Exception as exc:
        return {"ok": False, "kind": kind, "source": source,
                "reason": "immagine illeggibile (%s): fallback procedurale" % exc}
    digest = hashlib.sha256(src.read_bytes()).hexdigest()[:16]
    record = {"ok": True, "kind": kind, "source": source, "file": str(src),
              "sha256": digest, "size": list(img.size),
              "phase": {"character_sheet": "scheda personaggio",
                        "keyframe": "keyframe inizio/fine",
                        "plate": "plate ambiente",
                        "sprite": "sprite personaggio"}[kind]}
    if cache_dir:
        cache = Path(cache_dir)
        cache.mkdir(parents=True, exist_ok=True)
        dest = cache / (kind + "-" + digest + ".png")
        if not dest.exists():
            img.save(dest)
        (cache / (kind + "-" + digest + ".json")).write_text(
            json.dumps(record, ensure_ascii=False, indent=2), encoding="utf-8")
        record["cached"] = str(dest)
    _fuel_cache[(str(src), kind)] = img
    return record


def fuel_sprite(path, fid, style="dipinto", target_h=560, source="manuale"):
    """Sprite da fuel (scheda/keyframe scontornata e ripulita) oppure None
    per fallback procedurale. La pittura resta quella della model sheet."""
    cache_key = ("processed", str(path), fid, style, target_h)
    if cache_key in _fuel_cache:
        return _fuel_cache[cache_key].copy(), {"ok": True, "kind": "sprite",
                                               "source": source, "cached": True}
    record = ingest_fuel(path, "sprite", source)
    if not record["ok"]:
        return None, record
    import photoshop_25d as ps
    img = _fuel_cache[(str(path), "sprite")]
    clean = ps.cutout(img) if img.split()[3].getextrema()[0] > 250 else img
    clean, _ = ps.cleanup_sheet(clean)
    bbox = clean.split()[3].getbbox()
    if bbox:
        clean = clean.crop(bbox)
    scale = target_h / max(1, clean.height)
    clean = clean.resize((max(8, int(clean.width * scale)), target_h),
                         Image.LANCZOS)
    painted = paint_sprite(clean, fid, style)
    _fuel_cache[cache_key] = painted
    return painted.copy(), record


def fuel_plate(path, size, seed=7, style="dipinto", source="manuale"):
    """Plate ambiente da fuel (cover-crop + pittura) oppure None."""
    record = ingest_fuel(path, "plate", source)
    if not record["ok"]:
        return None, record
    img = _fuel_cache[(str(path), "plate")].convert("RGB")
    w, h = size
    scale = max(w / img.width, h / img.height)
    img = img.resize((int(img.width * scale) + 1, int(img.height * scale) + 1),
                     Image.LANCZOS)
    x, y = (img.width - w) // 2, (img.height - h) // 2
    return paint_plate(img.crop((x, y, x + w, y + h)), seed, style), record


def fuel_report(params):
    """Provenienza fuel per fase, per monitor live e manifest."""
    p = params or {}
    phases = []
    for key, kind in (("fuel_sheet", "character_sheet"),
                      ("fuel_keyframe", "keyframe"),
                      ("fuel_plate", "plate")):
        path = p.get(key)
        phases.append({"phase": kind, "file": path or None,
                       "source": p.get("fuel_source", "manuale") if path
                       else "procedurale (nessun fuel)",
                       "status": "pronto" if path and Path(path).exists()
                       else "fallback procedurale"})
    return {"fuel": phases, "zero_spend": True,
            "note": "generazione fuel manuale/API gratuita con quota; "
                    "il motore ingerisce e cacha, non genera a pagamento"}


def acting_overlay(sprite, fid, state, mood="pronto", t=0.8):
    """Recitazione facciale + moto secondario ancorati al rig dipinto."""
    import arena_25d
    import motion_acting_25d as acting
    sheet = MODEL_SHEETS[fid]
    kind = sheet["kind"]
    rig = _RIG[kind]
    u = sprite.width / rig["size"][0]
    bounce = _bounce(kind, mood, t, rig["unit"] * u)
    face = (rig["face"][0] * u, rig["face"][1] * u - bounce)
    info = (arena_25d.HUMANS if kind == "umano" else arena_25d.MONSTERS)[fid]
    skin = info.get("skin", info.get("belly"))
    img = acting.draw_face_acting(sprite, face, rig["face_unit"] * u, state,
                                  skin, sheet["iris"])
    # Secondari: ciocche capelli (umani) / cresta-ciuffi (mostri) dalla testa.
    if kind == "umano" or fid in ("gorilla", "tigre"):
        behind = -1 if kind == "umano" else 1
        anchor = (rig["head"][0] * u + behind * 42 * u,
                  rig["head"][1] * u - bounce - 26 * u)
        img = acting.draw_secondary(img, fid, state, anchor, sheet["hair_color"])
    return acting.apply_acting(img, state)
