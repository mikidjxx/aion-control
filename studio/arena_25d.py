"""Modalità ARENA del motore 2.5D autonomo AION: scontri umani vs mostri.

Una grande arena firma, sempre la stessa ogni episodio (colosseo geometrico
cartonesco: arcate, colonne, statue AION, stendardi, torce, folla animata,
emblema centrale sulla sabbia) — la continuità è il punto. Cambiano solo
sfidanti, vincitore, seme e luce. Movimento cartonato geometrico: anticipazione,
affondi ad arco, squash & stretch, smear, scintille d'impatto, numeri di danno,
mossa speciale, KO, posa del vincitore e folla in festa. Zero chiavi/servizi.
"""
import math
import random
import wave

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animation_quality_25d as anim
import engine_tools_25d as tools

INK = (27, 19, 51)
HUMANS = {
    "cavernicolo": {"name": "Cavernicolo", "skin": (244, 190, 140), "cloth": (150, 95, 55),
                    "accent": (255, 170, 60), "weapon": "clava"},
    "guerriero": {"name": "Guerriero", "skin": (238, 175, 125), "cloth": (70, 110, 190),
                  "accent": (255, 214, 64), "weapon": "spada"},
    "cavaliere": {"name": "Cavaliere", "skin": (245, 200, 155), "cloth": (190, 200, 215),
                  "accent": (230, 60, 80), "weapon": "lancia"},
    "arciere": {"name": "Arciere", "skin": (225, 165, 115), "cloth": (60, 160, 95),
                "accent": (255, 230, 140), "weapon": "arco"},
    "mago": {"name": "Mago", "skin": (250, 215, 175), "cloth": (110, 70, 200),
             "accent": (120, 230, 255), "weapon": "bastone"},
}
MONSTERS = {
    "gorilla": {"name": "Gorilla", "body": (74, 64, 84), "belly": (160, 145, 150),
                "accent": (255, 110, 180)},
    "tigre": {"name": "Tigre", "body": (245, 150, 50), "belly": (255, 240, 215),
              "accent": (40, 34, 50)},
    "bufalo": {"name": "Bufalo", "body": (120, 82, 58), "belly": (165, 125, 90),
               "accent": (240, 230, 205)},
    "orco": {"name": "Orco", "body": (95, 175, 85), "belly": (190, 225, 150),
             "accent": (90, 60, 40)},
    "drago": {"name": "Drago", "body": (70, 185, 150), "belly": (255, 230, 160),
              "accent": (255, 110, 70)},
}
ARENA_NAME = "AION ARENA"


def validate_arena(p):
    p = dict(p)
    human = str(p.get("human", "cavernicolo")).strip().lower()
    monster = str(p.get("monster", "gorilla")).strip().lower()
    if human not in HUMANS:
        raise ValueError("human non valido: " + human)
    if monster not in MONSTERS:
        raise ValueError("monster non valido: " + monster)
    p["human"], p["monster"] = human, monster
    winner = str(p.get("winner", "umano")).strip().lower()
    if winner in ("umano", human):
        winner = "umano"
    elif winner in ("mostro", monster):
        winner = "mostro"
    else:
        raise ValueError("winner arena deve essere umano o mostro")
    p["winner"] = winner
    return p


def battle_plan(p):
    """Scambi deterministici: danni, speciale, KO. Il vincitore scelto vince."""
    p = validate_arena(p)
    rng = random.Random(p["seed"] * 6151 + 29)
    winner, loser = p["winner"], ("mostro" if p["winner"] == "umano" else "umano")
    exchanges, hp = [], {"umano": 100.0, "mostro": 100.0}
    # 7 scambi: il perdente parte forte, il vincitore rimonta, speciale e KO.
    attackers = [loser, winner, loser, winner, winner, loser, winner]
    for i, atk in enumerate(attackers):
        dfn = "mostro" if atk == "umano" else "umano"
        special = i == 5
        ko = i == len(attackers) - 1
        if ko:
            dmg = hp[dfn]
        elif atk == winner:
            dmg = rng.uniform(13, 19) + (10 if special else 0)
        else:
            dmg = rng.uniform(8, 14) + (6 if special else 0)
        dmg = min(dmg, hp[dfn] - (0 if ko else 6))
        hp[dfn] = max(0.0, hp[dfn] - dmg)
        exchanges.append({"at": 0.06 + i * 0.125, "attacker": atk, "defender": dfn,
                          "damage": round(dmg, 1), "special": special, "ko": ko,
                          "hp_after": dict(hp)})
    return {"human": p["human"], "monster": p["monster"], "winner": winner,
            "exchanges": exchanges, "arena": ARENA_NAME}


def health_at(plan, fight_x):
    hp = {"umano": 100.0, "mostro": 100.0}
    for ex in plan["exchanges"]:
        if fight_x >= ex["at"] + 0.045:
            hp = dict(ex["hp_after"])
    return hp


def phases(duration):
    return {"intro": (0.0, 0.12), "fight": (0.12, 0.84), "ko": (0.84, 0.92),
            "victory": (0.92, 1.0)}


def arena_spec(p):
    p = validate_arena(p)
    plan = battle_plan(p)
    ph = phases(p["duration"])
    return {**p, "engine": "aion-25d-autonomo", "mode": "arena", "external_services": [],
            "scenes": [{"at": round(ph[k][0] * p["duration"], 2),
                        "until": round(ph[k][1] * p["duration"], 2),
                        "line": label, "action": k}
                       for k, label in [("intro", "Presentazione sfidanti nell'AION ARENA"),
                                        ("fight", "Scontro con speciali e impatti"),
                                        ("ko", "KO decisivo"),
                                        ("victory", "Posa del vincitore e folla in festa")]],
            "arena": {"name": ARENA_NAME, "human": p["human"], "monster": p["monster"],
                      "winner": p["winner"],
                      "winner_id": p["human"] if p["winner"] == "umano" else p["monster"],
                      "exchanges": plan["exchanges"]}}


# --- Grafica: arena firma --------------------------------------------------------------------

_GRADIENT_CACHE = {}


def _gradient(img, top, bottom, upto):
    """Gradiente con dithering: niente banding."""
    w, h = img.size
    cached = _GRADIENT_CACHE.get((w, h, top, bottom, upto))
    if cached is not None:
        img.paste(cached, (0, 0))
        return
    rows = int(h * upto)
    arr = np.zeros((rows, w, 3), dtype=np.float32)
    for i in range(3):
        arr[..., i] = np.linspace(top[i], bottom[i], rows)[:, None]
    rng = np.random.default_rng(7)
    arr += rng.uniform(-1.6, 1.6, arr.shape)
    grad = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    _GRADIENT_CACHE[(w, h, top, bottom, upto)] = grad
    img.paste(grad, (0, 0))


