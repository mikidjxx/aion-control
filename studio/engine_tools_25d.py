"""Strumenti utili per il motore 2.5D autonomo AION.

Toolset coerente, senza chiavi e senza servizi esterni (Pillow + numpy):
effetti camera (zoom, speed lines, vignettatura, color grading, meteo,
luce giorno/tramonto/notte), HUD broadcast (torre classifica, minimappa,
tachimetro, distacchi, ticker telecronaca), export social (preset formato,
thumbnail PNG, contact sheet, metadata JSON per import/pubblicazione),
torneo a punti e batch di episodi con seme deterministico.
"""
import json
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance

INK = (27, 19, 51)
LIGHTING = ("giorno", "tramonto", "notte")
GRADING = ("nessuno", "vivace", "cinema", "vintage", "neon")
WEATHER = ("nessuno", "cenere", "pioggia", "neve", "scintille", "coriandoli")
HUD_LEVELS = ("off", "base", "completo")
SHAKE_LEVELS = ("off", "leggera", "forte")
AUDIO_MODES = ("completo", "musica", "motori", "muto")
MUSIC_TEMPI = ("lento", "normale", "veloce")
FORMAT_PRESETS = {"verticale": (720, 1280), "quadrato": (1080, 1080),
                  "orizzontale": (1280, 720), "personalizzato": None}
QUALITY_PRESETS = {"bozza": (28, "veryfast"), "standard": (21, "medium"),
                   "alta": (17, "slow")}
POINTS = [10, 8, 6, 5, 4, 3, 2, 1]
THEME_ROTATION = ["vulcano", "fantasy", "neon", "caramelle", "neve", "deserto"]


def _choice(p, key, options, default):
    v = str(p.get(key, default)).strip().lower()
    if v not in options:
        raise ValueError(key + " non valido: " + v)
    return v


def _bool(p, key, default):
    v = p.get(key, default)
    if isinstance(v, str):
        v = v.strip().lower() in ("1", "true", "si", "sì", "yes", "on")
    return bool(v)


def validate_tools(p):
    """Valida e normalizza le opzioni strumento; valori mancanti = default sicuri."""
    p = dict(p)
    p["lighting"] = _choice(p, "lighting", LIGHTING, "giorno")
    p["grading"] = _choice(p, "grading", GRADING, "nessuno")
    p["weather"] = _choice(p, "weather", WEATHER, "nessuno")
    p["hud"] = _choice(p, "hud", HUD_LEVELS, "base")
    p["shake"] = _choice(p, "shake", SHAKE_LEVELS, "leggera")
    p["audio_mode"] = _choice(p, "audio_mode", AUDIO_MODES, "completo")
    p["music_tempo"] = _choice(p, "music_tempo", MUSIC_TEMPI, "normale")
    p["format_preset"] = _choice(p, "format_preset", tuple(FORMAT_PRESETS), "personalizzato")
    p["quality"] = _choice(p, "quality", tuple(QUALITY_PRESETS), "standard")
    p["render_quality"] = _choice(p, "render_quality",
                                  ("bozza", "standard", "premium"), "standard")
    for key, default in (("replay", False), ("speed_lines", True), ("vignette", False),
                         ("captions", False), ("sfx", True), ("squash", True),
                         ("smear", True), ("thumbnail", False),
                         ("metadata", False), ("contact_sheet", False)):
        p[key] = _bool(p, key, default)
    p["subtitle"] = str(p.get("subtitle", "")).strip()[:110]
    names = p.get("racer_names") or {}
    if isinstance(names, str):
        names = dict(x.split("=", 1) for x in names.split(",") if "=" in x)
    p["racer_names"] = {str(k).strip().lower(): str(v).strip()[:22]
                        for k, v in dict(names).items() if str(v).strip()}
    colours = p.get("racer_colors") or {}
    if isinstance(colours, str):
        colours = dict(x.split("=", 1) for x in colours.split(",") if "=" in x)
    clean = {}
    for k, v in dict(colours).items():
        v = str(v).strip().lstrip("#")
        if len(v) == 6 and all(c in "0123456789abcdefABCDEF" for c in v):
            clean[str(k).strip().lower()] = tuple(int(v[i:i + 2], 16) for i in (0, 2, 4))
    p["racer_colors"] = clean
    preset = FORMAT_PRESETS[p["format_preset"]]
    if preset:
        p["width"], p["height"] = preset
    return p


