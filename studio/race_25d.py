"""Modalità GARA del motore 2.5D autonomo AION.

Video verticale cartonesco tipo episodio di corsa, senza chiavi e senza servizi
esterni: piloti e veicoli disegnati da regole, pista a corsie con parallasse,
sorpassi veri (la classifica cambia durante la gara), ostacoli, semaforo,
fotofinish, coriandoli, podio con trofeo e audio procedurale (musica arcade,
motori, turbo, pubblico). Deterministico a parità di seme.

È cartone procedurale 2.5D, non animazione IA: niente fotorealismo, i veicoli
sono visti di lato (quattro ruote disegnate, due coppie sfalsate) e i piloti
sono pupini stilizzati riconoscibili da silhouette e colori.
"""
import math
import random
import wave

import numpy as np
from PIL import Image, ImageDraw

import animation_quality_25d as anim
import engine_tools_25d as tools

INK = (27, 19, 51)
RACERS = {
    "banana": {"name": "Banana", "body": (255, 205, 30), "accent": (60, 50, 20), "kind": "banana"},
    "criceto": {"name": "Criceto", "body": (245, 250, 255), "accent": (70, 170, 235), "kind": "vasca"},
    "fragola": {"name": "Fragola", "body": (255, 80, 130), "accent": (255, 215, 235), "kind": "fragola"},
    "gorilla": {"name": "Gorilla", "body": (255, 190, 45), "accent": (215, 140, 30), "kind": "formaggio"},
    "pinguino": {"name": "Pinguino", "body": (225, 238, 245), "accent": (45, 60, 85), "kind": "frigo"},
    "cipolla": {"name": "Cipolla", "body": (205, 215, 225), "accent": (255, 150, 60), "kind": "tostapane"},
    "papera": {"name": "Papera", "body": (45, 175, 85), "accent": (255, 95, 120), "kind": "anguria"},
    "aion": {"name": "AION", "body": (30, 28, 58), "accent": (255, 196, 0), "kind": "squalo"},
}
DEFAULT_RACERS = list(RACERS)
THEMES = ("vulcano", "fantasy", "neon", "caramelle", "neve", "deserto")
THEME_STYLE = {
    "vulcano": {"sky": ((46, 26, 74), (255, 122, 54)), "lanes": [(58, 48, 72), (66, 54, 80)],
                "edge": (255, 140, 45), "ground": (40, 30, 58), "panel": (38, 26, 64),
                "obstacle": "massi"},
    "fantasy": {"sky": ((86, 190, 255), (215, 248, 255)), "lanes": [(96, 96, 125), (108, 108, 140)],
                "edge": (255, 255, 255), "ground": (70, 175, 105), "panel": (255, 214, 235),
                "obstacle": "arance"},
    "neon": {"sky": ((16, 10, 54), (88, 28, 140)), "lanes": [(34, 30, 72), (42, 36, 88)],
             "edge": (0, 240, 255), "ground": (20, 16, 48), "panel": (26, 20, 64),
             "obstacle": "coni"},
    "caramelle": {"sky": ((255, 170, 220), (255, 235, 250)), "lanes": [(196, 120, 200), (210, 140, 214)],
                  "edge": (255, 255, 255), "ground": (255, 150, 205), "panel": (255, 226, 244),
                  "obstacle": "caramelle"},
    "neve": {"sky": ((140, 195, 240), (240, 250, 255)), "lanes": [(205, 222, 238), (220, 234, 248)],
             "edge": (90, 160, 220), "ground": (245, 250, 255), "panel": (226, 242, 255),
             "obstacle": "palle-neve"},
    "deserto": {"sky": ((255, 176, 92), (255, 232, 180)), "lanes": [(222, 178, 110), (234, 192, 128)],
                "edge": (255, 250, 235), "ground": (240, 200, 130), "panel": (255, 236, 205),
                "obstacle": "cactus"},
}
# Ordine d'arrivo preferito dietro al vincitore: la papera è la rivale storica.
RIVAL_ORDER = ["papera", "criceto", "aion", "banana", "gorilla", "fragola", "pinguino", "cipolla"]
CHECKPOINTS = [0.0, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.93, 1.0]
RANK_GAP = 0.0135  # distacco in progresso tra una posizione e la successiva


def validate_race(p):
    p = dict(p)
    theme = str(p.get("theme", "vulcano")).strip().lower()
    if theme not in THEMES:
        raise ValueError("theme non valido: " + theme)
    p["theme"] = theme
    racers = p.get("racers") or DEFAULT_RACERS
    if isinstance(racers, str):
        racers = [x.strip().lower() for x in racers.split(",") if x.strip()]
    racers = list(dict.fromkeys(str(x).strip().lower() for x in racers))
    unknown = [x for x in racers if x not in RACERS]
    if unknown:
        raise ValueError("piloti sconosciuti: " + ",".join(unknown))
    if not 2 <= len(racers) <= 8:
        raise ValueError("servono da 2 a 8 piloti")
    p["racers"] = racers
    winner = str(p.get("winner", "criceto")).strip().lower()
    if winner not in racers:
        raise ValueError("winner deve essere uno dei piloti")
    p["winner"] = winner
    return p


def race_plan(p):
    """Classifiche ai checkpoint: sorpassi veri, vincitore garantito al fotofinish."""
    p = validate_race(p)
    rng = random.Random(p["seed"] * 7919 + 13)
    racers, winner = p["racers"], p["winner"]
    final = [winner] + [r for r in RIVAL_ORDER if r in racers and r != winner]
    start = racers[:]
    rng.shuffle(start)
    if start[0] == winner and len(start) > 2:
        start[0], start[2] = start[2], start[0]
    orders = [start]
    for step in range(1, len(CHECKPOINTS) - 1):
        order = orders[-1][:]
        # Sorpassi: scambi casuali, più frequenti a metà gara.
        for _ in range(rng.randint(2, 4)):
            i = rng.randrange(len(order) - 1)
            order[i], order[i + 1] = order[i + 1], order[i]
        if step == len(CHECKPOINTS) - 4:
            # Il gruppo di testa si forma: vincitore e rivale entrano nei primi quattro.
            head = [r for r in order if r in (winner, final[1])]
            order = head + [r for r in order if r not in head]
            order = order[2:4] + order[:2] + order[4:]
        if step == len(CHECKPOINTS) - 3:
            # Quasi l'ordine finale, con un ultimo scambio a centro gruppo.
            order = final[:]
            if len(order) > 5:
                order[3], order[4] = order[4], order[3]
            order[0], order[1] = order[1], order[0]
        if step == len(CHECKPOINTS) - 2:
            # Penultimo checkpoint: il vincitore è secondo, incollato al rivale.
            order = [final[1], winner] + final[2:]
        orders.append(order)
    orders.append(final)
    return {"racers": racers, "winner": winner, "theme": p["theme"],
            "checkpoints": CHECKPOINTS, "orders": orders, "final_order": final}


def _smooth(a, b, k):
    k = k * k * (3 - 2 * k)
    return a + (b - a) * k


def progress_at(plan, x):
    """Progresso 0..~1 di ogni pilota alla frazione x della gara (monotono)."""
    x = min(1.0, max(0.0, x))
    cps, orders = plan["checkpoints"], plan["orders"]
    seg = max(0, min(len(cps) - 2, next((i for i in range(len(cps) - 1) if x <= cps[i + 1]),
                                         len(cps) - 2)))
    k = 0.0 if cps[seg + 1] == cps[seg] else (x - cps[seg]) / (cps[seg + 1] - cps[seg])
    out = {}
    for rid in plan["racers"]:
        a = cps[seg] - orders[seg].index(rid) * RANK_GAP
        b = cps[seg + 1] - orders[seg + 1].index(rid) * RANK_GAP
        out[rid] = _smooth(a, b, k)
    return out


def ranking_at(plan, x):
    prog = progress_at(plan, x)
    return sorted(plan["racers"], key=lambda r: -prog[r])


