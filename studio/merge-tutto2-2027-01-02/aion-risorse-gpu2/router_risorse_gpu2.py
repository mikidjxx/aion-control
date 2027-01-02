#!/usr/bin/env python3
"""RisorseGPU2: router fail-closed risorse gratuite online per AION.
Regole Mirko: niente carta, niente EverX, niente MiniMax/Hunyuan UE,
Kaggle solo interno, watermark/personale mai pubblicabile.
"""
import json
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

OUT = Path(__file__).resolve().parent

RESOURCES = [
    # nome, lane, carta, commerciale_chiaro, watermark, ue_ok, quota_nota, secondi_hero_giorno_conservativi, nota
    dict(name="Google Flow Veo Lite", lane="hero_manuale", card=False, commercial="condizionale", watermark=False, eu=True, quota_known=True, hero_s_day=40, note="50 crediti/giorno, clip 8s=10 crediti, 5 clip; commerciale non dichiarato nelle pagine lette"),
    dict(name="HF ZeroGPU Wan/LTX", lane="hero_api", card=False, commercial=True, watermark=False, eu=True, quota_known=True, hero_s_day=10, note="300s GPU/giorno account free; piano 156+75=231, riserva 69; Wan Apache-2.0, LTX <10M"),
    dict(name="Adobe Firefly Free", lane="bonus_commerciale", card=False, commercial=True, watermark=False, eu=True, quota_known=False, hero_s_day=0, note="generazioni giornaliere limitate numero non pubblicato; solo modelli Firefly commerciali"),
    dict(name="Google Colab T4", lane="opportunistica_manuale", card=False, commercial=True, watermark=False, eu=True, quota_known=False, hero_s_day=0, note="GPU non garantita/limiti non pubblicati; Wan 1.3B 8.19GB su T4 16GB, mai servizio web"),
    dict(name="Paperspace M4000", lane="legacy_condizionale", card=False, commercial=True, watermark=False, eu=True, quota_known=False, hero_s_day=0, note="M4000 8GB sessioni 6h coda; legacy, progetti free pubblici secondo fonti; previs/upscale"),
    dict(name="Lightning 5 crediti", lane="una_tantum_condizionale", card=False, commercial=True, watermark=False, eu=True, quota_known=True, hero_s_day=0, note="5 crediti senza carta, 25 extra solo carta esclusi; saldo AION noto 0, verificare console"),
    dict(name="Kaggle 2xT4", lane="interno", card=False, commercial=False, watermark=False, eu=True, quota_known=True, hero_s_day=0, note="30h/settimana ma termini interno/personale/non commerciale: mai pubblicabile"),
    dict(name="LTX Studio Free", lane="test", card=False, commercial=False, watermark=True, eu=True, quota_known=True, hero_s_day=0, note="800 crediti una tantum, watermark, licenza personale"),
    dict(name="Wan web Free", lane="test", card=False, commercial=False, watermark=True, eu=True, quota_known=False, hero_s_day=0, note="check-in giornaliero, watermark, commerciale free non chiaro"),
    dict(name="Modal", lane="bloccata", card=True, commercial=True, watermark=False, eu=True, quota_known=True, hero_s_day=0, note="carta obbligatoria: bloccata regola Mirko"),
    dict(name="MiniMax/Hunyuan", lane="bloccata", card=False, commercial=False, watermark=False, eu=False, quota_known=True, hero_s_day=0, note="licenze escludono UE/Italia: bloccati"),
]

def verdict(r):
    if r["card"]:
        return "BLOCK_CARD"
    if not r["eu"]:
        return "BLOCK_EU"
    if r["commercial"] is not True or r["watermark"]:
        return "CONDITIONAL_OR_TEST" if r["lane"] == "hero_manuale" else "NOT_PUBLISHABLE"
    if not r["quota_known"]:
        return "BONUS_NOT_COUNTED"
    return "PUBLISHABLE_COUNTED" if r["hero_s_day"] > 0 else "CONDITIONAL_NOT_COUNTED"

for r in RESOURCES:
    r["verdict"] = verdict(r)

counted = sum(r["hero_s_day"] for r in RESOURCES if r["verdict"] == "PUBLISHABLE_COUNTED")
conditional = sum(r["hero_s_day"] for r in RESOURCES if r["verdict"] == "CONDITIONAL_OR_TEST")
gate = {
    "pass": counted >= 10 and conditional == 40,
    "publishable_counted_hero_s_day": counted,
    "conditional_flow_hero_s_day": conditional,
    "total_if_flow_rights_ok_s_day": counted + conditional,
    "zerogpu_plan_s": {"ltx_roar": 156, "wan_bite": 75, "reserve_qa": 69, "total": 300},
    "blocked": [r["name"] for r in RESOURCES if r["verdict"].startswith("BLOCK")],
    "not_publishable": [r["name"] for r in RESOURCES if r["verdict"] == "NOT_PUBLISHABLE"],
    "resources": RESOURCES,
    "honest_gap": "Nessuna GPU gratuita continua commerciale: hero giornalieri a quota + volume motore CPU/WebGPU PC. Flow commerciale da confermare nei termini account prima di contarlo garantito.",
}
assert gate["zerogpu_plan_s"]["ltx_roar"] + gate["zerogpu_plan_s"]["wan_bite"] + gate["zerogpu_plan_s"]["reserve_qa"] == 300
assert all(not r["card"] for r in RESOURCES if r["verdict"] == "PUBLISHABLE_COUNTED")
(OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False), encoding="utf-8")

# Prima/dopo: prima solo quota ZeroGPU esaurita, dopo stack router
W, H = 1080, 1350
img = Image.new("RGB", (W, H), (18, 16, 38))
d = ImageDraw.Draw(img)
try:
    big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 54)
    mid = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 34)
    small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 27)
except Exception:
    big = mid = small = ImageFont.load_default()
d.text((50, 40), "RISORSE GPU GRATIS - AION", font=big, fill=(255, 210, 60))
d.text((50, 120), "niente carta - gate fail-closed", font=mid, fill=(220, 220, 255))
rows = [
    ("PRIMA", "ZeroGPU 0s rimasto", 8, (150, 150, 170)),
    ("HF ZeroGPU", "300s GPU/giorno", 300, (80, 220, 190)),
    ("Flow condiz.", "5 clip x 8s = 40s", 260, (255, 190, 70)),
    ("Firefly bonus", "commerciale, quota ?", 120, (255, 120, 180)),
    ("Colab T4", "opportunistico", 150, (120, 180, 255)),
    ("Paperspace", "M4000 legacy", 90, (170, 140, 255)),
    ("Lightning", "5 crediti no carta", 70, (140, 230, 140)),
]
y = 230
for name, note, val, color in rows:
    d.text((50, y), name, font=mid, fill=(255, 255, 255))
    d.text((50, y + 45), note, font=small, fill=(200, 200, 225))
    d.rounded_rectangle([520, y + 8, 520 + val * 1.55, y + 58], radius=12, fill=color)
    y += 125
d.rounded_rectangle([50, y + 10, W - 50, y + 150], radius=18, fill=(38, 32, 78), outline=(255, 210, 60), width=3)
d.text((75, y + 35), "Contati sicuri: 10s hero/giorno", font=mid, fill=(255, 255, 255))
d.text((75, y + 85), "+40s Flow se diritti ok", font=mid, fill=(255, 210, 60))
img.save(OUT / "prima-dopo.png")
print(json.dumps({k: gate[k] for k in ("pass", "publishable_counted_hero_s_day", "conditional_flow_hero_s_day", "blocked", "not_publishable")}, ensure_ascii=False))
