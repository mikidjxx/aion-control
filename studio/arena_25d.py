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
import motion_acting_25d as acting
import painted_sprites_25d as painted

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



_CROWD_CACHE = {}

def _crowd_specs(seed):
    if seed in _CROWD_CACHE:
        return _CROWD_CACHE[seed]
    cols = [(255,120,140),(255,205,80),(110,200,255),(140,230,150),(200,150,255),(255,170,100),(240,240,250),(255,110,90)]
    skins = [(244,205,165),(232,180,135),(198,140,100),(160,105,72),(255,220,190)]
    hairs = [(52,40,34),(110,72,42),(240,210,120),(200,90,60),(40,40,70),(230,230,235)]
    specs=[]
    for row in range(5):
        n = 22 + row*3
        for i in range(n):
            r=random.Random(seed*977+row*131+i*17)
            specs.append((row,i,n,r.random(),cols[r.randrange(len(cols))],skins[r.randrange(len(skins))],hairs[r.randrange(len(hairs))],r.random()))
    _CROWD_CACHE[seed]=specs
    return specs

def _crowd(d, w, h, t, seed, excitement):
    """Folla a profondità: 5 file, spettatori variati (pelle/capelli/cappelli/sciarpe),
    file lontane più piccole e velate, vicine più grandi e sature."""
    s=w/720
    for row,i,n,jit,col,skin,hair,kind in _crowd_specs(seed):
        depth=row/4
        y=h*(0.222+row*0.041) if row<3 else h*(0.372+(row-3)*0.040)
        x=(i+0.5)*w/n+(jit-0.5)*10*s
        jump=abs(math.sin(t*(3+excitement*6)+i*1.3+row*0.7))*(2+excitement*14)*s*(0.55+depth*0.7)
        rad=(7.2+depth*4.6)*s
        veil=int(70*(1-depth)) if row<2 else 0
        body=tuple(min(255,c+veil) for c in col)
        d.rounded_rectangle([int(x-rad*1.3),int(y-jump+rad*0.55),int(x+rad*1.3),int(y-jump+rad*2.25)],radius=max(0.5,rad*0.26),fill=body,outline=INK,width=max(1,int(1.5*s)))
        if kind>0.72:  # sciarpa
            d.rectangle([x-rad*0.9,y-jump+rad*0.62,x+rad*0.9,y-jump+rad*0.95],fill=(255,235,150),outline=INK,width=max(1,int(s)))
        d.ellipse([x-rad,y-jump-rad,x+rad,y-jump+rad],fill=skin,outline=INK,width=max(1,int(1.8*s)))
        d.pieslice([x-rad,y-jump-rad*1.08,x+rad,y-jump+rad*0.35],180,360,fill=hair)
        if kind>0.86:  # cappellino
            d.rectangle([x-rad*1.15,y-jump-rad*0.72,x+rad*1.15,y-jump-rad*0.38],fill=(70,90,220),outline=INK,width=max(1,int(s)))
        if excitement>0.5 and i%3==0:
            sway=math.sin(t*7+i)*rad*0.35
            d.line([(x-rad,y-jump),(x-rad*1.75+sway,y-jump-rad*1.6)],fill=INK,width=max(2,int(3.2*s)))
            d.line([(x+rad,y-jump),(x+rad*1.75+sway,y-jump-rad*1.6)],fill=INK,width=max(2,int(3.2*s)))
        if row>=3 and i%4==1:  # bandierine nelle file vicine
            fx=x+rad*1.55; fy=y-jump-rad*2.0+math.sin(t*6+i)*3*s
            d.line([(x+rad,y-jump),(fx,fy+rad*1.2)],fill=INK,width=max(1,int(2*s)))
            d.polygon([(fx,fy),(fx+rad*1.7,fy+rad*0.42),(fx,fy+rad*0.85)],fill=(255,196,0),outline=INK,width=max(1,int(s)))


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
    for fx in (0.10, 0.90):  # pieghe degli stendardi che ondeggiano
        x = w * fx
        for j in range(3):
            off = math.sin(t * 3.2 + j * 1.4 + fx * 9) * 6 * s
            d.line([(x - 22 * s + j * 22 * s + off, h * 0.178),
                    (x - 22 * s + j * 22 * s - off, h * 0.40)],
                   fill=(90, 40, 145, 150), width=max(2, int(7 * s)))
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
    # Pozze di luce delle torce sulla sabbia, tremolanti con la fiamma.
    for i, fx in enumerate((0.13, 0.87)):
        flick = 1 + math.sin(t * 11 + i * 2.4) * 0.13
        d.ellipse([w * fx - 150 * s * flick, h * 0.655, w * fx + 150 * s * flick, h * 0.745],
                  fill=(255, 176, 80, 42))
    # Pulviscolo dorato nella luce (dust motes) a profondità diverse.
    for i in range(46):
        r = random.Random(4000 + i)
        depth = r.random()
        x = (r.random() * w + t * (7 + depth * 17) * s + math.sin(t * 0.9 + i) * 9 * s) % w
        y = h * (0.16 + r.random() * 0.62) + math.sin(t * 1.3 + i * 2.1) * 7 * s
        rad = (1.4 + depth * 3.2) * s
        d.ellipse([x - rad, y - rad, x + rad, y + rad],
                  fill=(255, 238, 190, int(45 + depth * 95)))
    # Torce ai lati dell'anello.
    for i, fx in enumerate((0.13, 0.87)):
        _torch(img, w * fx, h * 0.575, s, t, i * 2.4)
    return img


