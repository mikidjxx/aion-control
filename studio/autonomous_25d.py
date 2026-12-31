"""Motore 2.5D autonomo AION: fa un video verticale da solo, senza chiavi e senza servizi esterni.

    python studio/autonomous_25d.py --title "AION presenta" --line "Ciao! Sono AION." --out aion.mp4
    python studio/autonomous_25d.py --params job.json --out aion.mp4
    python studio/autonomous_25d.py --info
    python studio/autonomous_25d.py --mode gara --theme vulcano --winner criceto --duration 25 --out gara.mp4

Serve solo Python con Pillow e numpy, più ffmpeg/ffprobe di sistema. Nessuna IA esterna:
la scena nasce da regole cartonesche (strati con parallasse, pupino AION che saluta e balla,
bolle di testo, particelle, camera che si muove) e la musica è procedurale.
Hugging Face e gli altri percorsi secondari non vengono mai chiamati da qui.
"""
import argparse
import json
import math
import os
import random
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import animation_quality_25d as anim
import arena_25d
import autonomous_tools_25d as auto_tools
import cartoon_25d
import cartoon3d_25d
import director_system_25d as director
import film_25d
import fluid_25d
import motion_acting_25d as acting
import painted_sprites_25d as painted
import series_bible_25d as bible
import software_bridge_25d as software_bridge
import progress_25d
import engine_tools_25d as tools
import race_25d

HERE = Path(__file__).resolve().parent
MOODS = {
    "giorno": {"sky": (110, 205, 255), "sky2": (210, 245, 255), "sun": (255, 214, 64), "far": (120, 190, 150),
               "near": (70, 170, 105), "ground": (255, 183, 77), "ink": (27, 19, 51)},
    "tramonto": {"sky": (255, 140, 105), "sky2": (255, 214, 165), "sun": (255, 110, 80), "far": (170, 105, 160),
                 "near": (120, 80, 140), "ground": (255, 170, 90), "ink": (43, 20, 55)},
    "notte": {"sky": (35, 40, 110), "sky2": (90, 80, 180), "sun": (255, 240, 200), "far": (60, 70, 140),
              "near": (45, 90, 110), "ground": (80, 70, 150), "ink": (16, 14, 45)},
    "festa": {"sky": (255, 120, 200), "sky2": (255, 225, 150), "sun": (255, 230, 60), "far": (90, 220, 190),
              "near": (60, 200, 140), "ground": (255, 160, 210), "ink": (55, 18, 70)},
}
CAMERA_SPEED = {"lenta": 0.35, "normale": 0.7, "veloce": 1.25}
DEFAULTS = {"title": "AION presenta", "lines": ["Ciao! Sono AION.", "Oggi facciamo un video.", "Pronti? Via!"],
            "duration": 12, "mood": "giorno", "seed": 7, "camera": "normale", "fog": 0.15, "sparks": 80,
            "width": 720, "height": 1280, "fps": 30,
            "fluid_preset": fluid_25d.DEFAULT_PRESET, "blur_samples": None,
            "shutter_deg": None, "temporal_aa": None, "interpolation": None,
            "mode": "presentazione", "theme": "vulcano", "winner": "criceto",
            "racers": list(race_25d.DEFAULT_RACERS), "human": "cavernicolo", "monster": "gorilla",
            "story_template": "arena", "episode": 1, "series": "AION CARTOONS", "film_title": "",
            # Strumenti (engine_tools_25d): effetti, HUD, export, audio.
            "lighting": "giorno", "grading": "nessuno", "weather": "nessuno",
            "hud": "base", "shake": "leggera", "replay": False, "speed_lines": True,
            "vignette": False, "captions": False, "subtitle": "",
            "audio_mode": "completo", "music_tempo": "normale", "sfx": True,
            "format_preset": "personalizzato", "quality": "standard",
            "render_quality": "standard", "squash": True, "smear": True, "cinematography": True, "depth_of_field": True,
            "thumbnail": False, "metadata": False, "contact_sheet": False,
            "racer_names": {}, "racer_colors": {},
            "sprite_style": "geometrico", "fuel_sheet": "", "fuel_plate": "",
            "fuel_keyframe": "", "fuel_source": "manuale",
            # Dialoghi doppiati locali (dialogue_tts_25d): blip/voci/sottotitoli.
            "dialogue_mode": "blip", "dialogue_language": "it-en",
            "tts_backend": "auto", "speech_bubbles": True,
            # Look 3D cartoon di default (Mirko: «Deve essere un 3D cartoon»).
            "visual_style": cartoon3d_25d.DEFAULT_STYLE}


