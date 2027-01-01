"""Pattern/Layout Animation System AION (insight Mirko, 2027-01-01).

Idea: "vanno fatti molti piu' disegni insieme per ogni cosa e piu' pattern
anche per i paesaggi, anche per renderli in movimento cosi' si cambiano i
layout solamente."

Quindi il motore non ridisegna una scena da zero a ogni frame: possiede una
biblioteca enorme di disegni/pattern riusabili (parti personaggio, pose,
espressioni, bocche, mani, tile paesaggio seamless, oggetti, effetti,
layout fg/mid/bg, cicli, transizioni) e anima CAMBIANDO LAYOUT: swap di
pattern, offset, parallasse, frame di ciclo, timing on-ones/on-twos,
varianti smear/impact. Ogni voce del catalogo e' una ricetta deterministica
che produce davvero quel disegno (draw_motif / painted cast), non un nome
vuoto: export_library() materializza un sottoinsieme in PNG con hash.
Stile uniforme Livello 2+ dipinto (quality_finish_25d), zero spese.
"""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quality_finish_25d as qf
from quality_finish_25d import INK, lerp

# ------------------------------------------------------------------ temi
THEMES = {
    "formaggio": dict(base=(255, 201, 58), deep=(214, 132, 24), dark=(140, 80, 18),
                      light=(255, 236, 170), accent=(255, 140, 40), sky=(70, 38, 110)),
    "gelatina": dict(base=(120, 245, 205), deep=(0, 190, 160), dark=(0, 110, 105),
                     light=(225, 255, 245), accent=(255, 92, 168), sky=(38, 30, 96)),
    "specchio": dict(base=(190, 235, 255), deep=(90, 170, 235), dark=(40, 80, 160),
                     light=(255, 255, 255), accent=(255, 92, 220), sky=(26, 24, 78)),
    "calzini": dict(base=(255, 170, 200), deep=(235, 90, 150), dark=(150, 45, 105),
                    light=(255, 235, 245), accent=(38, 198, 255), sky=(52, 36, 104)),
    "lumache": dict(base=(150, 235, 150), deep=(70, 190, 105), dark=(30, 115, 70),
                    light=(240, 255, 225), accent=(255, 209, 46), sky=(30, 60, 110)),
    "gravita": dict(base=(190, 175, 255), deep=(130, 105, 235), dark=(72, 52, 150),
                    light=(245, 240, 255), accent=(0, 216, 178), sky=(22, 18, 66)),
    "bolle": dict(base=(170, 230, 255), deep=(90, 185, 245), dark=(45, 110, 190),
                  light=(255, 255, 255), accent=(255, 150, 210), sky=(36, 70, 140)),
    "denti": dict(base=(255, 250, 238), deep=(255, 170, 195), dark=(180, 60, 105),
                  light=(255, 255, 255), accent=(38, 198, 255), sky=(88, 34, 84)),
    "eco": dict(base=(140, 240, 220), deep=(60, 200, 190), dark=(30, 110, 130),
                light=(240, 255, 250), accent=(255, 92, 168), sky=(24, 14, 72)),
    "vulcano": dict(base=(255, 140, 60), deep=(220, 70, 35), dark=(90, 42, 48),
                    light=(255, 220, 160), accent=(255, 209, 46), sky=(52, 24, 58)),
    "domanda": dict(base=(196, 160, 255), deep=(124, 58, 237), dark=(62, 28, 110),
                    light=(255, 240, 200), accent=(255, 220, 90), sky=(30, 16, 72)),
    "deserto": dict(base=(245, 205, 140), deep=(214, 160, 92), dark=(140, 95, 50),
                    light=(255, 242, 210), accent=(38, 198, 255), sky=(52, 36, 104)),
    # stagione 2
    "calamite": dict(base=(240, 90, 90), deep=(190, 45, 60), dark=(90, 30, 55),
                     light=(255, 235, 225), accent=(90, 200, 255), sky=(26, 24, 78)),
    "ombrelli": dict(base=(255, 170, 90), deep=(235, 110, 70), dark=(120, 55, 70),
                     light=(255, 240, 200), accent=(70, 210, 220), sky=(44, 60, 130)),
    "ghiaccioli": dict(base=(170, 235, 255), deep=(90, 190, 240), dark=(45, 100, 160),
                       light=(255, 255, 255), accent=(255, 130, 190), sky=(36, 44, 110)),
    "tamburi": dict(base=(255, 205, 110), deep=(220, 130, 60), dark=(130, 70, 40),
                    light=(255, 245, 215), accent=(240, 80, 110), sky=(60, 30, 90)),
    # arena citta' futuristica originale (benchmark tratti 2027-01-01)
    "citta": dict(base=(255, 190, 150), deep=(240, 120, 140), dark=(90, 60, 130),
                  light=(255, 246, 225), accent=(38, 220, 210), sky=(92, 165, 245)),
    # arena remake: alba PBR, riflessi planari, pelliccia shell
    "citta-alba": dict(base=(255, 205, 160), deep=(245, 130, 150), dark=(80, 55, 125),
                  light=(255, 250, 230), accent=(40, 235, 220), sky=(110, 180, 250)),
    # Ep.12 ombrelli: variante tempesta/arcobaleno dello stesso pianeta
    "ombrelli-tempesta": dict(base=(255, 120, 150), deep=(190, 60, 120),
                  dark=(70, 40, 90), light=(255, 240, 210),
                  accent=(80, 225, 235), sky=(34, 44, 105)),
}
LIGHTS = {  # varianti luce/stagione: moltiplicatore + tinta
    "giorno": (1.0, (255, 255, 255)),
    "tramonto": (0.96, (255, 190, 140)),
    "notte": (0.72, (150, 180, 255)),
    "neon": (1.06, (190, 255, 240)),
}
CAST = ["astronauta", "criceto", "alieno", "robotino", "aion", "carota"]
CYCLES = ["walk", "run", "bounce", "wave", "dance", "surf", "spin", "stick"]
EXPRESSIONS = ["felice", "wow", "determinato", "risata", "cuore", "stordito"]
PARTS = ["mano-aperta", "mano-pugno", "mano-indica", "bocca-sorriso",
         "bocca-wow", "bocca-risata", "occhio", "piede", "orecchio",
         "coda", "casco", "zaino", "mano-esita", "mano-preme",
         "mano-pollice", "sopracciglio", "sciarpa", "ciuffo", "cravatta", "mantello"]
MOTIFS = ["wedge", "holes", "crystal", "tooth", "jelly", "mirror", "sock",
          "island", "arch", "mountain", "cloud", "star", "bubble", "cracker",
          "grape", "fondue", "wheel", "crown", "flag", "spark", "ring",
          "smear", "impact", "mouse", "crumb", "hole-door", "moon", "wave",
          "question", "stone-block", "pedestal", "button", "portal-ring",
          "banner", "dune", "obelisk", "magnet", "umbrella", "elevator",
          "popsicle", "drum", "balloon", "clock", "shoe", "remote",
          "spoon", "key", "gear",
          # citta' arena: torri, cupole, alberi, cockpit, VFX combattimento
          "tower", "dome", "candy-tree", "plaza-ring", "cockpit", "screen",
          "lever", "robot-fist", "horn", "dizzy-stars", "energy-orb",
          "crack", "bridge", "waterfall", "vehicle-ring", "fur-shell",
          "reflection", "sunglasses", "chest-core", "claw",
          # Ep.12 pianeta ombrelli: pioggia, pozzanghere, barca/paracadute
          "raindrop", "puddle", "rainbow", "umbrella-boat", "parachute",
          "splash-crown", "storm-cloud", "wind-swirl"]
LAYERS = ["sky", "far", "mid", "ground", "fg"]
LAYOUTS = ["parade", "chase", "chorus", "surf", "door", "coronation",
           "trampoline", "rain", "tunnel", "orbit", "staircase", "finale",
           "hesitation-ecu", "portal-return", "levitating-blocks",
           "magnet-stick", "umbrella-rain", "drum-bounce", "melt-slide",
           "arena-fight", "cockpit-reveal", "city-charge", "hero-landing",
           "arena-remake", "city-bridge", "reflection-plaza",
           "umbrella-parachute", "umbrella-boat-ride", "rain-up-column",
           "puddle-splash", "storm-chase"]
CAMERAS = ["wide", "medium", "closeup", "ecu", "tracking", "dutch"]
TRANSITIONS = ["teleport-spiral", "whip-pan", "impact-flash", "hole-pop",
               "iris", "smear-cut", "bounce-cut", "sparkle-wipe",
               "portal-vortex", "rack-focus", "magnet-snap", "spring-whip",
               "energy-punch", "chest-open", "dizzy-stars", "hero-landing",
               "fur-burst", "reflection-flip", "rig-morph",
               "rain-reverse", "umbrella-pop", "splash-wipe"]


def lit(color, light="giorno"):
    mul, tint = LIGHTS[light]
    return tuple(max(0, min(255, int(c * mul * (0.72 + 0.28 * t / 255))))
                 for c, t in zip(color, tint))


def palette(theme="formaggio", light="giorno"):
    return {k: lit(v, light) for k, v in THEMES[theme].items()}