def draw_foreground(img, t, excitement=0.4):
    """Primo piano sfocato: teste e mani del pubblico in basso, pilastri laterali.
    Dà profondità vera: la camera è dentro l'arena, non davanti a un fondale."""
    w, h = img.size
    s = w / 720
    fg = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(fg, "RGBA")
    ink = (24, 16, 44, 235)
    for side in (-1, 1):  # pilastri vicini alla camera
        x = w * (0.012 if side < 0 else 0.988)
        d.rectangle([x - 30 * s, h * 0.30, x + 30 * s, h], fill=(92, 64, 96, 205))
        d.rectangle([x - 38 * s, h * 0.285, x + 38 * s, h * 0.325], fill=(70, 48, 78, 220))
    for i in range(9):
        r = random.Random(900 + i)
        x = (i + 0.5) * w / 9 + (r.random() - 0.5) * 26 * s
        bob = abs(math.sin(t * (2.6 + excitement * 5) + i * 1.7)) * (4 + excitement * 15) * s
        rad = (34 + r.random() * 20) * s
        y = h + rad * 0.28 - bob
        d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=ink)
        d.rounded_rectangle([x - rad * 1.45, min(y + rad * 0.55, h - 12 * s), x + rad * 1.45, h + 8 * s],
                            radius=rad * 0.6, fill=ink)
        if excitement > 0.55 and i % 2 == 0:  # mani alzate in silhouette
            sway = math.sin(t * 8 + i * 2) * 12 * s
            for side in (-1, 1):
                hx = x + side * rad * 1.25 + sway
                d.line([(x + side * rad * 0.8, y + rad * 0.5), (hx, y - rad * 1.35)],
                       fill=ink, width=max(6, int(15 * s)))
                d.ellipse([hx - 13 * s, y - rad * 1.35 - 13 * s, hx + 13 * s,
                           y - rad * 1.35 + 13 * s], fill=ink)
    img.alpha_composite(fg.filter(ImageFilter.GaussianBlur(max(1.0, 3.2 * s))))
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