def validate(params):
    """Parametri sicuri e limitati: un job sbagliato si ferma qui, non a metà render."""
    p = {**DEFAULTS, **{k: v for k, v in (params or {}).items() if k in DEFAULTS}}
    p["title"] = str(p["title"]).strip()[:90] or DEFAULTS["title"]
    lines = p["lines"] if isinstance(p["lines"], list) else str(p["lines"]).split("\n")
    p["lines"] = [str(x).strip()[:90] for x in lines if str(x).strip()][:12] or DEFAULTS["lines"]
    p["duration"] = float(min(120 if p.get("mode") in ("film", "regia") else 60, max(3, float(p["duration"]))))
    if p["mood"] not in MOODS:
        raise ValueError("mood non valido: " + str(p["mood"]))
    if p["camera"] not in CAMERA_SPEED:
        raise ValueError("camera non valida: " + str(p["camera"]))
    p["seed"] = int(min(999999, max(0, int(p["seed"]))))
    p["fog"] = float(min(1, max(0, float(p["fog"]))))
    p["sparks"] = int(min(300, max(0, int(p["sparks"]))))
    p["width"] = int(min(1080, max(270, int(p["width"])))) // 2 * 2
    p["height"] = int(min(1920, max(480, int(p["height"])))) // 2 * 2
    fluid_in = dict(p)
    if not (params and "fps" in params):
        fluid_in.pop("fps", None)  # il preset decide gli fps, salvo override esplicito
    p.update(fluid_25d.validate_fluid(fluid_in))
    if p.get("dialogue_mode") not in ("blip", "voci", "sottotitoli"):
        raise ValueError("dialogue_mode non valido: " + str(p.get("dialogue_mode")))
    if p.get("dialogue_language") not in ("it", "en", "it-en"):
        raise ValueError("dialogue_language non valida: " + str(p.get("dialogue_language")))
    if p.get("tts_backend") not in ("auto", "piper", "kokoro", "espeak", "flite", "blip"):
        raise ValueError("tts_backend non valido: " + str(p.get("tts_backend")))
    if isinstance(p.get("speech_bubbles"), str):
        p["speech_bubbles"] = p["speech_bubbles"] != "no"
    p["visual_style"] = cartoon3d_25d.validate_style(p["visual_style"])
    if p["mode"] not in ("presentazione", "gara", "arena", "cartone", "film", "regia"):
        raise ValueError("mode non valido: " + str(p["mode"]))
    p = tools.validate_tools(p)
    p["sprite_style"] = painted.validate_sprite_style(p.get("sprite_style"))
    for key in ("fuel_sheet", "fuel_plate", "fuel_keyframe", "fuel_source"):
        p[key] = str(p.get(key) or "")[:400]
    if p["mode"] == "gara":
        p = race_25d.validate_race(p)
    if p["mode"] == "cartone":
        p = cartoon_25d.validate_cartoon(p)
        if p["story_template"] == "arena" and p.get("winner") not in ("umano", "mostro", p["human"], p["monster"]):
            p["winner"] = "umano"
    if p["mode"] == "arena":
        if p.get("winner") not in ("umano", "mostro", p["human"], p["monster"]):
            p["winner"] = "umano"
        p = arena_25d.validate_arena(p)
    if p["mode"] == "film":
        film_p = film_25d.validate_film({
            "duration": p["duration"], "seed": p["seed"], "width": p["width"],
            "height": p["height"], "fps": p["fps"], "episode": p["episode"],
            "series": p["series"] if p["series"] != "AION CARTOONS" else "AION FILM",
            "title": p["film_title"] or (p["title"] if p["title"] != DEFAULTS["title"]
            else "La Battaglia delle Tre Stelle")})
        p.update({k: film_p[k] for k in ("duration", "episode")})
        p["film_title"] = film_p["title"]
        if p["series"] == "AION CARTOONS":
            p["series"] = "AION FILM"
    return p


def _film_params(p):
    return {"duration": p["duration"], "seed": p["seed"], "width": p["width"],
            "height": p["height"], "fps": p["fps"], "episode": p["episode"],
            "series": p["series"],
            "visual_style": p.get("visual_style", cartoon3d_25d.DEFAULT_STYLE),
            "title": p.get("film_title") or "La Battaglia delle Tre Stelle"}


def scene_spec(params):
    """La scena come dati: il pannello di controllo mostra esattamente questo."""
    p = validate(params)
    if p["mode"] == "gara":
        return race_25d.race_spec(p)
    if p["mode"] == "arena":
        return arena_25d.arena_spec(p)
    if p["mode"] == "cartone":
        return cartoon_25d.cartoon_spec(p)
    if p["mode"] == "film":
        return {**film_25d.film_spec(_film_params(p)), "mode": "film"}
    if p["mode"] == "regia":
        plan = director.plan_episode(
            p["film_title"] or p["title"], duration=max(10, p["duration"]),
            seed=p["seed"], width=p["width"], height=p["height"], fps=p["fps"])
        return {**plan, "mode": "regia",
                "scenes": [{"at": c["at"], "until": c["until"],
                            "line": c["action"], "action": c["action"],
                            "camera": c["camera"],
                            "protagonists": c["protagonists"]}
                           for c in plan["clips"]]}
    each = p["duration"] / max(1, len(p["lines"]))
    return {**p, "engine": "aion-25d-autonomo", "external_services": [],
            "scenes": [{"at": round(i * each, 2), "until": round((i + 1) * each, 2), "line": line,
                        "action": ["saluta", "presenta", "balla", "indica"][i % 4]}
                       for i, line in enumerate(p["lines"])]}


def font(size):
    path = HERE / "fonts" / "Baloo2.ttf"
    try:
        return ImageFont.truetype(str(path), size)
    except Exception:
        return ImageFont.load_default()


def wrap(draw, text, fnt, width):
    words, rows, row = text.split(), [], ""
    for w in words:
        trial = (row + " " + w).strip()
        if draw.textlength(trial, font=fnt) <= width or not row:
            row = trial
        else:
            rows.append(row); row = w
    if row:
        rows.append(row)
    return rows[:4]


