"""Memoria asset AION: libreria continua di ambienti, sfondi, personaggi e
strumenti di scena, sempre nello stile nostro (Livello 2 medio cel shading).

Il motore parte da qualcosa: prima di generare, descrivi/autonomia cercano
in libreria (retrieve-first) e riusano asset coerenti; se manca qualcosa,
la pipeline lo crea in stile, lo controlla (QA), lo deduplica e lo aggiunge
al catalogo versionato. Cosi' la memoria cresce a ogni episodio.

Dati: catalogo testuale versionato in studio/asset_library/manifest.json
(nel repo). File PNG generati: fuori dal repo, in ~/workspace/aion-asset-library
(o --root), per non gonfiare git con binari.

CLI:
  python3 studio/asset_memory_25d.py seed [--root DIR]     # semina libreria
  python3 studio/asset_memory_25d.py grow --batch 24       # nuovi asset in stile
  python3 studio/asset_memory_25d.py search "pianeta gelatina criceto"
  python3 studio/asset_memory_25d.py qa                    # coerenza + dedupe
  python3 studio/asset_memory_25d.py sheet --out sheet.png # foglio campioni
  python3 studio/asset_memory_25d.py stats
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import random
import re
import sys
from pathlib import Path

MANIFEST_PATH = Path(__file__).resolve().parent / "asset_library" / "manifest.json"
DEFAULT_ROOT = Path.home() / "workspace" / "aion-asset-library"
STYLE = "livello2-cel"
VERSION = 1

# Palette firma AION + toni cel (core/ombra/base/highlight derivati per tinta).
PALETTE = {
    "rosa": (255, 92, 168), "viola": (122, 82, 220), "giallo": (255, 205, 45),
    "azzurro": (64, 190, 255), "menta": (84, 230, 190), "corallo": (255, 120, 90),
    "indaco": (48, 44, 110), "crema": (255, 243, 214), "outline": (52, 40, 92),
}

CHARACTERS = [
    # id, nome IT, colore base, tratti identitari, tag
    ("astronauta", "Astronauta", (245, 248, 255), "casco vetro, zaino bombole, pulsante rosso", "orbit eroe spazio casco"),
    ("alieno", "Alieno verde", (110, 230, 130), "antenne, occhi enormi, tre dita", "orbit alieno pianeta"),
    ("robotino", "Robotino", (170, 200, 230), "antenna lampadina, pannello petto, ruote", "orbit robot metallo"),
    ("aion", "AION", (255, 190, 70), "criniera, muso squalo, dente oro, smoking, cravatta gazzella", "mascotte presentatore arena"),
    ("criceto", "Criceto", (255, 170, 90), "guance piene, dentini, sneakers", "gara eroe piccolo"),
    ("papera", "Papera", (255, 225, 80), "becco arancio, ala azzurra, ciuffo", "gara rivale"),
    ("cavernicolo", "Cavernicolo", (240, 180, 130), "clava, pelle maculata, capelli selvaggi", "arena caccia preistoria"),
    ("gorilla", "Gorilla", (90, 90, 120), "petto possente, sopracciglia, pugni enormi", "arena mostro"),
    ("carota", "Carota vivente", (255, 130, 45), "foglie-capelli, lentiggini, guanti bianchi, sneakers", "riferimento livello2 orto"),
    ("banana", "Banana pilota", (255, 215, 60), "buccia aperta, occhiali gara", "gara pilota"),
    ("fragola", "Fragola pilota", (255, 70, 110), "semi, fogliolina, guance rosa", "gara pilota"),
    ("pinguino", "Pinguino pilota", (70, 90, 140), "pancia crema, sciarpa azzurra", "gara pilota neve"),
    ("cipolla", "Cipolla pilota", (240, 220, 255), "strati viola, ciuffo verde, lacrime comiche", "gara pilota"),
    ("cavaliere", "Cavaliere", (190, 200, 220), "elmo piuma rosa, scudo, mantello viola", "arena umano"),
]
POSES = ["stand", "run", "jump", "celebrate", "fall", "point"]
EXPRESSIONS = ["neutra", "felice", "sorpresa", "determinata", "spaventata", "innamorata"]
PARTS = ["testa", "occhi", "bocca", "braccia", "gambe", "accessorio"]

ENVIRONMENTS = [
    # id, nome, cielo, suolo, accento, elementi, tag
    ("gelatina", "Pianeta Gelatina", (90, 60, 180), (255, 92, 168), (84, 230, 190), "cupole gelatina, bolle, occhio gigante", "orbit rimbalzo rosa"),
    ("specchio", "Pianeta Specchio", (40, 40, 100), (150, 220, 255), (255, 92, 200), "monolito specchio, pavimento riflettente", "orbit riflesso doppio"),
    ("calzini", "Pianeta Calzini", (70, 90, 190), (255, 205, 45), (255, 120, 90), "vortice lavatrice, calzini giganti", "orbit inseguimento"),
    ("lumache", "Pianeta Lumache Turbo", (60, 160, 190), (110, 230, 130), (255, 205, 45), "pista bava lucida, gusci casco", "orbit gara veloce"),
    ("bolle", "Pianeta Bolle", (64, 160, 255), (170, 235, 255), (255, 160, 220), "bolle pesce, coralli", "orbit acqua pesci"),
    ("formaggio", "Pianeta Formaggio", (255, 170, 80), (255, 205, 45), (255, 140, 60), "buchi, topi, fette", "orbit topi"),
    ("gravita", "Pianeta Gravita Pazza", (80, 50, 160), (150, 110, 255), (84, 230, 190), "isole fluttuanti, frecce su giu", "orbit salti"),
    ("denti", "Pianeta Denti", (255, 180, 200), (255, 243, 214), (255, 92, 168), "denti montagne, spazzolino ponte", "orbit bocca"),
    ("eco", "Pianeta Eco Visiva", (50, 60, 140), (100, 200, 255), (255, 255, 255), "onde concentriche, copie ritardo", "orbit eco"),
    ("punto", "Pianeta Punto Interrogativo", (60, 50, 130), (255, 205, 45), (255, 92, 168), "punti interrogativi rocce, porte", "orbit mistero"),
    ("arena", "AION ARENA", (70, 45, 140), (240, 205, 150), (255, 205, 45), "colosseo, folla, torce, banner viola", "arena scontro"),
    ("vulcano", "Vulcano Grand Prix", (90, 40, 70), (60, 50, 70), (255, 110, 40), "lava, massi, tunnel, arco basalto", "gara lava"),
    ("savana", "Savana", (120, 205, 255), (255, 205, 110), (255, 140, 60), "acacie, erba alta, bufali lontani", "caccia natura"),
    ("neon", "Citta Neon", (35, 30, 90), (60, 60, 120), (255, 92, 200), "palazzi neon, insegne forme, pioggia luce", "citta notte gara"),
    ("spiaggia", "Spiaggia", (110, 215, 255), (255, 235, 180), (64, 190, 255), "ombrelloni, onde, castello sabbia", "mare estate"),
    ("caramelle", "Mondo Caramelle", (255, 180, 225), (255, 220, 240), (255, 92, 168), "lecca-lecca, fiumi cioccolato, cupcake", "dolce festa"),
    ("spazio", "Spazio profondo", (25, 22, 70), (48, 44, 110), (255, 255, 255), "stelle, nebulose, pianetini, comete", "orbit teleport stelle"),
    ("stazione", "Stazione orbitale", (50, 60, 120), (150, 170, 200), (255, 205, 45), "moduli, oblò, pannelli solari", "orbit base"),
]
PROPS = ["pulsante-rosso", "trofeo-oro", "clava", "scudo", "spada-giocattolo",
         "zaino-jet", "casco-bolla", "panettone", "pizza", "formaggio-fetta",
         "calzino-gigante", "bolla-pesce", "monolito", "bandiera-traguardo",
         "semaforo-gara", "coppa-confetti", "ombrello", "cannocchiale",
         "chiave-inglese", "batteria", "cuore", "stella", "punto-interrogativo",
         "portale-teleport"]
EFFECTS = ["teleport-spirale", "particelle", "scia-velocita", "shockwave",
           "polvere", "scintille", "bolle", "coriandoli", "speed-lines",
           "cuori", "stelle-ko", "sudore", "fumo", "fuochi-artificio",
           "pioggia", "neve", "braci", "glow"]
LIGHT_RIGS = ["giorno-cartoon", "tramonto-caldo", "notte-neon", "arena-torcie",
              "spazio-rim", "sottacqua", "festa-colorata", "dramma-spot"]
CAMERA_PRESETS = ["whip-pan", "push-in", "pull-back", "orbit", "tracking",
                  "crash-zoom", "dutch-angle", "low-hero", "top-down",
                  "handheld-shake", "slow-mo", "match-cut"]
GAG_BEATS = ["arrivo-teleport", "regola-assurda", "inseguimento", "quasi-preso",
             "inghiottito", "rimbalzi-catena", "slow-mo-snap", "danza-cerchio",
             "clandestino", "fotofinish", "scambio-posto", "gravita-inversa",
             "pioggia-oggetti", "creatura-gigante", "high-five", "cliffhanger"]
PALETTES = ["aion-firma", "gelatina-rosa", "specchio-ciano", "vulcano-lava",
            "savana-calda", "neon-notte", "spiaggia-azzurra", "caramelle-pastello",
            "spazio-indaco", "formaggio-oro", "bolle-acqua", "arena-viola"]
MATERIALS = ["gelatina", "specchio", "metallo", "stoffa", "formaggio", "asfalto",
             "vetro-casco", "pelliccia", "pelle", "legno", "ghiaccio", "cioccolato"]


def _tones(base):
    def scale(f):
        return tuple(max(0, min(255, int(c * f))) for c in base)
    return {"core": scale(0.55), "ombra": scale(0.78), "base": tuple(base),
            "highlight": scale(1.18)}


def build_catalog():
    """Catalogo seed completo: record con ricetta di generazione e tag."""
    assets = []
    for cid, name, base, traits, tags in CHARACTERS:
        assets.append({"id": f"char/{cid}", "kind": "character", "name": name,
                       "style": STYLE, "base": list(base), "tones": _tones(base),
                       "traits": traits, "tags": f"{cid} {tags} personaggio livello2",
                       "recipe": "sheet:front+side+back, poses, expressions, parts"})
        for pose in POSES:
            assets.append({"id": f"char/{cid}/pose/{pose}", "kind": "pose",
                           "name": f"{name} · {pose}", "style": STYLE,
                           "tags": f"{cid} posa {pose}", "parent": f"char/{cid}"})
        for expr in EXPRESSIONS:
            assets.append({"id": f"char/{cid}/expr/{expr}", "kind": "expression",
                           "name": f"{name} · {expr}", "style": STYLE,
                           "tags": f"{cid} espressione {expr}", "parent": f"char/{cid}"})
        for part in PARTS:
            assets.append({"id": f"char/{cid}/part/{part}", "kind": "part",
                           "name": f"{name} · {part}", "style": STYLE,
                           "tags": f"{cid} parte {part} strato", "parent": f"char/{cid}"})
    for eid, name, sky, ground, accent, elements, tags in ENVIRONMENTS:
        assets.append({"id": f"env/{eid}", "kind": "environment", "name": name,
                       "style": STYLE, "sky": list(sky), "ground": list(ground),
                       "accent": list(accent), "elements": elements,
                       "tags": f"{eid} ambiente sfondo {tags}",
                       "recipe": "plate:sky+far+mid+ground+fg parallax"})
        for layer in ("far", "mid", "fg"):
            assets.append({"id": f"env/{eid}/layer/{layer}", "kind": "bg-layer",
                           "name": f"{name} · {layer}", "style": STYLE,
                           "tags": f"{eid} sfondo strato {layer} parallasse",
                           "parent": f"env/{eid}"})
    for kind, names, extra in (
            ("prop", PROPS, "oggetto"), ("effect", EFFECTS, "effetto fx"),
            ("light-rig", LIGHT_RIGS, "luci rig"), ("camera", CAMERA_PRESETS, "camera movimento"),
            ("gag-beat", GAG_BEATS, "gag beat azione"), ("palette", PALETTES, "colori palette"),
            ("material", MATERIALS, "materiale superficie")):
        for n in names:
            assets.append({"id": f"{kind}/{n}", "kind": kind,
                           "name": n.replace("-", " ").title(), "style": STYLE,
                           "tags": f"{n} {extra}"})
    return {"version": VERSION, "style": STYLE, "assets": assets}


def save_manifest(catalog, path=MANIFEST_PATH):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(catalog, ensure_ascii=False, indent=1), encoding="utf-8")
    return path


def load_manifest(path=MANIFEST_PATH):
    p = Path(path)
    if p.exists():
        return json.loads(p.read_text(encoding="utf-8"))
    return build_catalog()


def stats(catalog):
    counts = {}
    for a in catalog["assets"]:
        counts[a["kind"]] = counts.get(a["kind"], 0) + 1
    return {"total": len(catalog["assets"]), "by_kind": counts,
            "style": catalog.get("style"), "version": catalog.get("version")}


# ------------------------------------------------------------- generazione PNG
def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def draw_environment(env, size=(540, 960), variant=0):
    """Plate ambiente procedurale in stile: cielo, piani, suolo, elementi."""
    from PIL import Image, ImageDraw
    w, h = size
    sky, ground, accent = tuple(env["sky"]), tuple(env["ground"]), tuple(env["accent"])
    rng = random.Random(hash(env["id"]) % 9999 + variant * 131)
    im = Image.new("RGB", size, sky)
    d = ImageDraw.Draw(im, "RGBA")
    for y in range(h):  # gradiente cielo -> orizzonte
        d.line([(0, y), (w, y)], fill=_lerp(sky, _lerp(sky, (255, 255, 255), .35), y / h))
    for _ in range(70):  # stelle/particelle lontane
        x, y, r = rng.uniform(0, w), rng.uniform(0, h * .55), rng.uniform(1, 3.4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 255, 170))
    horizon = int(h * .68)
    for depth, (col, base_y, amp) in enumerate((
            (_lerp(sky, ground, .45), horizon - 90, 60),
            (_lerp(sky, ground, .7), horizon - 35, 45))):  # colline far/mid
        pts = [(x, base_y - abs(math.sin(x / (90 - depth * 25) + variant)) * amp)
               for x in range(0, w + 20, 20)]
        d.polygon(pts + [(w, h), (0, h)], fill=col + (255,))
    d.rectangle([0, horizon, w, h], fill=ground)  # suolo
    d.ellipse([-w * .2, horizon - 26, w * 1.2, horizon + 90],
              fill=_lerp(ground, (255, 255, 255), .18))  # luce suolo
    for _ in range(14):  # elementi/props stilizzati (cupole, rocce, cristalli)
        x, y = rng.uniform(20, w - 20), rng.uniform(horizon + 10, h - 30)
        s = rng.uniform(14, 52) * (0.5 + (y - horizon) / (h - horizon))
        col = accent if rng.random() < .5 else _lerp(ground, (0, 0, 0), .25)
        if rng.random() < .5:
            d.pieslice([x - s, y - s, x + s, y + s], 180, 360, fill=col,
                       outline=PALETTE["outline"], width=3)
        else:
            d.polygon([(x, y - s * 1.5), (x - s * .6, y), (x + s * .6, y)],
                      fill=col, outline=PALETTE["outline"])
    for _ in range(26):  # primo piano: ciuffi/punti, profondita'
        x, y = rng.uniform(0, w), rng.uniform(h * .86, h)
        d.ellipse([x, y, x + rng.uniform(8, 30), y + 6],
                  fill=_lerp(ground, (0, 0, 0), .35) + (200,))
    return im


def draw_character_card(char, size=(420, 560)):
    """Scheda personaggio procedurale Livello 2: forme tonde, 4 toni, occhi."""
    from PIL import Image, ImageDraw
    w, h = size
    base = tuple(char["base"]); tones = _tones(base)
    im = Image.new("RGB", size, (255, 248, 238))
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([w * .18, h * .78, w * .82, h * .9], fill=(0, 0, 0, 60))  # ombra
    cx, cy, r = w / 2, h * .42, w * .3
    d.ellipse([cx - r, cy - r * 1.15, cx + r, cy + r * 1.35], fill=tones["base"],
              outline=PALETTE["outline"], width=6)  # corpo/testa tonda
    d.pieslice([cx - r, cy - r * 1.15, cx + r, cy + r * 1.35], 300, 80,
               fill=tones["ombra"])  # banda ombra cel
    d.ellipse([cx - r * .62, cy - r * .95, cx - r * .1, cy - r * .45],
              fill=tones["highlight"])  # highlight
    for sgn in (-1, 1):  # occhi grandi espressivi, doppio highlight
        ex, ey = cx + sgn * r * .38, cy - r * .25
        d.ellipse([ex - r * .3, ey - r * .42, ex + r * .3, ey + r * .42],
                  fill=(255, 255, 255), outline=PALETTE["outline"], width=4)
        d.ellipse([ex - r * .16, ey - r * .2, ex + r * .16, ey + r * .24],
                  fill=(70, 45, 30))
        d.ellipse([ex - r * .07, ey - r * .14, ex + r * .03, ey - r * .02],
                  fill=(255, 255, 255))
        d.arc([ex - r * .34, ey - r * .72, ex + r * .34, ey - r * .3], 200, 340,
              fill=PALETTE["outline"], width=6)  # sopracciglio
        d.ellipse([cx + sgn * r * .62 - 16, cy + r * .28, cx + sgn * r * .62 + 16,
                   cy + r * .48], fill=(255, 150, 170, 170))  # guancia
    d.arc([cx - r * .34, cy + r * .18, cx + r * .34, cy + r * .78], 15, 165,
          fill=PALETTE["outline"], width=6)  # sorriso
    _character_traits(d, char["id"].split("/")[1], cx, cy, r)
    for sgn in (-1, 1):  # arti rubber-hose + guanti bianchi + sneakers
        d.line([(cx + sgn * r * .9, cy + r * .5), (cx + sgn * r * 1.45, cy + r * .95)],
               fill=PALETTE["outline"], width=13)
        gx, gy = cx + sgn * r * 1.5, cy + r * 1.0
        d.ellipse([gx - 26, gy - 24, gx + 26, gy + 24], fill=(255, 255, 255),
                  outline=PALETTE["outline"], width=4)
        d.line([(cx + sgn * r * .4, cy + r * 1.3), (cx + sgn * r * .55, cy + r * 1.85)],
               fill=PALETTE["outline"], width=13)
        sx, sy = cx + sgn * r * .58, cy + r * 1.92
        d.rounded_rectangle([sx - 34, sy - 14, sx + 38, sy + 16], 12,
                            fill=PALETTE["rosa"], outline=PALETTE["outline"], width=4)
    return im


def _character_traits(d, cid, cx, cy, r):
    """Tratti identitari per personaggio: la scheda si riconosce a colpo d'occhio."""
    O = PALETTE["outline"]
    if cid == "astronauta":  # casco vetro + zaino
        d.ellipse([cx - r * 1.18, cy - r * 1.32, cx + r * 1.18, cy + r * .72],
                  outline=(150, 220, 255), width=10)
        d.arc([cx - r * .95, cy - r * 1.2, cx - r * .2, cy - r * .3], 120, 220,
              fill=(255, 255, 255), width=8)
        d.rounded_rectangle([cx - r * .42, cy + r * .62, cx + r * .42, cy + r * .95], 10,
                            fill=(230, 240, 255), outline=O, width=4)
        d.ellipse([cx + r * .12, cy + r * .7, cx + r * .34, cy + r * .9],
                  fill=(255, 60, 80), outline=O, width=3)
    elif cid == "alieno":  # antenne con sfere
        for sgn in (-1, 1):
            d.line([(cx + sgn * r * .4, cy - r * 1.05), (cx + sgn * r * .75, cy - r * 1.65)],
                   fill=O, width=7)
            d.ellipse([cx + sgn * r * .75 - 15, cy - r * 1.65 - 15,
                       cx + sgn * r * .75 + 15, cy - r * 1.65 + 15],
                      fill=PALETTE["giallo"], outline=O, width=4)
    elif cid == "robotino":  # antenna lampadina + pannello
        d.line([(cx, cy - r * 1.12), (cx, cy - r * 1.55)], fill=O, width=7)
        d.ellipse([cx - 18, cy - r * 1.55 - 18, cx + 18, cy - r * 1.55 + 18],
                  fill=PALETTE["giallo"], outline=O, width=4)
        d.rounded_rectangle([cx - r * .45, cy + r * .6, cx + r * .45, cy + r * 1.0], 8,
                            fill=(90, 120, 180), outline=O, width=4)
        for i, col in enumerate((PALETTE["rosa"], PALETTE["menta"], PALETTE["giallo"])):
            d.ellipse([cx - r * .3 + i * r * .3, cy + r * .72,
                       cx - r * .12 + i * r * .3, cy + r * .9], fill=col, outline=O, width=3)
    elif cid == "aion":  # criniera + dente oro + cravatta
        for i in range(14):
            ang = i / 14 * math.tau
            x, y = cx + math.cos(ang) * r * 1.02, cy - r * .1 + math.sin(ang) * r * 1.12
            d.ellipse([x - 24, y - 24, x + 24, y + 24], fill=(255, 150, 40), outline=O, width=3)
        d.polygon([(cx + r * .18, cy + r * .52), (cx + r * .34, cy + r * .52),
                   (cx + r * .26, cy + r * .74)], fill=PALETTE["giallo"], outline=O)
        d.polygon([(cx - 14, cy + r * .82), (cx + 14, cy + r * .82),
                   (cx + 22, cy + r * 1.3), (cx, cy + r * 1.42), (cx - 22, cy + r * 1.3)],
                  fill=PALETTE["azzurro"], outline=O)
    elif cid == "criceto":  # orecchie tonde + dentini
        for sgn in (-1, 1):
            d.ellipse([cx + sgn * r * .72 - 30, cy - r * 1.28, cx + sgn * r * .72 + 30,
                       cy - r * .68], fill=(255, 170, 90), outline=O, width=4)
            d.ellipse([cx + sgn * r * .72 - 15, cy - r * 1.13, cx + sgn * r * .72 + 15,
                       cy - r * .83], fill=(255, 190, 210))
        d.rectangle([cx - 13, cy + r * .55, cx + 13, cy + r * .8],
                    fill=(255, 255, 255), outline=O, width=3)
    elif cid == "papera":  # becco + ciuffo
        d.ellipse([cx - r * .42, cy + r * .3, cx + r * .42, cy + r * .68],
                  fill=(255, 140, 40), outline=O, width=4)
        d.arc([cx - 20, cy - r * 1.45, cx + 34, cy - r * .95], 300, 140,
              fill=O, width=7)
    elif cid == "cavernicolo":  # capelli selvaggi + clava
        for i in range(7):
            x = cx - r * .8 + i * r * .27
            d.polygon([(x, cy - r * .92), (x + 16, cy - r * 1.5), (x + 32, cy - r * .92)],
                      fill=(90, 55, 35), outline=O)
        d.line([(cx + r * 1.42, cy + r * .92), (cx + r * 1.78, cy + r * .25)],
               fill=(140, 95, 55), width=20)
    elif cid == "gorilla":  # sopracciglia possenti + petto
        d.rounded_rectangle([cx - r * .72, cy - r * .78, cx + r * .72, cy - r * .52], 16,
                            fill=(60, 60, 85), outline=O, width=4)
        d.ellipse([cx - r * .55, cy + r * .55, cx + r * .55, cy + r * 1.25],
                  fill=(200, 200, 215), outline=O, width=4)
    elif cid == "carota":  # foglie-capelli + lentiggini
        for ang in (-.6, -.25, 0, .25, .6):
            x2, y2 = cx + math.sin(ang) * r * 1.1, cy - r * 1.12 - math.cos(ang) * r * .62
            d.line([(cx, cy - r * 1.05), (x2, y2)], fill=(60, 190, 90), width=15)
            d.ellipse([x2 - 17, y2 - 17, x2 + 17, y2 + 17], fill=(84, 230, 130), outline=O, width=3)
        for dx, dy in ((-0.55, .42), (-0.42, .5), (0.45, .45), (0.58, .38)):
            d.ellipse([cx + dx * r - 4, cy + dy * r - 4, cx + dx * r + 4, cy + dy * r + 4],
                      fill=(200, 110, 50))
    elif cid == "banana":  # buccia aperta
        for sgn in (-1, 0, 1):
            d.arc([cx + sgn * r * .55 - 30, cy - r * 1.75, cx + sgn * r * .55 + 30,
                   cy - r * .8], 200 if sgn else 180, 340 if sgn else 360,
                  fill=(255, 190, 40), width=16)
    elif cid == "fragola":  # fogliolina + semi
        for ang in (-.5, 0, .5):
            x2 = cx + math.sin(ang) * r * .8
            d.ellipse([x2 - 24, cy - r * 1.42, x2 + 24, cy - r * 1.02],
                      fill=(70, 205, 110), outline=O, width=3)
        rng = random.Random(7)
        for _ in range(16):
            x, y = cx + rng.uniform(-.75, .75) * r, cy + rng.uniform(-.7, 1.1) * r
            d.ellipse([x - 4, y - 6, x + 4, y + 6], fill=(255, 240, 200))
    elif cid == "pinguino":  # pancia crema + sciarpa
        d.ellipse([cx - r * .58, cy + r * .18, cx + r * .58, cy + r * 1.28],
                  fill=(255, 248, 230), outline=O, width=4)
        d.rounded_rectangle([cx - r * .62, cy + r * .34, cx + r * .62, cy + r * .56], 12,
                            fill=PALETTE["azzurro"], outline=O, width=4)
    elif cid == "cipolla":  # strati + ciuffo
        for f in (.78, .55, .32):
            d.arc([cx - r * f, cy - r * 1.12, cx + r * f, cy + r * 1.3], 100, 260,
                  fill=(190, 150, 235), width=5)
        d.line([(cx, cy - r * 1.1), (cx + 12, cy - r * 1.6)], fill=(70, 205, 110), width=12)
    elif cid == "cavaliere":  # piuma + scudo
        d.arc([cx - 10, cy - r * 1.8, cx + r * .95, cy - r * .85], 250, 60,
              fill=PALETTE["rosa"], width=17)
        d.polygon([(cx + r * 1.18, cy + r * .55), (cx + r * 1.68, cy + r * .68),
                   (cx + r * 1.6, cy + r * 1.25), (cx + r * 1.43, cy + r * 1.45),
                   (cx + r * 1.26, cy + r * 1.25)], fill=PALETTE["viola"], outline=O)