def _face(d, x, y, s, mood, skin=(244, 190, 140), t=0.0, look=0.0):
    """Occhi, sopracciglia, bocca: l'espressione cambia con l'azione."""
    for side in (-1, 1):
        ex = x + side * 17 * s
        if mood == "ko":
            d.line([(ex - 8 * s, y - 8 * s), (ex + 8 * s, y + 8 * s)], fill=INK,
                   width=max(2, int(4 * s)))
            d.line([(ex - 8 * s, y + 8 * s), (ex + 8 * s, y - 8 * s)], fill=INK,
                   width=max(2, int(4 * s)))
        elif mood != "ko" and (t * 0.55 + (0.31 if side > 0 else 0.0)) % 1.0 > 0.965:
            d.line([(ex - 9 * s, y), (ex + 9 * s, y)], fill=INK, width=max(2, int(4 * s)))  # blink
        else:
            d.ellipse([ex - 9 * s, y - 11 * s, ex + 9 * s, y + 11 * s], fill=(255, 255, 255),
                      outline=INK, width=max(1, int(3 * s)))
            px = ex + max(-4.0, min(4.0, look * 4)) * s
            py = y + (2 * s if mood == "colpito" else 0)
            d.ellipse([px - 4 * s, py - 5 * s, px + 4 * s, py + 5 * s], fill=INK)
            d.ellipse([px - 1.6 * s, py - 3.6 * s, px + 1.2 * s, py - 0.8 * s], fill=(255,255,255))
        brow_y = y - 20 * s + (7 * s if mood in ("attacco", "colpito") else 0)
        d.line([(ex - 11 * s, brow_y + (5 * s if side < 0 and mood == "attacco" else 0)),
                (ex + 11 * s, brow_y + (5 * s if side > 0 and mood == "attacco" else 0))],
               fill=INK, width=max(2, int(5 * s)))
    for side in (-1, 1):  # guance
        d.ellipse([x + side * 30 * s - 9 * s, y + 12 * s, x + side * 30 * s + 9 * s, y + 24 * s],
                  fill=(255, 130, 130, 105))
    d.line([(x + look * 3 * s, y + 2 * s), (x + look * 3 * s - 4 * s, y + 12 * s)],
           fill=tuple(int(c * 0.72) for c in skin), width=max(2, int(3.5 * s)))  # naso
    if mood == "attacco":  # vena della rabbia cartoon
        vx, vy = x + 34 * s, y - 30 * s
        for a in (0.4, 2.0, 3.6, 5.2):
            d.line([(vx, vy), (vx + math.cos(a) * 11 * s, vy + math.sin(a) * 11 * s)],
                   fill=(235, 70, 80), width=max(2, int(4 * s)))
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


def joint_position(start, end, bend=0.35):
    """Articolazione (gomito/ginocchio): punto medio spinto in fuori.
    bend>0 piega in un verso, <0 nell'altro; la silhouette resta leggibile."""
    mx, my = (start[0] + end[0]) / 2, (start[1] + end[1]) / 2
    dx, dy = end[0] - start[0], end[1] - start[1]
    length = max(1.0, math.hypot(dx, dy))
    return (mx - dy / length * bend * length * 0.34, my + dx / length * bend * length * 0.34)