def draw_aion(draw, cx, cy, s, t, action, ink):
    """Il pupino AION: corpo da leone, testa da squalo, smoking, cravatta a gazzelle, dente d'oro."""
    bounce = abs(math.sin(t * 3.2)) * 14 * s if action == "balla" else math.sin(t * 2.0) * 5 * s
    cy -= bounce
    wave = math.sin(t * 7) * 0.55 if action == "saluta" else math.sin(t * 3) * 0.18
    point = -0.9 if action == "indica" else wave
    # Coda da leone con ciuffo.
    tail = [(cx - 78 * s, cy + 118 * s), (cx - 150 * s, cy + 90 * s + math.sin(t * 4) * 16 * s),
            (cx - 168 * s, cy + 20 * s + math.sin(t * 4 + 1) * 20 * s)]
    draw.line(tail, fill=(214, 140, 45), width=max(3, int(17 * s)))
    draw.ellipse([tail[-1][0] - 24 * s, tail[-1][1] - 30 * s, tail[-1][0] + 24 * s, tail[-1][1] + 26 * s],
                 fill=(150, 85, 25), outline=ink, width=max(2, int(5 * s)))
    # Gambe e scarpe.
    step = math.sin(t * 6) * 16 * s if action == "balla" else 0
    for side, lift in ((-1, step), (1, -step)):
        x = cx + side * 42 * s
        draw.line([(x, cy + 128 * s), (x + side * 12 * s, cy + 198 * s - abs(lift))],
                  fill=(40, 35, 70), width=max(4, int(30 * s)))
        draw.ellipse([x - 30 * s, cy + 192 * s - abs(lift), x + 38 * s, cy + 224 * s - abs(lift)],
                     fill=(25, 22, 45), outline=ink, width=max(2, int(5 * s)))
    # Smoking: giacca, camicia, risvolti.
    draw.rounded_rectangle([cx - 92 * s, cy - 8 * s, cx + 92 * s, cy + 150 * s], radius=42 * s,
                           fill=(32, 30, 62), outline=ink, width=max(3, int(7 * s)))
    draw.polygon([(cx - 46 * s, cy), (cx + 46 * s, cy), (cx, cy + 128 * s)], fill=(255, 252, 245))
    draw.polygon([(cx - 92 * s, cy), (cx - 30 * s, cy + 8 * s), (cx - 58 * s, cy + 96 * s)], fill=(52, 48, 92))
    draw.polygon([(cx + 92 * s, cy), (cx + 30 * s, cy + 8 * s), (cx + 58 * s, cy + 96 * s)], fill=(52, 48, 92))
    # Cravatta a gazzelle: fondo crema, macchie e corna stilizzate.
    draw.polygon([(cx - 17 * s, cy + 6 * s), (cx + 17 * s, cy + 6 * s), (cx + 24 * s, cy + 92 * s),
                  (cx, cy + 122 * s), (cx - 24 * s, cy + 92 * s)], fill=(255, 226, 170), outline=ink,
                 width=max(2, int(4 * s)))
    for dx, dy in ((-8, 34), (9, 58), (-6, 82)):
        draw.ellipse([cx + (dx - 6) * s, cy + (dy - 8) * s, cx + (dx + 6) * s, cy + (dy + 8) * s],
                     fill=(196, 130, 60))
    # Braccia: una saluta/indica, l'altra tiene il ritmo.
    for side, ang in ((-1, 0.75 + math.sin(t * 3) * 0.15), (1, point)):
        sx, sy = cx + side * 84 * s, cy + 26 * s
        ex, ey = sx + side * math.cos(ang) * 92 * s, sy - math.sin(ang) * 92 * s + (52 * s if side < 0 else 0)
        draw.line([(sx, sy), (ex, ey)], fill=(32, 30, 62), width=max(4, int(30 * s)))
        draw.ellipse([ex - 24 * s, ey - 24 * s, ex + 24 * s, ey + 24 * s], fill=(232, 165, 70),
                     outline=ink, width=max(2, int(5 * s)))
    # Criniera da leone.
    for i in range(14):
        a = i / 14 * math.tau + math.sin(t * 2 + i) * 0.04
        x, y = cx + math.cos(a) * 104 * s, cy - 108 * s + math.sin(a) * 100 * s
        draw.ellipse([x - 42 * s, y - 42 * s, x + 42 * s, y + 42 * s], fill=(226, 145, 42),
                     outline=(150, 85, 25), width=max(2, int(4 * s)))
    # Testa da squalo: muso, pinna, occhi, sorriso con dente d'oro.
    draw.polygon([(cx - 18 * s, cy - 218 * s), (cx + 34 * s, cy - 282 * s), (cx + 52 * s, cy - 205 * s)],
                 fill=(95, 160, 205), outline=ink, width=max(2, int(5 * s)))
    draw.ellipse([cx - 96 * s, cy - 212 * s, cx + 96 * s, cy - 28 * s], fill=(125, 190, 225),
                 outline=ink, width=max(3, int(7 * s)))
    draw.ellipse([cx - 74 * s, cy - 118 * s, cx + 74 * s, cy - 34 * s], fill=(240, 250, 255))
    blink = (t % 3.4) > 3.22
    for side in (-1, 1):
        ex = cx + side * 42 * s
        if blink:
            draw.line([(ex - 15 * s, cy - 142 * s), (ex + 15 * s, cy - 142 * s)], fill=ink,
                      width=max(3, int(7 * s)))
        else:
            draw.ellipse([ex - 15 * s, cy - 160 * s, ex + 15 * s, cy - 124 * s], fill=(255, 255, 255),
                         outline=ink, width=max(2, int(4 * s)))
            draw.ellipse([ex - 7 * s, cy - 150 * s, ex + 7 * s, cy - 132 * s], fill=ink)
    draw.arc([cx - 58 * s, cy - 128 * s, cx + 58 * s, cy - 52 * s], start=18, end=162, fill=ink,
             width=max(3, int(8 * s)))
    for i, dx in enumerate((-38, -14, 14, 38)):
        gold = dx == 14
        draw.polygon([(cx + (dx - 9) * s, cy - 76 * s), (cx + (dx + 9) * s, cy - 76 * s),
                      (cx + dx * s, cy - 50 * s)], fill=(255, 196, 0) if gold else (255, 255, 255),
                     outline=ink, width=max(1, int(3 * s)))


def _styled(img, params, t):
    style = params.get("visual_style", cartoon3d_25d.DEFAULT_STYLE)
    if cartoon3d_25d.is_3d(style):
        return cartoon3d_25d.postprocess(img, t, style, math.sin(t * 0.45))
    return img