# --------------------------------------------------------------- catalogo
def catalog():
    """Tutte le ricette disegno/layout disponibili, id unici, tag cercabili."""
    out = []
    # personaggi: cast x cicli x frame x espressioni (painted_cast_25d)
    for name in CAST:
        for cycle in CYCLES:
            for frame in range(8):
                for expr in EXPRESSIONS:
                    out.append(dict(
                        id=f"draw/char/{name}/{cycle}/f{frame}/{expr}",
                        kind="character-drawing", theme="cast", layer="actor",
                        tags=f"{name} personaggio {cycle} posa {expr} livello2 dipinto",
                        recipe=f"painted_cast:{name}:phase={frame * 12 // 8}:expr={EXPRESSIONS.index(expr)}:cycle={cycle}"))
    # parti separate: mani, bocche, occhi... da sovrapporre nei layout
    for name in CAST:
        for part in PARTS:
            for variant in range(6):
                out.append(dict(
                    id=f"draw/part/{name}/{part}/v{variant}",
                    kind="character-part", theme="cast", layer="actor",
                    tags=f"{name} parte {part} strato sovrapposizione livello2",
                    recipe=f"part:{part}:seed={variant}:owner={name}"))
    # pattern paesaggio: temi x motivi x strati x varianti x luci
    for theme in THEMES:
        for motif in MOTIFS:
            for layer in LAYERS:
                for variant in range(4):
                    for light in ("giorno", "tramonto"):
                        out.append(dict(
                            id=f"pattern/{theme}/{motif}/{layer}/v{variant}/{light}",
                            kind="landscape-pattern", theme=theme, layer=layer,
                            tags=f"{theme} paesaggio pattern {motif} {layer} {light} seamless tile",
                            recipe=f"motif:{motif}:theme={theme}:seed={variant}:light={light}"))
    # oggetti/effetti pattern
    for motif in MOTIFS:
        for variant in range(8):
            for light in LIGHTS:
                out.append(dict(
                    id=f"draw/prop-fx/{motif}/v{variant}/{light}",
                    kind="prop-effect", theme="multi", layer="mid",
                    tags=f"oggetto effetto {motif} {light} pattern",
                    recipe=f"motif:{motif}:seed={variant}:light={light}"))
    # layout completi fg/mid/bg + camera (la scena come ricetta)
    for theme in THEMES:
        for layout in LAYOUTS:
            for camera in CAMERAS:
                out.append(dict(
                    id=f"layout/{theme}/{layout}/{camera}",
                    kind="layout", theme=theme, layer="scene",
                    tags=f"{theme} layout scena {layout} camera {camera} parallasse",
                    recipe=f"layout:{layout}:theme={theme}:camera={camera}"))
    # transizioni
    for tr in TRANSITIONS:
        for variant in range(6):
            for theme in THEMES:
                out.append(dict(
                    id=f"transition/{theme}/{tr}/v{variant}",
                    kind="transition", theme=theme, layer="fx",
                    tags=f"{theme} transizione {tr}",
                    recipe=f"transition:{tr}:seed={variant}"))
    return out


_CATALOG = None


def get_catalog():
    global _CATALOG
    if _CATALOG is None:
        _CATALOG = catalog()
    return _CATALOG


def stats():
    from collections import Counter
    cat = get_catalog()
    return dict(total=len(cat), by_kind=dict(Counter(c["kind"] for c in cat)),
                themes=len(THEMES), motifs=len(MOTIFS), cast=len(CAST),
                cycles=len(CYCLES), parts=len(PARTS), layouts=len(LAYOUTS))


def search(query, limit=12):
    """Retrieve-first: il motore cerca in memoria prima di generare."""
    words = [w for w in query.lower().replace("-", " ").split() if w]
    scored = []
    for entry in get_catalog():
        hay = (entry["id"] + " " + entry["tags"]).lower()
        score = sum(2 if w in entry["id"] else 1 for w in words if w in hay)
        if score:
            scored.append((score, entry))
    scored.sort(key=lambda s: -s[0])
    return [e for _, e in scored[:limit]]


# ------------------------------------------------------------ disegni veri
_CACHE = {}


def _finish(img, seed):
    img = qf.brush_texture(img, seed=seed + 7, strength=10)
    return qf.rim_light(img, width=5)