def phases(duration, replay=False):
    """Intro, griglia/semaforo, gara, eventuale replay slow-mo, podio."""
    if replay:
        return {"intro": (0.0, 0.09), "grid": (0.09, 0.17), "race": (0.17, 0.74),
                "replay": (0.74, 0.87), "podium": (0.87, 1.0)}
    return {"intro": (0.0, 0.11), "grid": (0.11, 0.20), "race": (0.20, 0.87),
            "podium": (0.87, 1.0)}


def race_spec(p):
    p = validate_race(p)
    plan = race_plan(p)
    ph = phases(p["duration"], p.get("replay", False))
    labels = [("intro", "Presentazione piloti"), ("grid", "Griglia e semaforo"),
              ("race", "Gara con sorpassi e ostacoli")]
    if "replay" in ph:
        labels.append(("replay", "Replay slow-motion del fotofinish"))
    labels.append(("podium", "Fotofinish, trofeo e ballo del vincitore"))
    return {**p, "engine": "aion-25d-autonomo", "mode": "gara", "external_services": [],
            "scenes": [{"at": round(ph[k][0] * p["duration"], 2),
                        "until": round(ph[k][1] * p["duration"], 2),
                        "line": label, "action": k} for k, label in labels],
            "race": {"theme": plan["theme"], "winner": plan["winner"],
                     "final_order": plan["final_order"],
                     "racers": [{"id": r, "name": tools.racer_name(p, r, RACERS[r]["name"])}
                                for r in plan["racers"]]}}


# --- Disegno --------------------------------------------------------------------------------

def _rr(d, box, radius=0, **kw):
    """rounded_rectangle con raggio limitato: Pillow esplode se il raggio è quasi metà altezza."""
    x0, y0, x1, y1 = box
    radius = max(0.0, min(radius, (x1 - x0) / 2 - kw.get("width", 1) - 1.5, (y1 - y0) / 2 - kw.get("width", 1) - 1.5))
    d.rounded_rectangle(box, radius=radius, **kw)


def _wheel(d, x, y, r, angle, dark=False, speed=0.0):
    tyre = (35, 32, 48) if not dark else (22, 20, 34)
    d.ellipse([x - r, y - r, x + r, y + r], fill=tyre, outline=INK, width=max(2, int(r * 0.16)))
    hub = r * 0.52
    d.ellipse([x - hub, y - hub, x + hub, y + hub], fill=(235, 240, 248), outline=INK,
              width=max(1, int(r * 0.10)))
    if anim.wheel_blur_arcs(d, x, y, r, angle, speed):
        return
    for i in range(3):
        a = angle + i * math.tau / 3
        d.line([(x, y), (x + math.cos(a) * hub, y + math.sin(a) * hub)], fill=INK,
               width=max(2, int(r * 0.14)))


def _driver(d, rid, x, y, s, t):
    """Testa del pilota: silhouette e colori riconoscibili a colpo d'occhio."""
    bob = math.sin(t * 9 + hash(rid) % 7) * 2.2 * s
    y += bob
    if rid == "banana":
        d.pieslice([x - 26 * s, y - 58 * s, x + 30 * s, y + 18 * s], 300, 130,
                   fill=(255, 220, 55), outline=INK, width=max(2, int(4 * s)))
        _rr(d,[x - 20 * s, y - 34 * s, x + 24 * s, y - 16 * s], radius=8 * s,
                            fill=(25, 22, 40))
    elif rid == "criceto":
        for side in (-1, 1):
            d.ellipse([x + side * 22 * s - 13 * s, y - 58 * s, x + side * 22 * s + 13 * s, y - 32 * s],
                      fill=(245, 200, 150), outline=INK, width=max(2, int(3 * s)))
            d.ellipse([x + side * 22 * s - 6 * s, y - 51 * s, x + side * 22 * s + 6 * s, y - 39 * s],
                      fill=(255, 150, 170))
        d.ellipse([x - 34 * s, y - 52 * s, x + 34 * s, y + 14 * s], fill=(250, 220, 180),
                  outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 30 * s, y - 22 * s, x - 6 * s, y + 4 * s], fill=(255, 245, 230))
        d.ellipse([x + 6 * s, y - 22 * s, x + 30 * s, y + 4 * s], fill=(255, 245, 230))
        _rr(d,[x - 30 * s, y - 44 * s, x + 30 * s, y - 24 * s], radius=10 * s,
                            fill=(70, 190, 240), outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 6 * s, y - 14 * s, x + 6 * s, y - 4 * s], fill=(255, 130, 160))
        d.rectangle([x - 7 * s, y + 2 * s, x + 7 * s, y + 12 * s], fill=(255, 255, 255), outline=INK,
                    width=max(1, int(2 * s)))
    elif rid == "fragola":
        d.ellipse([x - 28 * s, y - 50 * s, x + 28 * s, y + 14 * s], fill=(255, 70, 95),
                  outline=INK, width=max(2, int(4 * s)))
        for dx, dy in ((-14, -30), (10, -36), (-4, -12), (16, -8)):
            d.ellipse([x + (dx - 3) * s, y + (dy - 4) * s, x + (dx + 3) * s, y + (dy + 4) * s],
                      fill=(255, 235, 180))
        for i in range(5):
            a = -math.pi / 2 + (i - 2) * 0.5
            d.polygon([(x, y - 48 * s), (x + math.cos(a) * 30 * s, y - 48 * s + math.sin(a) * 24 * s),
                       (x + math.cos(a + 0.35) * 16 * s, y - 48 * s + math.sin(a + 0.35) * 14 * s)],
                      fill=(55, 190, 90), outline=INK, width=max(1, int(2 * s)))
        d.arc([x - 16 * s, y - 26 * s, x + 16 * s, y + 2 * s], 15, 165, fill=INK, width=max(2, int(4 * s)))
        for i in range(6):  # catenina d'oro
            a = math.pi * (0.15 + i * 0.14)
            gx, gy = x + math.cos(a) * 24 * s, y + 2 * s + math.sin(a) * 12 * s
            d.ellipse([gx - 4 * s, gy - 4 * s, gx + 4 * s, gy + 4 * s], fill=(255, 196, 0), outline=INK,
                      width=1)
    elif rid == "gorilla":
        d.ellipse([x - 36 * s, y - 52 * s, x + 36 * s, y + 16 * s], fill=(70, 62, 78),
                  outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 26 * s, y - 34 * s, x + 26 * s, y + 10 * s], fill=(150, 135, 140))
        d.pieslice([x - 38 * s, y - 62 * s, x + 38 * s, y - 6 * s], 180, 360,
                   fill=(255, 110, 180), outline=INK, width=max(2, int(4 * s)))
        for side in (-1, 1):
            d.ellipse([x + side * 13 * s - 5 * s, y - 28 * s, x + side * 13 * s + 5 * s, y - 16 * s],
                      fill=INK)
        d.arc([x - 15 * s, y - 16 * s, x + 15 * s, y + 8 * s], 10, 170, fill=INK, width=max(2, int(5 * s)))
    elif rid == "pinguino":
        d.ellipse([x - 28 * s, y - 54 * s, x + 28 * s, y + 14 * s], fill=(40, 48, 72),
                  outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 20 * s, y - 40 * s, x + 20 * s, y + 8 * s], fill=(248, 252, 255))
        for side in (-1, 1):
            d.ellipse([x + side * 11 * s - 5 * s, y - 36 * s, x + side * 11 * s + 5 * s, y - 24 * s],
                      fill=INK)
        d.polygon([(x - 9 * s, y - 18 * s), (x + 9 * s, y - 18 * s), (x, y - 4 * s)],
                  fill=(255, 150, 40), outline=INK, width=max(1, int(2 * s)))
        d.line([(x - 20 * s, y - 44 * s), (x - 6 * s, y - 38 * s)], fill=INK, width=max(2, int(5 * s)))
        d.line([(x + 20 * s, y - 44 * s), (x + 6 * s, y - 38 * s)], fill=INK, width=max(2, int(5 * s)))
    elif rid == "cipolla":
        d.ellipse([x - 30 * s, y - 50 * s, x + 30 * s, y + 14 * s], fill=(252, 244, 230),
                  outline=INK, width=max(2, int(4 * s)))
        for dx in (-18, 0, 18):
            d.arc([x + (dx - 14) * s, y - 50 * s, x + (dx + 14) * s, y + 12 * s], 90, 270,
                  fill=(215, 180, 200), width=max(2, int(3 * s)))
        d.polygon([(x - 6 * s, y - 50 * s), (x + 2 * s, y - 76 * s), (x + 10 * s, y - 50 * s)],
                  fill=(90, 200, 110), outline=INK, width=max(1, int(2 * s)))
        for side in (-1, 1):
            d.ellipse([x + side * 12 * s - 5 * s, y - 32 * s, x + side * 12 * s + 5 * s, y - 20 * s],
                      fill=INK)
            mx0, mx1 = sorted((x + side * 4 * s, x + side * 34 * s))
            d.arc([mx0, y - 14 * s, mx1, y + 8 * s],
                  0 if side > 0 else 90, 180 if side > 0 else 270, fill=(90, 60, 40),
                  width=max(3, int(7 * s)))
    elif rid == "papera":
        d.ellipse([x - 26 * s, y - 46 * s, x + 26 * s, y + 10 * s], fill=(255, 225, 70),
                  outline=INK, width=max(2, int(4 * s)))
        d.polygon([(x - 4 * s, y - 46 * s), (x + 6 * s, y - 66 * s), (x + 14 * s, y - 44 * s)],
                  fill=(255, 225, 70), outline=INK, width=max(1, int(2 * s)))
        for side in (-1, 1):
            d.ellipse([x + side * 11 * s - 6 * s, y - 34 * s, x + side * 11 * s + 6 * s, y - 20 * s],
                      fill=(255, 255, 255), outline=INK, width=max(1, int(2 * s)))
            d.ellipse([x + side * 11 * s - 3 * s, y - 29 * s, x + side * 11 * s + 3 * s, y - 23 * s],
                      fill=INK)
        d.ellipse([x - 16 * s, y - 16 * s, x + 20 * s, y + 2 * s], fill=(255, 150, 40),
                  outline=INK, width=max(2, int(3 * s)))
    else:  # aion: criniera, testa da squalo, dente d'oro, smoking
        for i in range(10):
            a = i / 10 * math.tau
            mx, my = x + math.cos(a) * 34 * s, y - 24 * s + math.sin(a) * 32 * s
            d.ellipse([mx - 15 * s, my - 15 * s, mx + 15 * s, my + 15 * s], fill=(226, 145, 42),
                      outline=(150, 85, 25), width=max(1, int(2 * s)))
        d.polygon([(x - 6 * s, y - 52 * s), (x + 14 * s, y - 76 * s), (x + 20 * s, y - 48 * s)],
                  fill=(95, 160, 205), outline=INK, width=max(1, int(3 * s)))
        d.ellipse([x - 32 * s, y - 54 * s, x + 32 * s, y + 12 * s], fill=(125, 190, 225),
                  outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 24 * s, y - 24 * s, x + 24 * s, y + 8 * s], fill=(240, 250, 255))
        for side in (-1, 1):
            d.ellipse([x + side * 14 * s - 5 * s, y - 42 * s, x + side * 14 * s + 5 * s, y - 30 * s],
                      fill=INK)
        d.arc([x - 19 * s, y - 28 * s, x + 19 * s, y + 2 * s], 18, 162, fill=INK,
              width=max(2, int(4 * s)))
        d.polygon([(x + 2 * s, y - 10 * s), (x + 12 * s, y - 10 * s), (x + 7 * s, y + 2 * s)],
                  fill=(255, 196, 0), outline=INK, width=max(1, int(2 * s)))
        d.polygon([(x - 20 * s, y + 10 * s), (x + 20 * s, y + 10 * s), (x + 26 * s, y + 30 * s),
                   (x - 26 * s, y + 30 * s)], fill=(32, 30, 62), outline=INK, width=max(1, int(3 * s)))
        d.polygon([(x - 5 * s, y + 12 * s), (x + 5 * s, y + 12 * s), (x, y + 28 * s)],
                  fill=(255, 226, 170))


