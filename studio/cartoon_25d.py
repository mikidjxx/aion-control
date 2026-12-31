"""Motore cartoni AION: episodi completi da un brief, in autonomia.

Struttura episodio (title card, scene con transizioni, climax, outro con
teaser del prossimo), template storie (arena, gara, caccia WHO EATS TONIGHT?,
inseguimento, salvataggio, gara/contest), acting riusabile (espressioni,
pose, cicli camminata/corsa, gesti, bolle, blip vocali procedurali),
mondi a strati con parallasse, linguaggio cartoon (BOOM/POW, cuori, ?!,
freeze frame, squash ovunque). Zero chiavi, offline, deterministico.
"""
import json
import math
import random
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

import animation_quality_25d as anim
import arena_25d
import engine_tools_25d as tools

INK = arena_25d.INK
TEMPLATES = {
    "arena": {"name": "Scontro in arena", "world": "arena",
              "beats": ["presentazione sfidanti", "primo scambio", "rimonta", "mossa speciale", "KO", "vincitore"]},
    "gara": {"name": "Gran premio", "world": "vulcano",
             "beats": ["presentazione piloti", "partenza", "sorpassi", "ostacoli", "turbo finale", "podio"]},
    "caccia": {"name": "WHO EATS TONIGHT?", "world": "savana",
               "beats": ["la preda pascola", "i cavernicoli si avvicinano", "la tigre osserva",
                         "la banda delle scimmie ruba la preda", "rissa finale", "chi mangia stasera"]},
    "inseguimento": {"name": "Inseguimento", "world": "foresta",
                     "beats": ["il tesoro viene rubato", "inseguimento", "trappole", "salto sul fiume", "cattura", "festa"]},
    "salvataggio": {"name": "Salvataggio", "world": "spiaggia",
                    "beats": ["grido d'aiuto", "l'eroe corre", "il mostro blocca la strada",
                              "idea geniale", "salvataggio", "abbraccio finale"]},
    "contest": {"name": "Contest", "world": "citta_neon",
                "beats": ["presentazione concorrenti", "prima prova", "gag comica", "prova finale", "giudizio", "premio"]},
}
WORLDS = ("arena", "savana", "vulcano", "caramelle", "citta_neon", "foresta", "spiaggia")
EMOTIONS = ("pronto", "attacco", "colpito", "vittoria", "ko", "sorpreso", "innamorato", "pensieroso")


def validate_cartoon(p):
    p = dict(p)
    tpl = str(p.get("story_template", "arena")).strip().lower()
    if tpl not in TEMPLATES:
        raise ValueError("story_template non valido: " + tpl)
    p["story_template"] = tpl
    p["episode"] = int(min(999, max(1, int(p.get("episode", 1)))))
    p["series"] = str(p.get("series", "AION CARTOONS"))[:40]
    return p


def episode_plan(p):
    """Episodio come dati: scene, tempi, transizioni, gag, climax, payoff."""
    p = validate_cartoon(p)
    dur = float(p["duration"])
    tpl = TEMPLATES[p["story_template"]]
    scenes = [{"at": 0.0, "until": round(dur * 0.09, 2), "kind": "title_card",
               "line": p["series"] + " — Episodio " + str(p["episode"]),
               "transition": "iris"}]
    beats = tpl["beats"]
    start, end = dur * 0.09, dur * 0.92
    transitions = ["wipe", "zoom", "match_cut", "wipe", "iris", "zoom"]
    for i, beat in enumerate(beats):
        a = start + (end - start) * i / len(beats)
        b = start + (end - start) * (i + 1) / len(beats)
        scenes.append({"at": round(a, 2), "until": round(b, 2), "kind": "scene",
                       "line": beat, "transition": transitions[i % len(transitions)],
                       "gag": ["sudore", "stelle", "cuori", "?!"][i % 4] if i in (1, 3) else None,
                       "climax": i == len(beats) - 2})
    scenes.append({"at": round(dur * 0.92, 2), "until": dur, "kind": "outro",
                   "line": "Prossimo episodio: " + _next_tease(p), "transition": "iris"})
    return {"template": p["story_template"], "world": tpl["world"], "episode": p["episode"],
            "series": p["series"], "scenes": scenes}


