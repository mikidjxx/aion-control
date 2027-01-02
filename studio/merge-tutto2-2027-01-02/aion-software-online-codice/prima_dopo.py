#!/usr/bin/env python3
"""Prima/dopo schematico dai dati reali del gate (fisica Matter snapshot).
Non è un render Pixi: il canvas Pixi va verificato in browser."""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

here = Path(__file__).parent
gate = json.loads((here / "gate.json").read_text())
layout, before, after = gate["layout"], gate["before"], gate["after"]
W, H = 1080, 960
img = Image.new("RGB", (W, H), (18, 14, 38))
d = ImageDraw.Draw(img, "RGBA")
try:
    font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 21)
except Exception:
    font = small = ImageFont.load_default()

def panel(ox, title, snap, vfx):
    d.rectangle([ox, 0, ox + 540, H], fill=(24, 18, 52) if vfx else (34, 32, 48))
    d.text((ox + 24, 22), title, font=font, fill=(255, 201, 51) if vfx else (200, 200, 210))
    gy = layout["groundY"]
    d.rectangle([ox, gy, ox + 540, H], fill=(52, 36, 30))
    d.line([ox, gy, ox + 540, gy], fill=(255, 122, 26), width=4)
    if vfx:
        rng = random.Random(7)
        for _ in range(90):
            x, y = ox + rng.randrange(540), rng.randrange(120, 900)
            d.ellipse([x, y, x + 5, y + 5], fill=(255, 122, 26, 190))
        ax, ay = ox + snap["aion"]["x"] + 40, snap["aion"]["y"] - layout["aion"]["h"] * 0.32
        for r in (52, 98, 144):
            d.ellipse([ax - r, ay - r * 0.62, ax + r, ay + r * 0.62], outline=(255, 201, 51, 220), width=5)
    for key, color in (("aion", (64, 110, 140)), ("rival", (110, 76, 52))):
        b, s = layout[key], snap[key]
        x0, y0 = ox + s["x"] - b["w"] / 2, s["y"] - b["h"] / 2
        d.rounded_rectangle([x0, y0, x0 + b["w"], y0 + b["h"]], 24, fill=color,
                            outline=(255, 201, 51) if vfx and key == "aion" else (255, 42, 42) if vfx else (150, 150, 160), width=4)
        # testa + occhio: Aion dente oro, rivale solo occhio destro rosso
        cx, cy, r = ox + s["x"], y0 + b["h"] * 0.16, b["w"] * 0.34
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(240, 190, 90) if key == "aion" else (90, 64, 44))
        if key == "aion":
            d.rectangle([cx - 6, cy + r * 0.45, cx + 6, cy + r * 0.75], fill=(255, 201, 51))
        elif vfx:
            d.ellipse([cx + r * 0.25, cy - 8, cx + r * 0.25 + 16, cy + 8], fill=(255, 30, 30))
    rx, ry, rr = ox + snap["rock"]["x"], snap["rock"]["y"], layout["rock"]["r"]
    d.ellipse([rx - rr, ry - rr, rx + rr, ry + rr], fill=(255, 90, 0) if vfx else (120, 110, 105), outline=(255, 201, 51), width=3)
    d.text((ox + 24, H - 64), "statico, niente fisica/VFX/audio" if not vfx else "Matter + Pixi overlay + Tone cue", font=small, fill=(230, 230, 240))

panel(0, "PRIMA", before, False)
panel(540, "DOPO software online", after, True)
d.line([540, 0, 540, H], fill=(255, 201, 51), width=4)
img.save(here / "prima-dopo.png")
print("prima-dopo.png", img.size, "gate pass", gate["pass"])