def draw_racer(d, rid, cx, cy, s, t, speed=1.0, turbo=False, body_override=None):
    """Veicolo di lato rivolto a destra, pilota, 4 ruote, scarichi e sospensioni."""
    info = RACERS[rid]
    body, accent, kind = body_override or info["body"], info["accent"], info["kind"]
    bob = math.sin(t * 13 + (hash(rid) % 11)) * 3.0 * s * min(1.5, speed)
    cy += bob
    w, h = 176 * s, 62 * s
    x0, x1, yb = cx - w / 2, cx + w / 2, cy + h / 2
    # Scarico: fiamme turbo o sbuffi di fumo.
    ex, ey = x0 - 4 * s, yb - 14 * s
    if turbo:
        for i, (ln, col) in enumerate([(86, (255, 120, 30)), (62, (255, 190, 40)), (38, (255, 240, 160))]):
            flick = 1 + math.sin(t * 42 + i * 2) * 0.22
            d.polygon([(ex, ey - (13 - i * 3) * s), (ex - ln * s * flick, ey),
                       (ex, ey + (13 - i * 3) * s)], fill=col)
    elif speed > 0.05:
        for i in range(3):
            k = (t * 2.2 + i / 3 + (hash(rid) % 5) / 5) % 1
            r = (7 + k * 15) * s
            d.ellipse([ex - k * 74 * s - r, ey - k * 20 * s - r, ex - k * 74 * s + r,
                       ey - k * 20 * s + r], fill=(240, 240, 245, int(150 * (1 - k))))
    # Ombra a terra.
    d.ellipse([x0 + 8 * s, yb + 18 * s, x1 - 8 * s, yb + 40 * s], fill=(0, 0, 0, 70))
    # Carrozzeria per tipo.
    if kind == "banana":
        d.pieslice([x0 - 14 * s, cy - 74 * s, x1 + 30 * s, yb + 44 * s], 18, 168,
                   fill=body, outline=INK, width=max(2, int(5 * s)))
        _rr(d,[cx - 6 * s, cy - 34 * s, cx + 58 * s, cy - 2 * s], radius=10 * s,
                            fill=(70, 70, 82), outline=INK, width=max(2, int(4 * s)))  # V8
        for i in range(3):
            d.rectangle([cx + (6 + i * 17) * s, cy - 46 * s, cx + (15 + i * 17) * s, cy - 30 * s],
                        fill=(150, 155, 170), outline=INK, width=max(1, int(2 * s)))
    elif kind == "vasca":
        _rr(d,[x0, cy - 26 * s, x1, yb], radius=26 * s, fill=body,
                            outline=INK, width=max(2, int(5 * s)))
        _rr(d,[x0 - 4 * s, cy - 40 * s, x1 + 4 * s, cy - 14 * s], radius=14 * s,
                            fill=accent, outline=INK, width=max(2, int(4 * s)))
        for i in range(6):  # bolle
            bx = x0 + (22 + i * 26) * s
            by = cy - 46 * s - abs(math.sin(t * 5 + i * 1.7)) * 12 * s
            r = (7 + (i % 3) * 3) * s
            d.ellipse([bx - r, by - r, bx + r, by + r], fill=(220, 245, 255, 220), outline=accent,
                      width=max(1, int(2 * s)))
        d.polygon([(x1 - 34 * s, cy - 40 * s), (x1 + 8 * s, cy - 66 * s), (x1 + 4 * s, cy - 34 * s)],
                  fill=(255, 110, 170), outline=INK, width=max(2, int(3 * s)))  # alettone
    elif kind == "fragola":
        d.polygon([(x0, yb), (x0 + 18 * s, cy - 18 * s), (cx - 6 * s, cy - 30 * s),
                   (cx + 52 * s, cy - 24 * s), (x1, cy + 8 * s), (x1 - 8 * s, yb)],
                  fill=body, outline=INK, width=max(2, int(5 * s)))
        d.polygon([(x0 + 4 * s, cy - 16 * s), (x0 - 22 * s, cy - 58 * s), (x0 + 30 * s, cy - 44 * s)],
                  fill=(255, 45, 105), outline=INK, width=max(2, int(4 * s)))  # spoiler
        d.line([(x0 + 26 * s, yb - 10 * s), (x1 - 22 * s, yb - 14 * s)], fill=accent,
               width=max(3, int(9 * s)))
    elif kind == "formaggio":
        d.polygon([(x0, yb), (x0 + 26 * s, cy - 34 * s), (x1 - 18 * s, cy - 10 * s), (x1, yb)],
                  fill=body, outline=INK, width=max(2, int(5 * s)))
        for dx, dy, r in ((-46, 4, 13), (6, -8, 10), (48, 8, 15), (-8, 16, 8)):
            d.ellipse([cx + (dx - r) * s, cy + (dy - r) * s, cx + (dx + r) * s, cy + (dy + r) * s],
                      fill=accent, outline=(180, 110, 25), width=max(1, int(2 * s)))
    elif kind == "frigo":
        _rr(d,[x0 + 16 * s, cy - 58 * s, x1 - 22 * s, yb - 6 * s], radius=14 * s,
                            fill=body, outline=INK, width=max(2, int(5 * s)))
        d.line([(x0 + 16 * s, cy - 24 * s), (x1 - 22 * s, cy - 24 * s)], fill=accent,
               width=max(2, int(4 * s)))
        d.line([(x1 - 40 * s, cy - 50 * s), (x1 - 40 * s, cy - 32 * s)], fill=accent,
               width=max(3, int(6 * s)))
        for i, col in enumerate([(255, 90, 90), (255, 200, 60), (90, 200, 120)]):
            d.ellipse([x0 + (34 + i * 20) * s, cy - 48 * s, x0 + (46 + i * 20) * s, cy - 36 * s],
                      fill=col)
    elif kind == "tostapane":
        _rr(d,[x0 + 8 * s, cy - 34 * s, x1 - 8 * s, yb], radius=20 * s, fill=body,
                            outline=INK, width=max(2, int(5 * s)))
        _rr(d,[cx - 44 * s, cy - 46 * s, cx + 44 * s, cy - 30 * s], radius=8 * s,
                            fill=(90, 100, 115), outline=INK, width=max(2, int(3 * s)))
        jump = abs(math.sin(t * 3.4)) * 22 * s if speed > 0.05 else 0
        _rr(d,[cx + 8 * s, cy - 78 * s - jump, cx + 52 * s, cy - 40 * s - jump],
                            radius=12 * s, fill=(255, 205, 130), outline=(190, 125, 55),
                            width=max(2, int(4 * s)))  # toast che salta
        d.ellipse([x1 - 34 * s, cy - 14 * s, x1 - 14 * s, cy + 6 * s], fill=accent, outline=INK,
                  width=max(1, int(3 * s)))
    elif kind == "anguria":
        d.pieslice([x0 - 6 * s, cy - 62 * s, x1 + 6 * s, yb + 40 * s], 0, 180,
                   fill=body, outline=INK, width=max(2, int(5 * s)))
        d.pieslice([x0 + 14 * s, cy - 48 * s, x1 - 14 * s, yb + 26 * s], 0, 180, fill=accent)
        for dx in (-52, -18, 18, 52):
            d.arc([cx + (dx - 16) * s, cy - 58 * s, cx + (dx + 16) * s, yb + 34 * s], 200, 340,
                  fill=(25, 120, 60), width=max(2, int(5 * s)))
        for dx, dy in ((-30, -6), (4, 2), (34, -10)):
            d.ellipse([cx + (dx - 4) * s, cy + (dy - 6) * s, cx + (dx + 4) * s, cy + (dy + 6) * s],
                      fill=INK)
    else:  # squalo nero e oro di AION
        d.polygon([(x0, yb - 6 * s), (x0 + 20 * s, cy - 22 * s), (cx - 10 * s, cy - 34 * s),
                   (cx + 58 * s, cy - 18 * s), (x1 + 14 * s, cy + 12 * s), (x1 - 6 * s, yb)],
                  fill=body, outline=accent, width=max(2, int(5 * s)))
        d.polygon([(cx - 34 * s, cy - 30 * s), (cx - 6 * s, cy - 78 * s), (cx + 16 * s, cy - 28 * s)],
                  fill=(95, 160, 205), outline=accent, width=max(2, int(4 * s)))  # pinna
        d.line([(x0 + 22 * s, yb - 12 * s), (x1 - 16 * s, yb - 16 * s)], fill=accent,
               width=max(3, int(8 * s)))
        for i in range(4):  # denti sul muso
            tx = x1 - (34 - i * 11) * s
            d.polygon([(tx, cy + 8 * s), (tx + 9 * s, cy + 8 * s), (tx + 4 * s, cy + 20 * s)],
                      fill=(255, 255, 255))
    _driver(d, rid, cx - 18 * s, cy - 34 * s, s, t)
    # Quattro ruote: coppia lontana sfalsata e scura, coppia vicina protagonista.
    wr = (30 if kind == "frigo" else 24) * s
    angle = t * 16 * max(0.0, speed)
    for wx in (cx - 56 * s, cx + 58 * s):
        _wheel(d, wx - 13 * s, yb + 14 * s, wr * 0.82, angle, dark=True, speed=speed)
    for wx in (cx - 56 * s, cx + 58 * s):
        _wheel(d, wx, yb + 22 * s, wr, angle, speed=speed)