def _limb(d, start, end, width, color, bend=0.35, joint_color=None):
    """Arto articolato in due segmenti con giunto tondo e contorno."""
    joint = joint_position(start, end, bend)
    for a, b, wdt in ((start, joint, width), (joint, end, width * 0.82)):
        d.line([a, b], fill=INK, width=int(wdt + max(3.0, wdt * 0.22)))
        d.line([a, b], fill=color, width=int(wdt))
    r = width * 0.52
    d.ellipse([joint[0] - r, joint[1] - r, joint[0] + r, joint[1] + r],
              fill=joint_color or color, outline=INK, width=max(1, int(width * 0.10)))
    return joint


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
        _limb(d, hip, foot, max(7, int(24 * s)), tuple(int(c * 0.88) for c in skin),
              bend=side * (0.42 + bend * 0.18))
        d.ellipse([foot[0] - 20 * s, foot[1] - 9 * s, foot[0] + 26 * s, foot[1] + 11 * s],
                  fill=(70, 48, 32), outline=INK, width=max(1, int(3 * s)))
    # Mantello/sciarpa con follow-through elastico dietro al corpo.
    if hid in ("cavaliere", "guerriero", "mago", "arciere"):
        sway = anim.spring_lag(t, 4.6, 0.4, 20 * s) - swing * facing * 26 * s
        cape = {"cavaliere": (215, 55, 80), "guerriero": (190, 60, 70),
                "mago": (70, 45, 150), "arciere": (255, 190, 70)}[hid]
        d.polygon([(cx - facing * 34 * s, cy - 44 * s), (cx + facing * 10 * s, cy - 50 * s),
                   (cx - facing * 88 * s + sway, cy + 118 * s),
                   (cx - facing * 30 * s + sway * 0.5, cy + 96 * s)],
                  fill=cape, outline=INK, width=max(2, int(4 * s)))
        d.polygon([(cx - facing * 34 * s, cy - 44 * s), (cx - facing * 60 * s + sway * 0.7, cy + 112 * s),
                   (cx - facing * 30 * s + sway * 0.5, cy + 96 * s)],
                  fill=tuple(int(c * 0.78) for c in cape))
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
    _limb(d, (cx - facing * 44 * s, cy - 28 * s), (cx - facing * 84 * s, cy + 26 * s),
          max(7, int(23 * s)), skin, bend=-facing * 0.55)
    d.ellipse([cx - facing * 84 * s - 15 * s, cy + 26 * s - 15 * s,
               cx - facing * 84 * s + 15 * s, cy + 26 * s + 15 * s],
              fill=skin, outline=INK, width=max(1, int(3 * s)))
    ang = math.radians(-115 + swing * 150) if facing > 0 else math.radians(295 - swing * 150)
    shoulder = (cx + facing * 44 * s, cy - 30 * s)
    hand = (shoulder[0] + math.cos(ang) * 92 * s, shoulder[1] + math.sin(ang) * 92 * s)
    if mood == "vittoria":
        hand = (cx + facing * 66 * s, cy - 150 * s)
    if swing > 0.12 and mood == "attacco":  # scia dell'arma (weapon trail)
        for i in range(4):
            a0 = ang - facing * (0.16 + i * 0.17)
            tip0 = (shoulder[0] + math.cos(a0) * 205 * s, shoulder[1] + math.sin(a0) * 205 * s)
            d.line([hand, tip0], fill=accent + (int(95 - i * 20),), width=max(3, int((15 - i * 3) * s)))
    _limb(d, shoulder, hand, max(7, int(24 * s)), skin, bend=facing * (0.62 - swing * 0.45))
    for sx in (-1, 1):  # spallacci
        d.ellipse([cx + sx * 46 * s - 19 * s, cy - 52 * s, cx + sx * 46 * s + 19 * s, cy - 18 * s],
                  fill=accent if hid in ("cavaliere", "guerriero") else cloth,
                  outline=INK, width=max(1, int(3 * s)))
    _weapon(d, info["weapon"], hand, ang, s, accent, t, mood)
    d.ellipse([hand[0] - 16 * s, hand[1] - 16 * s, hand[0] + 16 * s, hand[1] + 16 * s],
              fill=skin, outline=INK, width=max(1, int(3 * s)))
    # Testa e accessori.
    hy = cy - 96 * s
    d.ellipse([cx - 44 * s, hy - 48 * s, cx + 44 * s, hy + 48 * s], fill=skin,
              outline=INK, width=max(3, int(6 * s)))
    d.pieslice([cx - 44 * s, hy - 48 * s, cx + 44 * s, hy + 48 * s], 300, 60,
               fill=tuple(int(c * 0.88) for c in skin))
    _face(d, cx + facing * 6 * s, hy - 4 * s, s, mood, skin, t=t, look=facing)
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
        _limb(d, hip, foot, max(10, int(39 * s)), body, bend=side * 0.38)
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
    if mid in ("drago", "orco"):  # scaglie sul corpo
        for row in range(4):
            for col in range(5):
                x = cx + (col - 2) * 34 * s + (17 * s if row % 2 else 0)
                y = cy + (-58 + row * 38) * s
                if abs(col - 2) < 2 and row > 0:
                    continue
                d.arc([x - 17 * s, y - 13 * s, x + 17 * s, y + 13 * s], 15, 165,
                      fill=tuple(int(c * 0.72) for c in body), width=max(2, int(4 * s)))
    if mid == "gorilla":  # ciuffi di pelliccia sulle spalle
        for side in (-1, 1):
            for i in range(5):
                x = cx + side * (72 + i * 7) * s
                d.polygon([(x - 9 * s, cy - 62 * s), (x + 9 * s, cy - 62 * s),
                           (x + side * 12 * s, cy - 102 * s)], fill=body, outline=INK,
                          width=max(1, int(2 * s)))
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
    _limb(d, (cx - facing * 88 * s, cy - 40 * s), (cx - facing * 142 * s, cy + 44 * s),
          max(10, int(37 * s)), body, bend=-facing * 0.5)
    ang = math.radians(295 - swing * 150) if facing < 0 else math.radians(-115 + swing * 150)
    shoulder = (cx + facing * 88 * s, cy - 46 * s)
    hand = (shoulder[0] + math.cos(ang) * 126 * s, shoulder[1] + math.sin(ang) * 126 * s)
    if mood == "vittoria":
        hand = (cx + facing * 110 * s, cy - 190 * s)
    if swing > 0.12 and mood == "attacco":  # scia degli artigli
        for i in range(4):
            a0 = ang - facing * (0.15 + i * 0.16)
            tip0 = (shoulder[0] + math.cos(a0) * 235 * s, shoulder[1] + math.sin(a0) * 235 * s)
            d.line([hand, tip0], fill=(255, 240, 210, int(90 - i * 19)), width=max(3, int((16 - i * 3) * s)))
    _limb(d, shoulder, hand, max(10, int(39 * s)), body, bend=facing * (0.55 - swing * 0.4))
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
    _face(d, cx + facing * 8 * s, hy - 8 * s, 1.18 * s, mood, belly, t=t + 0.7, look=facing)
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


