#!/usr/bin/env python3
"""Proof Completamento16-30: prima/dopo assi 58.6 -> target modello >=64 (etichettato modello)."""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from completamento16_30 import ASSI, OUT, livello, main

def font(n):
    for p in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(p).exists():
            return ImageFont.truetype(p, n)
    return ImageFont.load_default()

gate = main()
ora, target = livello(ASSI, 1), livello(ASSI, 3)
W, H = 1080, 1350
img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
d.text((50, 36), "AION Completamento16-30", font=font(46), fill=(255, 205, 40))
d.text((50, 96), f"Ora REALE {ora}/100 -> target MODELLO {target}/100",
       font=font(30), fill=(230, 230, 245))
d.text((50, 140), "Barra sale solo con Monitor reale. Film-3D FAIL <85.",
       font=font(24), fill=(255, 150, 120))
y = 210
for nome, score, peso, tgt in ASSI:
    d.text((50, y), f"{nome} (peso {peso})  {score} -> {tgt}", font=font(28), fill=(230, 230, 245))
    d.rounded_rectangle([50, y + 40, 1030, y + 68], 14, fill=(45, 42, 80))
    d.rounded_rectangle([50, y + 40, 50 + 980 * tgt / 100, y + 68], 14, fill=(120, 90, 255))
    d.rounded_rectangle([50, y + 40, 50 + 980 * score / 100, y + 68], 14, fill=(40, 200, 190))
    d.line([50 + 980 * 0.64, y + 34, 50 + 980 * 0.64, y + 74], fill=(255, 205, 40), width=4)
    y += 104
a = gate["audit_cartelle"]
d.text((50, y + 10), f"Audit reale: {a['complete_4su4']}/{a['totali']} cartelle complete 4/4, "
       f"{a['incomplete']} incomplete", font=font(27), fill=(230, 230, 245))
d.text((50, y + 52), f"15 slot (16-30) in {len(gate['onde'])} onde, max 1 pesante, RAM <=5200MB",
       font=font(27), fill=(230, 230, 245))
d.text((50, y + 94), "Niente moduli separati: fusione proof unica (slot 30).",
       font=font(27), fill=(40, 200, 190))
d.text((50, y + 136), f"Gate piano: {'PASS' if gate['pass'] else 'FAIL'}  |  zero spend, nessun merge",
       font=font(27), fill=(255, 205, 40))
img.save(OUT / "prima-dopo.png")
print("prima-dopo.png", img.size, "gate pass", gate["pass"])