def _background(d, w, h, t, theme, scroll, seed):
    s = w / 720
    top, bottom = THEME_STYLE[theme]["sky"]
    for y in range(0, int(h * 0.34), 6):
        k = y / (h * 0.34)
        d.rectangle([0, y, w, y + 6],
                    fill=tuple(int(top[i] * (1 - k) + bottom[i] * k) for i in range(3)))
    if theme == "vulcano":
        # Vulcano con colate di lava (parallasse lenta).
        vx = w * 0.30 - (scroll * 0.12 % (w * 1.4)) + w * 0.35
        base, peak = h * 0.335, h * 0.075
        d.polygon([(vx - 300 * s, base), (vx - 62 * s, peak), (vx + 62 * s, peak),
                   (vx + 300 * s, base)], fill=(74, 52, 78), outline=INK, width=max(2, int(5 * s)))
        d.ellipse([vx - 66 * s, peak - 16 * s, vx + 66 * s, peak + 20 * s], fill=(255, 96, 32),
                  outline=(255, 190, 60), width=max(2, int(5 * s)))
        for i, dx in enumerate((-38, -8, 26)):
            pts = [(vx + dx * s, peak + 8 * s)]
            for j in range(1, 6):
                pts.append((vx + (dx + math.sin(j * 1.6 + i) * 26 + j * (dx * 0.55)) * s,
                            peak + (base - peak) * j / 5))
            d.line(pts, fill=(255, 110, 35), width=max(3, int(11 * s)))
            d.line(pts, fill=(255, 205, 80), width=max(2, int(4 * s)))
        for i in range(26):  # cenere e scintille
            r = random.Random(seed * 31 + i)
            x = (r.random() * w + t * (14 + r.random() * 30)) % w
            y = (r.random() * h * 0.34 + t * 22 * (0.5 + r.random())) % (h * 0.36)
            rad = (2 + r.random() * 3.5) * s
            d.ellipse([x - rad, y - rad, x + rad, y + rad],
                      fill=(255, 170, 70, 215) if i % 2 else (210, 200, 215, 170))
        # Colonne di basalto in parallasse.
        for i in range(9):
            x = ((i * 150 - scroll * 0.45) % (w + 180)) - 90
            bh = (70 + (i * 37) % 90) * s
            _rr(d,[x, h * 0.335 - bh, x + 44 * s, h * 0.335], radius=8 * s,
                                fill=(52, 42, 66), outline=INK, width=max(1, int(3 * s)))
    elif theme in ("neon", "caramelle", "neve", "deserto"):
        _theme_decor(d, w, h, t, theme, scroll, seed)
    else:
        # Circuito fantasy: arcobaleno, colline, nuvole, bandierine.
        for i, col in enumerate([(255, 95, 95), (255, 180, 70), (255, 235, 110),
                                 (110, 220, 130), (90, 190, 255), (190, 130, 255)]):
            r = (330 - i * 26) * s
            d.arc([w * 0.5 - r, h * 0.335 - r, w * 0.5 + r, h * 0.335 + r], 180, 360,
                  fill=col, width=max(4, int(24 * s)))
        sx, sy = w * 0.84, h * 0.10
        d.ellipse([sx - 52 * s, sy - 52 * s, sx + 52 * s, sy + 52 * s], fill=(255, 220, 70),
                  outline=INK, width=max(2, int(5 * s)))
        for i in range(5):
            x = ((i * 211 + t * (10 + i * 3) - scroll * 0.2) % (w + 260)) - 130
            y = h * (0.06 + i * 0.045)
            for dx, r in ((0, 42), (46, 32), (-46, 28)):
                d.ellipse([x + dx * s - r * s, y - r * 0.55 * s, x + dx * s + r * s, y + r * 0.55 * s],
                          fill=(255, 255, 255, 230))
        for layer, (base, amp, col, par) in enumerate(
                [(0.30, 0.10, (130, 215, 150), 0.35), (0.335, 0.07, (80, 195, 115), 0.6)]):
            pts = [(-60, h * 0.34)]
            for i in range(9):
                x = i * (w + 120) / 8 - 60 - (scroll * par % 90)
                y = h * base - (amp * h if i % 2 else amp * h * 0.4)
                pts.append((x, y))
            pts.append((w + 60, h * 0.34))
            d.polygon(pts, fill=col, outline=INK, width=max(2, int(4 * s)))