def draw_tile(asset, size=(300, 300)):
    """Tile prop/effetto stilizzata per foglio campioni e riuso rapido."""
    from PIL import Image, ImageDraw
    w, h = size
    rng = random.Random(hash(asset["id"]) % 9999)
    cols = [PALETTE[k] for k in ("rosa", "viola", "giallo", "azzurro", "menta", "corallo")]
    im = Image.new("RGB", size, (255, 248, 238))
    d = ImageDraw.Draw(im, "RGBA")
    cx, cy = w / 2, h / 2
    for i in range(10):
        ang = i / 10 * math.tau
        r = rng.uniform(46, 105)
        x, y = cx + math.cos(ang) * r, cy + math.sin(ang) * r
        s = rng.uniform(12, 34)
        d.ellipse([x - s, y - s, x + s, y + s], fill=cols[i % len(cols)] + (220,),
                  outline=PALETTE["outline"], width=3)
    d.ellipse([cx - 52, cy - 52, cx + 52, cy + 52], fill=cols[rng.randrange(len(cols))],
              outline=PALETTE["outline"], width=5)
    d.ellipse([cx - 30, cy - 38, cx + 6, cy - 6], fill=(255, 255, 255, 190))
    return im


def seed_library(root=DEFAULT_ROOT, catalog=None):
    """Genera i file PNG seed e registra hash/percorsi nel catalogo."""
    root = Path(root); root.mkdir(parents=True, exist_ok=True)
    catalog = catalog or build_catalog()
    by_id = {a["id"]: a for a in catalog["assets"]}
    made = []
    for env in ENVIRONMENTS:
        a = by_id[f"env/{env[0]}"]
        p = root / "environments" / f"{env[0]}.png"; p.parent.mkdir(exist_ok=True)
        draw_environment(a).save(p); _register_file(a, p, root); made.append(p)
    for ch in CHARACTERS:
        a = by_id[f"char/{ch[0]}"]
        p = root / "characters" / f"{ch[0]}.png"; p.parent.mkdir(exist_ok=True)
        draw_character_card(a).save(p); _register_file(a, p, root); made.append(p)
    for kind, names in (("prop", PROPS), ("effect", EFFECTS)):
        for n in names:
            a = by_id[f"{kind}/{n}"]
            p = root / f"{kind}s" / f"{n}.png"; p.parent.mkdir(exist_ok=True)
            draw_tile(a).save(p); _register_file(a, p, root); made.append(p)
    return catalog, made