def _crowd(d, w, h, t, seed, excitement):
    """Folla individuale animata sugli spalti: teste, colori, salti."""
    s = w / 720
    cols = [(255, 120, 140), (255, 205, 80), (110, 200, 255), (140, 230, 150),
            (200, 150, 255), (255, 170, 100), (240, 240, 250)]
    for row in range(4):
        y = h * (0.238 + row * 0.034) if row < 2 else h * (0.392 + (row - 2) * 0.034)
        for i in range(26):
            r = random.Random(seed * 977 + row * 131 + i)
            x = (i + 0.5) * w / 26 + (r.random() - 0.5) * 8 * s
            jump = abs(math.sin(t * (3 + excitement * 6) + i * 1.3 + row)) \
                * (3 + excitement * 13) * s
            rad = (9.5 - row * 0.6) * s
            d.rounded_rectangle([x - rad * 1.25, y - jump + rad * 0.55,
                                 x + rad * 1.25, y - jump + rad * 2.1], radius=max(1.0, rad * 0.45),
                                fill=cols[(i + row * 3) % len(cols)], outline=INK,
                                width=max(1, int(1.6 * s)))
            d.ellipse([x - rad, y - jump - rad, x + rad, y - jump + rad],
                      fill=(244, 205, 165), outline=INK, width=max(1, int(2 * s)))
            if excitement > 0.55 and i % 3 == 0:  # braccia alzate
                d.line([(x - rad, y - jump), (x - rad * 1.7, y - jump - rad * 1.5)],
                       fill=INK, width=max(2, int(3.5 * s)))
                d.line([(x + rad, y - jump), (x + rad * 1.7, y - jump - rad * 1.5)],
                       fill=INK, width=max(2, int(3.5 * s)))


def _torch(img, x, y, s, t, phase):
    """Torcia con fiamma e alone luminoso (bloom approssimato)."""
    flick = 1 + math.sin(t * 11 + phase) * 0.16 + math.sin(t * 23 + phase * 2) * 0.08
    box = int(120 * s)
    glow = Image.new("RGBA", (box * 2, box * 2), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow)
    for r, a in ((95, 26), (62, 42), (38, 70)):
        gd.ellipse([box - r * s * flick, box - r * s * flick, box + r * s * flick,
                    box + r * s * flick], fill=(255, 160, 60, a))
    img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(14 * s)),
                        (int(x - box), int(y - box)))
    d = ImageDraw.Draw(img, "RGBA")
    d.line([(x, y + 66 * s), (x, y + 6 * s)], fill=(110, 72, 42), width=max(4, int(13 * s)))
    d.polygon([(x - 20 * s, y + 10 * s), (x + 20 * s, y + 10 * s), (x + 12 * s, y + 34 * s),
               (x - 12 * s, y + 34 * s)], fill=(70, 60, 85), outline=INK,
              width=max(2, int(4 * s)))
    for ln, col in ((58, (255, 110, 35)), (42, (255, 180, 50)), (26, (255, 238, 165))):
        sway = math.sin(t * 9 + phase) * 7 * s
        d.polygon([(x - ln * 0.34 * s, y + 8 * s), (x + sway, y - ln * flick * s),
                   (x + ln * 0.34 * s, y + 8 * s)], fill=col)


def draw_arena(img, p, t, excitement=0.3):
    """L'arena firma: identica ogni episodio, cambia solo la luce."""
    w, h = img.size
    s = w / 720
    lighting = p.get("lighting", "giorno")
    skies = {"giorno": ((92, 190, 250), (215, 245, 255)),
             "tramonto": ((255, 138, 92), (255, 214, 160)),
             "notte": ((24, 26, 78), (86, 70, 150))}
    _gradient(img, *skies[lighting], 0.46)
    d = ImageDraw.Draw(img, "RGBA")
    # Raggi di luce (god rays) dal centro alto.
    for i, fx in enumerate((0.25, 0.5, 0.75)):
        d.polygon([(w * (fx - 0.05), 0), (w * (fx + 0.05), 0),
                   (w * (fx + 0.22), h * 0.66), (w * (fx - 0.22), h * 0.66)],
                  fill=(255, 244, 190, 15 if lighting != "notte" else 8))
    # Muro del colosseo con arcate su due livelli.
    stone, stone_dark = (238, 205, 160), (205, 168, 122)
    d.rectangle([0, h * 0.155, w, h * 0.475], fill=stone)
    for level, (y0, y1, n) in enumerate([(0.175, 0.315, 7), (0.335, 0.465, 9)]):
        for i in range(n):
            cx = (i + 0.5) * w / n
            aw = w / n * 0.62
            d.rounded_rectangle([cx - aw / 2, h * y0, cx + aw / 2, h * y1],
                                radius=aw / 2, fill=(88, 62, 92) if level == 0 else (104, 76, 104),
                                outline=stone_dark, width=max(2, int(5 * s)))
            d.rounded_rectangle([cx - aw / 2 + 7 * s, h * y0 + 8 * s, cx + aw / 2 - 7 * s,
                                 h * y1 - 4 * s], radius=aw / 2,
                                fill=(120, 88, 128) if level == 0 else (132, 100, 136))
    d.rectangle([0, h * 0.150, w, h * 0.172], fill=stone_dark)
    d.rectangle([0, h * 0.462, w, h * 0.485], fill=stone_dark)
    # Stendardi viola/rosa con emblema.
    for fx in (0.10, 0.90):
        x = w * fx
        d.rectangle([x - 34 * s, h * 0.172, x + 34 * s, h * 0.40], fill=(124, 58, 190),
                    outline=INK, width=max(2, int(4 * s)))
        d.polygon([(x - 34 * s, h * 0.40), (x + 34 * s, h * 0.40), (x, h * 0.455)],
                  fill=(124, 58, 190), outline=INK, width=max(2, int(4 * s)))
        d.ellipse([x - 20 * s, h * 0.225, x + 20 * s, h * 0.285], fill=(255, 196, 0),
                  outline=INK, width=max(2, int(4 * s)))
        d.polygon([(x - 12 * s, h * 0.268), (x + 12 * s, h * 0.268), (x, h * 0.242)],
                  fill=(30, 28, 58))
    _crowd(d, w, h, t, p["seed"], excitement)
    # Colonne laterali e statue AION.
    for fx in (0.045, 0.955):
        x = w * fx
        d.rectangle([x - 24 * s, h * 0.44, x + 24 * s, h * 0.78], fill=stone,
                    outline=stone_dark, width=max(2, int(4 * s)))
        for j in range(5):
            d.line([(x - 24 * s, h * (0.50 + j * 0.06)), (x + 24 * s, h * (0.50 + j * 0.06))],
                   fill=stone_dark, width=max(1, int(3 * s)))
        d.rectangle([x - 32 * s, h * 0.425, x + 32 * s, h * 0.452], fill=stone_dark,
                    outline=INK, width=max(1, int(3 * s)))
    # Sabbia dell'arena con texture, anello ed emblema centrale.
    _gradient_sand(img, h)
    d = ImageDraw.Draw(img, "RGBA")
    rng = random.Random(99)
    for _ in range(240):
        x, y = rng.random() * w, h * (0.50 + rng.random() * 0.48)
        r = (1.5 + rng.random() * 3) * s
        d.ellipse([x - r, y - r * 0.5, x + r, y + r * 0.5],
                  fill=(190, 150, 95, 130) if rng.random() > 0.5 else (255, 230, 180, 130))
    d.ellipse([w * 0.07, h * 0.665, w * 0.93, h * 0.945], outline=(150, 105, 70),
              width=max(3, int(9 * s)))
    d.ellipse([w * 0.34, h * 0.745, w * 0.66, h * 0.875], outline=(124, 58, 190, 200),
              width=max(3, int(8 * s)))
    # Emblema: dente d'oro stilizzato.
    cx, cy = w * 0.5, h * 0.81
    d.polygon([(cx - 42 * s, cy - 26 * s), (cx + 42 * s, cy - 26 * s), (cx, cy + 38 * s)],
              fill=(255, 196, 0, 215), outline=INK, width=max(2, int(4 * s)))
    # Torce ai lati dell'anello.
    for i, fx in enumerate((0.13, 0.87)):
        _torch(img, w * fx, h * 0.575, s, t, i * 2.4)
    return img