def _theme_decor(d, w, h, t, theme, scroll, seed):
    """Decorazioni parallasse dei temi neon/caramelle/neve/deserto."""
    s = w / 720
    base = h * 0.335
    if theme == "neon":
        for i in range(8):  # palazzi con finestre e insegne luminose
            x = ((i * 132 - scroll * 0.4) % (w + 220)) - 110
            bh = (120 + (i * 53) % 150) * s
            d.rectangle([x, base - bh, x + 96 * s, base], fill=(30, 24, 72),
                        outline=(0, 240, 255), width=max(2, int(3 * s)))
            for r in range(5):
                for c in range(3):
                    if (i + r + c) % 2:
                        d.rectangle([x + (12 + c * 28) * s, base - bh + (14 + r * 30) * s,
                                     x + (30 + c * 28) * s, base - bh + (32 + r * 30) * s],
                                    fill=(255, 230, 120) if (r + c) % 3 else (255, 90, 220))
        for i in range(30):  # stelle
            r = random.Random(seed * 17 + i)
            x, y = r.random() * w, r.random() * h * 0.20
            d.ellipse([x - 2.5 * s, y - 2.5 * s, x + 2.5 * s, y + 2.5 * s],
                      fill=(255, 255, 255, 220))
    elif theme == "caramelle":
        for i in range(7):  # lecca-lecca giganti e colline zuccherose
            x = ((i * 158 - scroll * 0.45) % (w + 240)) - 120
            cy = base - (120 + (i % 3) * 34) * s
            d.line([(x, base), (x, cy)], fill=(255, 255, 255), width=max(4, int(11 * s)))
            cols = [(255, 95, 160), (255, 255, 255), (110, 220, 255)]
            for j, col in enumerate(cols):
                r = (58 - j * 17) * s
                d.ellipse([x - r, cy - r, x + r, cy + r], fill=col, outline=INK,
                          width=max(1, int(3 * s)))
        for i in range(6):
            x = ((i * 190 - scroll * 0.6) % (w + 260)) - 130
            d.pieslice([x - 110 * s, base - 62 * s, x + 110 * s, base + 62 * s], 180, 360,
                       fill=(255, 190, 230), outline=INK, width=max(2, int(4 * s)))
    elif theme == "neve":
        for i in range(5):  # montagne innevate
            x = ((i * 240 - scroll * 0.3) % (w + 420)) - 210
            d.polygon([(x - 190 * s, base), (x, base - 230 * s), (x + 190 * s, base)],
                      fill=(170, 205, 235), outline=INK, width=max(2, int(4 * s)))
            d.polygon([(x - 52 * s, base - 166 * s), (x, base - 230 * s),
                       (x + 52 * s, base - 166 * s), (x + 18 * s, base - 140 * s),
                       (x - 18 * s, base - 140 * s)], fill=(255, 255, 255))
        for i in range(9):  # pini
            x = ((i * 118 - scroll * 0.55) % (w + 180)) - 90
            for j in range(3):
                ww = (44 - j * 11) * s
                yy = base - j * 30 * s
                d.polygon([(x - ww, yy), (x + ww, yy), (x, yy - 52 * s)],
                          fill=(45, 140, 95), outline=INK, width=max(1, int(2 * s)))
    else:  # deserto: dune, sole, cactus, piramidi lontane
        sx, sy = w * 0.82, h * 0.11
        d.ellipse([sx - 56 * s, sy - 56 * s, sx + 56 * s, sy + 56 * s],
                  fill=(255, 214, 80), outline=INK, width=max(2, int(5 * s)))
        for i in range(3):
            x = ((i * 330 - scroll * 0.25) % (w + 520)) - 260
            d.polygon([(x - 170 * s, base), (x, base - 170 * s), (x + 170 * s, base)],
                      fill=(232, 190, 120), outline=INK, width=max(2, int(4 * s)))
        for i in range(7):
            x = ((i * 168 - scroll * 0.55) % (w + 240)) - 120
            d.pieslice([x - 150 * s, base - 54 * s, x + 150 * s, base + 54 * s], 180, 360,
                       fill=(246, 206, 140), outline=(205, 160, 90), width=max(2, int(3 * s)))
            cx = x + 70 * s
            d.rounded_rectangle([cx - 11 * s, base - 96 * s, cx + 11 * s, base],
                                radius=10 * s, fill=(60, 170, 95), outline=INK,
                                width=max(1, int(3 * s)))
            d.rounded_rectangle([cx - 38 * s, base - 74 * s, cx - 16 * s, base - 34 * s],
                                radius=10 * s, fill=(60, 170, 95), outline=INK,
                                width=max(1, int(3 * s)))


def _track(d, w, h, t, theme, scroll, lanes):
    s = w / 720
    top, lane_h = h * 0.335, (h * 0.905 - h * 0.335) / lanes
    style = THEME_STYLE[theme]
    lane_cols, edge = style["lanes"], style["edge"]
    for i in range(lanes):
        y0 = top + i * lane_h
        d.rectangle([0, y0, w, y0 + lane_h], fill=lane_cols[i % 2])
        # Crepe di magma / righe corsia che scorrono.
        for j in range(6):
            x = ((j * 170 - scroll) % (w + 200)) - 100
            if theme == "vulcano":
                d.line([(x, y0 + lane_h * 0.78), (x + 44 * s, y0 + lane_h * 0.66),
                        (x + 86 * s, y0 + lane_h * 0.80)], fill=(255, 120, 40),
                       width=max(2, int(4 * s)))
            _rr(d,[x, y0 + lane_h - 7 * s, x + 76 * s, y0 + lane_h - 2 * s],
                                radius=3 * s, fill=edge + (200,) if len(edge) == 3 else edge)
    d.rectangle([0, h * 0.905, w, h], fill=style["ground"])
    if theme == "vulcano":  # fiume di lava in primo piano
        for j in range(8):
            x = ((j * 150 - scroll * 1.35) % (w + 220)) - 110
            d.ellipse([x, h * 0.945, x + 130 * s, h * 0.985], fill=(255, 105, 35))
            d.ellipse([x + 26 * s, h * 0.955, x + 96 * s, h * 0.978], fill=(255, 200, 80))
    return top, lane_h