def _register_file(asset, path, root):
    data = Path(path).read_bytes()
    asset["file"] = str(Path(path).relative_to(root))
    asset["sha256"] = hashlib.sha256(data).hexdigest()
    asset["bytes"] = len(data)


def grow(root=DEFAULT_ROOT, batch=24, catalog=None):
    """Crescita continua: varianti nuove in stile (ora/luce/palette), dedupe."""
    root = Path(root); catalog = catalog or load_manifest()
    envs = [a for a in catalog["assets"] if a["kind"] == "environment"]
    existing = {a.get("sha256") for a in catalog["assets"]}
    made, skipped = [], 0
    for i in range(batch):
        env = envs[i % len(envs)]
        variant = 1 + (i // len(envs)) + sum(1 for a in catalog["assets"]
                                             if a["id"].startswith(env["id"] + "/variant"))
        aid = f"{env['id']}/variant/{variant}"
        if any(a["id"] == aid for a in catalog["assets"]):
            skipped += 1; continue
        p = root / "environments" / f"{env['id'].split('/')[1]}-v{variant}.png"
        p.parent.mkdir(parents=True, exist_ok=True)
        draw_environment(env, variant=variant).save(p)
        digest = hashlib.sha256(p.read_bytes()).hexdigest()
        if digest in existing:  # dedupe per contenuto
            p.unlink(); skipped += 1; continue
        rec = {"id": aid, "kind": "environment-variant",
               "name": f"{env['name']} · variante {variant}", "style": STYLE,
               "tags": env["tags"] + f" variante{variant}", "parent": env["id"]}
        _register_file(rec, p, root)
        catalog["assets"].append(rec); existing.add(digest); made.append(rec)
    return catalog, made, skipped