def _sprite(draw_fn, w_px, h_px, squash=(1.0, 1.0), cel=True, fid=None,
            mood="pronto", t=0.8, style="geometrico", velocity=0.0,
            impact_age=None, anticipation_k=0.0, seed=7, target_dx=1.0,
            fuel_sheet=None, fuel_source="manuale"):
    sprite = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(sprite, "RGBA"))
    if fid and style != "geometrico":
        # Sprite dipinto sul rig + recitazione (peso/inerzia/blink/gaze/
        # secondari). Fuel sheet opzionale con fallback procedurale.
        if fuel_sheet:
            fuel_img, _rec = painted.fuel_sprite(
                fuel_sheet, fid, style, target_h=h_px, source=fuel_source)
            if fuel_img is not None:
                canvas = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
                canvas.paste(fuel_img, ((w_px - fuel_img.width) // 2,
                                        h_px - fuel_img.height), fuel_img)
                sprite = canvas
            else:
                sprite = painted.apply_painted(sprite, fid, mood, t, style)
        else:
            sprite = painted.apply_painted(sprite, fid, mood, t, style)
        state = acting.acting_state(t, mood, velocity, impact_age, seed,
                                    target_dx, anticipation_k=anticipation_k)
        sprite = painted.acting_overlay(sprite, fid, state, mood, t)
    elif cel:
        sprite = anim.cel_shade_sprite(sprite)
    if squash != (1.0, 1.0):
        sprite = sprite.resize((max(8, int(w_px * squash[0])),
                                max(8, int(h_px * squash[1]))), Image.LANCZOS)
    return sprite