def racer_name(p, rid, fallback):
    return (p.get("racer_names") or {}).get(rid) or fallback


# --- Effetti immagine -----------------------------------------------------------------------

def apply_grading(img, grading):
    if grading == "nessuno":
        return img
    if grading == "vivace":
        img = ImageEnhance.Color(img).enhance(1.35)
        return ImageEnhance.Contrast(img).enhance(1.08)
    if grading == "cinema":
        img = ImageEnhance.Color(img).enhance(0.82)
        img = ImageEnhance.Contrast(img).enhance(1.16)
        arr = np.asarray(img).astype(np.float32)
        arr[..., 0] *= 1.05; arr[..., 2] *= 0.92  # ombre fredde, luci calde
        return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    if grading == "vintage":
        arr = np.asarray(img).astype(np.float32)
        sepia = np.stack([arr @ [0.393, 0.769, 0.189], arr @ [0.349, 0.686, 0.168],
                          arr @ [0.272, 0.534, 0.131]], -1)
        return Image.fromarray(np.clip(arr * 0.45 + sepia * 0.55, 0, 255).astype(np.uint8))
    if grading == "neon":
        img = ImageEnhance.Color(img).enhance(1.55)
        img = ImageEnhance.Brightness(img).enhance(1.06)
        return ImageEnhance.Contrast(img).enhance(1.12)
    return img


def apply_lighting(img, lighting):
    if lighting == "giorno":
        return img
    overlay = Image.new("RGBA", img.size,
                        (255, 120, 50, 46) if lighting == "tramonto" else (25, 30, 95, 92))
    out = Image.alpha_composite(img.convert("RGBA"), overlay).convert("RGB")
    if lighting == "notte":
        out = ImageEnhance.Brightness(out).enhance(0.82)
    return out


_VIGNETTE_CACHE = {}


def apply_vignette(img, strength=0.42):
    w, h = img.size
    mask = _VIGNETTE_CACHE.get((w, h, strength))
    if mask is None:
        y, x = np.mgrid[0:h, 0:w]
        dist = np.sqrt(((x - w / 2) / (w * 0.72)) ** 2 + ((y - h / 2) / (h * 0.72)) ** 2)
        mask = np.clip(1 - strength * np.clip(dist - 0.55, 0, None) ** 2 * 2.2,
                       0.35, 1).astype(np.float32)
        _VIGNETTE_CACHE[(w, h, strength)] = mask
    arr = np.asarray(img).astype(np.float32) * mask[..., None]
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def zoom_crop(img, factor, focus_x=0.58, focus_y=0.55):
    """Zoom camera dinamico: ritaglia e riscala, fattore 1 = nessun zoom."""
    if factor <= 1.01:
        return img
    w, h = img.size
    cw, ch = int(w / factor), int(h / factor)
    x0 = int(min(max(0, focus_x * w - cw / 2), w - cw))
    y0 = int(min(max(0, focus_y * h - ch / 2), h - ch))
    return img.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.LANCZOS)


def draw_weather(d, w, h, t, weather, seed):
    if weather == "nessuno":
        return
    s = w / 720
    count = 90 if weather in ("pioggia", "neve") else 60
    for i in range(count):
        r = random.Random(seed * 733 + i)
        speed = {"pioggia": 620, "neve": 95, "cenere": 55, "scintille": 130,
                 "coriandoli": 170}[weather]
        x = (r.random() * w + t * (30 if weather == "pioggia" else 16) * s
             + math.sin(t * 2 + i) * 12 * s) % w
        y = (r.random() * h + t * speed * s * (0.6 + r.random() * 0.7)) % h
        if weather == "pioggia":
            d.line([(x, y), (x - 7 * s, y + 26 * s)], fill=(180, 220, 255, 190),
                   width=max(1, int(2.4 * s)))
        elif weather == "neve":
            rad = (2.5 + r.random() * 4) * s
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(255, 255, 255, 225))
        elif weather == "cenere":
            rad = (2 + r.random() * 3.5) * s
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(215, 205, 220, 175))
        elif weather == "scintille":
            rad = (2 + r.random() * 3) * s
            d.ellipse([x - rad, y - rad, x + rad, y + rad], fill=(255, 185, 70, 230))
        else:
            cols = [(255, 95, 140), (255, 210, 60), (90, 220, 255), (120, 235, 140)]
            sz = (6 + r.random() * 7) * s
            d.rectangle([x, y, x + sz, y + sz * 0.55], fill=cols[i % 4] + (235,))