def _confetti(d, w, h, t, seed, amount=130):
    s = w / 720
    cols = [(255, 95, 140), (255, 210, 60), (90, 220, 255), (120, 235, 140), (190, 130, 255)]
    for i in range(amount):
        r = random.Random(seed * 101 + i)
        x = (r.random() * w + math.sin(t * 3 + i) * 26 * s) % w
        y = (r.random() * h + t * (130 + r.random() * 170) * s) % h
        sz = (6 + r.random() * 8) * s
        d.rectangle([x, y, x + sz, y + sz * 0.55], fill=cols[i % len(cols)])


def _banner(d, w, y, text, font_fn, size, fill=(255, 255, 255, 242)):
    fnt = font_fn(int(size))
    tw = d.textlength(text, font=fnt)
    s = w / 720
    _rr(d,[(w - tw) / 2 - 24 * s, y, (w + tw) / 2 + 24 * s, y + size * 1.5],
                        radius=min(26 * s, size * 0.7), fill=fill, outline=INK, width=max(2, int(5 * s)))
    d.text(((w - tw) / 2, y + size * 0.16), text, font=fnt, fill=INK)


def frame_race(p, t, font_fn, draw_aion_fn):
    plan = race_plan(p)
    w, h, dur = p["width"], p["height"], p["duration"]
    s = w / 720
    ph = phases(dur, p.get("replay", False))
    frac = t / dur
    img = Image.new("RGB", (w, h), (46, 26, 74))
    d = ImageDraw.Draw(img, "RGBA")
    racers = plan["racers"]
    lanes = len(racers)
    lane_of = {rid: i for i, rid in enumerate(racers)}

    if frac < ph["intro"][1]:
        # Presentazione rapida: schede 2 colonne con veicolo e nome.
        _background(d, w, h, t, p["theme"], 0, p["seed"])
        d.rectangle([0, h * 0.30, w, h], fill=THEME_STYLE[p["theme"]]["panel"])
        _banner(d, w, h * 0.035, p["title"], font_fn, 46 * s)
        cols = 2
        rows = math.ceil(lanes / cols)
        cw, ch = w / cols, (h * 0.66) / rows
        reveal = frac / ph["intro"][1] * (lanes + 2.5)
        for i, rid in enumerate(racers):
            if i > reveal:
                continue
            cx = cw * (i % cols) + cw / 2
            cy = h * 0.315 + ch * (i // cols) + ch * 0.44
            pop = min(1.0, max(0.55, reveal - i))
            _rr(d,[cx - cw * 0.46, cy - ch * 0.46, cx + cw * 0.46, cy + ch * 0.46],
                                radius=28 * s, fill=(255, 255, 255, 238), outline=INK,
                                width=max(2, int(5 * s)))
            draw_racer(d, rid, cx, cy - ch * 0.10, 0.92 * s * pop, t, speed=0,
                        body_override=(p.get("racer_colors") or {}).get(rid))
            name = tools.racer_name(p, rid, RACERS[rid]["name"]).upper()
            fnt = font_fn(int(34 * s))
            d.text((cx - d.textlength(name, font=fnt) / 2, cy + ch * 0.24), name, font=fnt, fill=INK)
        return tools.finish_frame(img, p, t)

    if frac >= ph["podium"][0]:
        # Podio: vincitore al centro, AION consegna il trofeo, coriandoli e ballo.
        k = (frac - ph["podium"][0]) / (1 - ph["podium"][0])
        _background(d, w, h, t, p["theme"], t * 30, p["seed"])
        d.rectangle([0, h * 0.335, w, h], fill=THEME_STYLE[p["theme"]]["panel"])
        _banner(d, w, h * 0.04, "VINCE " + tools.racer_name(p, plan["winner"], RACERS[plan["winner"]]["name"]).upper() + "!",
                font_fn, 52 * s, fill=(255, 230, 120, 250))
        # Gradini del podio con i primi tre.
        order = plan["final_order"]
        steps = [(0.5, 0.64, 1), (0.20, 0.72, 2), (0.80, 0.72, 3)]
        for (fx, fy, place), rid in zip(steps, order):
            cx, top_y = w * fx, h * fy
            _rr(d,[cx - 105 * s, top_y, cx + 105 * s, h * 0.92], radius=18 * s,
                                fill=[(255, 205, 60), (215, 222, 235), (240, 170, 110)][place - 1],
                                outline=INK, width=max(2, int(5 * s)))
            fnt = font_fn(int(64 * s))
            d.text((cx - d.textlength(str(place), font=fnt) / 2, top_y + 26 * s), str(place),
                   font=fnt, fill=INK)
            bounce = abs(math.sin(t * 6 + place)) * (16 if place == 1 else 7) * s
            draw_racer(d, rid, cx, top_y - 58 * s - bounce, (1.22 if place == 1 else 0.92) * s,
                       t, speed=0, turbo=False,
                       body_override=(p.get("racer_colors") or {}).get(rid))
        # AION presentatore col trofeo (se non è lui il vincitore sul gradino centrale).
        if plan["winner"] != "aion":
            draw_aion_fn(d, w * 0.5, h * 0.862, 0.44 * s, t, "presenta", INK)
            tx, ty = w * 0.5 + 104 * s, h * 0.772 + math.sin(t * 4) * 6 * s
            d.polygon([(tx - 34 * s, ty), (tx + 34 * s, ty), (tx + 20 * s, ty + 52 * s),
                       (tx - 20 * s, ty + 52 * s)], fill=(255, 205, 45), outline=INK,
                      width=max(2, int(4 * s)))
            d.arc([tx - 52 * s, ty - 6 * s, tx - 16 * s, ty + 42 * s], 90, 270, fill=(255, 205, 45),
                  width=max(3, int(8 * s)))
            d.arc([tx + 16 * s, ty - 6 * s, tx + 52 * s, ty + 42 * s], 270, 90, fill=(255, 205, 45),
                  width=max(3, int(8 * s)))
            d.rectangle([tx - 8 * s, ty + 52 * s, tx + 8 * s, ty + 76 * s], fill=(255, 205, 45),
                        outline=INK, width=max(1, int(3 * s)))
            _rr(d,[tx - 30 * s, ty + 76 * s, tx + 30 * s, ty + 94 * s], radius=6 * s,
                                fill=(120, 80, 45), outline=INK, width=max(1, int(3 * s)))
        _confetti(d, w, h, t, p["seed"])
        if p.get("captions"):
            tools.draw_caption(d, w, h, font_fn, p.get("subtitle") or
                               "Vince " + tools.racer_name(p, plan["winner"], RACERS[plan["winner"]]["name"]) + "!")
        return tools.finish_frame(img, p, t)

    # Griglia + gara.
    in_grid = frac < ph["race"][0]
    in_replay = "replay" in ph and ph["replay"][0] <= frac < ph["replay"][1]
    if in_grid:
        race_x = 0.0
    elif in_replay:  # slow-motion: ultimi metri rigiocati al rallentatore
        k = (frac - ph["replay"][0]) / (ph["replay"][1] - ph["replay"][0])
        race_x = 0.855 + 0.145 * k
    else:
        race_x = (frac - ph["race"][0]) / (ph["race"][1] - ph["race"][0])
    prog = progress_at(plan, race_x)
    leader = max(prog, key=prog.get)
    scroll = race_x * 5200 * s
    shake_amp = {"off": 0.0, "leggera": 3.2, "forte": 7.0}.get(p.get("shake", "leggera"), 3.2)
    shake = 0.0
    if not in_grid and not in_replay and race_x > 0.86:
        shake = math.sin(t * 47) * shake_amp * s
    _background(d, w, h, t, p["theme"], scroll, p["seed"])
    top, lane_h = _track(d, w, h, t, p["theme"], scroll, lanes)
    ranking = ranking_at(plan, race_x)
    # HUD: titolo, leader, barra di progresso.
    _banner(d, w, h * 0.025, p["title"], font_fn, 40 * s)
    if in_grid:
        label = "PRONTI..."
    else:
        label = "REPLAY FOTOFINISH" if in_replay else "1° " + tools.racer_name(p, leader, RACERS[leader]["name"]).upper()
    _banner(d, w, h * 0.105, label, font_fn, 36 * s, fill=(255, 230, 120, 245))
    # Ostacoli: massi vulcanici / arance rotolanti a progresso fisso.
    obstacles = [(0.34, 1), (0.52, 4), (0.68, 2), (0.82, 5)]
    cam_prog = prog[leader] - 0.030
    def screen_x(pr):
        return w * 0.60 + (pr - cam_prog) * w * 4.4 + shake
    if not in_grid:
        for ox, lane in obstacles:
            lane = lane % lanes
            x = screen_x(ox)
            if -90 * s < x < w + 90 * s:
                cy = top + lane_h * (lane + 0.62)
                r = 34 * s
                if p["theme"] == "vulcano":
                    d.ellipse([x - r, cy - r, x + r, cy + r], fill=(86, 72, 92), outline=INK,
                              width=max(2, int(5 * s)))
                    for i in range(4):
                        a = -race_x * 40 + i * math.tau / 4
                        d.line([(x, cy), (x + math.cos(a) * r * 0.8, cy + math.sin(a) * r * 0.8)],
                               fill=(255, 130, 45), width=max(2, int(4 * s)))
                elif p["theme"] == "neon":  # cono stradale luminoso
                    d.polygon([(x - r, cy + r), (x + r, cy + r), (x, cy - r * 1.25)],
                              fill=(255, 110, 40), outline=(0, 240, 255),
                              width=max(2, int(4 * s)))
                    d.rectangle([x - r * 0.55, cy - r * 0.15, x + r * 0.55, cy + r * 0.25],
                                fill=(255, 255, 255))
                elif p["theme"] == "caramelle":  # caramella rotolante a spirale
                    for j, col in enumerate([(255, 95, 160), (255, 255, 255), (110, 220, 255)]):
                        rr = r * (1 - j * 0.3)
                        d.ellipse([x - rr, cy - rr, x + rr, cy + rr], fill=col, outline=INK,
                                  width=max(1, int(3 * s)))
                elif p["theme"] == "neve":  # palla di neve
                    d.ellipse([x - r, cy - r, x + r, cy + r], fill=(255, 255, 255),
                              outline=(150, 190, 225), width=max(2, int(4 * s)))
                    d.arc([x - r * 0.7, cy - r * 0.7, x + r * 0.7, cy + r * 0.7],
                          -race_x * 300, -race_x * 300 + 200, fill=(180, 215, 245),
                          width=max(2, int(4 * s)))
                elif p["theme"] == "deserto":  # cactus in corsia
                    _rr(d, [x - 13 * s, cy - r * 1.5, x + 13 * s, cy + r],
                        radius=12 * s, fill=(60, 170, 95), outline=INK,
                                        width=max(2, int(4 * s)))
                    _rr(d, [x - 42 * s, cy - r * 0.9, x - 18 * s, cy - r * 0.1],
                        radius=11 * s, fill=(60, 170, 95), outline=INK,
                                        width=max(1, int(3 * s)))
                else:
                    d.ellipse([x - r, cy - r, x + r, cy + r], fill=(255, 150, 35), outline=INK,
                              width=max(2, int(5 * s)))
                    d.polygon([(x, cy - r), (x + 16 * s, cy - r - 18 * s), (x + 24 * s, cy - r + 4 * s)],
                              fill=(70, 190, 90), outline=INK, width=max(1, int(3 * s)))
        # Linea del traguardo a scacchi.
        fx = screen_x(1.0)
        if -60 * s < fx < w + 60 * s:
            cell = 22 * s
            for row in range(int((h * 0.905 - top) / cell) + 1):
                for col in range(2):
                    if (row + col) % 2 == 0:
                        d.rectangle([fx + col * cell, top + row * cell,
                                     fx + (col + 1) * cell, top + (row + 1) * cell],
                                    fill=(250, 250, 250))
                    else:
                        d.rectangle([fx + col * cell, top + row * cell,
                                     fx + (col + 1) * cell, top + (row + 1) * cell],
                                    fill=(30, 28, 45))
    # Veicoli dal fondo alla testa, così chi sorpassa passa sopra.
    for rid in reversed(ranking):
        lane = lane_of[rid]
        cy = top + lane_h * (lane + 0.58)
        if in_grid:
            grid_rank = plan["orders"][0].index(rid)
            cx = w * 0.66 - grid_rank * 34 * s
            speed, turbo = 0.0, False
        else:
            cx = screen_x(prog[rid])
            # Schivata: si sposta nella corsia se un ostacolo è vicino.
            for ox, olane in obstacles:
                if olane % lanes == lane and abs(prog[rid] - ox) < 0.028:
                    cy -= math.sin((0.028 - abs(prog[rid] - ox)) / 0.028 * math.pi) * lane_h * 0.34
            ahead = progress_at(plan, min(1.0, race_x + 0.01))[rid]
            speed = max(0.25, (ahead - prog[rid]) / 0.01)
            turbo = (race_x > 0.86 and rid in (plan["winner"], plan["final_order"][1])) or \
                    (0.45 < race_x < 0.58 and rid == plan["winner"])
        place_is_leader = ranking.index(rid) == 0 and not in_grid
        # Sprite del veicolo: squash & stretch, anticipazione, smear, cel shading.
        staging = 1.09 if place_is_leader else 1.0
        scale = 0.74 * s * staging
        sw, sh = int(460 * scale), int(330 * scale)
        sprite = Image.new("RGBA", (sw, sh), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sprite, "RGBA")
        draw_racer(sd, rid, sw / 2, sh / 2, scale, t,
                   speed=speed * (0.35 if in_replay else 1.0), turbo=turbo,
                   body_override=(p.get("racer_colors") or {}).get(rid))
        if p.get("render_quality", "standard") != "bozza":
            sprite = anim.cel_shade_sprite(sprite)
        if p.get("squash", True) and not in_grid:
            antic = anim.anticipation_amount(race_x) if rid in (plan["winner"], plan["final_order"][1]) else 0.0
            impact = 0.0
            for ox, olane in obstacles:
                if olane % lanes == lane and abs(prog[rid] - ox) < 0.012:
                    impact = 0.8
            sx, sy = anim.squash_stretch(speed, turbo, antic, impact)
            sprite = sprite.resize((max(8, int(sw * sx)), max(8, int(sh * sy))),
                                   Image.LANCZOS)
        if p.get("smear", True) and not in_grid and not in_replay:
            preset = anim.quality_preset(p.get("render_quality", "standard"))
            for dx, alpha in anim.smear_offsets(speed, preset["smear"]):
                ghost = sprite.copy()
                ghost.putalpha(ghost.split()[3].point(lambda a: a * alpha // 255))
                img.paste(ghost, (int(cx - sprite.width / 2 + dx * s),
                                  int(cy - sprite.height / 2)), ghost)
        img.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2)), sprite)
        d = ImageDraw.Draw(img, "RGBA")
        # Numero di posizione a sinistra della corsia.
        place = ranking.index(rid) + 1
        px, py = 30 * s, top + lane_h * (lane + 0.5)
        d.ellipse([px - 21 * s, py - 21 * s, px + 21 * s, py + 21 * s],
                  fill=(255, 205, 60) if place == 1 else (255, 255, 255, 235),
                  outline=INK, width=max(2, int(4 * s)))
        fnt = font_fn(int(26 * s))
        d.text((px - d.textlength(str(place), font=fnt) / 2, py - 16 * s), str(place),
               font=fnt, fill=INK)
    if in_grid:
        # Semaforo: rosso, giallo, verde.
        k = (frac - ph["grid"][0]) / (ph["grid"][1] - ph["grid"][0])
        lit = 0 if k < 0.45 else (1 if k < 0.8 else 2)
        gx, gy = w * 0.5, h * 0.205
        _rr(d,[gx - 118 * s, gy - 42 * s, gx + 118 * s, gy + 42 * s], radius=30 * s,
                            fill=(30, 28, 48), outline=INK, width=max(2, int(5 * s)))
        for i, col in enumerate([(255, 70, 70), (255, 205, 60), (80, 235, 120)]):
            x = gx + (i - 1) * 72 * s
            fill = col if i == lit else tuple(int(c * 0.32) for c in col)
            d.ellipse([x - 27 * s, gy - 27 * s, x + 27 * s, gy + 27 * s], fill=fill,
                      outline=(255, 255, 255), width=max(2, int(4 * s)))
        if lit == 2:
            _banner(d, w, h * 0.265, "VIA!", font_fn, 54 * s, fill=(140, 255, 170, 250))
    else:
        # Barra progresso gara in basso.
        _rr(d,[w * 0.08, h * 0.955, w * 0.92, h * 0.978], radius=12 * s,
                            fill=(255, 255, 255, 210), outline=INK, width=max(2, int(4 * s)))
        _rr(d,[w * 0.08, h * 0.955, w * (0.08 + 0.84 * race_x), h * 0.978],
                            radius=12 * s, fill=(255, 170, 45))
        if race_x > 0.93:
            _confetti(d, w, h, t, p["seed"], amount=80)
    if not in_grid and p.get("hud", "base") == "completo":
        names = {r: tools.racer_name(p, r, RACERS[r]["name"]) for r in racers}
        ahead = progress_at(plan, min(1.0, race_x + 0.01))[leader]
        kmh = 150 + max(0.0, (ahead - prog[leader]) / 0.01) * 90
        tools.draw_hud(d, w, h, font_fn, ranking, prog, names, race_x, kmh)
        tools.draw_ticker(d, w, h, font_fn, tools.commentary(
            race_x, names[leader], names[plan["winner"]]))
    if p.get("captions") and not in_grid:
        tools.draw_caption(d, w, h, font_fn, p.get("subtitle") or
                           tools.commentary(race_x, tools.racer_name(p, leader, RACERS[leader]["name"]),
                                            tools.racer_name(p, plan["winner"], RACERS[plan["winner"]]["name"])))
    zoom = 1.0
    if in_replay:
        zoom = 1.35
    elif not in_grid and race_x > 0.86:
        zoom = 1.12
    intensity = 0.0 if in_grid or in_replay else (0.9 if race_x > 0.86 else
                                                  0.45 if race_x > 0.45 else 0.0)
    impact = max(0.0, 1.0 - abs(race_x - 0.995) / 0.012) if not in_grid else 0.0
    return tools.finish_frame(img, p, t, zoom=zoom, speed_intensity=intensity,
                              impact=impact if not in_replay else impact * 0.7)