def draw_motif(kind, size=256, theme="formaggio", seed=0, light="giorno",
               frame=0):
    """Un disegno pattern dipinto Livello 2+ (cutout RGBA, cache)."""
    key = (kind, size, theme, seed, light, frame % 8)
    if key in _CACHE:
        return _CACHE[key]
    if len(_CACHE) > 900:
        _CACHE.clear()
    p = palette(theme, light)
    rng = np.random.default_rng(seed * 131 + frame * 17 + len(kind))
    SS = 2
    s = size * SS
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = s / 2, s / 2
    wob = math.sin(frame / 8 * math.pi * 2) * 0.03 * s
    ink_w = max(3, int(s * 0.022))

    def hole(x, y, r, fill=None):
        d.ellipse([x - r, y - r * 0.82, x + r, y + r * 0.82],
                  fill=fill or p["deep"], outline=p["dark"], width=ink_w)
        d.arc([x - r * 0.8, y - r * 0.62, x + r * 0.8, y + r * 0.62],
              200, 330, fill=p["light"] + (220,), width=max(2, ink_w - 1))

    if kind in ("wedge", "mountain", "island"):
        pts = [(s * 0.06, s * 0.86), (cx + wob, s * 0.12), (s * 0.94, s * 0.86)]
        d.polygon(pts, fill=p["base"], outline=INK)
        d.polygon([(cx + wob, s * 0.12), (s * 0.94, s * 0.86), (cx, s * 0.86)],
                  fill=p["deep"])
        d.line(pts + [pts[0]], fill=INK, width=ink_w, joint="curve")
        for _ in range(7):
            hole(rng.uniform(0.25, 0.78) * s, rng.uniform(0.42, 0.78) * s,
                 rng.uniform(0.045, 0.11) * s)
        d.line([cx + wob, s * 0.12, s * 0.3, s * 0.86], fill=p["light"] + (200,),
               width=ink_w)
    elif kind in ("holes", "hole-door"):
        d.rounded_rectangle([s * 0.05, s * 0.14, s * 0.95, s * 0.9],
                            int(s * 0.16), fill=p["base"], outline=INK, width=ink_w)
        d.rounded_rectangle([s * 0.05, s * 0.62, s * 0.95, s * 0.9],
                            int(s * 0.1), fill=p["deep"])
        for _ in range(9):
            hole(rng.uniform(0.16, 0.86) * s, rng.uniform(0.28, 0.76) * s,
                 rng.uniform(0.05, 0.13) * s)
        if kind == "hole-door":
            d.ellipse([cx - s * 0.17, s * 0.3, cx + s * 0.17, s * 0.88],
                      fill=p["dark"], outline=INK, width=ink_w)
            d.ellipse([cx - s * 0.13, s * 0.36, cx + s * 0.05, s * 0.62],
                      fill=p["sky"] + (255,))
    elif kind == "crystal":
        for i, (ox, hh, ww) in enumerate([(-0.22, 0.62, 0.2), (0.02, 0.84, 0.26),
                                          (0.26, 0.52, 0.17)]):
            x = cx + ox * s
            d.polygon([(x - ww * s / 2, s * 0.92), (x + wob, s * (0.92 - hh)),
                       (x + ww * s / 2, s * 0.92)], fill=p["base"], outline=INK)
            d.polygon([(x + wob, s * (0.92 - hh)), (x + ww * s / 2, s * 0.92),
                       (x, s * 0.92)], fill=p["deep"])
            d.line([x + wob, s * (0.92 - hh), x - ww * s * 0.16, s * 0.9],
                   fill=p["light"] + (230,), width=ink_w)
    elif kind == "tooth":
        img.alpha_composite(qf.enamel_tooth(s, s, seed=seed), (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
    elif kind in ("jelly", "bubble", "fondue", "moon"):
        squash = 1 + math.sin(frame / 8 * math.pi * 2) * 0.08
        box = [cx - s * 0.4 * squash, cy - s * 0.36 / squash,
               cx + s * 0.4 * squash, cy + s * 0.4 / squash]
        d.ellipse(box, fill=p["base"], outline=INK, width=ink_w)
        d.ellipse([box[0] + s * 0.08, box[1] + s * 0.06, box[0] + s * 0.34,
                   box[1] + s * 0.3], fill=p["light"] + (235,))
        for _ in range(6):
            r = rng.uniform(0.03, 0.08) * s
            x, y = rng.uniform(0.3, 0.72) * s, rng.uniform(0.42, 0.74) * s
            d.ellipse([x - r, y - r, x + r, y + r], fill=p["deep"] + (190,))
        if kind == "moon":
            hole(cx + s * 0.14, cy + s * 0.08, s * 0.13)
            hole(cx - s * 0.16, cy - s * 0.1, s * 0.08)
    elif kind == "mirror":
        d.rounded_rectangle([s * 0.18, s * 0.06, s * 0.82, s * 0.94],
                            int(s * 0.12), fill=p["base"], outline=INK, width=ink_w)
        d.polygon([(s * 0.3, s * 0.9), (s * 0.58, s * 0.1), (s * 0.72, s * 0.1),
                   (s * 0.44, s * 0.9)], fill=(255, 255, 255, 150))
        d.ellipse([cx - s * 0.13, s * 0.3, cx + s * 0.13, s * 0.56],
                  fill=p["accent"] + (210,), outline=INK, width=ink_w)
    elif kind == "sock":
        pts = [(s * 0.34, s * 0.08), (s * 0.62, s * 0.08), (s * 0.62, s * 0.52),
               (s * 0.88, s * 0.72), (s * 0.88, s * 0.9), (s * 0.36, s * 0.9),
               (s * 0.34, s * 0.08)]
        d.polygon(pts, fill=p["base"], outline=INK)
        d.line(pts, fill=INK, width=ink_w, joint="curve")
        for i, col in enumerate([p["accent"], p["light"], p["deep"]]):
            y = s * (0.16 + i * 0.13)
            d.rectangle([s * 0.34, y, s * 0.62, y + s * 0.07], fill=col)
        d.ellipse([s * 0.68, s * 0.72, s * 0.9, s * 0.92], fill=p["accent"],
                  outline=INK, width=ink_w)
    elif kind == "arch":
        d.pieslice([s * 0.05, s * 0.08, s * 0.95, s * 0.98], 180, 360,
                   fill=p["base"], outline=INK, width=ink_w)
        d.rectangle([s * 0.05, s * 0.52, s * 0.95, s * 0.94], fill=p["base"])
        d.pieslice([s * 0.27, s * 0.3, s * 0.73, s * 0.96], 180, 360,
                   fill=(0, 0, 0, 0))
        # ritaglia il foro con maschera
        mask = Image.new("L", (s, s), 255)
        md = ImageDraw.Draw(mask)
        md.pieslice([s * 0.27, s * 0.3, s * 0.73, s * 0.98], 180, 360, fill=0)
        md.rectangle([s * 0.27, s * 0.63, s * 0.73, s * 0.98], fill=0)
        alpha = np.minimum(np.asarray(img.split()[3]), np.asarray(mask))
        img.putalpha(Image.fromarray(alpha))
        d = ImageDraw.Draw(img, "RGBA")
        d.arc([s * 0.05, s * 0.08, s * 0.95, s * 0.98], 180, 360, fill=INK,
              width=ink_w)
        d.arc([s * 0.27, s * 0.3, s * 0.73, s * 0.98], 180, 360, fill=p["dark"],
              width=ink_w)
        for _ in range(6):
            hole(rng.uniform(0.14, 0.86) * s, rng.uniform(0.2, 0.5) * s,
                 rng.uniform(0.035, 0.07) * s)
    elif kind == "cloud":
        for ox, oy, r in [(-0.24, 0.08, 0.24), (0, -0.08, 0.32), (0.26, 0.08, 0.24)]:
            d.ellipse([cx + (ox - r) * s, cy + (oy - r * 0.72) * s,
                       cx + (ox + r) * s, cy + (oy + r * 0.72) * s],
                      fill=p["light"], outline=INK, width=ink_w)
        d.rectangle([s * 0.2, cy, s * 0.8, cy + s * 0.16], fill=p["light"])
    elif kind in ("star", "spark", "impact"):
        n = 5 if kind == "star" else 9
        pts = []
        for i in range(n * 2):
            a = i / (n * 2) * math.pi * 2 - math.pi / 2
            r = s * (0.44 if i % 2 == 0 else 0.19)
            if kind == "impact":
                r *= 0.8 + rng.random() * 0.45
            pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        d.polygon(pts, fill=p["accent"] if kind != "star" else p["base"],
                  outline=INK)
        d.line(pts + [pts[0]], fill=INK, width=ink_w, joint="curve")
        d.ellipse([cx - s * 0.09, cy - s * 0.09, cx + s * 0.09, cy + s * 0.09],
                  fill=p["light"])
    elif kind == "cracker":
        d.rounded_rectangle([s * 0.08, s * 0.2, s * 0.92, s * 0.82],
                            int(s * 0.1), fill=(238, 196, 120), outline=INK,
                            width=ink_w)
        d.rounded_rectangle([s * 0.08, s * 0.62, s * 0.92, s * 0.82],
                            int(s * 0.09), fill=(205, 152, 78))
        for ix in range(4):
            for iy in range(3):
                x, y = s * (0.22 + ix * 0.19), s * (0.34 + iy * 0.17)
                d.ellipse([x - s * 0.025, y - s * 0.025, x + s * 0.025,
                           y + s * 0.025], fill=(160, 105, 45))
        for _ in range(26):
            x, y = rng.uniform(0.12, 0.88) * s, rng.uniform(0.24, 0.78) * s
            d.ellipse([x, y, x + 5, y + 5], fill=(255, 240, 200, 200))
    elif kind == "grape":
        cols = [(150, 80, 220), (124, 60, 200), (175, 110, 240)]
        for row in range(4):
            for i in range(4 - row):
                x = cx + (i - (3 - row) / 2) * s * 0.19
                y = s * (0.34 + row * 0.17)
                r = s * 0.105
                d.ellipse([x - r, y - r, x + r, y + r],
                          fill=cols[(row + i) % 3], outline=INK, width=ink_w)
                d.ellipse([x - r * 0.45, y - r * 0.55, x - r * 0.05, y - r * 0.15],
                          fill=(255, 255, 255, 220))
        d.line([cx, s * 0.3, cx + s * 0.08, s * 0.1], fill=(90, 60, 30),
               width=ink_w + 2)
        d.polygon([(cx, s * 0.18), (cx + s * 0.3, s * 0.06), (cx + s * 0.34, s * 0.28),
                   (cx + s * 0.08, s * 0.3)], fill=(70, 190, 105), outline=INK)
    elif kind == "wheel":
        d.ellipse([s * 0.07, s * 0.07, s * 0.93, s * 0.93], fill=p["base"],
                  outline=INK, width=ink_w)
        d.ellipse([s * 0.16, s * 0.16, s * 0.84, s * 0.84], outline=p["deep"],
                  width=ink_w)
        for _ in range(10):
            a, rr = rng.random() * math.pi * 2, rng.uniform(0.08, 0.34) * s
            hole(cx + math.cos(a) * rr, cy + math.sin(a) * rr,
                 rng.uniform(0.04, 0.1) * s)
        d.arc([s * 0.14, s * 0.12, s * 0.7, s * 0.62], 180, 300,
              fill=p["light"] + (235,), width=ink_w + 2)
    elif kind == "crown":
        pts = [(s * 0.1, s * 0.78), (s * 0.08, s * 0.3), (s * 0.3, s * 0.52),
               (cx, s * 0.16), (s * 0.7, s * 0.52), (s * 0.92, s * 0.3),
               (s * 0.9, s * 0.78)]
        d.polygon(pts, fill=(255, 209, 46), outline=INK)
        d.line(pts + [pts[0]], fill=INK, width=ink_w, joint="curve")
        d.rectangle([s * 0.1, s * 0.66, s * 0.9, s * 0.8], fill=(245, 170, 30),
                    outline=INK, width=ink_w)
        for x, col in [(0.28, (255, 60, 90)), (0.5, (38, 198, 255)),
                       (0.72, (0, 216, 178))]:
            d.ellipse([s * x - s * 0.055, s * 0.56, s * x + s * 0.055, s * 0.67],
                      fill=col, outline=INK, width=ink_w)
        for x in (0.08, 0.5, 0.92):
            d.ellipse([s * x - s * 0.045, s * (0.22 if x == 0.5 else 0.24),
                       s * x + s * 0.045, s * (0.31 if x == 0.5 else 0.33)],
                      fill=(255, 240, 170), outline=INK, width=ink_w)
    elif kind == "flag":
        d.line([s * 0.24, s * 0.06, s * 0.24, s * 0.96], fill=(120, 80, 45),
               width=ink_w + 3)
        wave = math.sin(frame / 8 * math.pi * 2) * s * 0.05
        pts = [(s * 0.24, s * 0.1), (s * 0.9, s * 0.2 + wave),
               (s * 0.78, s * 0.38), (s * 0.9, s * 0.54 - wave),
               (s * 0.24, s * 0.46)]
        d.polygon(pts, fill=p["accent"], outline=INK)
        d.line(pts + [pts[0]], fill=INK, width=ink_w, joint="curve")
        d.ellipse([s * 0.44, s * 0.24, s * 0.64, s * 0.42], fill=p["light"],
                  outline=INK, width=ink_w)
    elif kind == "ring":
        for r, col in [(0.42, p["accent"]), (0.32, p["base"]), (0.22, p["light"])]:
            d.ellipse([cx - s * r, cy - s * r * 0.72, cx + s * r, cy + s * r * 0.72],
                      outline=col + (235,), width=ink_w + 3)
    elif kind == "smear":
        for i in range(6):
            y = s * (0.24 + i * 0.1)
            ln = s * (0.55 - abs(i - 2.5) * 0.07)
            d.rectangle([cx - ln / 2 + wob * i, y, cx + ln / 2 + wob * i,
                         y + s * 0.045], fill=p["base"] + (210 - i * 18,))
    elif kind == "mouse":
        # topo astronauta originale: casco bolla, orecchie tonde, tuta
        d.line([cx + s * 0.2, s * 0.78, cx + s * 0.48, s * 0.66 + wob],
               fill=(255, 170, 190), width=ink_w + 3)
        d.ellipse([cx - s * 0.24, s * 0.52, cx + s * 0.24, s * 0.94],
                  fill=(245, 248, 255), outline=INK, width=ink_w)
        d.rounded_rectangle([cx - s * 0.15, s * 0.66, cx + s * 0.15, s * 0.8],
                            int(s * 0.05), fill=p["accent"], outline=INK, width=ink_w)
        for side in (-1, 1):
            ex = cx + side * s * 0.27
            d.ellipse([ex - s * 0.15, s * 0.08, ex + s * 0.15, s * 0.38],
                      fill=(175, 180, 195), outline=INK, width=ink_w)
            d.ellipse([ex - s * 0.09, s * 0.15, ex + s * 0.09, s * 0.32],
                      fill=(255, 180, 205))
        d.ellipse([cx - s * 0.27, s * 0.18, cx + s * 0.27, s * 0.66],
                  fill=(190, 195, 210), outline=INK, width=ink_w)
        d.polygon([(cx - s * 0.05, s * 0.62), (cx + s * 0.05, s * 0.62),
                   (cx, s * 0.72)], fill=(255, 130, 165), outline=INK)
        for side in (-1, 1):
            ex = cx + side * s * 0.12
            d.ellipse([ex - s * 0.055, s * 0.36, ex + s * 0.055, s * 0.5],
                      fill=(255, 255, 255), outline=INK, width=ink_w)
            d.ellipse([ex - s * 0.025, s * 0.4, ex + s * 0.025, s * 0.47],
                      fill=(30, 24, 54))
            for k in range(3):
                y = s * (0.56 + k * 0.035)
                d.line([cx + side * s * 0.08, y, cx + side * s * 0.34,
                        y - s * 0.03 + k * s * 0.035], fill=INK, width=2)
        d.ellipse([cx - s * 0.36, s * 0.1, cx + s * 0.36, s * 0.74],
                  outline=(170, 235, 255, 235), width=ink_w + 2)
        d.arc([cx - s * 0.3, s * 0.14, cx + s * 0.12, s * 0.5], 160, 280,
              fill=(255, 255, 255, 230), width=ink_w + 2)
    elif kind == "crumb":
        for _ in range(14):
            x, y = rng.uniform(0.18, 0.82) * s, rng.uniform(0.2, 0.82) * s
            r = rng.uniform(0.03, 0.09) * s
            d.polygon([(x - r, y + r * 0.6), (x, y - r), (x + r, y + r * 0.5)],
                      fill=p["base"], outline=p["dark"])
    elif kind == "wave":
        for band in range(4):
            pts = [(x, cy + math.sin(x / s * 9 + band + frame) * s * 0.09
                    + band * s * 0.11 - s * 0.16) for x in range(0, s + 1, 12)]
            d.line(pts, fill=[p["base"], p["accent"], p["light"], p["deep"]][band]
                   + (235,), width=ink_w + 5)

    elif kind == "question":
        # punto interrogativo-monolite del pianeta (simbolo, non testo)
        bob = math.sin(frame / 8 * math.pi * 2) * s * 0.02
        pts = []
        for i in range(41):
            a = math.pi * (1.15 - 1.3 * i / 40)
            pts.append((cx + math.cos(a) * s * 0.21,
                        s * 0.34 + bob + math.sin(a) * -s * 0.21))
        pts += [(cx + s * 0.02, s * 0.52 + bob), (cx, s * 0.64 + bob)]
        for col, wd in [(INK, ink_w * 7), (p["base"], ink_w * 5),
                        (p["light"], ink_w * 2)]:
            d.line(pts, fill=col, width=int(wd), joint="curve")
        d.ellipse([cx - s * 0.085, s * 0.74 + bob, cx + s * 0.085,
                   s * 0.9 + bob], fill=p["accent"], outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.04, s * 0.77 + bob, cx + s * 0.01,
                   s * 0.83 + bob], fill=(255, 255, 255, 230))
    elif kind in ("stone-block", "pedestal", "obelisk"):
        import benchmark_finish_25d as bf
        if kind == "obelisk":
            box = [s * 0.34, s * 0.06, s * 0.66, s * 0.94]
        elif kind == "pedestal":
            box = [s * 0.2, s * 0.34, s * 0.8, s * 0.94]
        else:
            box = [s * 0.1, s * 0.24, s * 0.9, s * 0.86]
        tex = bf.material_texture("stone", int(box[2] - box[0]),
                                  int(box[3] - box[1]), seed=seed + frame,
                                  base=p["base"])
        mask = Image.new("L", tex.size, 0)
        md = ImageDraw.Draw(mask)
        if kind == "obelisk":
            md.polygon([(tex.size[0] * 0.5, 0), (tex.size[0], tex.size[1] * 0.16),
                        (tex.size[0], tex.size[1]), (0, tex.size[1]),
                        (0, tex.size[1] * 0.16)], fill=255)
        else:
            md.rounded_rectangle([0, 0, tex.size[0] - 1, tex.size[1] - 1],
                                 int(s * 0.05), fill=255)
        tex.putalpha(mask)
        img.alpha_composite(tex, (int(box[0]), int(box[1])))
        d = ImageDraw.Draw(img, "RGBA")
        d.rounded_rectangle(box, int(s * 0.05), outline=INK, width=ink_w)
        d.line([box[0] + s * 0.04, box[1] + s * 0.05,
                box[2] - s * 0.2, box[1] + s * 0.05],
               fill=p["light"] + (230,), width=ink_w)
        if kind == "pedestal":  # capitello + base scolpiti
            d.rectangle([s * 0.14, s * 0.26, s * 0.86, s * 0.38],
                        fill=p["deep"], outline=INK, width=ink_w)
            d.rectangle([s * 0.12, s * 0.84, s * 0.88, s * 0.96],
                        fill=p["deep"], outline=INK, width=ink_w)
    elif kind == "button":
        glow = qf.radial_glow(s, (255, 70, 80), alpha=110)
        img.alpha_composite(glow, (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
        d.ellipse([s * 0.14, s * 0.34, s * 0.86, s * 0.86],
                  fill=(120, 130, 160), outline=INK, width=ink_w)
        press = 0.03 * s * (1 + math.sin(frame / 8 * math.pi * 2))
        d.ellipse([s * 0.2, s * 0.2 + press, s * 0.8, s * 0.74 + press],
                  fill=(232, 40, 62), outline=INK, width=ink_w)
        d.ellipse([s * 0.3, s * 0.27 + press, s * 0.56, s * 0.45 + press],
                  fill=(255, 170, 180, 235))
    elif kind == "portal-ring":
        import benchmark_finish_25d as bf
        img.alpha_composite(bf.portal_vortex(s, frame / 8 * 2.4), (0, 0))
        d = ImageDraw.Draw(img, "RGBA")
    elif kind == "banner":
        import benchmark_finish_25d as bf
        wave = math.sin(frame / 8 * math.pi * 2) * s * 0.04
        tex = bf.material_texture("fabric", int(s * 0.72), int(s * 0.5),
                                  seed=seed, base=p["accent"])
        img.alpha_composite(tex, (int(s * 0.24), int(s * 0.16 + wave)))
        d = ImageDraw.Draw(img, "RGBA")
        d.line([s * 0.2, s * 0.05, s * 0.2, s * 0.97], fill=(120, 80, 45),
               width=ink_w + 4)
        d.rectangle([s * 0.24, s * 0.16 + wave, s * 0.96, s * 0.66 + wave],
                    outline=INK, width=ink_w)
        d.ellipse([s * 0.5, s * 0.28 + wave, s * 0.72, s * 0.54 + wave],
                  fill=p["light"], outline=INK, width=ink_w)
    elif kind == "dune":
        import benchmark_finish_25d as bf
        tex = bf.material_texture("sand", s, int(s * 0.62), seed=seed,
                                  base=(245, 205, 140))
        mask = Image.new("L", tex.size, 0)
        md = ImageDraw.Draw(mask)
        pts = [(0, tex.size[1])]
        for x in range(0, s + 1, 24):
            pts.append((x, tex.size[1] * 0.34
                        + math.sin(x / s * 5 + seed) * tex.size[1] * 0.2))
        pts.append((s, tex.size[1]))
        md.polygon(pts, fill=255)
        tex.putalpha(mask)
        img.alpha_composite(tex, (0, int(s * 0.38)))
        d = ImageDraw.Draw(img, "RGBA")
        d.line(pts[1:-1], fill=(255, 242, 210, 235), width=ink_w)

    elif kind == "magnet":  # calamita a ferro di cavallo stagione 2
        d.arc([s * 0.16, s * 0.1, s * 0.84, s * 0.78], 180, 360,
              fill=(232, 45, 62), width=int(s * 0.24))
        for x in (s * 0.16, s * 0.6):
            d.rectangle([x, s * 0.42, x + s * 0.24, s * 0.88],
                        fill=(232, 45, 62), outline=INK, width=ink_w)
            d.rectangle([x, s * 0.72, x + s * 0.24, s * 0.88],
                        fill=(240, 244, 250), outline=INK, width=ink_w)
        for i in range(5):  # linee di campo
            a = math.pi * (0.15 + i * 0.175)
            d.arc([cx - s * 0.46, cy - s * 0.2, cx + s * 0.46, cy + s * 0.62],
                  20 + i * 8, 160 - i * 8, fill=p["accent"] + (190,),
                  width=max(2, ink_w - 2))
    elif kind == "umbrella":
        cols = [(255, 90, 110), (255, 205, 60), (70, 210, 220),
                (150, 120, 255), (120, 235, 160)]
        for i in range(5):  # pannelli colorati che ruotano col seed
            a0 = 180 + i * 36
            d.pieslice([s * 0.06, s * 0.12, s * 0.94, s * 0.78], a0, a0 + 36,
                       fill=cols[(i + seed) % 5], outline=INK, width=ink_w)
        for i in range(6):  # smerli + gocce alle punte
            x = s * (0.06 + i * 0.176)
            d.ellipse([x - s * 0.045, s * 0.4, x + s * 0.045, s * 0.5],
                      fill=(170, 230, 255, 230), outline=INK, width=2)
        d.arc([s * 0.06, s * 0.12, s * 0.94, s * 0.78], 180, 360,
              fill=INK, width=ink_w + 2)
        d.line([cx, s * 0.08, cx, s * 0.86], fill=(120, 80, 45),
               width=ink_w + 3)
        d.ellipse([cx - s * 0.035, s * 0.04, cx + s * 0.035, s * 0.12],
                  fill=p["accent"], outline=INK, width=2)
        d.arc([cx - s * 0.14, s * 0.72, cx + s * 0.02, s * 0.98], 0, 180,
              fill=(120, 80, 45), width=ink_w + 3)
    elif kind == "elevator":
        d.rounded_rectangle([s * 0.18, s * 0.06, s * 0.82, s * 0.96],
                            int(s * 0.06), fill=p["deep"], outline=INK, width=ink_w)
        d.rectangle([s * 0.26, s * 0.2, s * 0.48, s * 0.9], fill=p["light"],
                    outline=INK, width=ink_w)
        d.rectangle([s * 0.52, s * 0.2, s * 0.74, s * 0.9], fill=p["base"],
                    outline=INK, width=ink_w)
        d.polygon([(cx, s * 0.08), (cx - s * 0.07, s * 0.17),
                   (cx + s * 0.07, s * 0.17)], fill=p["accent"], outline=INK)
    elif kind == "popsicle":
        d.rounded_rectangle([s * 0.3, s * 0.06, s * 0.7, s * 0.78],
                            int(s * 0.18), fill=p["accent"], outline=INK, width=ink_w)
        d.rounded_rectangle([s * 0.3, s * 0.42, s * 0.7, s * 0.62],
                            int(s * 0.08), fill=p["light"])
        d.rounded_rectangle([cx - s * 0.045, s * 0.74, cx + s * 0.045, s * 0.97],
                            int(s * 0.03), fill=(225, 185, 130), outline=INK,
                            width=ink_w)
        d.ellipse([s * 0.38, s * 0.14, s * 0.5, s * 0.34], fill=(255, 255, 255, 200))
    elif kind == "drum":
        d.ellipse([s * 0.12, s * 0.24, s * 0.88, s * 0.52], fill=p["light"],
                  outline=INK, width=ink_w)
        d.rectangle([s * 0.12, s * 0.38, s * 0.88, s * 0.8], fill=p["base"])
        d.ellipse([s * 0.12, s * 0.66, s * 0.88, s * 0.94], fill=p["deep"],
                  outline=INK, width=ink_w)
        for i in range(6):
            x = s * (0.16 + i * 0.135)
            d.line([x, s * 0.42, x + s * 0.07, s * 0.76], fill=INK, width=ink_w)
        for a in (-0.7, 0.7):  # bacchette
            d.line([cx + a * s * 0.3, s * 0.3, cx + a * s * 0.46, s * 0.06],
                   fill=(160, 110, 60), width=ink_w + 2)
            d.ellipse([cx + a * s * 0.46 - s * 0.045, s * 0.02,
                       cx + a * s * 0.46 + s * 0.045, s * 0.11],
                      fill=p["accent"], outline=INK, width=ink_w)
    elif kind == "balloon":
        d.ellipse([s * 0.2, s * 0.05, s * 0.8, s * 0.68], fill=p["accent"],
                   outline=INK, width=ink_w)
        d.ellipse([s * 0.32, s * 0.14, s * 0.5, s * 0.36], fill=(255, 255, 255, 210))
        d.polygon([(cx - s * 0.05, s * 0.68), (cx + s * 0.05, s * 0.68),
                   (cx, s * 0.76)], fill=p["deep"], outline=INK)
        pts = [(cx + math.sin(i / 3 + frame) * s * 0.05, s * (0.76 + i * 0.035))
               for i in range(7)]
        d.line(pts, fill=INK, width=max(2, ink_w - 1))
    elif kind == "clock":
        d.ellipse([s * 0.12, s * 0.12, s * 0.88, s * 0.88], fill=p["light"],
                  outline=INK, width=ink_w + 3)
        for i in range(12):
            a = i * math.pi / 6
            d.line([cx + math.cos(a) * s * 0.3, cy + math.sin(a) * s * 0.3,
                    cx + math.cos(a) * s * 0.35, cy + math.sin(a) * s * 0.35],
                   fill=INK, width=ink_w)
        a1 = frame / 8 * math.pi * 2
        d.line([cx, cy, cx + math.cos(a1) * s * 0.26, cy + math.sin(a1) * s * 0.26],
               fill=p["accent"], width=ink_w + 3)
        d.line([cx, cy, cx + s * 0.16, cy - s * 0.18], fill=INK, width=ink_w + 2)
    elif kind == "shoe":
        d.rounded_rectangle([s * 0.08, s * 0.44, s * 0.92, s * 0.78],
                            int(s * 0.14), fill=p["accent"], outline=INK, width=ink_w)
        d.rectangle([s * 0.08, s * 0.72, s * 0.92, s * 0.86], fill=p["light"],
                    outline=INK, width=ink_w)
        for i in range(4):
            x = s * (0.34 + i * 0.13)
            d.line([x, s * 0.48, x + s * 0.07, s * 0.62], fill=(255, 255, 255),
                   width=ink_w + 2)
    elif kind == "remote":
        d.rounded_rectangle([s * 0.32, s * 0.05, s * 0.68, s * 0.95],
                            int(s * 0.09), fill=(52, 56, 84), outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.09, s * 0.13, cx + s * 0.09, s * 0.31],
                   fill=(232, 40, 62), outline=INK, width=ink_w)
        for i in range(6):
            x, y = cx + (i % 2 - 0.5) * s * 0.18, s * (0.42 + (i // 2) * 0.16)
            d.ellipse([x - s * 0.05, y - s * 0.05, x + s * 0.05, y + s * 0.05],
                      fill=p["accent"], outline=INK, width=max(2, ink_w - 2))
    elif kind in ("spoon", "key"):
        metal = (205, 218, 235)
        if kind == "spoon":
            d.ellipse([s * 0.34, s * 0.06, s * 0.66, s * 0.44], fill=metal,
                       outline=INK, width=ink_w)
            d.ellipse([s * 0.41, s * 0.13, s * 0.59, s * 0.37],
                      fill=(160, 178, 205))
            d.rounded_rectangle([cx - s * 0.04, s * 0.4, cx + s * 0.04, s * 0.96],
                                int(s * 0.03), fill=metal, outline=INK, width=ink_w)
        else:
            d.ellipse([s * 0.14, s * 0.3, s * 0.52, s * 0.68], outline=(245, 195, 70),
                      width=int(s * 0.09))
            d.line([s * 0.48, cy, s * 0.9, cy], fill=(245, 195, 70),
                   width=int(s * 0.09))
            for x in (s * 0.72, s * 0.86):
                d.line([x, cy, x, cy + s * 0.16], fill=(245, 195, 70),
                       width=int(s * 0.07))
    elif kind == "gear":
        for i in range(8):
            a = i * math.pi / 4 + frame * 0.1
            x, y = cx + math.cos(a) * s * 0.34, cy + math.sin(a) * s * 0.34
            d.rounded_rectangle([x - s * 0.09, y - s * 0.09, x + s * 0.09,
                                 y + s * 0.09], int(s * 0.04), fill=p["deep"],
                                outline=INK, width=ink_w)
        d.ellipse([s * 0.2, s * 0.2, s * 0.8, s * 0.8], fill=p["base"],
                   outline=INK, width=ink_w)
        hole(cx, cy, s * 0.15, fill=p["sky"])
    elif kind == "tower":  # torre futuristica arrotondata + cupola + anello
        d.rounded_rectangle([s * 0.3, s * 0.22, s * 0.7, s * 0.96],
                            int(s * 0.1), fill=p["base"], outline=INK, width=ink_w)
        d.rectangle([s * 0.3, s * 0.62, s * 0.7, s * 0.96], fill=p["deep"])
        d.pieslice([s * 0.26, s * 0.02, s * 0.74, s * 0.42], 180, 360,
                   fill=(150, 225, 255), outline=INK, width=ink_w)
        d.ellipse([s * 0.16, s * 0.4, s * 0.84, s * 0.56],
                  outline=p["accent"], width=int(s * 0.045))
        for i in range(6):
            x = cx + math.sin(i * 1.1 + seed) * s * 0.13
            y = s * (0.3 + i * 0.1)
            d.rounded_rectangle([x - s * 0.045, y, x + s * 0.045, y + s * 0.05],
                                int(s * 0.02), fill=(120, 240, 255),
                                outline=INK, width=max(2, ink_w - 2))
        d.line([s * 0.38, s * 0.26, s * 0.38, s * 0.92],
               fill=p["light"] + (210,), width=ink_w)
    elif kind == "dome":
        d.pieslice([s * 0.08, s * 0.16, s * 0.92, s * 0.98], 180, 360,
                   fill=(150, 225, 255, 235), outline=INK, width=ink_w)
        d.polygon([(s * 0.24, s * 0.82), (s * 0.48, s * 0.24),
                   (s * 0.62, s * 0.24), (s * 0.42, s * 0.82)],
                  fill=(255, 255, 255, 150))
        d.ellipse([s * 0.06, s * 0.8, s * 0.94, s * 0.97], fill=p["base"],
                  outline=INK, width=ink_w)
        hole(cx, s * 0.86, s * 0.07, fill=p["accent"])
    elif kind == "candy-tree":
        d.rounded_rectangle([cx - s * 0.045, s * 0.52, cx + s * 0.045, s * 0.96],
                            int(s * 0.04), fill=(140, 95, 60), outline=INK,
                            width=ink_w)
        cols = [(255, 130, 180), (110, 230, 170), (255, 190, 90),
                (130, 220, 255)]
        for i, (ox, oy, r) in enumerate([(-0.2, 0.36, 0.24), (0.18, 0.34, 0.26),
                                         (0, 0.2, 0.3), (-0.05, 0.44, 0.22)]):
            col = cols[(i + seed) % 4]
            d.ellipse([cx + (ox - r) * s, s * (oy - r * 0.8),
                       cx + (ox + r) * s, s * (oy + r * 0.8)],
                      fill=col, outline=INK, width=ink_w)
            d.ellipse([cx + (ox - r * 0.55) * s, s * (oy - r * 0.55),
                       cx + (ox - r * 0.1) * s, s * (oy - r * 0.15)],
                      fill=(255, 255, 255, 190))
    elif kind == "plaza-ring":
        for i, rr in enumerate((0.44, 0.34, 0.24)):
            d.ellipse([cx - s * rr, cy - s * rr * 0.42, cx + s * rr,
                       cy + s * rr * 0.42],
                      outline=[p["accent"], p["deep"], p["light"]][i],
                      width=int(s * 0.035))
        hole(cx, cy, s * 0.08, fill=p["accent"])
    elif kind in ("cockpit", "screen"):
        d.rounded_rectangle([s * 0.06, s * 0.1, s * 0.94, s * 0.9],
                            int(s * 0.12), fill=(38, 52, 84), outline=INK,
                            width=ink_w)
        d.rounded_rectangle([s * 0.14, s * 0.18, s * 0.86, s * 0.82],
                            int(s * 0.08), fill=(18, 90, 110))
        pts = [(s * (0.2 + i * 0.09),
                s * (0.62 - abs(math.sin(i * 1.3 + frame)) * 0.3))
               for i in range(8)]
        d.line(pts, fill=(90, 255, 220), width=int(s * 0.03), joint="curve")
        for i in range(5):
            x = s * (0.24 + i * 0.13)
            d.rectangle([x, s * (0.7 - 0.08 - (i % 3) * 0.07), x + s * 0.07,
                         s * 0.7],
                        fill=[(255, 150, 90), (255, 220, 90),
                              (140, 255, 190)][i % 3])
        d.ellipse([s * 0.66, s * 0.24, s * 0.8, s * 0.38],
                  fill=(255, 170, 120), outline=(255, 240, 200), width=ink_w)
        if kind == "cockpit":
            d.ellipse([s * 0.38, s * 0.78, s * 0.62, s * 0.96],
                      fill=(240, 80, 60), outline=INK, width=ink_w)
    elif kind == "lever":
        d.rounded_rectangle([s * 0.22, s * 0.78, s * 0.78, s * 0.95],
                            int(s * 0.06), fill=(90, 100, 130), outline=INK,
                            width=ink_w)
        d.line([cx, s * 0.82, cx + wob * 3, s * 0.3], fill=(200, 215, 235),
               width=int(s * 0.07))
        d.ellipse([cx + wob * 3 - s * 0.13, s * 0.1, cx + wob * 3 + s * 0.13,
                   s * 0.36], fill=(240, 70, 60), outline=INK, width=ink_w)
        d.ellipse([cx + wob * 3 - s * 0.07, s * 0.15, cx + wob * 3 - s * 0.01,
                   s * 0.23], fill=(255, 255, 255, 220))
    elif kind == "robot-fist":
        d.rounded_rectangle([s * 0.16, s * 0.3, s * 0.84, s * 0.82],
                            int(s * 0.14), fill=(245, 248, 255), outline=INK,
                            width=ink_w)
        for i in range(4):
            x = s * (0.2 + i * 0.16)
            d.rounded_rectangle([x, s * 0.16, x + s * 0.13, s * 0.42],
                                int(s * 0.05), fill=(255, 170, 70),
                                outline=INK, width=ink_w)
        d.ellipse([s * 0.38, s * 0.48, s * 0.62, s * 0.72],
                  fill=p["accent"], outline=INK, width=ink_w)
        d.ellipse([s * 0.45, s * 0.53, s * 0.55, s * 0.63],
                  fill=(255, 255, 255, 235))
    elif kind == "horn":
        d.polygon([(s * 0.3, s * 0.92), (cx + wob, s * 0.08),
                   (s * 0.72, s * 0.92)], fill=(255, 240, 210), outline=INK)
        d.line([(s * 0.3, s * 0.92), (cx + wob, s * 0.08),
                (s * 0.72, s * 0.92)], fill=INK, width=ink_w, joint="curve")
        for i in range(3):
            y = s * (0.38 + i * 0.18)
            d.arc([cx - s * (0.1 + i * 0.05), y - s * 0.06,
                   cx + s * (0.1 + i * 0.05), y + s * 0.1], 15, 165,
                  fill=p["deep"], width=ink_w)
    elif kind in ("dizzy-stars", "energy-orb"):
        if kind == "energy-orb":
            for rr, a in ((0.42, 70), (0.32, 120), (0.22, 190)):
                d.ellipse([cx - s * rr, cy - s * rr, cx + s * rr, cy + s * rr],
                          fill=(90, 230, 255, a))
            d.ellipse([cx - s * 0.13, cy - s * 0.13, cx + s * 0.13,
                       cy + s * 0.13], fill=(255, 255, 255, 255))
        for i in range(6):
            a = frame / 8 * math.pi * 2 + i * math.pi / 3
            x, y = cx + math.cos(a) * s * 0.36, cy + math.sin(a) * s * 0.3
            r = s * 0.09
            pts = []
            for k in range(10):
                aa = k / 10 * math.pi * 2 - math.pi / 2
                rad = r if k % 2 == 0 else r * 0.45
                pts.append((x + math.cos(aa) * rad, y + math.sin(aa) * rad))
            d.polygon(pts, fill=(255, 220, 70), outline=INK)
    elif kind == "crack":
        rng2 = np.random.default_rng(seed * 7 + 3)
        for i in range(7):
            a = i / 7 * math.pi * 2 + rng2.random() * 0.4
            x, y = cx, cy
            pts = [(x, y)]
            for step in range(4):
                x += math.cos(a) * s * 0.11 + rng2.uniform(-0.03, 0.03) * s
                y += math.sin(a) * s * 0.07 + rng2.uniform(-0.02, 0.02) * s
                pts.append((x, y))
            d.line(pts, fill=(70, 60, 110, 235), width=max(3, ink_w - 1),
                   joint="curve")
        d.ellipse([cx - s * 0.07, cy - s * 0.045, cx + s * 0.07,
                   cy + s * 0.045], fill=(90, 80, 130, 220))
    elif kind in ("bridge", "waterfall", "vehicle-ring", "fur-shell",
                  "reflection", "sunglasses", "chest-core", "claw"):
        # arena remake motifs: citta' ricca, PBR/riflessi/pelliccia (pattern veri)
        if kind == "bridge":
            d.arc([s*0.04, s*0.3, s*0.96, s*0.95], 180, 360, fill=p["base"], width=int(s*0.09))
            d.line([s*0.04, s*0.62, s*0.96, s*0.62], fill=INK, width=ink_w)
            for i in range(7):
                x = s*(0.12+i*0.127); y = s*(0.62-abs(i-3)*-0.0- (0.24-abs(i-3)*0.055))
                d.line([x, y, x, s*0.62], fill=p["accent"], width=max(3, ink_w-1))
                d.ellipse([x-s*0.025, s*0.58, x+s*0.025, s*0.63], fill=(255,240,170), outline=INK)
        elif kind == "waterfall":
            for i in range(6):
                x = s*(0.3+i*0.08)+math.sin(frame+i)*s*0.012
                d.line([x, s*0.08, x+math.sin(i*2+frame)*s*0.03, s*0.82],
                       fill=(140,230,255,215), width=int(s*0.045))
            for i in range(9):
                x, y = rng.uniform(0.22,0.78)*s, rng.uniform(0.78,0.94)*s
                d.ellipse([x-s*0.05,y-s*0.03,x+s*0.05,y+s*0.03], fill=(230,250,255,220))
        elif kind == "vehicle-ring":
            d.ellipse([s*0.1,s*0.3,s*0.9,s*0.72], outline=p["accent"], width=int(s*0.07))
            d.rounded_rectangle([s*0.34,s*0.4,s*0.66,s*0.62], int(s*0.08), fill=p["base"], outline=INK, width=ink_w)
            d.ellipse([s*0.42,s*0.44,s*0.58,s*0.58], fill=(170,235,255), outline=INK, width=ink_w)
            for i in range(4):
                d.line([s*(0.02+i*0.05), s*(0.44+i*0.05), s*(0.2+i*0.05), s*(0.44+i*0.05)],
                       fill=(255,255,255,200), width=ink_w)
        elif kind == "fur-shell":
            for layer in range(5,0,-1):
                r = s*(0.16+layer*0.055)
                col = tuple(max(0,int(c*(0.72+layer*0.07))) for c in (40,205,200))
                pts=[]
                for k in range(36):
                    a=k/36*math.pi*2; rr=r*(1+0.13*math.sin(a*9+layer))
                    pts.append((cx+math.cos(a)*rr, cy+math.sin(a)*rr*0.92))
                d.polygon(pts, fill=col+(255-layer*28,))
            d.ellipse([cx-s*0.13,cy-s*0.12,cx+s*0.13,cy+s*0.12], fill=(90,235,225), outline=INK, width=ink_w)
        elif kind == "reflection":
            for i,rr in enumerate((0.42,0.32,0.22)):
                d.ellipse([cx-s*rr,cy-s*rr*0.34,cx+s*rr,cy+s*rr*0.34],
                          outline=[p["accent"],p["deep"],p["light"]][i], width=int(s*0.03))
            for i in range(8):
                x=s*(0.18+i*0.09); d.line([x,cy-s*0.2,x+math.sin(frame+i)*s*0.02,cy+s*0.22],
                                           fill=(255,255,255,170), width=max(2,ink_w-2))
        elif kind == "sunglasses":
            for sx in (0.14,0.56):
                d.rounded_rectangle([s*sx,s*0.36,s*(sx+0.3),s*0.64], int(s*0.09),
                                    fill=(25,28,48), outline=INK, width=ink_w)
                d.polygon([(s*(sx+0.05),s*0.6),(s*(sx+0.16),s*0.38),(s*(sx+0.23),s*0.38),(s*(sx+0.12),s*0.6)],
                          fill=(255,255,255,190))
            d.line([s*0.44,s*0.44,s*0.56,s*0.44], fill=INK, width=int(s*0.045))
        elif kind == "chest-core":
            d.rounded_rectangle([s*0.16,s*0.16,s*0.84,s*0.84], int(s*0.14), fill=(245,248,255), outline=INK, width=ink_w)
            d.polygon([(s*0.16,s*0.16),(cx,cy),(s*0.16,s*0.84)], fill=(255,170,70))
            d.polygon([(s*0.84,s*0.16),(cx,cy),(s*0.84,s*0.84)], fill=(255,190,90))
            for rr,a in ((0.2,90),(0.14,160)):
                d.ellipse([cx-s*rr,cy-s*rr,cx+s*rr,cy+s*rr], fill=(90,230,255,a))
            d.ellipse([cx-s*0.08,cy-s*0.08,cx+s*0.08,cy+s*0.08], fill=(255,255,255))
        else:  # claw
            for i in range(4):
                x=s*(0.24+i*0.17)
                d.polygon([(x,s*0.82),(x+s*0.07,s*0.14+abs(i-1.5)*s*0.05),(x+s*0.14,s*0.82)],
                          fill=(255,244,214), outline=INK)
            d.rounded_rectangle([s*0.16,s*0.74,s*0.9,s*0.95], int(s*0.07), fill=(40,190,185), outline=INK, width=ink_w)
    elif kind in ("raindrop", "puddle", "rainbow", "umbrella-boat",
                  "parachute", "splash-crown", "storm-cloud", "wind-swirl"):
        # Ep.12: motivi ombrelli/pioggia disegnati veri, non blob fallback
        if kind == "raindrop":
            d.polygon([(cx, s * 0.06), (cx + s * 0.3, s * 0.62),
                       (cx - s * 0.3, s * 0.62)], fill=(120, 215, 255),
                      outline=INK)
            d.ellipse([cx - s * 0.3, s * 0.38, cx + s * 0.3, s * 0.94],
                      fill=(120, 215, 255), outline=INK, width=ink_w)
            d.ellipse([cx - s * 0.18, s * 0.5, cx - s * 0.02, s * 0.78],
                      fill=(255, 255, 255, 220))
            d.ellipse([cx + s * 0.06, s * 0.66, cx + s * 0.2, s * 0.86],
                      fill=(70, 170, 240, 200))
        elif kind == "puddle":
            d.ellipse([s * 0.05, s * 0.55, s * 0.95, s * 0.92],
                      fill=(110, 205, 250), outline=INK, width=ink_w)
            for i, rr in enumerate((0.34, 0.24, 0.14)):
                d.ellipse([cx - s * rr, s * (0.735 - rr * 0.32),
                           cx + s * rr, s * (0.735 + rr * 0.32)],
                          outline=(255, 255, 255, 215 - i * 45),
                          width=max(2, ink_w - 1))
            d.pieslice([cx - s * 0.2, s * 0.5, cx + s * 0.2, s * 0.86],
                       180, 360, fill=(255, 140, 170, 110))
        elif kind == "rainbow":
            for i, col in enumerate([(255, 90, 110), (255, 170, 70),
                                     (255, 230, 90), (120, 235, 160),
                                     (80, 200, 255), (170, 130, 255)]):
                r = 0.46 - i * 0.055
                d.arc([cx - s * r, cy - s * r * 0.9, cx + s * r,
                       cy + s * r * 0.9], 180, 360, fill=col,
                      width=int(s * 0.052))
            for x in (s * 0.12, s * 0.88):
                for dx, dy, r in ((-0.08, 0.02, 0.085), (0.0, -0.03, 0.11),
                                  (0.08, 0.02, 0.085)):
                    d.ellipse([s * (x / s + dx - r), s * (0.52 + dy - r),
                               s * (x / s + dx + r), s * (0.52 + dy + r)],
                              fill=(255, 255, 255), outline=INK,
                              width=max(2, ink_w - 1))
        elif kind == "umbrella-boat":  # ombrello capovolto = scafo
            d.pieslice([s * 0.05, s * 0.18, s * 0.95, s * 0.98], 0, 180,
                       fill=p["base"], outline=INK, width=ink_w)
            for i in range(1, 5):
                x = s * (0.05 + i * 0.18)
                d.arc([x - s * 0.1, s * 0.18, x + s * 0.1, s * 0.98],
                      90, 270, fill=p["deep"], width=ink_w)
            d.line([cx, s * 0.58, cx, s * 0.14], fill=(120, 80, 45),
                   width=ink_w + 3)
            d.polygon([(cx, s * 0.14), (cx + s * 0.3, s * 0.3),
                       (cx, s * 0.42)], fill=p["accent"], outline=INK)
            for i in range(4):
                x = s * (0.14 + i * 0.22)
                d.arc([x - s * 0.1, s * 0.78, x + s * 0.1, s * 0.98],
                      180, 360, fill=(170, 230, 255), width=ink_w)
        elif kind == "parachute":  # cupola ombrello + funi
            d.pieslice([s * 0.05, s * 0.04, s * 0.95, s * 0.66], 180, 360,
                       fill=p["accent"], outline=INK, width=ink_w)
            for i in range(1, 5):
                x = s * (0.05 + i * 0.18)
                d.arc([x - s * 0.09, s * 0.04, x + s * 0.09, s * 0.66],
                      270, 90, fill=p["base"], width=ink_w)
            for x in (s * 0.1, s * 0.34, s * 0.66, s * 0.9):
                d.line([x, s * 0.36, cx, s * 0.88], fill=INK,
                       width=max(2, ink_w - 1))
            d.ellipse([cx - s * 0.07, s * 0.82, cx + s * 0.07, s * 0.96],
                      fill=p["light"], outline=INK, width=ink_w)
        elif kind == "splash-crown":
            for i in range(7):
                a = math.pi * (0.12 + i * 0.127)
                x = cx + math.cos(a) * s * 0.36
                y = s * 0.82 - math.sin(a) * s * 0.5
                d.line([cx + math.cos(a) * s * 0.14, s * 0.82, x, y],
                       fill=(130, 220, 255), width=ink_w + 2)
                d.ellipse([x - s * 0.045, y - s * 0.045, x + s * 0.045,
                           y + s * 0.045], fill=(170, 235, 255),
                          outline=INK, width=2)
            d.ellipse([s * 0.14, s * 0.72, s * 0.86, s * 0.96],
                      fill=(110, 205, 250), outline=INK, width=ink_w)
        elif kind == "storm-cloud":
            body = (96, 104, 150)
            for x, y, r in ((0.3, 0.52, 0.24), (0.52, 0.4, 0.3),
                            (0.74, 0.52, 0.24)):
                d.ellipse([s * (x - r), s * (y - r * 0.8), s * (x + r),
                           s * (y + r * 0.8)], fill=body, outline=INK,
                          width=ink_w)
            d.rectangle([s * 0.14, s * 0.5, s * 0.9, s * 0.68], fill=body)
            d.ellipse([cx - s * 0.2, s * 0.28, cx + s * 0.05, s * 0.44],
                      fill=(150, 160, 200, 200))
            for i in range(5):  # pioggia sotto la nube
                x = s * (0.24 + i * 0.13)
                d.line([x, s * 0.74, x - s * 0.05, s * 0.92],
                       fill=(130, 220, 255), width=ink_w)
        else:  # wind-swirl
            for i, rr in enumerate((0.42, 0.3, 0.18)):
                d.arc([cx - s * rr, cy - s * rr * 0.72, cx + s * rr,
                       cy + s * rr * 0.72], 300 - i * 40, 210 + i * 30,
                      fill=(190, 240, 255, 235 - i * 45),
                      width=ink_w + 3 - i)
            for i in range(4):
                x = s * (0.16 + i * 0.22)
                d.line([x, s * 0.86, x + s * 0.16, s * 0.8],
                       fill=(190, 240, 255, 200), width=ink_w)
    else:  # fallback blob dipinto, mai vuoto
        d.ellipse([s * 0.14, s * 0.14, s * 0.86, s * 0.86], fill=p["base"],
                  outline=INK, width=ink_w)
        hole(cx, cy, s * 0.16)
    out = img.resize((size, size), Image.LANCZOS)
    out = _finish(out, seed + frame)
    _CACHE[key] = out
    return out


def draw_part(part, size=192, seed=0, owner="criceto"):
    """Parte separata da sovrapporre: mani con dita, bocche, occhi, ecc."""
    key = ("part", part, size, seed, owner)
    if key in _CACHE:
        return _CACHE[key]
    s = size * 2
    img = Image.new("RGBA", (s, s), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = s / 2, s / 2
    skin = {"criceto": (255, 205, 150), "astronauta": (255, 220, 195),
            "aion": (150, 200, 235)}.get(owner, (255, 215, 180))
    ink_w = max(3, int(s * 0.024))
    if part in ("mano-esita", "mano-preme", "mano-pollice"):
        import benchmark_finish_25d as bf
        pose = {"mano-esita": "hesitate", "mano-preme": "press",
                "mano-pollice": "thumbs"}[part]
        out = bf.hand_pose(pose, size, owner=owner, phase=seed / 6)
        _CACHE[key] = out
        return out
    if part == "sopracciglio":
        lift = (seed % 3 - 1) * s * 0.05
        d.arc([cx - s * 0.3, cy - s * 0.16 + lift, cx + s * 0.3,
               cy + s * 0.2 + lift], 190, 345, fill=INK, width=ink_w + 7)
        out = _finish(img.resize((size, size), Image.LANCZOS), seed)
        _CACHE[key] = out
        return out
    if part.startswith("mano"):
        spread = {"mano-aperta": 1.0, "mano-pugno": 0.25,
                  "mano-indica": 0.5}[part]
        for i in range(4):
            a = -0.9 + i * 0.55 * spread + seed * 0.03
            ln = s * (0.3 if part != "mano-indica" or i == 1 else 0.16)
            x1, y1 = cx + math.sin(a) * ln, cy - math.cos(a) * ln
            d.line([cx, cy, x1, y1], fill=INK, width=int(s * 0.11))
            d.line([cx, cy, x1, y1], fill=skin, width=int(s * 0.075))
            d.ellipse([x1 - s * 0.05, y1 - s * 0.05, x1 + s * 0.05, y1 + s * 0.05],
                      fill=skin, outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.17, cy - s * 0.1, cx + s * 0.17, cy + s * 0.24],
                  fill=skin, outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.1, cy - s * 0.04, cx + s * 0.02, cy + s * 0.08],
                  fill=(255, 255, 255, 170))
    elif part.startswith("bocca"):
        if part == "bocca-wow":
            d.ellipse([cx - s * 0.14, cy - s * 0.18, cx + s * 0.14, cy + s * 0.2],
                      fill=(120, 40, 70), outline=INK, width=ink_w)
            d.ellipse([cx - s * 0.09, cy + s * 0.04, cx + s * 0.09, cy + s * 0.18],
                      fill=(255, 130, 160))
        elif part == "bocca-risata":
            d.pieslice([cx - s * 0.3, cy - s * 0.24, cx + s * 0.3, cy + s * 0.3],
                       0, 180, fill=(120, 40, 70), outline=INK, width=ink_w)
            d.rectangle([cx - s * 0.26, cy - s * 0.02, cx + s * 0.26, cy + s * 0.07],
                        fill=(255, 255, 255))
            d.pieslice([cx - s * 0.18, cy + s * 0.02, cx + s * 0.18, cy + s * 0.28],
                       0, 180, fill=(255, 130, 160))
        else:
            d.arc([cx - s * 0.28, cy - s * 0.2, cx + s * 0.28, cy + s * 0.22],
                  15, 165, fill=INK, width=ink_w + 4)
    elif part == "occhio":
        d.ellipse([cx - s * 0.2, cy - s * 0.27, cx + s * 0.2, cy + s * 0.27],
                  fill=(255, 255, 255), outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.09, cy - s * 0.12, cx + s * 0.09, cy + s * 0.12],
                  fill=(30, 24, 54))
        d.ellipse([cx - s * 0.05, cy - s * 0.16, cx + s * 0.02, cy - s * 0.06],
                  fill=(255, 255, 255))
    elif part == "piede":
        d.ellipse([cx - s * 0.3, cy - s * 0.12, cx + s * 0.34, cy + s * 0.18],
                  fill=(255, 92, 168), outline=INK, width=ink_w)
        d.rectangle([cx - s * 0.3, cy + s * 0.08, cx + s * 0.34, cy + s * 0.18],
                    fill=(255, 255, 255), outline=INK, width=ink_w)
    elif part == "orecchio":
        d.ellipse([cx - s * 0.24, cy - s * 0.3, cx + s * 0.24, cy + s * 0.3],
                  fill=skin, outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.13, cy - s * 0.18, cx + s * 0.13, cy + s * 0.18],
                  fill=(255, 170, 200))
    elif part == "coda":
        pts = [(cx - s * 0.3 + i * s * 0.06,
                cy + math.sin(i * 0.9 + seed) * s * 0.14) for i in range(11)]
        d.line(pts, fill=INK, width=int(s * 0.09))
        d.line(pts, fill=(255, 170, 190), width=int(s * 0.055))
    elif part == "casco":
        d.ellipse([cx - s * 0.38, cy - s * 0.38, cx + s * 0.38, cy + s * 0.38],
                  outline=(170, 235, 255, 240), width=ink_w + 4)
        d.arc([cx - s * 0.32, cy - s * 0.34, cx + s * 0.1, cy + s * 0.05],
              150, 285, fill=(255, 255, 255, 235), width=ink_w + 3)
    elif part == "zaino":
        d.rounded_rectangle([cx - s * 0.24, cy - s * 0.34, cx + s * 0.24,
                             cy + s * 0.36], int(s * 0.1), fill=(38, 198, 255),
                            outline=INK, width=ink_w)
        for side in (-1, 1):
            x = cx + side * s * 0.13
            d.rounded_rectangle([x - s * 0.08, cy - s * 0.44, x + s * 0.08,
                                 cy + s * 0.1], int(s * 0.06),
                                fill=(220, 235, 250), outline=INK, width=ink_w)
        d.ellipse([cx - s * 0.07, cy + s * 0.08, cx + s * 0.07, cy + s * 0.22],
                  fill=(232, 40, 62), outline=INK, width=ink_w)
    out = _finish(img.resize((size, size), Image.LANCZOS), seed)
    _CACHE[key] = out
    return out


# ------------------------------------------------------- tile seamless
def seamless_tile(motif="holes", theme="formaggio", size=360, seed=0,
                  light="giorno", bg=None):
    """Tile paesaggio seamless: motivi disegnati anche wrappati ai bordi."""
    p = palette(theme, light)
    tile = Image.new("RGBA", (size, size), (bg or p["base"]) + (255,))
    rng = np.random.default_rng(seed * 977 + 13)
    spots = [(rng.random(), rng.random(), rng.uniform(0.32, 0.62))
             for _ in range(7)]
    for i, (ux, uy, us) in enumerate(spots):
        spr = draw_motif(motif, int(size * us), theme, seed + i, light,
                         frame=i)
        for dx in (-size, 0, size):
            for dy in (-size, 0, size):
                tile.alpha_composite(
                    spr, (int(ux * size - spr.size[0] / 2 + dx),
                          int(uy * size - spr.size[1] / 2 + dy)))
    return tile


def seamless_score(tile):
    """0 = perfetto: differenza media tra bordi opposti (wrap)."""
    arr = np.asarray(tile.convert("RGB")).astype(np.float32)
    return float((np.abs(arr[:, 0] - arr[:, -1]).mean()
                  + np.abs(arr[0, :] - arr[-1, :]).mean()) / 2)


def tile_strip(motif, theme, w, h, seed=0, light="giorno", bg=None,
               tile_size=360):
    tile = seamless_tile(motif, theme, tile_size, seed, light, bg)
    strip = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    for x in range(0, w, tile_size):
        for y in range(0, h, tile_size):
            strip.alpha_composite(tile, (x, y))
    return strip.crop((0, 0, w, h))


# ------------------------------------------------------------- cicli/layout
def cycle_transform(cycle, t, speed=1.0):
    """(dx, dy, rot, squash, phase12) del ciclo di animazione a tempo t."""
    u = t * speed
    if cycle == "run":
        return (math.sin(u * 9) * 14, -abs(math.sin(u * 9)) * 46,
                math.sin(u * 9) * 9, math.sin(u * 18) * 0.5, int(u * 14) % 12)
    if cycle == "walk":
        return (math.sin(u * 5) * 8, -abs(math.sin(u * 5)) * 22,
                math.sin(u * 5) * 5, math.sin(u * 10) * 0.3, int(u * 8) % 12)
    if cycle == "bounce":
        b = abs(math.sin(u * 4.6))
        return (0, -b * 130, math.sin(u * 4.6) * 8, (0.5 - b) * 1.2,
                int(u * 9) % 12)
    if cycle == "wave":
        return (math.sin(u * 3) * 18, -abs(math.sin(u * 3.6)) * 55,
                math.sin(u * 3.6) * 10, math.sin(u * 7.2) * 0.4, int(u * 9) % 12)
    if cycle == "dance":
        return (math.sin(u * 4.4) * 55, -abs(math.sin(u * 4.4)) * 95,
                math.sin(u * 4.4) * 14, math.sin(u * 8.8) * 0.6, int(u * 11) % 12)
    if cycle == "surf":
        return (math.sin(u * 2.6) * 30, math.sin(u * 5.2) * 70,
                math.cos(u * 5.2) * 20, math.sin(u * 5.2) * 0.4, int(u * 9) % 12)
    return (0, 0, 0, 0, int(u * 9) % 12)


def quantize_time(t, timing="twos", fps=60):
    """Timing animazione: ones=ogni frame, twos=30 disegni/s, threes=20."""
    step = {"ones": 1, "twos": 2, "threes": 3, "fours": 4}.get(timing, 2)
    return math.floor(t * fps / step) * step / fps


@dataclass
class Layer:
    """Un disegno nel layout: cambiare questi campi = animare la scena."""
    sprite: object = None          # PIL RGBA oppure callable(t)->RGBA
    x: float = 0.0
    y: float = 0.0
    scale: float = 1.0
    rot: float = 0.0
    alpha: float = 1.0
    parallax: float = 0.0          # 0 lontano .. 1 primo piano
    cycle: str = ""
    timing: str = "twos"
    phase: float = 0.0
    flip: bool = False


def place(img, sprite, cx, cy, rot=0.0, scale=1.0, alpha=1.0, flip=False):
    sp = sprite
    if flip:
        sp = sp.transpose(Image.FLIP_LEFT_RIGHT)
    if abs(scale - 1) > 0.01:
        sp = sp.resize((max(8, int(sp.size[0] * scale)),
                        max(8, int(sp.size[1] * scale))), Image.BILINEAR)
    if abs(rot) > 0.4:
        sp = sp.rotate(-rot, resample=Image.BILINEAR, expand=True)
    if alpha < 0.999:
        a = sp.split()[3].point(lambda v: int(v * alpha))
        sp = sp.copy()
        sp.putalpha(a)
    img.alpha_composite(sp, (int(cx - sp.size[0] / 2),
                             int(cy - sp.size[1] / 2)))


def compose(base, layers, t, camera_x=0.0, camera_y=0.0):
    """Compone il layout al tempo t: swap/offset/parallasse/cicli."""
    img = base.copy()
    for layer in layers:
        lt = quantize_time(t + layer.phase, layer.timing)
        sprite = layer.sprite(lt) if callable(layer.sprite) else layer.sprite
        dx = dy = rot = 0.0
        if layer.cycle:
            dx, dy, rot, _sq, _ph = cycle_transform(layer.cycle, lt)
        place(img, sprite,
              layer.x + dx - camera_x * layer.parallax,
              layer.y + dy - camera_y * layer.parallax,
              layer.rot + rot, layer.scale, layer.alpha, layer.flip)
    return img


def layout_variants(theme, layout, n=6):
    """Varianti layout deterministiche (posizioni pattern) per una scena."""
    rng = np.random.default_rng(abs(hash((theme, layout))) % 100000)
    variants = []
    for v in range(n):
        spots = []
        for i in range(14):
            spots.append(dict(motif=MOTIFS[(i * 3 + v) % len(MOTIFS)],
                              x=float(rng.uniform(0, 720)),
                              y=float(rng.uniform(120, 1180)),
                              scale=float(rng.uniform(0.35, 1.15)),
                              rot=float(rng.uniform(-16, 16)),
                              layer=LAYERS[i % len(LAYERS)]))
        variants.append(spots)
    return variants


# ------------------------------------------------------------- export/QA
def export_library(out_dir, per_motif=8, size=256):
    """Materializza PNG veri: motivi x temi campione + parti + tile."""
    os.makedirs(out_dir, exist_ok=True)
    records = []
    themes = list(THEMES)[:5]
    for theme in themes:
        for motif in MOTIFS:
            for v in range(per_motif // 2):
                img = draw_motif(motif, size, theme, seed=v, frame=v)
                name = f"{theme}-{motif}-v{v}.png"
                path = os.path.join(out_dir, name)
                img.save(path)
                records.append(dict(file=name, kind="motif", theme=theme,
                                    motif=motif,
                                    sha256=hashlib.sha256(open(path, "rb").read()).hexdigest(),
                                    bytes=os.path.getsize(path)))
    for part in PARTS:
        for v in range(6):
            img = draw_part(part, 192, seed=v)
            name = f"part-{part}-v{v}.png"
            path = os.path.join(out_dir, name)
            img.save(path)
            records.append(dict(file=name, kind="part", part=part,
                                sha256=hashlib.sha256(open(path, "rb").read()).hexdigest(),
                                bytes=os.path.getsize(path)))
    for theme in THEMES:
        tile = seamless_tile("holes", theme, 360, seed=3)
        name = f"tile-{theme}-holes.png"
        path = os.path.join(out_dir, name)
        tile.save(path)
        records.append(dict(file=name, kind="seamless-tile", theme=theme,
                            seamless_score=round(seamless_score(tile), 2),
                            sha256=hashlib.sha256(open(path, "rb").read()).hexdigest(),
                            bytes=os.path.getsize(path)))
    manifest = dict(version=1, style="livello2+dipinto pattern/layout",
                    catalog=stats(), exported=len(records), records=records)
    with open(os.path.join(out_dir, "pattern-manifest.json"), "w",
              encoding="utf-8") as fh:
        json.dump(manifest, fh, ensure_ascii=False, indent=1)
    return manifest


def qa():
    cat = get_catalog()
    ids = [c["id"] for c in cat]
    checks = dict(
        catalog_total=len(cat),
        unique_ids=len(set(ids)) == len(ids),
        motifs_drawn=all(draw_motif(m, 128, "formaggio", 1).split()[3].getbbox()
                         for m in MOTIFS),
        parts_drawn=all(draw_part(p, 128, 1).split()[3].getbbox()
                        for p in PARTS),
        seamless_holes=round(seamless_score(
            seamless_tile("holes", "formaggio", 360, 3)), 2),
        search_cheese=len(search("formaggio wedge ground")),
        timing_twos=quantize_time(0.051, "twos") < 0.051,
    )
    checks["ok"] = bool(checks["unique_ids"] and checks["motifs_drawn"]
                        and checks["parts_drawn"] and checks["search_cheese"]
                        and checks["timing_twos"])
    return checks


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "stats"
    if cmd == "stats":
        print(json.dumps(stats(), indent=1))
    elif cmd == "qa":
        print(json.dumps(qa(), indent=1))
    elif cmd == "search":
        for e in search(" ".join(sys.argv[2:])):
            print(e["id"], "|", e["tags"])
    elif cmd == "export":
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(
            "~/workspace/aion-pattern-library")
        m = export_library(out)
        print("exported", m["exported"], "->", out)