def frame(params, spec, t, rng):
    if params.get("mode") == "gara":
        return _styled(race_25d.frame_race(params, t, font, draw_aion), params, t)
    if params.get("mode") == "arena":
        return _styled(arena_25d.frame_arena(params, t, font, draw_aion), params, t)
    if params.get("mode") == "cartone":
        return _styled(cartoon_25d.frame_cartoon(params, t, font, draw_aion), params, t)
    if params.get("mode") == "film":
        return film_25d.frame_film(_film_params(params), t, font)
    p, mood = params, MOODS[params["mood"]]
    w, h = p["width"], p["height"]
    img = Image.new("RGB", (w, h), mood["sky"])
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, h, 8):
        k = y / h
        d.rectangle([0, y, w, y + 8], fill=tuple(int(mood["sky"][i] * (1 - k) + mood["sky2"][i] * k) for i in range(3)))
    cam = math.sin(t * 0.45 * CAMERA_SPEED[p["camera"]]) * w * 0.045
    # Sole/luna e nuvole (strato lontano, parallasse lenta).
    sx, sy = w * 0.78 - cam * 0.25, h * 0.14 + math.sin(t * 0.8) * 8
    d.ellipse([sx - 62, sy - 62, sx + 62, sy + 62], fill=mood["sun"] + (255,), outline=mood["ink"], width=6)
    for i in range(5):
        x = ((i * 211 + t * (9 + i * 3)) % (w + 260)) - 130 - cam * 0.4
        y = h * (0.08 + i * 0.055)
        for dx, r in ((0, 44), (48, 34), (-48, 30)):
            d.ellipse([x + dx - r, y - r * 0.55, x + dx + r, y + r * 0.55], fill=(255, 255, 255, 225))
    # Montagne e colline (strati intermedi).
    for layer, (base, amp, colour, par) in enumerate([(0.62, 0.16, mood["far"], 0.55), (0.72, 0.11, mood["near"], 0.8)]):
        pts = [(-60, h)]
        for i in range(9):
            x = i * (w + 120) / 8 - 60 - cam * par
            y = h * base - (amp * h if i % 2 else amp * h * 0.35) - math.sin(i * 2.1 + layer) * 18
            pts.append((x, y))
        pts.append((w + 60, h))
        d.polygon(pts, fill=colour + (255,), outline=mood["ink"], width=5)
    # Terreno e strada cartonesca.
    d.rectangle([0, h * 0.80, w, h], fill=mood["ground"] + (255,))
    d.line([(0, h * 0.80), (w, h * 0.80)], fill=mood["ink"], width=6)
    for i in range(7):
        x = ((i * 150 - t * 130) % (w + 180)) - 90
        d.rounded_rectangle([x, h * 0.905, x + 82, h * 0.925], radius=10, fill=(255, 255, 255, 235))
    # Scintille/particelle deterministiche dal seme.
    for i in range(p["sparks"]):
        r = random.Random(p["seed"] * 1000 + i)
        x = (r.random() * w + t * (18 + r.random() * 42)) % w
        y = (r.random() * h * 0.78 + math.sin(t * 2 + i) * 14) % (h * 0.82)
        rad = 2.5 + r.random() * 4.5
        d.ellipse([x - rad, y - rad, x + rad, y + rad],
                  fill=[(255, 214, 64, 220), (255, 110, 170, 220), (90, 220, 255, 220)][i % 3])
    scene = next((s for s in spec["scenes"] if s["at"] <= t < s["until"]), spec["scenes"][-1])
    draw_aion(d, w * 0.5 - cam, h * 0.635, min(w, h) / 720 * 1.0, t, scene["action"], mood["ink"])
    # Titolo e bolla della battuta.
    title_font, line_font = font(int(w * 0.062)), font(int(w * 0.052))
    rows = wrap(d, p["title"], title_font, w * 0.84)
    tw = max(d.textlength(r, font=title_font) for r in rows)
    d.rounded_rectangle([(w - tw) / 2 - 26, h * 0.035, (w + tw) / 2 + 26, h * 0.035 + len(rows) * w * 0.075 + 26],
                        radius=30, fill=(255, 255, 255, 238), outline=mood["ink"], width=6)
    for i, r in enumerate(rows):
        d.text(((w - d.textlength(r, font=title_font)) / 2, h * 0.05 + i * w * 0.075), r,
               font=title_font, fill=mood["ink"])
    rows = wrap(d, scene["line"], line_font, w * 0.72)
    bh = len(rows) * w * 0.066 + 34
    d.rounded_rectangle([w * 0.09, h * 0.845 - bh, w * 0.91, h * 0.845], radius=34,
                        fill=(255, 255, 255, 242), outline=mood["ink"], width=6)
    d.polygon([(w * 0.44, h * 0.845), (w * 0.56, h * 0.845), (w * 0.5, h * 0.878)],
              fill=(255, 255, 255, 242), outline=mood["ink"], width=5)
    for i, r in enumerate(rows):
        d.text(((w - d.textlength(r, font=line_font)) / 2, h * 0.845 - bh + 16 + i * w * 0.066), r,
               font=line_font, fill=mood["ink"])
    if p["fog"] > 0:
        fog = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        fd = ImageDraw.Draw(fog)
        for i in range(7):
            x = ((i * 173 + t * 26) % (w + 360)) - 180
            y = h * (0.55 + (i % 3) * 0.11)
            fd.ellipse([x - 190, y - 42, x + 190, y + 42], fill=(255, 255, 255, int(120 * p["fog"])))
        img = Image.alpha_composite(img.convert("RGBA"), fog).convert("RGB")
    return _styled(tools.finish_frame(img, p, t), p, t)