def race_audio_wav(path, p):
    """Musica arcade veloce + motori + semaforo + turbo + pubblico, tutto procedurale."""
    sr = 44100
    dur = p["duration"]
    total = int(dur * sr)
    t = np.arange(total) / sr
    audio = np.zeros(total)
    ph = phases(dur, p.get("replay", False))
    race_start, race_end = ph["race"][0] * dur, ph["race"][1] * dur
    # Arpeggio arcade a 150 BPM circa.
    base = 329.63
    scale = [1, 1.5, 2, 2.5, 2, 1.5, 1.25, 1.5]
    beat = {"lento": 0.30, "normale": 0.20, "veloce": 0.145}.get(p.get("music_tempo", "normale"), 0.20)
    for i in range(int(dur / beat) + 1) if p.get("audio_mode", "completo") in ("completo", "musica") else []:
        f = base * scale[i % len(scale)]
        start = int(i * beat * sr)
        n = min(int(beat * 1.6 * sr), total - start)
        if n <= 0:
            break
        tt = np.arange(n) / sr
        square = np.sign(np.sin(2 * np.pi * f * tt)) * 0.05
        audio[start:start + n] += (np.sin(2 * np.pi * f * tt) * 0.13 + square) * np.exp(-tt * 4.5)
        if i % 2 == 0:
            audio[start:start + n] += np.sin(2 * np.pi * base / 2 * tt) * 0.10 * np.exp(-tt * 3.0)
    # Motori: dente di sega con giri che salgono in gara, rombo in griglia.
    rpm = np.where(t < race_start, 55 + 25 * np.sin(2 * np.pi * 2.2 * t),
                   np.where(t < race_end, 95 + 55 * np.sin(2 * np.pi * 0.55 * t) ** 2, 60))
    phase = np.cumsum(rpm) / sr
    engine = (2 * (phase % 1) - 1) * 0.10 + np.sin(2 * np.pi * phase * 2) * 0.05
    engine *= np.where(t < ph["grid"][0] * dur, 0.25, 1.0)
    if p.get("audio_mode", "completo") in ("completo", "motori"):
        audio += engine
    rng = np.random.default_rng(p["seed"])
    noise = rng.standard_normal(total)
    # Semaforo: due bip bassi e uno alto al VIA.
    grid_start = ph["grid"][0] * dur
    for at, f in ([(grid_start + 0.25, 440), (grid_start + 0.85, 440), (race_start - 0.05, 880)] if p.get("sfx", True) else []):
        start, n = int(at * sr), int(0.22 * sr)
        if 0 <= start < total:
            n = min(n, total - start)
            tt = np.arange(n) / sr
            audio[start:start + n] += np.sin(2 * np.pi * f * tt) * 0.22 * np.exp(-tt * 6)
    # Turbo finale: sweep di rumore filtrato in modo grezzo.
    turbo_at = race_start + (race_end - race_start) * 0.86
    start, n = int(turbo_at * sr), int(1.4 * sr)
    if p.get("sfx", True) and start < total:
        n = min(n, total - start)
        seg = np.convolve(noise[start:start + n], np.ones(24) / 24, mode="same")
        audio[start:start + n] += seg * np.linspace(0, 0.35, n)
    # Colpi sul battito ai checkpoint: i sorpassi si sentono.
    if p.get("sfx", True):
        for cp in CHECKPOINTS[1:-1]:
            at = race_start + (race_end - race_start) * cp
            start, n = int(at * sr), int(0.16 * sr)
            if start < total:
                n = min(n, total - start)
                tt = np.arange(n) / sr
                audio[start:start + n] += np.sin(2 * np.pi * 98 * tt) * 0.30 * np.exp(-tt * 22)
    # Pubblico al traguardo/podio: rumore che cresce e resta.
    cheer_at = race_end - 0.4
    start = int(cheer_at * sr)
    if p.get("sfx", True) and start < total:
        seg = np.convolve(noise[start:], np.ones(180) / 180, mode="same")
        env = np.minimum(1.0, np.arange(total - start) / (0.8 * sr))
        audio[start:] += seg * env * 0.55
    audio = np.zeros(total) if p.get("audio_mode") == "muto" else np.clip(audio, -0.92, 0.92)
    stereo = np.stack([audio, np.roll(audio, 260)], 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes((stereo * 32767).astype("<i2").tobytes())