def _next_tease(p):
    teasers = {"arena": "un nuovo mostro entra in arena!", "gara": "rivincita sul circuito neon!",
               "caccia": "la tigre torna a caccia!", "inseguimento": "il tesoro è di nuovo in pericolo!",
               "salvataggio": "un nuovo grido d'aiuto!", "contest": "la finale del contest!"}
    return teasers[p["story_template"]]


def cartoon_spec(p):
    p = validate_cartoon(p)
    plan = episode_plan(p)
    return {**p, "engine": "aion-25d-autonomo", "mode": "cartone",
            "external_services": [], "scenes": plan["scenes"], "episode_plan": plan}


# --- Mondi a strati --------------------------------------------------------------------------------

def draw_world(img, world, t, lighting="giorno", cam=0.0):
    w, h = img.size
    s = w / 720
    skies = {"giorno": ((96, 196, 252), (218, 246, 255)), "tramonto": ((255, 140, 95), (255, 216, 165)),
             "notte": ((24, 26, 82), (92, 74, 158))}
    arena_25d._gradient(img, *skies.get(lighting, skies["giorno"]), 0.62)
    d = ImageDraw.Draw(img, "RGBA")
    # Sole/luna e nuvole (strato lontano).
    sx, sy = w * 0.80 - cam * 0.2, h * 0.13
    d.ellipse([sx - 54 * s, sy - 54 * s, sx + 54 * s, sy + 54 * s],
              fill=(255, 220, 90) if lighting != "notte" else (245, 242, 225), outline=INK,
              width=max(2, int(5 * s)))
    for i in range(5):
        x = ((i * 230 + t * (10 + i * 3) * s - cam * 0.35) % (w + 280 * s)) - 140 * s
        y = h * (0.07 + i * 0.05)
        for dx, r in ((0, 46), (50, 35), (-50, 31)):
            d.ellipse([x + (dx - r) * s, y - r * 0.55 * s, x + (dx + r) * s, y + r * 0.55 * s],
                      fill=(255, 255, 255, 228))
    if world == "savana":
        for layer, (base, col, par) in enumerate([(0.58, (214, 178, 105), 0.45),
                                                  (0.68, (196, 152, 82), 0.7)]):
            pts = [(-60, h)]
            for i in range(9):
                pts.append((i * (w + 120) / 8 - 60 - cam * par,
                            h * base - (h * 0.10 if i % 2 else h * 0.035)))
            pts.append((w + 60, h))
            d.polygon(pts, fill=col, outline=INK, width=max(2, int(4 * s)))
        for fx in (0.12, 0.86):  # acacie
            x = w * fx - cam * 0.8
            d.line([(x, h * 0.78), (x + 8 * s, h * 0.56)], fill=(105, 72, 42),
                   width=max(5, int(17 * s)))
            d.ellipse([x - 105 * s, h * 0.50, x + 115 * s, h * 0.60], fill=(92, 170, 82),
                      outline=INK, width=max(2, int(5 * s)))
        d.rectangle([0, h * 0.78, w, h], fill=(232, 190, 112))
    elif world == "foresta":
        for i in range(9):
            x = (i * 105 - cam * (0.4 + (i % 3) * 0.25)) % (w + 160 * s) - 80 * s
            th = h * (0.34 + (i % 3) * 0.07)
            d.rectangle([x - 11 * s, h * 0.80 - th * 0.4, x + 11 * s, h * 0.82], fill=(105, 72, 42))
            for j in range(3):
                ww = (86 - j * 22) * s
                yy = h * 0.80 - th * 0.4 - j * th * 0.24
                d.polygon([(x - ww, yy), (x + ww, yy), (x, yy - th * 0.34)],
                          fill=(52, 150, 88) if j % 2 else (66, 175, 100), outline=INK,
                          width=max(1, int(3 * s)))
        d.rectangle([0, h * 0.80, w, h], fill=(116, 196, 105))
    elif world == "spiaggia":
        d.rectangle([0, h * 0.52, w, h * 0.78], fill=(70, 195, 235))
        for i in range(7):
            y = h * (0.56 + i * 0.032)
            for j in range(4):
                x = ((j * 210 + i * 60 + t * 26 * s) % (w + 160 * s)) - 80 * s
                d.arc([x, y, x + 92 * s, y + 26 * s], 180, 360, fill=(255, 255, 255, 220),
                      width=max(2, int(5 * s)))
        d.rectangle([0, h * 0.78, w, h], fill=(248, 224, 160))
        x = w * 0.88 - cam * 0.7  # palma
        d.arc([x - 90 * s, h * 0.42, x + 30 * s, h * 0.86], 285, 95, fill=(120, 84, 48),
              width=max(6, int(18 * s)))
        for a in range(6):
            ang = math.radians(190 + a * 32)
            d.line([(x - 28 * s, h * 0.46),
                    (x - 28 * s + math.cos(ang) * 112 * s, h * 0.46 + math.sin(ang) * 62 * s)],
                   fill=(70, 185, 95), width=max(4, int(13 * s)))
    elif world == "citta_neon":
        rng = random.Random(42)
        for layer, par in ((0, 0.35), (1, 0.65)):
            x = -40 * s - cam * par
            while x < w + 40 * s:
                bw = rng.uniform(80, 150) * s
                bh = h * rng.uniform(0.22, 0.42) * (0.8 + layer * 0.35)
                col = (52, 46, 96) if layer == 0 else (36, 30, 72)
                d.rectangle([x, h * 0.82 - bh, x + bw, h * 0.82], fill=col, outline=INK,
                            width=max(1, int(3 * s)))
                for wy in range(int(bh // (34 * s))):
                    for wx in range(int(bw // (30 * s))):
                        if rng.random() > 0.45:
                            d.rectangle([x + 10 * s + wx * 30 * s, h * 0.82 - bh + 12 * s + wy * 34 * s,
                                         x + 26 * s + wx * 30 * s, h * 0.82 - bh + 28 * s + wy * 34 * s],
                                        fill=rng.choice([(255, 220, 110), (120, 230, 255), (255, 130, 200)]))
                x += bw + 14 * s
        d.rectangle([0, h * 0.82, w, h], fill=(44, 38, 82))
        d.line([(0, h * 0.90), (w, h * 0.90)], fill=(255, 110, 200), width=max(3, int(7 * s)))
    elif world in ("vulcano", "caramelle"):
        cx = w * 0.5 - cam * 0.4
        body = (96, 74, 92) if world == "vulcano" else (255, 170, 205)
        d.polygon([(cx - w * 0.46, h * 0.82), (cx - w * 0.13, h * 0.34),
                   (cx + w * 0.13, h * 0.34), (cx + w * 0.46, h * 0.82)],
                  fill=body, outline=INK, width=max(3, int(6 * s)))
        top_col = (255, 110, 40) if world == "vulcano" else (255, 240, 250)
        d.ellipse([cx - w * 0.13, h * 0.315, cx + w * 0.13, h * 0.375], fill=top_col,
                  outline=INK, width=max(2, int(5 * s)))
        for i in range(4):
            x = cx + (i - 1.5) * w * 0.07
            d.line([(x, h * 0.36), (x + (i - 1.5) * w * 0.05, h * 0.80)],
                   fill=top_col, width=max(4, int(13 * s)))
        d.rectangle([0, h * 0.82, w, h], fill=(70, 56, 76) if world == "vulcano" else (255, 205, 228))
    else:  # arena come mondo: riusa l'arena firma
        arena_25d.draw_arena(img, {"seed": 7, "lighting": lighting}, t, 0.45)
        return img
    return img


# --- Acting e linguaggio cartoon -------------------------------------------------------------------

def walk_cycle(t, speed=1.0):
    """Ciclo camminata/corsa: fase gambe/braccia, rimbalzo, inclinazione."""
    ph = t * (7.5 * speed)
    return {"leg": math.sin(ph), "arm": math.sin(ph + math.pi),
            "bounce": abs(math.sin(ph)) * 10, "lean": 4 + speed * 5}


def speech_bubble(d, x, y, text, font_fn, s, thought=False):
    fnt = font_fn(int(34 * s))
    tw = d.textlength(text, font=fnt)
    box = [x - tw / 2 - 24 * s, y - 34 * s, x + tw / 2 + 24 * s, y + 34 * s]
    d.rounded_rectangle(box, radius=30 * s, fill=(255, 255, 255, 245), outline=INK,
                        width=max(2, int(5 * s)))
    if thought:
        for i, r in enumerate((13, 9, 6)):
            d.ellipse([x - 30 * s - i * 20 * s - r * s, y + 42 * s + i * 18 * s - r * s,
                       x - 30 * s - i * 20 * s + r * s, y + 42 * s + i * 18 * s + r * s],
                      fill=(255, 255, 255, 245), outline=INK, width=max(1, int(3 * s)))
    else:
        d.polygon([(x - 16 * s, y + 30 * s), (x + 20 * s, y + 30 * s), (x - 34 * s, y + 74 * s)],
                  fill=(255, 255, 255, 245), outline=INK, width=max(1, int(4 * s)))
    d.text((x - tw / 2, y - 21 * s), text, font=fnt, fill=INK)


def cartoon_pop(d, x, y, kind, s, t=0.0, font_fn=None):
    """Simboli cartoon: BOOM/POW, cuori, ?!, stelle, gocce, rabbia."""
    pop = 1 + math.sin(min(1.0, t) * math.pi) * 0.25
    if kind in ("BOOM", "POW", "BAM"):
        pts = []
        for j in range(16):
            a = j / 16 * math.tau
            r = (105 if j % 2 == 0 else 62) * s * pop
            pts.append((x + math.cos(a) * r, y + math.sin(a) * r * 0.72))
        d.polygon(pts, fill=(255, 214, 64), outline=INK, width=max(3, int(6 * s)))
        if font_fn:
            fnt = font_fn(int(52 * s * pop))
            d.text((x - d.textlength(kind, font=fnt) / 2, y - 32 * s), kind, font=fnt,
                   fill=(215, 45, 60), stroke_width=max(2, int(3 * s)), stroke_fill=(255, 255, 255))
    elif kind == "cuori":
        for i in range(5):
            hx = x + (i - 2) * 52 * s
            hy = y - abs(math.sin(t * 4 + i)) * 26 * s
            r = 20 * s * pop
            d.ellipse([hx - r, hy - r * 0.8, hx, hy + r * 0.3], fill=(255, 95, 140), outline=INK,
                      width=max(1, int(3 * s)))
            d.ellipse([hx, hy - r * 0.8, hx + r, hy + r * 0.3], fill=(255, 95, 140), outline=INK,
                      width=max(1, int(3 * s)))
            d.polygon([(hx - r, hy), (hx + r, hy), (hx, hy + r * 1.35)], fill=(255, 95, 140),
                      outline=INK, width=max(1, int(3 * s)))
    elif kind in ("?!", "?", "!"):
        if font_fn:
            fnt = font_fn(int(96 * s * pop))
            d.text((x - d.textlength(kind, font=fnt) / 2, y - 58 * s), kind, font=fnt,
                   fill=(255, 214, 64), stroke_width=max(3, int(6 * s)), stroke_fill=INK)
    elif kind == "stelle":
        arena_25d._ko_stars(d, x, y, s, t)


def _transition(img, kind, k):
    """Transizioni cartoon tra scene: wipe, iris, zoom, match cut (lampo)."""
    if k <= 0 or k >= 1:
        return img
    w, h = img.size
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(overlay)
    if kind == "wipe":
        x = w * k
        d.rectangle([x - w * 0.16, 0, x, h], fill=(124, 58, 190, 235))
        d.rectangle([x, 0, w, h], fill=(24, 18, 52, 255))
    elif kind == "iris":
        r = max(w, h) * 0.75 * (1 - abs(k - 0.5) * 2)
        mask = Image.new("L", (w, h), 255)
        ImageDraw.Draw(mask).ellipse([w / 2 - r, h / 2 - r, w / 2 + r, h / 2 + r], fill=0)
        overlay.paste(Image.new("RGBA", (w, h), (24, 18, 52, 255)), (0, 0), mask)
    elif kind == "zoom":
        img = tools.zoom_crop(img, 1 + math.sin(k * math.pi) * 0.35, 0.5, 0.55)
    else:  # match cut: lampo bianco breve
        overlay = Image.new("RGBA", (w, h), (255, 255, 255, int(200 * math.sin(k * math.pi))))
    return Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")


def _stage_characters(img, p, t, scene_idx, font_fn):
    """Palco generico per template non-arena/gara: eroe, mostro, gag, bolle."""
    w, h = img.size
    s = w / 720
    d = ImageDraw.Draw(img, "RGBA")
    ground = h * 0.80
    tpl = p["story_template"]
    hero_x = w * (0.28 + 0.10 * math.sin(t * 0.9))
    monster_x = w * (0.72 - 0.08 * math.sin(t * 0.7 + 1))
    if tpl in ("inseguimento", "salvataggio"):
        cyc = walk_cycle(t, 1.5)
        hero_x = w * (0.20 + (t * 0.055) % 0.45)
        monster_x = hero_x + w * 0.34
        mood_h, mood_m = "attacco", "sorpreso" if scene_idx > 3 else "attacco"
        bounce = cyc["bounce"] * s
    elif tpl == "caccia":
        mood_h = "attacco" if scene_idx in (1, 4) else "pronto"
        mood_m = "colpito" if scene_idx == 4 else "pronto"
        bounce = abs(math.sin(t * 5)) * 8 * s
    else:
        mood_h = "vittoria" if scene_idx >= 5 else "pronto"
        mood_m = "ko" if scene_idx >= 5 else "attacco" if scene_idx == 3 else "pronto"
        bounce = abs(math.sin(t * 4.4)) * 9 * s
    swing = 0.35 + 0.3 * math.sin(t * 3.2)
    for draw_fn, fid, x, mood, facing, size in (
            (arena_25d.draw_human, p.get("human", "cavernicolo"), hero_x, mood_h, 1, (420, 560)),
            (arena_25d.draw_monster, p.get("monster", "gorilla"), monster_x, mood_m, -1, (540, 620))):
        sprite = Image.new("RGBA", (int(size[0] * s), int(size[1] * s)), (0, 0, 0, 0))
        sd = ImageDraw.Draw(sprite, "RGBA")
        if draw_fn is arena_25d.draw_human:
            draw_fn(sd, fid, size[0] * s / 2, size[1] * s / 2, 0.86 * s, t, mood, swing, facing)
        else:
            draw_fn(sd, fid, size[0] * s / 2, size[1] * s / 2, 0.88 * s, t, mood, swing, facing)
        style = p.get("sprite_style", "geometrico")
        if style != "geometrico":
            import painted_sprites_25d as painted
            import motion_acting_25d as acting
            sprite = painted.apply_painted(sprite, fid, mood, t, style)
            state = acting.acting_state(t, mood, 0.25 * math.sin(t * 2),
                                        seed=p.get("seed", 7),
                                        target_dx=1.0 if facing > 0 else -1.0)
            sprite = painted.acting_overlay(sprite, fid, state, mood, t)
        else:
            sprite = anim.cel_shade_sprite(sprite)
        img.paste(sprite, (int(x - sprite.width / 2),
                           int(ground - sprite.height * 0.82 - bounce)), sprite)
    d = ImageDraw.Draw(img, "RGBA")
    lines = {0: "Ecco la preda...", 1: "Piano piano...", 2: "Chi ci guarda?",
             3: "Ehi! È nostra!", 4: "POW!", 5: "Chi mangia stasera?"}
    if tpl == "caccia" and scene_idx in lines:
        speech_bubble(d, hero_x, h * 0.30, lines[scene_idx], font_fn, s,
                      thought=scene_idx == 2)
    if scene_idx == 4:
        cartoon_pop(d, w * 0.5, h * 0.42, "POW", s, (t % 1.2) / 1.2, font_fn)
    if scene_idx == 5:
        cartoon_pop(d, w * 0.5, h * 0.22, "cuori", s, t, font_fn)


def frame_cartoon(p, t, font_fn, draw_aion_fn):
    p = validate_cartoon(p)
    plan = episode_plan(p)
    w, h, dur = p["width"], p["height"], p["duration"]
    s = w / 720
    frac = t / dur
    scene = next((sc for sc in plan["scenes"] if sc["at"] <= t < sc["until"]),
                 plan["scenes"][-1])
    scene_idx = max(0, plan["scenes"].index(scene) - 1)
    # Freeze frame sul climax: il tempo si ferma un attimo sull'impatto.
    if scene.get("climax") and 0.45 < (t - scene["at"]) / max(0.1, scene["until"] - scene["at"]) < 0.62:
        t = scene["at"] + (scene["until"] - scene["at"]) * 0.52
    if scene["kind"] == "title_card":
        img = Image.new("RGBA", (w, h), (124, 58, 190, 255))
        draw_world(img, plan["world"], t, p.get("lighting", "giorno"))
        d = ImageDraw.Draw(img, "RGBA")
        d.rectangle([0, 0, w, h], fill=(60, 28, 110, 120))
        arena_25d._banner(d, w, h * 0.30, p["series"], font_fn, 54 * s, fill=(255, 230, 120, 250))
        arena_25d._banner(d, w, h * 0.42, "Episodio " + str(p["episode"]), font_fn, 44 * s)
        arena_25d._banner(d, w, h * 0.52, p["title"], font_fn, 40 * s)
        draw_aion_fn(d, w * 0.5, h * 0.74, s * 0.9, t, "saluta", INK)
        img = img.convert("RGB")
    elif scene["kind"] == "outro":
        img = Image.new("RGBA", (w, h), (36, 26, 72, 255))
        d = ImageDraw.Draw(img, "RGBA")
        arena_25d._banner(d, w, h * 0.26, "FINE", font_fn, 72 * s, fill=(255, 230, 120, 250))
        arena_25d._banner(d, w, h * 0.40, scene["line"], font_fn, 34 * s)
        draw_aion_fn(d, w * 0.5, h * 0.68, s * 0.95, t, "balla", (255, 255, 255))
        tools.draw_weather(d, w, h, t, "coriandoli", p["seed"])
        img = img.convert("RGB")
    elif p["story_template"] == "arena":
        # Riusa la battaglia arena, riscalando il tempo dentro le scene episodio.
        inner = {**p, "mode": "arena"}
        tt = min(dur - 0.01, max(0.0, (frac - 0.09) / 0.83)) * dur
        img = arena_25d.frame_arena(inner, tt, font_fn, draw_aion_fn)
    elif p["story_template"] == "gara":
        import race_25d
        tt = min(dur - 0.01, max(0.0, (frac - 0.09) / 0.83)) * dur
        img = race_25d.frame_race({**p, "mode": "gara"}, tt, font_fn, draw_aion_fn)
    else:
        img = Image.new("RGBA", (w, h), (96, 196, 252, 255))
        cam = math.sin(t * 0.5) * 26 * s
        draw_world(img, plan["world"], t, p.get("lighting", "giorno"), cam)
        _stage_characters(img, p, t, scene_idx, font_fn)
        d = ImageDraw.Draw(img, "RGBA")
        arena_25d._banner(d, w, h * 0.115, scene["line"], font_fn, 36 * s)
        if scene.get("gag") == "?!":
            cartoon_pop(d, w * 0.5, h * 0.28, "?!", s, (t % 1.0), font_fn)
        if p.get("cinematography", True):
            arena_25d.draw_foreground(img, t, 0.55)
        img = tools.finish_frame(img.convert("RGB"), p, t, zoom=1.08, focus=(0.5, 0.58))
    # Transizione all'inizio di ogni scena.
    local = (t - scene["at"]) / 0.55
    if 0 <= local < 1 and scene["kind"] != "title_card":
        img = _transition(img, scene.get("transition", "wipe"), local)
    return img


def cartoon_audio_wav(path, p):
    """Audio episodio: musica, blip vocali procedurali sulle battute, impatti."""
    p = validate_cartoon(p)
    plan = episode_plan(p)
    sr, dur = 44100, float(p["duration"])
    total = int(dur * sr)
    audio = np.zeros(total)
    rng = np.random.default_rng(p["seed"])
    noise = rng.standard_normal(total)
    if p.get("audio_mode", "completo") != "muto":
        beat = 0.30
        scale = [1, 1.25, 1.5, 2, 1.5, 1.25, 1, 0.75]
        for i in range(int(dur / beat) + 1):
            start, n = int(i * beat * sr), min(int(beat * 1.6 * sr), total - int(i * beat * sr))
            if n <= 0:
                break
            tt = np.arange(n) / sr
            f = 262 * scale[i % len(scale)]
            audio[start:start + n] += np.sin(2 * np.pi * f * tt) * 0.13 * np.exp(-tt * 4)
            audio[start:start + n] += np.sin(2 * np.pi * 98 * tt) * 0.16 * np.exp(-tt * 9)
        for scene in plan["scenes"]:
            at = scene["at"] + 0.25
            start = int(at * sr)
            # Blip vocale: sillabe sintetiche con formanti semplici.
            for j in range(4):
                s0 = start + int(j * 0.13 * sr)
                n = min(int(0.11 * sr), total - s0)
                if n <= 0:
                    break
                tt = np.arange(n) / sr
                f = 320 + 90 * math.sin(j * 1.7 + scene["at"])
                audio[s0:s0 + n] += (np.sin(2 * np.pi * f * tt) * 0.10
                                     + np.sin(2 * np.pi * f * 2.7 * tt) * 0.045) * np.exp(-tt * 18)
            if scene.get("climax"):
                s0 = int((scene["at"] + (scene["until"] - scene["at"]) * 0.52) * sr)
                n = min(int(0.4 * sr), total - s0)
                if n > 0:
                    tt = np.arange(n) / sr
                    audio[s0:s0 + n] += np.sin(2 * np.pi * 70 * tt) * 0.5 * np.exp(-tt * 14)
                    audio[s0:s0 + n] += noise[s0:s0 + n] * 0.14 * np.exp(-tt * 26)
    audio = np.clip(audio, -0.92, 0.92)
    stereo = np.stack([audio, np.roll(audio, 240)], 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(sr)
        out.writeframes((stereo * 32767).astype("<i2").tobytes())


def storyboard(p, out_png, font_fn, draw_aion_fn):
    """Storyboard/contact-sheet dell'episodio: una vignetta per scena."""
    p = validate_cartoon(p)
    plan = episode_plan(p)
    frames = []
    small = {**p, "width": 360, "height": 640}
    for scene in plan["scenes"]:
        t = min(float(p["duration"]) - 0.05, (scene["at"] + scene["until"]) / 2)
        frames.append(frame_cartoon(small, t, font_fn, draw_aion_fn))
    return tools.make_contact_sheet(frames, out_png)


def episode_sidecar(p, out_json):
    """Scene list JSON editabile + metadata social per import aion-control."""
    p = validate_cartoon(p)
    plan = episode_plan(p)
    data = {"series": p["series"], "episode": p["episode"], "title": p["title"],
            "template": p["story_template"], "world": plan["world"],
            "scenes": plan["scenes"],
            "caption": p["title"] + " — Episodio " + str(p["episode"]) + " di " + p["series"],
            "hashtags": ["#cartoon", "#animazione", "#" + p["story_template"], "#aionstudio"]}
    Path(out_json).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data