def _gradient_sand(img, h):
    w = img.width
    top, bottom = int(h * 0.485), h
    cached = _GRADIENT_CACHE.get(("sand", w, h))
    if cached is not None:
        img.paste(cached, (0, top))
        return
    arr = np.zeros((bottom - top, w, 3), dtype=np.float32)
    for i, (a, b) in enumerate(zip((243, 214, 158), (222, 182, 118))):
        arr[..., i] = np.linspace(a, b, bottom - top)[:, None]
    rng = np.random.default_rng(11)
    arr += rng.uniform(-2.2, 2.2, arr.shape)
    grad = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    _GRADIENT_CACHE[("sand", w, h)] = grad
    img.paste(grad, (0, top))


# --- Sfidanti: costruzione geometrica ricca ---------------------------------------------------

def _face(d, x, y, s, mood, skin=(244, 190, 140)):
    """Occhi, sopracciglia, bocca: l'espressione cambia con l'azione."""
    for side in (-1, 1):
        ex = x + side * 17 * s
        if mood == "ko":
            d.line([(ex - 8 * s, y - 8 * s), (ex + 8 * s, y + 8 * s)], fill=INK,
                   width=max(2, int(4 * s)))
            d.line([(ex - 8 * s, y + 8 * s), (ex + 8 * s, y - 8 * s)], fill=INK,
                   width=max(2, int(4 * s)))
        else:
            d.ellipse([ex - 9 * s, y - 11 * s, ex + 9 * s, y + 11 * s], fill=(255, 255, 255),
                      outline=INK, width=max(1, int(3 * s)))
            d.ellipse([ex - 4 * s, y - 5 * s, ex + 4 * s, y + 5 * s], fill=INK)
        brow_y = y - 20 * s + (7 * s if mood in ("attacco", "colpito") else 0)
        d.line([(ex - 11 * s, brow_y + (5 * s if side < 0 and mood == "attacco" else 0)),
                (ex + 11 * s, brow_y + (5 * s if side > 0 and mood == "attacco" else 0))],
               fill=INK, width=max(2, int(5 * s)))
    if mood == "attacco":
        d.ellipse([x - 13 * s, y + 14 * s, x + 13 * s, y + 34 * s], fill=(120, 45, 45),
                  outline=INK, width=max(1, int(3 * s)))
        d.rectangle([x - 13 * s, y + 14 * s, x + 13 * s, y + 21 * s], fill=(255, 255, 255))
    elif mood == "vittoria":
        d.arc([x - 20 * s, y + 6 * s, x + 20 * s, y + 38 * s], 10, 170, fill=INK,
              width=max(2, int(5 * s)))
    elif mood == "colpito":
        d.arc([x - 14 * s, y + 22 * s, x + 14 * s, y + 44 * s], 190, 350, fill=INK,
              width=max(2, int(5 * s)))
    else:
        d.line([(x - 13 * s, y + 24 * s), (x + 13 * s, y + 24 * s)], fill=INK,
               width=max(2, int(5 * s)))