def draw_speed_lines(d, w, h, t, intensity):
    """Linee di velocità ai bordi quando l'azione accelera (turbo/finale)."""
    if intensity <= 0:
        return
    s = w / 720
    for i in range(int(26 * intensity)):
        r = random.Random(int(t * 9) * 131 + i * 17)
        y = r.random() * h
        length = (70 + r.random() * 170) * s * intensity
        x = r.random() * w
        d.line([(x, y), (x - length, y)], fill=(255, 255, 255, int(120 * intensity)),
               width=max(1, int(3 * s)))


def finish_frame(img, p, t, zoom=1.0, speed_intensity=0.0, impact=0.0, focus=(0.5, 0.55), letterbox=0.0):
    """Pipeline effetti finale: camera con fuoco, meteo, speed lines, luce, grading, vignetta, letterbox."""
    img = zoom_crop(img, zoom, focus[0], focus[1])
    if p.get("weather", "nessuno") != "nessuno" or (p.get("speed_lines") and speed_intensity > 0):
        d = ImageDraw.Draw(img, "RGBA")
        draw_weather(d, img.width, img.height, t, p.get("weather", "nessuno"), p.get("seed", 7))
        if p.get("speed_lines"):
            draw_speed_lines(d, img.width, img.height, t, speed_intensity)
    import animation_quality_25d as anim
    img = anim.atmospheric(img, 0.10 if p.get("render_quality") == "bozza" else 0.16)
    img = anim.impact_flash(img, impact)
    img = apply_lighting(img, p.get("lighting", "giorno"))
    img = apply_grading(img, p.get("grading", "nessuno"))
    if p.get("vignette"):
        img = apply_vignette(img)
    if letterbox > 0:
        d = ImageDraw.Draw(img, "RGBA")
        bar = int(img.height * min(0.11, letterbox))
        d.rectangle([0, 0, img.width, bar], fill=(8, 6, 20, 255))
        d.rectangle([0, img.height - bar, img.width, img.height], fill=(8, 6, 20, 255))
    return img


# --- HUD broadcast --------------------------------------------------------------------------

def commentary(race_x, leader_name, winner_name):
    if race_x < 0.08:
        return "Partenza fulminea, gruppo compatto!"
    if race_x < 0.35:
        return leader_name + " comanda, ma dietro si sorpassa ovunque!"
    if race_x < 0.62:
        return "Ostacoli in pista, schivate spettacolari!"
    if race_x < 0.86:
        return "Il gruppo di testa si forma: " + winner_name + " risale!"
    if race_x < 0.97:
        return "Turbo finale, fotofinish in arrivo!"
    return "È finita: vince " + winner_name + "!"


