"""Motore 2.5D autonomo AION: fa un video verticale da solo, senza chiavi e senza servizi esterni.

    python studio/autonomous_25d.py --title "AION presenta" --line "Ciao! Sono AION." --out aion.mp4
    python studio/autonomous_25d.py --params job.json --out aion.mp4
    python studio/autonomous_25d.py --info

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
            "width": 720, "height": 1280, "fps": 24}


def validate(params):
    """Parametri sicuri e limitati: un job sbagliato si ferma qui, non a metà render."""
    p = {**DEFAULTS, **{k: v for k, v in (params or {}).items() if k in DEFAULTS}}
    p["title"] = str(p["title"]).strip()[:90] or DEFAULTS["title"]
    lines = p["lines"] if isinstance(p["lines"], list) else str(p["lines"]).split("\n")
    p["lines"] = [str(x).strip()[:90] for x in lines if str(x).strip()][:12] or DEFAULTS["lines"]
    p["duration"] = float(min(60, max(3, float(p["duration"]))))
    if p["mood"] not in MOODS:
        raise ValueError("mood non valido: " + str(p["mood"]))
    if p["camera"] not in CAMERA_SPEED:
        raise ValueError("camera non valida: " + str(p["camera"]))
    p["seed"] = int(min(999999, max(0, int(p["seed"]))))
    p["fog"] = float(min(1, max(0, float(p["fog"]))))
    p["sparks"] = int(min(300, max(0, int(p["sparks"]))))
    p["width"] = int(min(1080, max(270, int(p["width"])))) // 2 * 2
    p["height"] = int(min(1920, max(480, int(p["height"])))) // 2 * 2
    p["fps"] = int(min(30, max(12, int(p["fps"]))))
    return p


def scene_spec(params):
    """La scena come dati: il pannello di controllo mostra esattamente questo."""
    p = validate(params)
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


def frame(params, spec, t, rng):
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
    return img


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
    spec = scene_spec(p)
    out_path = Path(out_path)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    frames = int(round(p["duration"] * p["fps"]))
    with tempfile.TemporaryDirectory() as tmp:
        wav = Path(tmp) / "music.wav"
        music_wav(wav, p["duration"], p["mood"])
        cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{p['width']}x{p['height']}",
               "-r", str(p["fps"]), "-i", "-", "-i", str(wav), "-c:v", "libx264", "-pix_fmt", "yuv420p",
               "-crf", "21", "-preset", "medium", "-c:a", "aac", "-b:a", "128k", "-shortest",
               "-movflags", "+faststart", str(out_path)]
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
        rng = random.Random(p["seed"])
        try:
            for i in range(frames):
                proc.stdin.write(frame(p, spec, i / p["fps"], rng).tobytes())
            proc.stdin.close()
        except BrokenPipeError:
            pass
        err = proc.stderr.read().decode("utf-8", "replace")
        if proc.wait() != 0:
            raise RuntimeError("ffmpeg: " + err[-500:])
    return {"file": str(out_path), "bytes": out_path.stat().st_size, "spec": spec}


def info():
    return {"engine": "aion-25d-autonomo", "entry": "studio/autonomous_25d.py",
            "needs": ["python3", "Pillow", "numpy", "ffmpeg"], "external_services": [], "keys": [],
            "moods": list(MOODS), "camera": list(CAMERA_SPEED), "defaults": DEFAULTS,
            "secondary_paths": "Hugging Face e simili non sono chiamati: solo combo manuali dal pannello."}


def main(argv=None):
    ap = argparse.ArgumentParser(description="Motore 2.5D autonomo AION")
    ap.add_argument("--params", help="file JSON con i parametri del job")
    ap.add_argument("--title")
    ap.add_argument("--line", action="append", dest="lines")
    ap.add_argument("--duration", type=float)
    ap.add_argument("--mood", choices=list(MOODS))
    ap.add_argument("--seed", type=int)
    ap.add_argument("--out", default="aion-25d.mp4")
    ap.add_argument("--info", action="store_true")
    ap.add_argument("--scene-only", action="store_true", help="stampa solo la specifica della scena")
    args = ap.parse_args(argv)
    if args.info:
        print(json.dumps(info(), ensure_ascii=False, indent=2)); return 0
    params = {}
    if args.params:
        params = json.loads(Path(args.params).read_text(encoding="utf-8"))
        params = params.get("params", params)
    for key in ("title", "lines", "duration", "mood", "seed"):
        if getattr(args, key) is not None:
            params[key] = getattr(args, key)
    if args.scene_only:
        print(json.dumps(scene_spec(params), ensure_ascii=False, indent=2)); return 0
    result = render(params, args.out)
    print(json.dumps({"file": result["file"], "bytes": result["bytes"],
                      "duration": result["spec"]["duration"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