def draw_human(d, hid, cx, cy, s, t, mood="pronto", swing=0.0, facing=1):
    """Umano geometrico dettagliato: gambe, torso, braccia, arma, accessori."""
    info = HUMANS[hid]
    skin, cloth, accent = info["skin"], info["cloth"], info["accent"]
    bounce = abs(math.sin(t * 5.2)) * 7 * s if mood in ("pronto", "vittoria") else 0
    cy -= bounce
    # Ombra morbida.
    d.ellipse([cx - 78 * s, cy + 168 * s, cx + 78 * s, cy + 196 * s], fill=(90, 60, 30, 90))
    # Gambe in posa da combattimento.
    for side, bend in ((-1, 0.5), (1, -0.3)):
        hip = (cx + side * 26 * s, cy + 78 * s)
        knee = (cx + side * (52 + bend * 14) * s, cy + 126 * s)
        foot = (cx + side * 66 * s, cy + 178 * s)
        d.line([hip, knee, foot], fill=tuple(int(c * 0.82) for c in skin), width=max(6, int(25 * s)))
        d.ellipse([foot[0] - 20 * s, foot[1] - 9 * s, foot[0] + 26 * s, foot[1] + 11 * s],
                  fill=(70, 48, 32), outline=INK, width=max(1, int(3 * s)))
    # Torso/abito con cel shading: lato luce e lato ombra.
    d.polygon([(cx - 52 * s, cy - 42 * s), (cx + 52 * s, cy - 42 * s),
               (cx + 42 * s, cy + 86 * s), (cx - 42 * s, cy + 86 * s)],
              fill=cloth, outline=INK, width=max(3, int(6 * s)))
    d.polygon([(cx, cy - 42 * s), (cx + 52 * s, cy - 42 * s), (cx + 42 * s, cy + 86 * s),
               (cx, cy + 86 * s)], fill=tuple(int(c * 0.78) for c in cloth))
    d.rectangle([cx - 44 * s, cy + 62 * s, cx + 44 * s, cy + 86 * s], fill=(90, 60, 38),
                outline=INK, width=max(1, int(3 * s)))
    d.rectangle([cx - 13 * s, cy + 64 * s, cx + 13 * s, cy + 84 * s], fill=accent,
                outline=INK, width=max(1, int(3 * s)))
    if hid == "cavernicolo":  # pelliccia maculata + collana denti
        for dx, dy in ((-28, -18), (16, 6), (-8, 34), (30, -28)):
            d.ellipse([cx + (dx - 11) * s, cy + (dy - 8) * s, cx + (dx + 11) * s,
                       cy + (dy + 8) * s], fill=(105, 66, 38))
        for i in range(5):
            x = cx + (i - 2) * 17 * s
            d.polygon([(x - 7 * s, cy - 38 * s), (x + 7 * s, cy - 38 * s),
                       (x, cy - 16 * s)], fill=(255, 250, 235), outline=INK,
                      width=max(1, int(2 * s)))
    elif hid == "cavaliere":  # corazza e stemma
        d.polygon([(cx - 20 * s, cy - 30 * s), (cx + 20 * s, cy - 30 * s),
                   (cx + 16 * s, cy + 26 * s), (cx, cy + 44 * s), (cx - 16 * s, cy + 26 * s)],
                  fill=(240, 246, 252), outline=INK, width=max(1, int(3 * s)))
        d.polygon([(cx, cy - 20 * s), (cx + 11 * s, cy + 4 * s), (cx - 11 * s, cy + 4 * s)],
                  fill=accent)
    elif hid == "mago":  # stelle sulla veste
        for dx, dy in ((-26, 0), (22, -22), (4, 38), (-14, 52)):
            d.polygon([(cx + dx * s, cy + (dy - 10) * s), (cx + (dx + 4) * s, cy + dy * s),
                       (cx + dx * s, cy + (dy + 10) * s), (cx + (dx - 4) * s, cy + dy * s)],
                      fill=accent)
    # Braccio posteriore (guardia) e braccio arma con swing ad arco.
    d.line([(cx - facing * 44 * s, cy - 28 * s), (cx - facing * 84 * s, cy + 26 * s)],
           fill=skin, width=max(6, int(24 * s)))
    d.ellipse([cx - facing * 84 * s - 15 * s, cy + 26 * s - 15 * s,
               cx - facing * 84 * s + 15 * s, cy + 26 * s + 15 * s],
              fill=skin, outline=INK, width=max(1, int(3 * s)))
    ang = math.radians(-115 + swing * 150) if facing > 0 else math.radians(295 - swing * 150)
    shoulder = (cx + facing * 44 * s, cy - 30 * s)
    hand = (shoulder[0] + math.cos(ang) * 92 * s, shoulder[1] + math.sin(ang) * 92 * s)
    if mood == "vittoria":
        hand = (cx + facing * 66 * s, cy - 150 * s)
    d.line([shoulder, hand], fill=skin, width=max(6, int(25 * s)))
    _weapon(d, info["weapon"], hand, ang, s, accent, t, mood)
    d.ellipse([hand[0] - 16 * s, hand[1] - 16 * s, hand[0] + 16 * s, hand[1] + 16 * s],
              fill=skin, outline=INK, width=max(1, int(3 * s)))
    # Testa e accessori.
    hy = cy - 96 * s
    d.ellipse([cx - 44 * s, hy - 48 * s, cx + 44 * s, hy + 48 * s], fill=skin,
              outline=INK, width=max(3, int(6 * s)))
    d.pieslice([cx - 44 * s, hy - 48 * s, cx + 44 * s, hy + 48 * s], 300, 60,
               fill=tuple(int(c * 0.88) for c in skin))
    _face(d, cx + facing * 6 * s, hy - 4 * s, s, mood, skin)
    if hid == "cavernicolo":
        for i in range(7):
            a = math.pi * (1.05 + i * 0.16)
            x, y = cx + math.cos(a) * 40 * s, hy + math.sin(a) * 42 * s
            d.polygon([(x - 13 * s, y), (x + 13 * s, y), (x, y - 34 * s)],
                      fill=(62, 42, 28), outline=INK, width=max(1, int(2 * s)))
        d.rectangle([cx - 44 * s, hy - 40 * s, cx + 44 * s, hy - 24 * s], fill=accent,
                    outline=INK, width=max(1, int(3 * s)))
    elif hid == "guerriero":
        d.pieslice([cx - 46 * s, hy - 56 * s, cx + 46 * s, hy + 30 * s], 180, 360,
                   fill=(52, 40, 34), outline=INK, width=max(2, int(4 * s)))
        d.rectangle([cx - 46 * s, hy - 34 * s, cx + 46 * s, hy - 18 * s], fill=(200, 55, 70),
                    outline=INK, width=max(1, int(3 * s)))
    elif hid == "cavaliere":
        d.pieslice([cx - 48 * s, hy - 58 * s, cx + 48 * s, hy + 42 * s], 180, 360,
                   fill=(205, 215, 228), outline=INK, width=max(2, int(5 * s)))
        for i in range(5):
            x = cx + (i - 2) * 13 * s
            d.polygon([(x - 8 * s, hy - 52 * s), (x + 8 * s, hy - 52 * s),
                       (x + 16 * s, hy - 96 * s)], fill=accent, outline=INK,
                      width=max(1, int(2 * s)))
        d.rectangle([cx - 48 * s, hy - 26 * s, cx + 48 * s, hy - 12 * s],
                    fill=(160, 172, 190), outline=INK, width=max(1, int(3 * s)))
    elif hid == "arciere":
        d.pieslice([cx - 47 * s, hy - 58 * s, cx + 47 * s, hy + 36 * s], 165, 375,
                   fill=(46, 120, 78), outline=INK, width=max(2, int(4 * s)))
        d.polygon([(cx + 30 * s, hy - 52 * s), (cx + 66 * s, hy - 84 * s),
                   (cx + 42 * s, hy - 40 * s)], fill=(255, 120, 90), outline=INK,
                  width=max(1, int(2 * s)))
    elif hid == "mago":
        d.polygon([(cx - 58 * s, hy - 34 * s), (cx + 58 * s, hy - 34 * s),
                   (cx + 10 * s, hy - 138 * s)], fill=cloth, outline=INK,
                  width=max(2, int(5 * s)))
        d.ellipse([cx - 64 * s, hy - 46 * s, cx + 64 * s, hy - 22 * s], fill=cloth,
                  outline=INK, width=max(2, int(4 * s)))
        d.polygon([(cx + 2 * s, hy - 104 * s), (cx + 9 * s, hy - 86 * s),
                   (cx + 2 * s, hy - 68 * s), (cx - 5 * s, hy - 86 * s)], fill=accent)
        d.polygon([(cx - 30 * s, hy + 26 * s), (cx + 30 * s, hy + 26 * s),
                   (cx, hy + 96 * s)], fill=(245, 245, 250), outline=INK,
                  width=max(1, int(3 * s)))


def _weapon(d, kind, hand, ang, s, accent, t, mood):
    hx, hy = hand
    tip = (hx + math.cos(ang) * 118 * s, hy + math.sin(ang) * 118 * s)
    if kind == "clava":
        d.line([hand, tip], fill=(120, 80, 45), width=max(7, int(30 * s)))
        d.ellipse([tip[0] - 30 * s, tip[1] - 30 * s, tip[0] + 30 * s, tip[1] + 30 * s],
                  fill=(150, 100, 58), outline=INK, width=max(2, int(5 * s)))
        for dx, dy in ((-12, -8), (10, 6), (0, -18)):
            d.ellipse([tip[0] + (dx - 6) * s, tip[1] + (dy - 6) * s,
                       tip[0] + (dx + 6) * s, tip[1] + (dy + 6) * s], fill=(110, 72, 40))
    elif kind in ("spada", "lancia"):
        d.line([hand, tip], fill=(235, 242, 250), width=max(4, int(15 * s)))
        d.polygon([(tip[0], tip[1]), (tip[0] + math.cos(ang) * 30 * s,
                                       tip[1] + math.sin(ang) * 30 * s),
                   (tip[0] - math.sin(ang) * 10 * s, tip[1] + math.cos(ang) * 10 * s)],
                  fill=(235, 242, 250), outline=INK, width=max(1, int(3 * s)))
        gx, gy = hx + math.cos(ang) * 18 * s, hy + math.sin(ang) * 18 * s
        d.line([(gx - math.sin(ang) * 26 * s, gy + math.cos(ang) * 26 * s),
                (gx + math.sin(ang) * 26 * s, gy - math.cos(ang) * 26 * s)],
               fill=accent, width=max(4, int(11 * s)))
    elif kind == "arco":
        d.arc([hx - 62 * s, hy - 92 * s, hx + 62 * s, hy + 92 * s], 290, 70,
              fill=(120, 80, 45), width=max(4, int(11 * s)))
        d.line([(hx + 34 * s, hy - 84 * s), (hx + 34 * s, hy + 84 * s)],
               fill=(250, 250, 250), width=max(1, int(3 * s)))
        d.line([(hx - 20 * s, hy), (hx + 86 * s, hy)], fill=(150, 105, 60),
               width=max(3, int(7 * s)))
        d.polygon([(hx + 86 * s, hy - 9 * s), (hx + 112 * s, hy), (hx + 86 * s, hy + 9 * s)],
                  fill=(220, 228, 238), outline=INK, width=max(1, int(2 * s)))
    else:  # bastone magico con gemma luminosa
        d.line([(hx, hy + 70 * s), (hx, hy - 96 * s)], fill=(105, 72, 42),
               width=max(5, int(15 * s)))
        pulse = 1 + math.sin(t * 6) * 0.18
        for r, a in ((44, 60), (30, 110)):
            d.ellipse([hx - r * s * pulse, hy - 118 * s - r * s * pulse,
                       hx + r * s * pulse, hy - 118 * s + r * s * pulse],
                      fill=accent + (a,))
        d.polygon([(hx, hy - 148 * s), (hx + 22 * s, hy - 118 * s), (hx, hy - 88 * s),
                   (hx - 22 * s, hy - 118 * s)], fill=accent, outline=INK,
                  width=max(1, int(3 * s)))