def search(catalog, query, limit=12):
    """Ricerca per tag/nome: il motore riusa prima di generare."""
    tokens = [t for t in re.split(r"[^a-z0-9àèéìòù]+", query.lower()) if len(t) > 2]
    scored = []
    for a in catalog["assets"]:
        hay = f"{a['id']} {a['name']} {a.get('tags', '')}".lower()
        score = sum(3 if t in a["id"] else 1 for t in tokens if t in hay)
        if score:
            scored.append((score, a))
    scored.sort(key=lambda x: (-x[0], x[1]["id"]))
    return [a for _, a in scored[:limit]]


def retrieve_for_plan(catalog, description, per_kind=3):
    """Retrieve-first per descrivi/autonomia: migliori asset per categoria."""
    picks = {}
    for a in search(catalog, description, limit=200):
        picks.setdefault(a["kind"], [])
        if len(picks[a["kind"]]) < per_kind:
            picks[a["kind"]].append(a["id"])
    return picks


def qa(catalog, root=DEFAULT_ROOT):
    """QA coerenza: stile uniforme, id unici, hash file, dedupe contenuto."""
    root = Path(root)
    ids = [a["id"] for a in catalog["assets"]]
    hashes = [a["sha256"] for a in catalog["assets"] if a.get("sha256")]
    missing, bad_hash = [], []
    for a in catalog["assets"]:
        if a.get("file"):
            p = root / a["file"]
            if not p.exists():
                missing.append(a["id"])
            elif a.get("sha256") and hashlib.sha256(p.read_bytes()).hexdigest() != a["sha256"]:
                bad_hash.append(a["id"])
    return {"assets": len(ids), "unique_ids": len(set(ids)),
            "style_ok": all(a.get("style") == STYLE for a in catalog["assets"]),
            "files": len(hashes), "duplicate_files": len(hashes) - len(set(hashes)),
            "missing_files": missing, "bad_hash": bad_hash,
            "pass": len(ids) == len(set(ids)) and not missing and not bad_hash
                    and len(hashes) == len(set(hashes))}