def music_wav(path, seconds, mood):
    """Musichetta procedurale: arpeggio allegro, nessun file esterno."""
    sr = 44100
    base = {"giorno": 261.63, "tramonto": 246.94, "notte": 220.0, "festa": 293.66}[mood]
    scale = [1, 1.25, 1.5, 2, 1.5, 1.25]
    total = int(seconds * sr)
    audio = np.zeros(total)
    beat = 0.42
    for i in range(int(seconds / beat) + 1):
        f = base * scale[i % len(scale)]
        start = int(i * beat * sr)
        n = min(int(beat * 1.8 * sr), total - start)
        if n <= 0:
            break
        t = np.arange(n) / sr
        audio[start:start + n] += (np.sin(2 * np.pi * f * t) * 0.20 + np.sin(2 * np.pi * f * 2 * t) * 0.06) * np.exp(-t * 3.2)
        audio[start:start + n] += np.sin(2 * np.pi * base / 2 * t) * 0.10 * np.exp(-t * 2.0)
    audio = np.clip(audio, -0.9, 0.9)
    stereo = np.stack([audio, np.roll(audio, 300)], 1)
    with wave.open(str(path), "wb") as out:
        out.setnchannels(2); out.setsampwidth(2); out.setframerate(sr)
        out.writeframes((stereo * 32767).astype("<i2").tobytes())