def shot_at(frac, active=None, local=0.0):
    """Regia cinematografica: inquadratura scelta sul momento narrativo.
    Ritorna nome, zoom, lato da seguire, letterbox e profondità di campo."""
    ph = phases(1.0)
    if frac < ph["intro"][1] * 0.55:
        return {"name": "wide_establishing", "zoom": 1.0, "focus": "centro", "letterbox": 0.0, "dof": 0.5}
    if frac < ph["intro"][1]:
        return {"name": "face_off_closeup", "zoom": 1.24, "focus": "centro", "letterbox": 0.045, "dof": 0.8}
    if frac >= ph["victory"][0]:
        return {"name": "winner_low_angle", "zoom": 1.20, "focus": "vincitore", "letterbox": 0.05, "dof": 0.7}
    if frac >= ph["ko"][0]:
        return {"name": "ko_slowmo", "zoom": 1.30, "focus": "perdente", "letterbox": 0.08, "dof": 0.9}
    if active and active.get("special") and local < 0.30:
        return {"name": "special_closeup", "zoom": 1.42, "focus": "attaccante", "letterbox": 0.075, "dof": 1.0}
    if active and local >= 0.50:
        return {"name": "impact_slowmo", "zoom": 1.30 if active.get("special") else 1.20,
                "focus": "difensore", "letterbox": 0.06 if active.get("special") else 0.0, "dof": 0.85}
    if active:
        return {"name": "medium_action", "zoom": 1.13, "focus": "centro", "letterbox": 0.0, "dof": 0.55}
    return {"name": "medium_idle", "zoom": 1.06, "focus": "centro", "letterbox": 0.0, "dof": 0.45}


def _shockwave(d, x, y, s, k, special=False):
    if k <= 0 or k >= 1:
        return
    for i in range(3):
        kk = max(0.0, k - i * 0.13)
        if kk <= 0:
            continue
        r = (30 + kk * (230 if special else 165)) * s
        d.ellipse([x - r, y - r * 0.42, x + r, y + r * 0.42],
                  outline=(255, 244, 200, int(190 * (1 - kk))), width=max(2, int((7 - i * 2) * s)))


def _debris(d, x, y, s, k, seed=7):
    if k <= 0 or k >= 1:
        return
    for i in range(16):
        r = random.Random(seed * 31 + i)
        a = r.uniform(-2.7, -0.45)
        dist = k * (120 + r.random() * 150) * s
        px = x + math.cos(a) * dist
        py = y + math.sin(a) * dist + k * k * 190 * s
        rad = (4 + r.random() * 9) * s * (1 - k * 0.35)
        col = (150, 108, 72, int(235 * (1 - k))) if i % 3 else (255, 214, 90, int(235 * (1 - k)))
        d.polygon([(px - rad, py), (px, py - rad), (px + rad, py), (px, py + rad * 0.7)], fill=col)


def _ko_stars(d, x, y, s, t):
    for i in range(5):
        a = t * 3.4 + i / 5 * math.tau
        px, py = x + math.cos(a) * 62 * s, y + math.sin(a) * 20 * s
        r = 13 * s
        pts = []
        for j in range(10):
            aa = -math.pi / 2 + j * math.pi / 5
            rr = r if j % 2 == 0 else r * 0.45
            pts.append((px + math.cos(aa) * rr, py + math.sin(aa) * rr))
        d.polygon(pts, fill=(255, 214, 64), outline=INK, width=max(1, int(2 * s)))