def draw_hud(d, w, h, font_fn, ranking, prog, names, race_x, leader_speed_kmh):
    """Torre classifica con distacchi, minimappa progresso, tachimetro, ticker."""
    s = w / 720
    # Torre classifica a sinistra.
    x0, y0, row_h, box_w = 14 * s, h * 0.185, 34 * s, 218 * s
    d.rounded_rectangle([x0, y0, x0 + box_w, y0 + row_h * len(ranking) + 12 * s],
                        radius=16 * s, fill=(24, 20, 48, 205), outline=(255, 255, 255),
                        width=max(2, int(3 * s)))
    leader_prog = prog[ranking[0]]
    for i, rid in enumerate(ranking):
        y = y0 + 8 * s + i * row_h
        fnt = font_fn(int(23 * s))
        gap = "" if i == 0 else "+%.2f" % max(0.0, (leader_prog - prog[rid]) * 14)
        d.text((x0 + 12 * s, y), "%d %s" % (i + 1, names[rid][:12]), font=fnt,
               fill=(255, 214, 64) if i == 0 else (255, 255, 255))
        if gap:
            d.text((x0 + box_w - 12 * s - d.textlength(gap, font=fnt), y), gap,
                   font=fnt, fill=(190, 220, 255))
    # Minimappa: linea di progresso con un punto per pilota.
    mx0, mx1, my = w * 0.30, w * 0.94, h * 0.205
    d.rounded_rectangle([mx0, my - 15 * s, mx1, my + 15 * s], radius=14 * s,
                        fill=(24, 20, 48, 190), outline=(255, 255, 255),
                        width=max(2, int(3 * s)))
    for i, rid in enumerate(ranking):
        x = mx0 + 16 * s + min(1.0, max(0.0, prog[rid])) * (mx1 - mx0 - 32 * s)
        rad = (9 if i == 0 else 6.5) * s
        d.ellipse([x - rad, my - rad, x + rad, my + rad],
                  fill=(255, 214, 64) if i == 0 else (255, 255, 255), outline=INK,
                  width=max(1, int(2 * s)))
    # Tachimetro del leader.
    cx, cy, rad = w * 0.875, h * 0.315, 62 * s
    d.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(24, 20, 48, 215),
              outline=(255, 255, 255), width=max(2, int(4 * s)))
    ang = math.radians(210 - min(1.0, leader_speed_kmh / 320) * 240)
    d.line([(cx, cy), (cx + math.cos(ang) * rad * 0.78, cy - math.sin(ang) * rad * 0.78)],
           fill=(255, 90, 90), width=max(3, int(6 * s)))
    fnt = font_fn(int(30 * s))
    txt = str(int(leader_speed_kmh))
    d.text((cx - d.textlength(txt, font=fnt) / 2, cy + rad * 0.28), txt, font=fnt,
           fill=(255, 255, 255))
    fnt = font_fn(int(17 * s))
    d.text((cx - d.textlength("km/h", font=fnt) / 2, cy + rad * 0.62), "km/h",
           font=fnt, fill=(190, 220, 255))


def draw_ticker(d, w, h, font_fn, text):
    s = w / 720
    fnt = font_fn(int(27 * s))
    tw = d.textlength(text, font=fnt)
    y = h * 0.905
    d.rounded_rectangle([(w - tw) / 2 - 20 * s, y, (w + tw) / 2 + 20 * s, y + 46 * s],
                        radius=20 * s, fill=(24, 20, 48, 220), outline=(255, 214, 64),
                        width=max(2, int(3 * s)))
    d.text(((w - tw) / 2, y + 7 * s), text, font=fnt, fill=(255, 255, 255))


def draw_caption(d, w, h, font_fn, text):
    if not text:
        return
    s = w / 720
    fnt = font_fn(int(34 * s))
    tw = min(d.textlength(text, font=fnt), w * 0.9)
    y = h * 0.845
    d.rounded_rectangle([(w - tw) / 2 - 22 * s, y, (w + tw) / 2 + 22 * s, y + 58 * s],
                        radius=22 * s, fill=(0, 0, 0, 185))
    d.text(((w - d.textlength(text, font=fnt)) / 2, y + 10 * s), text, font=fnt,
           fill=(255, 255, 0))


# --- Torneo e batch -------------------------------------------------------------------------

def tournament(racers, races=5, seed=7, themes=None):
    """Serie di gare a punti: vincitori deterministici dal seme, classifica generale."""
    races = int(min(20, max(1, races)))
    themes = themes or THEME_ROTATION
    rng = random.Random(seed * 104729 + races)
    totals = {r: 0 for r in racers}
    wins = {r: 0 for r in racers}
    rounds = []
    for i in range(races):
        order = racers[:]
        # Il seme mescola, ma chi ha meno punti ha una spinta: serie combattuta.
        order.sort(key=lambda r: totals[r] + rng.random() * 26)
        for place, rid in enumerate(order):
            totals[rid] += POINTS[min(place, len(POINTS) - 1)]
        wins[order[0]] += 1
        rounds.append({"race": i + 1, "theme": themes[i % len(themes)],
                       "winner": order[0], "order": order,
                       "seed": seed + i * 101})
    standings = sorted(racers, key=lambda r: (-totals[r], -wins[r], r))
    return {"races": races, "rounds": rounds,
            "standings": [{"racer": r, "points": totals[r], "wins": wins[r]}
                          for r in standings],
            "champion": standings[0]}