def render(params, out_path):
    p = validate(params)
    if p["mode"] == "regia":
        out_path = Path(out_path)
        result = director.produce(
            p["film_title"] or p["title"],
            out_path.parent / (out_path.stem + ".regia"), out_path,
            duration=max(10, p["duration"]), seed=p["seed"],
            width=p["width"], height=p["height"], fps=p["fps"])
        return {"file": str(out_path), "bytes": out_path.stat().st_size,
                "spec": result["plan"],
                "extras": {"thumbnail": result["thumbnail"],
                           "contact_sheet": result["contact_sheet"]["file"],
                           "qa_ok": result["qa"]["ok"]}}
    spec = scene_spec(p)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(round(p["duration"] * p["fps"]))
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "music.wav"
        if p["mode"] == "gara":
            race_25d.race_audio_wav(wav, p)
        elif p["mode"] == "arena":
            arena_25d.arena_audio_wav(wav, p)
        elif p["mode"] == "cartone":
            cartoon_25d.cartoon_audio_wav(wav, p)
        elif p["mode"] == "film":
            film_25d.film_audio_wav(wav, _film_params(p))
        else:
            music_wav(wav, p["duration"], p["mood"])
        cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{p['width']}x{p['height']}",
               "-r", str(p["fps"]), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", str(min(tools.QUALITY_PRESETS[p["quality"]][0],
                               anim.quality_preset(p["render_quality"])["crf"])),
               "-preset", anim.quality_preset(p["render_quality"])["preset"],
               "-profile:v", "high", "-color_primaries", "bt709",
               "-color_trc", "bt709", "-colorspace", "bt709",
               "-c:a", "aac", "-b:a",
               str(anim.quality_preset(p["render_quality"])["audio_kbps"]) + "k",
               "-shortest",
               "-movflags", "+faststart", str(out_path)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        rng = random.Random(p["seed"])
        try:
            factor = anim.quality_preset(p["render_quality"])["supersample"]
            prev_taa = None
            prev_raw = None
            for i in range(frames):
                t = i / p["fps"]
                if p["blur_samples"] <= 2:
                    # Otturatore economico: accumulo col frame precedente
                    # (stesso effetto motion blur, zero disegni extra: la
                    # coda resta pratica; misurato in docs/grafica-fluida.md).
                    img = anim.supersample_frame(
                        lambda w, h, t=t: frame({**p, "width": w, "height": h},
                                                spec, t, rng),
                        p["width"], p["height"], factor)
                    if p["blur_samples"] == 2 and prev_raw is not None \
                            and p["shutter_deg"] > 0:
                        w_prev = 0.35 * min(1.0, p["shutter_deg"] / 180.0)
                        img = fluid_25d.accumulate(
                            [prev_raw, img], weights=[w_prev, 1.0 - w_prev])
                    prev_raw = img
                else:
                    sub = []
                    for st in fluid_25d.shutter_times(t, p["fps"],
                                                      p["blur_samples"],
                                                      p["shutter_deg"]):
                        state = rng.getstate()
                        sub.append(anim.supersample_frame(
                            lambda w, h, st=st: frame(
                                {**p, "width": w, "height": h}, spec,
                                max(0.0, st), rng),
                            p["width"], p["height"], factor))
                        rng.setstate(state)
                    rng.random()
                    img = fluid_25d.accumulate(sub)
                if p["render_quality"] == "premium":
                    img = fluid_25d.soft_glow(img)
                img, prev_taa = fluid_25d.temporal_aa(img, prev_taa, p["temporal_aa"])
                proc.stdin.write(img.tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            pass
        err = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg: " + err[-500:])
    extras = {}
    if p["interpolation"] in ("ottica60", "blend60"):
        tmp60 = out_path.with_suffix(".fluid60.mp4")
        extras["interpolation"] = fluid_25d.interpolate_video(
            out_path, tmp60, 60, p["interpolation"])
        tmp60.replace(out_path)
        extras["interpolation"]["file"] = str(out_path)
    stem = out_path.with_suffix("")
    if p["thumbnail"]:
        winner = spec.get("race", {}).get("winner") or spec.get("arena", {}).get("winner_id", "aion")
        name = tools.racer_name(p, winner, race_25d.RACERS.get(winner, {}).get("name")
                                or arena_25d.HUMANS.get(winner, {}).get("name")
                                or arena_25d.MONSTERS.get(winner, {}).get("name", "AION"))
        extras["thumbnail"] = tools.make_thumbnail(
            frame(p, spec, p["duration"] * 0.93, rng), p["title"], name, font,
            str(stem) + ".thumb.png")
    if p["contact_sheet"]:
        frames = [frame(p, spec, p["duration"] * f, rng)
                  for f in (0.05, 0.16, 0.38, 0.58, 0.80, 0.95)]
        extras["contact_sheet"] = tools.make_contact_sheet(frames, str(stem) + ".contact.png")
    if p["metadata"]:
        extras["metadata"] = tools.write_metadata(p, spec, out_path, str(stem) + ".json")
    if p["visual_style"] == "3d-cartoon-blender":
        # Onesta': la coda rende il pseudo-3D veloce; il 3D vero Blender
        # (Cycles CPU, minuti per clip) si lancia da studio/blender3d_25d.py.
        import blender3d_25d
        extras["visual_style_note"] = (
            "preset Blender richiesto: in coda applicato il look pseudo-3D; "
            "Blender locale " + ("presente" if blender3d_25d.find_blender()
                                 else "assente") +
            ", render 3D vero con studio/blender3d_25d.py")
    return {"file": str(out_path), "bytes": out_path.stat().st_size, "spec": spec,
            "extras": extras}


def info():
    return {"engine": "aion-25d-autonomo", "entry": "studio/autonomous_25d.py",
            "needs": ["python3", "Pillow", "numpy", "ffmpeg"], "external_services": [], "keys": [],
            "moods": list(MOODS), "camera": list(CAMERA_SPEED), "defaults": DEFAULTS,
            "modes": ["presentazione", "gara", "arena", "cartone", "film", "regia"],
            "fluid": fluid_25d.info(),
            "film": {"name": "AION FILM v3: episodio multi-scena 3v3",
                     "cast": list(film_25d.CAST),
                     "acts": ["setup", "escalation", "climax", "payoff", "cliffhanger"],
                     "ai_hooks": "--export-shotlist DIR / --composite DIR (combo manuali)"},
            "regia": {"name": "Director System: 7 regole di regia validate",
                      "rules": ["immagini prima (schede/plate/keyframe)",
                                "clip 5-10s, una azione, max 2 protagonisti",
                                "beat a tempo causa->effetto",
                                "un solo movimento camera per clip",
                                "fisica, non aggettivi vuoti",
                                "vincoli espliciti, nessun testo in scena",
                                "contact sheet ogni 2s + rigenerazione segmento"],
                      "cli": "studio/director_system_25d.py --brief ... "
                             "--production-dir DIR --out episodio.mp4"},
            "story_templates": list(cartoon_25d.TEMPLATES), "worlds": list(cartoon_25d.WORLDS),
            "arena": {"name": arena_25d.ARENA_NAME, "humans": list(arena_25d.HUMANS),
                      "monsters": list(arena_25d.MONSTERS)}, "race_themes": list(race_25d.THEMES),
            "tools": {"lighting": list(tools.LIGHTING), "grading": list(tools.GRADING),
                      "weather": list(tools.WEATHER), "hud": list(tools.HUD_LEVELS),
                      "shake": list(tools.SHAKE_LEVELS), "audio_mode": list(tools.AUDIO_MODES),
                      "music_tempo": list(tools.MUSIC_TEMPI),
                      "format_preset": list(tools.FORMAT_PRESETS),
                      "quality": list(tools.QUALITY_PRESETS),
                      "flags": ["replay", "speed_lines", "vignette", "captions", "sfx",
                                "thumbnail", "metadata", "contact_sheet"],
                      "custom": ["racer_names", "racer_colors", "subtitle"],
                      "tournament": "--tournament N", "batch": "--batch N"},
            "render_quality": {k: v for k, v in anim.RENDER_QUALITY.items()},
            "painted_sprites": painted.capabilities(),
            "motion_acting": acting.capabilities(),
            "series_bible": bible.capabilities(),
            "software_bridge": software_bridge.status(),
            "fuel_inputs": painted.fuel_report({}),
            "animation_principles": [{"id": i, "what": w} for i, w in anim.PRINCIPLES],
            "racers": [{"id": r, "name": race_25d.RACERS[r]["name"]} for r in race_25d.DEFAULT_RACERS],
            "visual_style": {"default": cartoon3d_25d.DEFAULT_STYLE,
                             "presets": cartoon3d_25d.STYLE_PRESETS,
                             "blender": "studio/blender3d_25d.py --probe"},
            "secondary_paths": "Hugging Face e simili non sono chiamati: solo combo manuali dal pannello."}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Motore 2.5D autonomo AION")
    ap.add_argument("--params", help="file JSON con i parametri del job")
    ap.add_argument("--title")
    ap.add_argument("--line", action="append", dest="lines")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--mood", choices=list(MOODS))
    ap.add_argument("--mode", choices=["presentazione", "gara", "arena", "cartone", "film", "regia"])
    ap.add_argument("--visual-style", choices=list(cartoon3d_25d.STYLE_PRESETS),
                    help="look: 3d-cartoon (default pseudo-3D), "
                         "3d-cartoon-blender (3D vero se Blender presente), "
                         "2.5d-classico")
    ap.add_argument("--story-template", choices=list(cartoon_25d.TEMPLATES))
    ap.add_argument("--episode", type=int)
    ap.add_argument("--series")
    ap.add_argument("--theme", choices=list(race_25d.THEMES))
    ap.add_argument("--winner", help="gara: id pilota; arena: umano|mostro")
    ap.add_argument("--human", choices=list(arena_25d.HUMANS))
    ap.add_argument("--monster", choices=list(arena_25d.MONSTERS))
    ap.add_argument("--racers", help="piloti separati da virgola, es. criceto,papera,aion")
    ap.add_argument("--seed", type=int)
    ap.add_argument("--lighting", choices=list(tools.LIGHTING))
    ap.add_argument("--grading", choices=list(tools.GRADING))
    ap.add_argument("--weather", choices=list(tools.WEATHER))
    ap.add_argument("--hud", choices=list(tools.HUD_LEVELS))
    ap.add_argument("--shake", choices=list(tools.SHAKE_LEVELS))
    ap.add_argument("--audio-mode", choices=list(tools.AUDIO_MODES))
    ap.add_argument("--music-tempo", choices=list(tools.MUSIC_TEMPI))
    ap.add_argument("--format-preset", choices=list(tools.FORMAT_PRESETS))
    ap.add_argument("--quality", choices=list(tools.QUALITY_PRESETS))
    ap.add_argument("--render-quality", choices=list(anim.RENDER_QUALITY),
                    help="bozza/standard/premium: supersampling, smear, codifica")
    ap.add_argument("--sprite-style", choices=list(painted.SPRITE_STYLES),
                    help="geometrico/dipinto/dipinto_premium: sprite dipinti sui rig")
    ap.add_argument("--fuel-sheet", help="scheda personaggio fuel (file gia' generato, fallback procedurale)")
    ap.add_argument("--fuel-plate", help="plate ambiente fuel (file gia' generato, fallback procedurale)")
    ap.add_argument("--fuel-keyframe", help="keyframe fuel (provenienza/monitor)")
    ap.add_argument("--fuel-source", help="fonte fuel: manuale/API gratuita/combo (solo provenienza)")
    ap.add_argument("--subtitle")
    ap.add_argument("--racer-names", help="es. criceto=Turbo,papera=Saetta")
    ap.add_argument("--racer-colors", help="es. criceto=#ff8800,papera=#00ccff")
    for flag in ("replay", "vignette", "captions", "thumbnail", "metadata", "contact-sheet", "cinematography", "depth-of-field"):
        ap.add_argument("--" + flag, action="store_true", default=None)
    ap.add_argument("--no-sfx", action="store_true")
    ap.add_argument("--no-speed-lines", action="store_true")
    ap.add_argument("--brief", help="descrivi il video in italiano: il motore capisce piano, parametri e shot list")
    ap.add_argument("--plan-only", action="store_true",
                    help="con --brief: stampa solo il piano capito in JSON, senza render")
    ap.add_argument("--film-brief", help="brief film: episodio multi-scena v3 da una riga")
    ap.add_argument("--director-brief", help="brief Director System: clip corte, una azione, beat, camera semplice")
    ap.add_argument("--production-dir", default="produzione-regia",
                    help="cartella produzione regia (schede/plate/keyframe/clip/QA)")
    ap.add_argument("--export-shotlist", metavar="DIR",
                    help="esporta shot-list + reference per combo AI manuali")
    ap.add_argument("--composite", metavar="DIR",
                    help="ricompone clip AI shot-XX.mp4 con audio/didascalie motore")
    ap.add_argument("--progress-file", help="JSON di stato live per il monitor del sito")
    ap.add_argument("--preview-file", help="miniatura JPEG dell'ultimo frame")
    ap.add_argument("--progress-endpoint",
                    help="URL monitor live (predefinito /api/engine-live se AION_ENGINE_TOKEN e' in env; 'off' disattiva)")
    ap.add_argument("--asset-pack", help="genera un pacchetto asset riusabile in questa cartella")
    ap.add_argument("--queue", help="file JSON coda job [{brief|params, out}]")
    ap.add_argument("--dialogue-script", help="copione dialoghi JSON: scratch vocale prima, lip-sync, render")
    ap.add_argument("--dialogue-sample", action="store_true", help="scena dialogata campione criceto/papera/AION")
    ap.add_argument("--tts-check", action="store_true", help="quali backend TTS locali girano davvero qui")
    ap.add_argument("--dialogue-mode", choices=["blip", "voci", "sottotitoli"])
    ap.add_argument("--dialogue-language", choices=["it", "en", "it-en"])
    ap.add_argument("--tts-backend", choices=["auto", "piper", "kokoro", "espeak", "flite", "blip"])
    ap.add_argument("--fluid-preset", choices=list(fluid_25d.PRESETS),
                    help="cinema 24fps / fluido 30fps+blur / fluido60 / interpolato60")
    ap.add_argument("--fps", type=int, help="fps nativi 24/30/60")
    ap.add_argument("--blur-samples", type=int, help="sub-frame motion blur 1-6")
    ap.add_argument("--shutter-deg", type=float, help="otturatore gradi (180 standard)")
    ap.add_argument("--temporal-aa", type=float, help="anti-tremolio temporale 0-0.45")
    ap.add_argument("--interpolation", choices=list(fluid_25d.INTERPOLATIONS))
    ap.add_argument("--workers", type=int, default=2, help="core per il render parallelo")
    ap.add_argument("--blender-status", action="store_true")
    ap.add_argument("--tools-status", action="store_true",
                    help="inventario software studio (italiano; JSON con --tools-json)")
    ap.add_argument("--tools-json", action="store_true",
                    help="con --tools-status: output JSON")
    ap.add_argument("--tournament", type=int, help="stampa classifica torneo a punti (N gare)")
    ap.add_argument("--batch", type=int, help="stampa specifiche di N episodi in serie")
    ap.add_argument("--out", default="aion-25d.mp4")
    ap.add_argument("--info", action="store_true")
    ap.add_argument("--scene-only", action="store_true", help="stampa solo la specifica della scena")
    args = ap.parse_args(argv)
    if args.tts_check or args.dialogue_sample or args.dialogue_script:
        import dialogue_tts_25d as dialogue
        if args.tts_check:
            print(json.dumps(dialogue.detect_backends(), ensure_ascii=False, indent=2)); return 0
        script = dialogue.SAMPLE_SCRIPT if args.dialogue_sample else \
            json.loads(Path(args.dialogue_script).read_text(encoding="utf-8"))
        out_dir = str(Path(args.out).resolve().parent)
        result = dialogue.render_dialogue(script, out_dir, backend=args.tts_backend or "auto",
                                          prefix=Path(args.out).stem)
        print(json.dumps({k: v for k, v in result.items() if k != "timeline"},
                         ensure_ascii=False, indent=2)); return 0
    if args.tools_status:
        import software_studio_25d as software_studio
        status = software_studio.tools_status()
        print(json.dumps(status, ensure_ascii=False, indent=2)
              if args.tools_json
              else software_studio.format_tools_status_it(status))
        return 0
    if args.blender_status:
        print(json.dumps(auto_tools.blender_status(), ensure_ascii=False, indent=2)); return 0
    if args.asset_pack:
        man = auto_tools.make_asset_pack(args.asset_pack, seed=args.seed or 7,
                                         sprite_style=args.sprite_style or "geometrico")
        print(json.dumps({"pack": args.asset_pack, "assets": len(man["assets"]),
                          "rigs": len(man["rigs"])}, ensure_ascii=False)); return 0
    if args.queue:
        print(json.dumps(auto_tools.run_queue(args.queue, workers=args.workers),
                         ensure_ascii=False, indent=2)); return 0
    if args.info:
        print(json.dumps(info(), ensure_ascii=False, indent=2)); return 0
    params = {}
    if args.params:
        params = json.loads(Path(args.params).read_text(encoding="utf-8"))
        params = params.get("params", params)
    for key in ("title", "lines", "duration", "mood", "seed", "mode", "visual_style", "theme", "winner",
                "racers", "human", "monster", "story_template", "episode", "series", "lighting", "grading", "weather", "hud", "shake", "audio_mode",
                "music_tempo", "format_preset", "quality", "render_quality", "subtitle", "racer_names",
                "sprite_style", "fuel_sheet", "fuel_plate", "fuel_keyframe", "fuel_source",
                "racer_colors", "replay", "vignette", "captions", "thumbnail", "metadata",
                "contact_sheet", "cinematography", "depth_of_field", "dialogue_mode",
                "dialogue_language", "tts_backend", "fluid_preset", "fps",
                "blur_samples", "shutter_deg", "temporal_aa", "interpolation"):
        if getattr(args, key) is not None:
            params[key] = getattr(args, key)
    if args.no_sfx:
        params["sfx"] = False
    if args.no_speed_lines:
        params["speed_lines"] = False
    if args.tournament:
        p = validate({**params, "mode": "gara"})
        print(json.dumps(tools.tournament(p["racers"], args.tournament, p["seed"]),
                         ensure_ascii=False, indent=2)); return 0
    if args.batch:
        p = validate({**params, "mode": "gara"})
        print(json.dumps(tools.batch_specs(p, args.batch), ensure_ascii=False, indent=2,
                         default=str)); return 0
    if args.scene_only:
        print(json.dumps(scene_spec(params), ensure_ascii=False, indent=2)); return 0
    if args.export_shotlist or args.composite or args.film_brief:
        film_p = film_25d.direct_film(args.film_brief)["params"] if args.film_brief else {}
        film_p = {**film_p, "duration": args.duration or film_p.get("duration", 60),
                  "seed": args.seed or film_p.get("seed", 7),
                  "episode": args.episode or film_p.get("episode", 1)}
        if args.title:
            film_p["title"] = args.title
        if args.series:
            film_p["series"] = args.series
        if args.export_shotlist:
            data = film_25d.export_shot_list(film_p, args.export_shotlist)
            print(json.dumps({"shotlist": args.export_shotlist,
                              "shots": len(data["shots"])}, ensure_ascii=False))
            return 0
        if args.composite:
            print(json.dumps(film_25d.composite_ai_clips(film_p, args.composite, args.out),
                             ensure_ascii=False))
            return 0
        reporter = None
        if (args.progress_file or args.progress_endpoint
                or os.environ.get("AION_ENGINE_TOKEN")
                or os.environ.get("ENGINE_RUNNER_TOKEN")):
            reporter = progress_25d.ProgressReporter(
                job=Path(args.out).stem, mode="film", template="battaglia-squadre",
                brief=args.film_brief or film_p.get("title", ""),
                state_path=args.progress_file,
                preview_path=args.preview_file or (
                    str(Path(args.progress_file).with_suffix(".preview.jpg"))
                    if args.progress_file
                    else str(Path(args.out).with_suffix(".preview.jpg"))),
                endpoint=args.progress_endpoint, workers=args.workers)
        result = film_25d.render_film(film_p, args.out, workers=args.workers,
                                      reporter=reporter)
        print(json.dumps({k: result[k] for k in
                          ("file", "bytes", "duration", "render_seconds", "loudness")},
                         ensure_ascii=False))
        return 0
    if args.director_brief:
        result = director.produce(
            args.director_brief, args.production_dir, args.out,
            duration=args.duration or 40, seed=args.seed or 7,
            workers=args.workers)
        print(json.dumps({"file": result["assembled"]["file"],
                          "bytes": result["assembled"]["bytes"],
                          "clips": len(result["plan"]["clips"]),
                          "qa_ok": result["qa"]["ok"],
                          "production_dir": result["production_dir"]},
                         ensure_ascii=False))
        return 0
    if args.brief:
        directed = auto_tools.direct(args.brief)
        params = {**directed["params"], **params}
        if args.plan_only:
            print(json.dumps({"plan": directed["plan"], "params": params,
                              "shot_list": directed["shot_list"]},
                             ensure_ascii=False, indent=2))
            return 0
        print(json.dumps({"plan": directed["plan"],
                          "shot_list": directed["shot_list"]}, ensure_ascii=False))
        result = auto_tools.render_pipeline(params, args.out, workers=args.workers)
        print(json.dumps({"file": result["file"], "bytes": result["bytes"],
                          "qa": result["qa"], "extras": result["extras"],
                          "reused_frames": result["reused_frames"]}, ensure_ascii=False))
        return 0
    result = render(params, args.out)
    print(json.dumps({"file": result["file"], "bytes": result["bytes"],
                      "duration": result["spec"]["duration"],
                      "extras": result.get("extras", {})}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