def draw_monster(d, mid, cx, cy, s, t, mood="pronto", swing=0.0, facing=-1):
    """Mostro geometrico grande: corpo, arti, zanne/corna/ali, espressione."""
    info = MONSTERS[mid]
    body, belly, accent = info["body"], info["belly"], info["accent"]
    bounce = abs(math.sin(t * 4.2)) * 6 * s if mood in ("pronto", "vittoria") else 0
    cy -= bounce
    d.ellipse([cx - 110 * s, cy + 178 * s, cx + 110 * s, cy + 210 * s], fill=(90, 60, 30, 95))
    if mid == "drago":  # ali dietro al corpo, follow-through lento
        flap = math.sin(t * 3.4) * 16 * s
        for side in (-1, 1):
            d.polygon([(cx + side * 40 * s, cy - 70 * s),
                       (cx + side * 196 * s, cy - 168 * s - flap),
                       (cx + side * 150 * s, cy - 52 * s),
                       (cx + side * 196 * s, cy + 6 * s - flap),
                       (cx + side * 60 * s, cy + 30 * s)],
                      fill=(255, 140, 90), outline=INK, width=max(2, int(5 * s)))
    if mid == "tigre":  # coda ad arco
        pts = [(cx - facing * 92 * s, cy + 70 * s),
               (cx - facing * 168 * s, cy + 30 * s + anim.spring_lag(t, 4, 0, 14 * s)),
               (cx - facing * 178 * s, cy - 52 * s + anim.spring_lag(t, 4, 1, 18 * s))]
        d.line(pts, fill=body, width=max(7, int(24 * s)))
        d.ellipse([pts[-1][0] - 17 * s, pts[-1][1] - 17 * s, pts[-1][0] + 17 * s,
                   pts[-1][1] + 17 * s], fill=accent)
    # Zampe/gambe massicce.
    for side in (-1, 1):
        hip = (cx + side * 52 * s, cy + 96 * s)
        foot = (cx + side * 88 * s, cy + 190 * s)
        d.line([hip, (cx + side * 76 * s, cy + 148 * s), foot], fill=body,
               width=max(9, int(40 * s)))
        d.ellipse([foot[0] - 30 * s, foot[1] - 12 * s, foot[0] + 36 * s, foot[1] + 14 * s],
                  fill=tuple(int(c * 0.8) for c in body), outline=INK,
                  width=max(1, int(4 * s)))
        for i in range(3):  # artigli
            x = foot[0] + facing * (18 + i * 4) * s
            d.polygon([(x, foot[1] + 4 * s), (x + facing * 20 * s, foot[1] + 10 * s),
                       (x, foot[1] + 14 * s)], fill=(250, 246, 235), outline=INK,
                      width=max(1, int(2 * s)))
    # Corpo grande con pancia e cel shading.
    d.ellipse([cx - 104 * s, cy - 92 * s, cx + 104 * s, cy + 128 * s], fill=body,
              outline=INK, width=max(3, int(7 * s)))
    d.pieslice([cx - 104 * s, cy - 92 * s, cx + 104 * s, cy + 128 * s], 300, 80,
               fill=tuple(int(c * 0.82) for c in body))
    d.ellipse([cx - 58 * s, cy - 28 * s, cx + 58 * s, cy + 112 * s], fill=belly,
              outline=INK, width=max(1, int(3 * s)))
    if mid == "tigre":
        for i, dy in enumerate((-60, -26, 8, 42)):
            for side in (-1, 1):
                d.line([(cx + side * 96 * s, cy + dy * s), (cx + side * 58 * s, cy + (dy + 14) * s)],
                       fill=accent, width=max(4, int(12 * s)))
    if mid == "drago":
        for i in range(4):
            y = cy + (-6 + i * 30) * s
            d.arc([cx - 52 * s, y - 18 * s, cx + 52 * s, y + 18 * s], 15, 165,
                  fill=(220, 190, 120), width=max(2, int(5 * s)))
    # Braccio/zampa d'attacco con swing, altro in guardia.
    d.line([(cx - facing * 88 * s, cy - 40 * s), (cx - facing * 142 * s, cy + 44 * s)],
           fill=body, width=max(9, int(38 * s)))
    ang = math.radians(295 - swing * 150) if facing < 0 else math.radians(-115 + swing * 150)
    shoulder = (cx + facing * 88 * s, cy - 46 * s)
    hand = (shoulder[0] + math.cos(ang) * 126 * s, shoulder[1] + math.sin(ang) * 126 * s)
    if mood == "vittoria":
        hand = (cx + facing * 110 * s, cy - 190 * s)
    d.line([shoulder, hand], fill=body, width=max(9, int(40 * s)))
    d.ellipse([hand[0] - 34 * s, hand[1] - 34 * s, hand[0] + 34 * s, hand[1] + 34 * s],
              fill=tuple(int(c * 0.88) for c in body), outline=INK, width=max(2, int(5 * s)))
    for i in range(3):
        x = hand[0] + facing * (24 + i * 7) * s
        d.polygon([(x, hand[1] - 12 * s), (x + facing * 30 * s, hand[1]),
                   (x, hand[1] + 12 * s)], fill=(250, 246, 235), outline=INK,
                  width=max(1, int(2 * s)))
    # Testa grande con tratti per specie.
    hy = cy - 138 * s
    if mid == "gorilla":
        d.ellipse([cx - 72 * s, hy - 62 * s, cx + 72 * s, hy + 62 * s], fill=body,
                  outline=INK, width=max(3, int(6 * s)))
        d.ellipse([cx - 50 * s, hy - 34 * s, cx + 50 * s, hy + 48 * s], fill=belly)
        d.pieslice([cx - 74 * s, hy - 76 * s, cx + 74 * s, hy + 8 * s], 180, 360,
                   fill=accent, outline=INK, width=max(2, int(5 * s)))
        for side in (-1, 1):
            d.ellipse([cx + side * 70 * s - 17 * s, hy - 18 * s, cx + side * 70 * s + 17 * s,
                       hy + 16 * s], fill=body, outline=INK, width=max(1, int(3 * s)))
    elif mid == "tigre":
        for side in (-1, 1):
            d.polygon([(cx + side * 48 * s, hy - 44 * s), (cx + side * 78 * s, hy - 88 * s),
                       (cx + side * 22 * s, hy - 58 * s)], fill=body, outline=INK,
                      width=max(2, int(4 * s)))
        d.ellipse([cx - 70 * s, hy - 60 * s, cx + 70 * s, hy + 60 * s], fill=body,
                  outline=INK, width=max(3, int(6 * s)))
        for i, dx in enumerate((-42, -18, 18, 42)):
            d.line([(cx + dx * s, hy - 56 * s), (cx + dx * 0.7 * s, hy - 26 * s)],
                   fill=accent, width=max(3, int(9 * s)))
        d.ellipse([cx - 40 * s, hy + 8 * s, cx + 40 * s, hy + 56 * s], fill=belly)
    elif mid == "bufalo":
        for side in (-1, 1):  # corna enormi ad arco
            d.arc([cx + side * 96 * s - 62 * s, hy - 88 * s, cx + side * 96 * s + 62 * s,
                   hy + 36 * s], 200 if side < 0 else 280, 340 if side < 0 else 60,
                  fill=accent, width=max(7, int(24 * s)))
        d.ellipse([cx - 76 * s, hy - 58 * s, cx + 76 * s, hy + 68 * s], fill=body,
                  outline=INK, width=max(3, int(6 * s)))
        d.ellipse([cx - 46 * s, hy + 14 * s, cx + 46 * s, hy + 68 * s], fill=belly,
                  outline=INK, width=max(1, int(3 * s)))
        for side in (-1, 1):
            d.ellipse([cx + side * 20 * s - 8 * s, hy + 38 * s, cx + side * 20 * s + 8 * s,
                       hy + 54 * s], fill=(80, 55, 40))
        d.ellipse([cx - 10 * s, hy + 52 * s, cx + 10 * s, hy + 78 * s], fill=(255, 196, 0),
                  outline=INK, width=max(2, int(5 * s)))
    elif mid == "orco":
        for side in (-1, 1):
            d.polygon([(cx + side * 58 * s, hy - 30 * s), (cx + side * 104 * s, hy - 66 * s),
                       (cx + side * 66 * s, hy + 6 * s)], fill=body, outline=INK,
                      width=max(2, int(4 * s)))
        d.ellipse([cx - 68 * s, hy - 62 * s, cx + 68 * s, hy + 62 * s], fill=body,
                  outline=INK, width=max(3, int(6 * s)))
        d.pieslice([cx - 68 * s, hy - 74 * s, cx + 68 * s, hy + 6 * s], 180, 360,
                   fill=(52, 40, 34), outline=INK, width=max(2, int(4 * s)))
    else:  # drago: corna, cresta, muso lungo
        for side in (-1, 1):
            d.polygon([(cx + side * 40 * s, hy - 52 * s), (cx + side * 74 * s, hy - 112 * s),
                       (cx + side * 16 * s, hy - 62 * s)], fill=(250, 240, 210),
                      outline=INK, width=max(2, int(4 * s)))
        for i in range(4):
            x = cx + (i - 1.5) * 26 * s
            d.polygon([(x - 13 * s, hy - 58 * s), (x + 13 * s, hy - 58 * s),
                       (x, hy - 96 * s)], fill=accent, outline=INK, width=max(1, int(3 * s)))
        d.ellipse([cx - 66 * s, hy - 60 * s, cx + 66 * s, hy + 56 * s], fill=body,
                  outline=INK, width=max(3, int(6 * s)))
        d.ellipse([cx + facing * 18 * s - 44 * s, hy + 2 * s, cx + facing * 18 * s + 52 * s,
                   hy + 52 * s], fill=belly, outline=INK, width=max(1, int(3 * s)))
    _face(d, cx + facing * 8 * s, hy - 8 * s, 1.18 * s, mood, belly)
    # Zanne visibili in attacco/vittoria.
    if mood in ("attacco", "vittoria"):
        for side in (-1, 1):
            x = cx + side * 26 * s
            d.polygon([(x - 9 * s, hy + 30 * s), (x + 9 * s, hy + 30 * s),
                       (x, hy + 58 * s)], fill=(255, 252, 240), outline=INK,
                      width=max(1, int(2 * s)))