def make_sheet(catalog, root, out, cols=6, tile=(270, 340)):
    """Foglio campioni: ambienti + personaggi + tile, con nomi."""
    from PIL import Image, ImageDraw
    root = Path(root)
    items = [a for a in catalog["assets"]
             if a.get("file") and a["kind"] in ("environment", "character", "prop", "effect")]
    items.sort(key=lambda a: (a["kind"], a["id"]))
    rows = math.ceil(len(items) / cols)
    sheet = Image.new("RGB", (cols * tile[0], rows * tile[1]), (40, 34, 80))
    d = ImageDraw.Draw(sheet)
    for i, a in enumerate(items):
        x, y = (i % cols) * tile[0], (i // cols) * tile[1]
        try:
            im = Image.open(root / a["file"]).convert("RGB")
            im.thumbnail((tile[0] - 12, tile[1] - 44))
            sheet.paste(im, (x + (tile[0] - im.width) // 2, y + 6))
        except Exception:
            pass
        d.text((x + 8, y + tile[1] - 32), a["name"][:30], fill=(255, 255, 255))
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out, len(items)


def main(argv=None):
    ap = argparse.ArgumentParser(description="Memoria asset AION: libreria continua in stile")
    ap.add_argument("cmd", choices=["seed", "grow", "search", "qa", "sheet", "stats"])
    ap.add_argument("query", nargs="?", default="")
    ap.add_argument("--root", default=str(DEFAULT_ROOT))
    ap.add_argument("--batch", type=int, default=24)
    ap.add_argument("--out", default="")
    args = ap.parse_args(argv)
    root = Path(args.root)
    if args.cmd == "seed":
        catalog, made = seed_library(root)
        save_manifest(catalog)
        print(json.dumps({"seed_files": len(made), **stats(catalog)}, ensure_ascii=False))
    elif args.cmd == "grow":
        catalog, made, skipped = grow(root, args.batch)
        save_manifest(catalog)
        print(json.dumps({"new": len(made), "skipped_dedupe": skipped,
                          **stats(catalog)}, ensure_ascii=False))
    elif args.cmd == "search":
        for a in search(load_manifest(), args.query):
            print(f"{a['id']}  {a['name']}  [{a['kind']}]")
    elif args.cmd == "qa":
        print(json.dumps(qa(load_manifest(), root), ensure_ascii=False))
    elif args.cmd == "sheet":
        out = args.out or str(root / "sheet.png")
        path, n = make_sheet(load_manifest(), root, out)
        print(json.dumps({"sheet": str(path), "items": n}, ensure_ascii=False))
    else:
        print(json.dumps(stats(load_manifest()), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