def batch_specs(base, count=3):
    """Specifiche di una serie di episodi: semi, temi e vincitori ruotano."""
    count = int(min(20, max(1, count)))
    racers = base.get("racers") or []
    specs = []
    for i in range(count):
        spec = dict(base)
        spec["seed"] = int(base.get("seed", 7)) + i * 101
        spec["theme"] = THEME_ROTATION[i % len(THEME_ROTATION)]
        if racers:
            spec["winner"] = racers[i % len(racers)]
        spec["title"] = (str(base.get("title", "AION RACING")) + " EP." + str(i + 1))[:90]
        specs.append(spec)
    return specs


# --- Export: thumbnail, contact sheet, metadata ----------------------------------------------

def make_thumbnail(frame_img, title, winner_name, font_fn, path):
    """Copertina social: frame chiave + titolo grande + vincitore."""
    img = frame_img.convert("RGB").copy()
    w, h = img.size
    s = w / 720
    d = ImageDraw.Draw(img, "RGBA")
    d.rectangle([0, h * 0.70, w, h], fill=(24, 20, 48, 215))
    d.rectangle([0, h * 0.70, w, h * 0.715], fill=(255, 214, 64))
    for i, (text, size, col) in enumerate([(title.upper(), 58, (255, 255, 255)),
                                           ("VINCE " + winner_name.upper() + "!", 46,
                                            (255, 214, 64))]):
        fnt = font_fn(int(size * s))
        while d.textlength(text, font=fnt) > w * 0.92 and size > 24:
            size -= 4
            fnt = font_fn(int(size * s))
        d.text(((w - d.textlength(text, font=fnt)) / 2, h * (0.745 + i * 0.105)),
               text, font=fnt, fill=col, stroke_width=max(2, int(3 * s)), stroke_fill=INK)
    img.save(path)
    return str(path)


def make_contact_sheet(frames, path, cols=3):
    """Griglia di frame chiave per anteprima/controllo qualità."""
    if not frames:
        raise ValueError("nessun frame per la contact sheet")
    tw = 360
    thumbs = [f.convert("RGB").resize((tw, int(tw * f.height / f.width))) for f in frames]
    rows = math.ceil(len(thumbs) / cols)
    th = thumbs[0].height
    sheet = Image.new("RGB", (cols * tw + (cols + 1) * 8, rows * th + (rows + 1) * 8),
                      (24, 20, 48))
    for i, thumb in enumerate(thumbs):
        sheet.paste(thumb, (8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 8)))
    sheet.save(path)
    return str(path)


def metadata_sidecar(p, spec, video_file):
    """Metadata pronti per l'import/pubblicazione in aion-control."""
    race = spec.get("race", {})
    arena = spec.get("arena", {})
    winner = race.get("winner") or arena.get("winner_id")
    names = {r["id"]: r["name"] for r in race.get("racers", [])}
    title = p.get("title", "AION presenta")
    hashtags = ["#aion", "#cartoon", "#gara", "#animazione"]
    if race.get("theme"):
        hashtags.append("#" + race["theme"])
    if arena:
        hashtags += ["#arena", "#mostri", "#scontro"]
    description = title
    if winner:
        description += " — vince " + names.get(winner, winner) + (" per KO!" if arena else " al fotofinish!")
    return {
        "title": title, "description": description, "hashtags": hashtags,
        "file": str(video_file), "duration": p.get("duration"),
        "width": p.get("width"), "height": p.get("height"), "fps": p.get("fps"),
        "mode": p.get("mode"), "theme": race.get("theme") or arena.get("name"),
        "winner": winner, "human": arena.get("human"), "monster": arena.get("monster"),
        "final_order": race.get("final_order"), "seed": p.get("seed"),
        "purpose": "publish", "source": "engine25d",
        "tools": {k: p.get(k) for k in ("lighting", "grading", "weather", "hud",
                                         "replay", "format_preset", "quality",
                                         "audio_mode", "music_tempo")},
        "external_services": [],
    }


def write_metadata(p, spec, video_file, path):
    data = metadata_sidecar(p, spec, video_file)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, ensure_ascii=False, indent=2)
    return str(path)