# --- Frame battaglia ---------------------------------------------------------------------------

def _banner(d, w, y, text, font_fn, size, fill=(255, 255, 255, 245)):
    fnt = font_fn(int(size))
    while d.textlength(text, font=fnt) > w * 0.92 and size > 20:
        size -= 3
        fnt = font_fn(int(size))
    tw = d.textlength(text, font=fnt)
    s = w / 720
    d.rounded_rectangle([(w - tw) / 2 - 24 * s, y, (w + tw) / 2 + 24 * s, y + size * 1.55],
                        radius=min(26 * s, size * 0.7), fill=fill, outline=INK, width=max(2, int(5 * s)))
    d.text(((w - tw) / 2, y + size * 0.18), text, font=fnt, fill=INK)


def _health_bars(d, w, h, font_fn, p, hp):
    s = w / 720
    names = {"umano": HUMANS[p["human"]]["name"], "mostro": MONSTERS[p["monster"]]["name"]}
    for i, side in enumerate(("umano", "mostro")):
        x0 = w * (0.045 if i == 0 else 0.525)
        bw = w * 0.43
        y = h * 0.045
        d.rounded_rectangle([x0, y, x0 + bw, y + 64 * s], radius=20 * s,
                            fill=(24, 20, 48, 225), outline=(255, 255, 255),
                            width=max(2, int(4 * s)))
        fnt = font_fn(int(27 * s))
        d.text((x0 + 16 * s, y + 6 * s), names[side].upper(), font=fnt, fill=(255, 255, 255))
        frac = max(0.0, hp[side] / 100)
        col = (90, 230, 120) if frac > 0.45 else (255, 190, 60) if frac > 0.2 else (255, 80, 80)
        d.rounded_rectangle([x0 + 14 * s, y + 40 * s, x0 + bw - 14 * s, y + 56 * s],
                            radius=8 * s, fill=(70, 62, 92))
        if frac > 0:
            d.rounded_rectangle([x0 + 14 * s, y + 40 * s,
                                 x0 + 14 * s + (bw - 28 * s) * frac, y + 56 * s],
                                radius=8 * s, fill=col)