def _sweat(d, x, y, s, k, direction=1):
    if k <= 0 or k >= 1:
        return
    for i in range(6):
        a = -0.5 - i * 0.42
        dist = k * (70 + i * 13) * s
        px = x + direction * math.cos(a) * dist
        py = y + math.sin(a) * dist + k * k * 60 * s
        r = 7 * s
        d.polygon([(px, py - r * 1.5), (px - r, py + r * 0.6), (px + r, py + r * 0.6)],
                  fill=(130, 220, 255, int(230 * (1 - k))), outline=INK, width=max(1, int(1.6 * s)))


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
    shot = shot_at(frac, active, local) if p.get("cinematography", True) else {
        "name": "medium_idle", "zoom": 1.0, "focus": "centro", "letterbox": 0.0, "dof": 0.0}
    if p.get("depth_of_field", True) and shot["dof"] > 0 and p.get("render_quality") != "bozza":
        # Profondità di campo: spalti/arcate morbidi, sfidanti netti in primo piano.
        blurred = img.filter(ImageFilter.GaussianBlur(max(1.0, (2.2 + shot["dof"] * 3.4) * s)))
        mask = Image.new("L", (w, h), 0)
        md = ImageDraw.Draw(mask)
        top = int(h * 0.52)
        for yy in range(top):
            md.line([(0, yy), (w, yy)], fill=int(235 * (1 - yy / top) ** 1.4))
        img.paste(blurred, (0, 0), mask)
    style = painted.validate_sprite_style(p.get("sprite_style", "geometrico"))
    if p.get("fuel_plate"):
        plate_img, _rec = painted.fuel_plate(
            p["fuel_plate"], (w, h), p.get("seed", 7), style,
            p.get("fuel_source", "manuale"))
        if plate_img is not None:
            img = plate_img
    elif style != "geometrico":
        img = painted.paint_plate(img, p.get("seed", 7), style)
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
    for side in ("umano", "mostro"):  # respiro e spostamento del peso a riposo
        if mood[side] in ("pronto", "vittoria"):
            breath = math.sin(t * 2.4 + (0 if side == "umano" else 1.9))
            squash[side] = (squash[side][0] * (1 + breath * 0.012),
                            squash[side][1] * (1 - breath * 0.016))
            pos[side][0] += math.sin(t * 1.7 + (0 if side == "umano" else 2.2)) * 5 * s
    # Peso/inerzia: velocita' stimata dalla cinematica dello scambio.
    velocity = {"umano": 0.08 * math.sin(t * 1.7), "mostro": 0.08 * math.cos(t * 1.5)}
    impact_age = {"umano": None, "mostro": None}
    anticipation_k = {"umano": 0.0, "mostro": 0.0}
    if active:
        atk, dfn = active["attacker"], active["defender"]
        direction = 1 if atk == "umano" else -1
        if local < 0.30:
            anticipation_k[atk] = local / 0.30
            velocity[atk] = -direction * 0.35
        elif local < 0.58:
            velocity[atk] = direction * (1.35 if active["special"] else 1.1)
        else:
            velocity[atk] = -direction * 0.45 * (1 - local)
            velocity[dfn] = direction * 0.8 * max(0.0, 1 - (local - 0.58) * 2.4)
            impact_age[dfn] = (local - 0.58) * 0.12 * 0.72 * dur
            impact_age[atk] = impact_age[dfn] + 0.05
    sprites = {}
    sprites["umano"] = _sprite(
        lambda sd: draw_human(sd, p["human"], 210 * s, 275 * s, 0.86 * s, t, mood["umano"],
                              swing["umano"], facing=1),
        int(420 * s), int(560 * s), squash["umano"] if p.get("squash", True) else (1, 1), cel,
        fid=p["human"], mood=mood["umano"], t=t, style=style,
        velocity=velocity["umano"], impact_age=impact_age["umano"],
        anticipation_k=anticipation_k["umano"], seed=p.get("seed", 7),
        target_dx=1.0, fuel_sheet=p.get("fuel_sheet"),
        fuel_source=p.get("fuel_source", "manuale"))
    sprites["mostro"] = _sprite(
        lambda sd: draw_monster(sd, p["monster"], 270 * s, 300 * s, 0.88 * s, t, mood["mostro"],
                                swing["mostro"], facing=-1),
        int(540 * s), int(620 * s), squash["mostro"] if p.get("squash", True) else (1, 1), cel,
        fid=p["monster"], mood=mood["mostro"], t=t, style=style,
        velocity=velocity["mostro"], impact_age=impact_age["mostro"],
        anticipation_k=anticipation_k["mostro"], seed=p.get("seed", 7) + 3,
        target_dx=-1.0)
    for side in ("mostro", "umano"):  # ombre di contatto che reagiscono ai salti
        cx0, cy0 = pos[side]
        height_above = max(0.0, (ground - 168 * s) - cy0)
        shrink = max(0.45, 1 - height_above / (340 * s))
        sw = (118 if side == "mostro" else 92) * s * shrink
        d.ellipse([cx0 - sw, ground + 2 * s, cx0 + sw, ground + 30 * s * shrink],
                  fill=(80, 52, 28, int(105 * shrink)))
    for side in ("mostro", "umano"):
        sprite = sprites[side]
        if active and active["defender"] == side and impact_k > 0:  # reazione al colpo
            sprite = sprite.rotate((1 if side == "umano" else -1) * 7 * max(0.0, 1 - impact_k * 1.6),
                                   resample=Image.BICUBIC, center=(sprite.width / 2, sprite.height * 0.78))
        elif mood[side] == "vittoria":
            sprite = sprite.rotate(math.sin(t * 5) * 2.4, resample=Image.BICUBIC,
                                   center=(sprite.width / 2, sprite.height * 0.82))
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
    if active and active["special"] and 0.30 < local < 0.62:
        # Proiettile speciale a strati: fuoco/magia con alone e scia.
        atk, dfn = active["attacker"], active["defender"]
        k = (local - 0.30) / 0.32
        x0, y0 = pos[atk][0], pos[atk][1] - 130 * s
        x1, y1 = pos[dfn][0], pos[dfn][1] - 130 * s
        for i in range(7):
            kk = max(0.0, k - i * 0.045)
            px = x0 + (x1 - x0) * kk
            py = y0 + (y1 - y0) * kk - anim.arc_height(kk, 46 * s)
            r = (34 - i * 3.6) * s
            col = (255, 120, 50) if atk == "mostro" else (120, 225, 255)
            d.ellipse([px - r, py - r, px + r, py + r], fill=col + (int(215 - i * 26),))
            d.ellipse([px - r * 0.45, py - r * 0.45, px + r * 0.45, py + r * 0.45],
                      fill=(255, 248, 205, int(230 - i * 26)))
    if impact_at:
        _shockwave(d, impact_at[0], ground + 10 * s, s, impact_k, active["special"])
        _debris(d, impact_at[0], impact_at[1] + 90 * s, s, impact_k, p["seed"])
        _sweat(d, impact_at[0], impact_at[1] - 46 * s, s, impact_k,
               direction=1 if active["attacker"] == "umano" else -1)
    if frac >= ph["ko"][0]:
        loser = "mostro" if plan["winner"] == "umano" else "umano"
        _ko_stars(d, pos[loser][0], pos[loser][1] - 150 * s, s, t)
    if p.get("cinematography", True):
        draw_foreground(img, t, min(1.0, excitement))
        d = ImageDraw.Draw(img, "RGBA")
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
    zoom = shot["zoom"]
    focus_side = {"attaccante": active["attacker"] if active else "umano",
                  "difensore": active["defender"] if active else "mostro",
                  "vincitore": plan["winner"],
                  "perdente": "mostro" if plan["winner"] == "umano" else "umano"}.get(shot["focus"])
    if focus_side:
        focus = (pos[focus_side][0] / w, max(0.30, min(0.72, (pos[focus_side][1] - 70 * s) / h)))
    else:
        focus = (0.5, 0.58 if shot["name"] != "face_off_closeup" else 0.50)
    impact = max(0.0, 1.0 - impact_k * 2.4) if impact_at else 0.0
    if frac >= ph["ko"][0] and frac < ph["ko"][0] + 0.018:
        impact = 0.9
    return tools.finish_frame(img.convert("RGB"), p, t, zoom=zoom,
                              speed_intensity=0.85 if active and 0.3 < local < 0.62 else 0.0,
                              impact=impact, focus=focus, letterbox=shot["letterbox"])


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