def _sparks(d, x, y, s, k, special=False):
    """Scintille/stella d'impatto che esplode e svanisce."""
    if k <= 0 or k >= 1:
        return
    n = 14 if special else 10
    for i in range(n):
        a = i / n * math.tau + k * 1.4
        r0 = (18 + k * 90) * s * (1.5 if special else 1)
        r1 = r0 + (30 - k * 18) * s
        d.line([(x + math.cos(a) * r0, y + math.sin(a) * r0),
                (x + math.cos(a) * r1, y + math.sin(a) * r1)],
               fill=(255, 214, 64, int(255 * (1 - k))), width=max(3, int(7 * s)))
    r = (46 * (1 - k) + 10) * s * (1.6 if special else 1)
    d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 190, int(220 * (1 - k))))


def _sprite(draw_fn, w_px, h_px, squash=(1.0, 1.0), cel=True):
    sprite = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sprite, "RGBA"))
    if cel:
        sprite = anim.cel_shade_sprite(sprite)
    if squash != (1.0, 1.0):
        sprite = sprite.resize((max(8, int(w_px * squash[0])),
                                max(8, int(h_px * squash[1]))), Image.LANCZOS)
    return sprite


def frame_arena(p, t, font_fn, draw_aion_fn):
    plan = battle_plan(p)
    w, h, dur = p["width"], p["height"], p["duration"]
    s = w / 720
    ph = phases(dur)
    frac = t / dur
    fight_x = min(1.0, max(0.0, (frac - ph["fight"][0]) / (ph["fight"][1] - ph["fight"][0])))
    hp = health_at(plan, fight_x)
    # Scambio attivo: anticipazione -> affondo -> impatto -> recupero.
    active, local = None, 0.0
    for ex in plan["exchanges"]:
        if ex["at"] - 0.035 <= fight_x <= ex["at"] + 0.085:
            active, local = ex, (fight_x - (ex["at"] - 0.035)) / 0.12
    excitement = 0.25 + fight_x * 0.4 + (0.35 if frac >= ph["ko"][0] else 0)
    img = Image.new("RGBA", (w, h), (92, 190, 250, 255))
    draw_arena(img, p, t, min(1.0, excitement))
    d = ImageDraw.Draw(img, "RGBA")
    ground = h * 0.795
    # Posizioni base e cinematica dello scambio.
    pos = {"umano": [w * 0.255, ground - 168 * s], "mostro": [w * 0.745, ground - 182 * s]}
    mood = {"umano": "pronto", "mostro": "pronto"}
    swing = {"umano": 0.30 + math.sin(t * 3) * 0.05, "mostro": 0.34 + math.cos(t * 2.6) * 0.05}
    squash = {"umano": (1.0, 1.0), "mostro": (1.0, 1.0)}
    impact_k, impact_at = 0.0, None
    if frac < ph["intro"][1]:
        k = anim.ease_out_back(min(1.0, frac / ph["intro"][1] * 1.25))
        pos["umano"][0] = w * (0.255 - (1 - k) * 0.30)
        pos["mostro"][0] = w * (0.745 + (1 - k) * 0.30)
    elif active:
        atk, dfn = active["attacker"], active["defender"]
        direction = 1 if atk == "umano" else -1
        if local < 0.30:  # anticipazione: si comprime e arretra
            k = anim.ease_in_out(local / 0.30)
            pos[atk][0] -= direction * 42 * s * k
            squash[atk] = anim.squash_stretch(0.4, anticipation=k)
            mood[atk] = "attacco"
        elif local < 0.58:  # affondo ad arco con stretch e smear
            k = anim.ease_out_cubic((local - 0.30) / 0.28)
            pos[atk][0] += direction * (215 if active["special"] else 168) * s * k
            pos[atk][1] -= anim.arc_height(k, (92 if active["special"] else 46) * s)
            swing[atk] = k
            squash[atk] = anim.squash_stretch(1.5, turbo=active["special"])
            mood[atk] = "attacco"
        else:  # impatto e recupero elastico
            k = (local - 0.58) / 0.42
            pos[atk][0] += direction * (215 if active["special"] else 168) * s * (1 - anim.ease_in_out(k))
            pos[dfn][0] += direction * 58 * s * math.sin(min(1.0, k * 1.6) * math.pi)
            pos[dfn][1] -= anim.arc_height(min(1.0, k * 1.4), 30 * s)
            swing[atk] = 1 - k * 0.7
            squash[dfn] = anim.squash_stretch(0.2, impact=max(0.0, 1 - k * 2.2))
            mood[atk], mood[dfn] = "attacco", "colpito"
            impact_k = k
            impact_at = (pos[dfn][0] - direction * 60 * s, pos[dfn][1] - 120 * s)
            if active["ko"]:
                mood[dfn] = "ko"
    if frac >= ph["ko"][0]:
        loser = "mostro" if plan["winner"] == "umano" else "umano"
        winner = plan["winner"]
        k = anim.ease_out_cubic(min(1.0, (frac - ph["ko"][0]) / 0.05))
        pos[loser][1] += 118 * s * k
        pos[loser][0] += (1 if loser == "mostro" else -1) * 46 * s * k
        squash[loser] = (1.12, 0.72) if k > 0.6 else squash[loser]
        mood[loser] = "ko"
        mood[winner] = "vittoria" if frac >= ph["victory"][0] else "attacco"
        hp[loser] = 0.0
    # Polvere ai piedi durante gli affondi.
    if active and 0.3 < local < 0.9:
        for i in range(12):
            r = random.Random(p["seed"] + i)
            x = pos[active["attacker"]][0] + (r.random() - 0.5) * 190 * s
            y = ground + 8 * s - r.random() * 26 * s
            rad = (8 + r.random() * 16) * s
            d.ellipse([x - rad, y - rad * 0.55, x + rad, y + rad * 0.55],
                      fill=(226, 196, 150, 120))
    # Sprite sfidanti con smear durante l'affondo.
    cel = p.get("render_quality", "standard") != "bozza"
    sprites = {}
    sprites["umano"] = _sprite(
        lambda sd: draw_human(sd, p["human"], 210 * s, 275 * s, 0.86 * s, t, mood["umano"],
                              swing["umano"], facing=1),
        int(420 * s), int(560 * s), squash["umano"] if p.get("squash", True) else (1, 1), cel)
    sprites["mostro"] = _sprite(
        lambda sd: draw_monster(sd, p["monster"], 270 * s, 300 * s, 0.88 * s, t, mood["mostro"],
                                swing["mostro"], facing=-1),
        int(540 * s), int(620 * s), squash["mostro"] if p.get("squash", True) else (1, 1), cel)
    for side in ("mostro", "umano"):
        sprite = sprites[side]
        cx, cy = pos[side]
        if active and active["attacker"] == side and 0.3 < local < 0.62 \
                and p.get("smear", True):
            direction = 1 if side == "umano" else -1
            for i in range(3):
                ghost = sprite.copy()
                ghost.putalpha(ghost.split()[3].point(lambda a: a * (70 - i * 18) // 255))
                img.paste(ghost, (int(cx - sprite.width / 2 - direction * (i + 1) * 44 * s),
                                  int(cy - sprite.height / 2 + 60 * s)), ghost)
        img.paste(sprite, (int(cx - sprite.width / 2), int(cy - sprite.height / 2 + 60 * s)),
                  sprite)
    d = ImageDraw.Draw(img, "RGBA")
    if impact_at:
        _sparks(d, impact_at[0], impact_at[1], s, impact_k, active["special"])
        if impact_k < 0.55:  # numero di danno che sale e svanisce
            txt = "-" + str(int(active["damage"]))
            fnt = font_fn(int((54 if active["special"] else 42) * s))
            y = impact_at[1] - 90 * s - impact_k * 70 * s
            d.text((impact_at[0] - d.textlength(txt, font=fnt) / 2, y), txt, font=fnt,
                   fill=(255, 235, 90, int(255 * (1 - impact_k * 1.4))),
                   stroke_width=max(2, int(4 * s)), stroke_fill=INK)
    # HUD: barre salute, titolo, ticker telecronaca.
    if p.get("hud", "base") != "off":
        _health_bars(d, w, h, font_fn, p, hp)
    if frac < ph["intro"][1]:
        _banner(d, w, h * 0.125, HUMANS[p["human"]]["name"].upper() + "  VS  " +
                MONSTERS[p["monster"]]["name"].upper(), font_fn, 44 * s,
                fill=(255, 230, 120, 250))
        _banner(d, w, h * 0.205, ARENA_NAME, font_fn, 34 * s)
    elif frac >= ph["victory"][0]:
        wname = HUMANS[p["human"]]["name"] if plan["winner"] == "umano" \
            else MONSTERS[p["monster"]]["name"]
        _banner(d, w, h * 0.125, "VINCE " + wname.upper() + "!", font_fn, 54 * s,
                fill=(255, 230, 120, 250))
        tools.draw_weather(d, w, h, t, "coriandoli", p["seed"])
    elif frac >= ph["ko"][0]:
        _banner(d, w, h * 0.14, "K.O.!", font_fn, 92 * s, fill=(255, 90, 90, 250))
    elif active and active["special"] and local > 0.25:
        _banner(d, w, h * 0.125, "MOSSA SPECIALE!", font_fn, 42 * s,
                fill=(170, 235, 255, 250))
    else:
        _banner(d, w, h * 0.125, p["title"], font_fn, 38 * s)
    if p.get("hud") == "completo" and ph["intro"][1] <= frac < ph["victory"][0]:
        leader = "umano" if hp["umano"] >= hp["mostro"] else "mostro"
        lname = HUMANS[p["human"]]["name"] if leader == "umano" else MONSTERS[p["monster"]]["name"]
        tools.draw_ticker(d, w, h, font_fn,
                          "In vantaggio: " + lname + "  •  " + ARENA_NAME)
    if p.get("captions"):
        tools.draw_caption(d, w, h, font_fn, p.get("subtitle") or
                           HUMANS[p["human"]]["name"] + " contro " +
                           MONSTERS[p["monster"]]["name"] + "!")
    zoom = 1.14 if active and local > 0.5 else 1.07 if ph["ko"][0] <= frac < ph["victory"][0] else 1.0
    impact = max(0.0, 1.0 - impact_k * 2.4) if impact_at else 0.0
    if frac >= ph["ko"][0] and frac < ph["ko"][0] + 0.018:
        impact = 0.9
    return tools.finish_frame(img.convert("RGB"), p, t, zoom=zoom,
                              speed_intensity=0.7 if active and 0.3 < local < 0.62 else 0.0,
                              impact=impact)


def arena_audio_wav(path, p):
    """Tamburi di battaglia, colpi, ruggiti sintetizzati, folla, intensità crescente."""
    plan = battle_plan(p)
    sr, dur = 44100, p["duration"]
    total = int(dur * sr)
    t = np.arange(total) / sr
    audio = np.zeros(total)
    ph = phases(dur)
    fight_start, fight_end = ph["fight"][0] * dur, ph["fight"][1] * dur
    rng = np.random.default_rng(p["seed"])
    noise = rng.standard_normal(total)
    if p.get("audio_mode", "completo") in ("completo", "musica"):
        beat = {"lento": 0.34, "normale": 0.26, "veloce": 0.20}.get(
            p.get("music_tempo", "normale"), 0.26)
        base = 196.0
        scale = [1, 1, 1.5, 1, 1.25, 1, 2, 1.5]
        for i in range(int(dur / beat) + 1):
            at = i * beat
            intensity = 0.55 + 0.75 * min(1.0, max(0.0, (at - fight_start) /
                                                   max(0.1, fight_end - fight_start)))
            start, n = int(at * sr), min(int(beat * 1.7 * sr), total - int(at * sr))
            if n <= 0:
                break
            tt = np.arange(n) / sr
            f = base * scale[i % len(scale)]
            audio[start:start + n] += np.sin(2 * np.pi * 72 * tt) * 0.30 * intensity \
                * np.exp(-tt * 14)  # tamburo
            audio[start:start + n] += (np.sin(2 * np.pi * f * tt) * 0.11
                                       + np.sign(np.sin(2 * np.pi * f * tt)) * 0.035) \
                * intensity * np.exp(-tt * 4)
    if p.get("sfx", True) and p.get("audio_mode", "completo") != "musica":
        for ex in plan["exchanges"]:
            at = fight_start + ex["at"] * (fight_end - fight_start) + 0.18
            start = int(at * sr)
            # Whoosh dell'affondo + colpo.
            n = min(int(0.30 * sr), total - start)
            if n > 0:
                seg = np.convolve(noise[start:start + n], np.ones(18) / 18, mode="same")
                audio[start:start + n] += seg * np.linspace(0, 0.30, n)
            hit = start + int(0.22 * sr)
            n = min(int(0.35 * sr), total - hit)
            if n > 0:
                tt = np.arange(n) / sr
                power = 0.55 if ex["special"] or ex["ko"] else 0.38
                audio[hit:hit + n] += np.sin(2 * np.pi * (64 if ex["ko"] else 84) * tt) \
                    * power * np.exp(-tt * 16)
                audio[hit:hit + n] += noise[hit:hit + n] * 0.16 * np.exp(-tt * 30)
            if ex["attacker"] == "mostro" or ex["special"]:
                # Ruggito: dente di sega grave con vibrato e rumore.
                n = min(int(0.7 * sr), total - start)
                if n > 0:
                    tt = np.arange(n) / sr
                    f = 82 + 36 * np.sin(2 * np.pi * 9 * tt) + tt * 40
                    phase = np.cumsum(f) / sr
                    roar = (2 * (phase % 1) - 1) * 0.16 + noise[start:start + n] * 0.05
                    audio[start:start + n] += roar * np.sin(np.pi * tt / max(tt[-1], 0.01))
        # Folla: boato al KO e festa finale.
        for at, gain in [(fight_end, 0.55), (ph["victory"][0] * dur, 0.45)]:
            start = int(at * sr)
            if start < total:
                seg = np.convolve(noise[start:], np.ones(220) / 220, mode="same")
                env = np.minimum(1.0, np.arange(total - start) / (0.7 * sr))
                audio[start:] += seg * env * gain
    audio = np.zeros(total) if p.get("audio_mode") == "muto" else np.clip(audio, -0.92, 0.92)
    stereo = np.stack([audio, np.roll(audio, 240)], 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2)
        out.setsampwidth(2)
        out.setframerate(sr)
        out.writeframes((stereo * 32767).astype("<i2").tobytes())
