#!/usr/bin/env python3
"""Proof Ottimizzazione3-50: stack 64 micro-strati (8 gruppi x 8, principio Mirko)
applicato a una plate arena reale gia' consegnata (emissive-maps1, meta' destra),
metriche pixel prima/dopo vs benchmark Mecha Cat (sat 0.337, dettaglio 0.0562,
contrasto 0.155) + prima/dopo con piano assi verso 66,4."""
import colorsys, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont
from ottimizzazione3_50 import ASSI, OBIETTIVO, livello, piano_ottimo

HERE = Path(__file__).parent
ROOT = HERE.parent

def metriche(img):
    a = np.asarray(img).astype(np.float64) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean()
    g = a.mean(2)
    det = (np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2
    return {"saturazione": round(float(sat), 4), "dettaglio": round(float(det), 4),
            "contrasto": round(float(g.std()), 4)}

def stack64(img):
    """64 micro-strati: ogni gruppo applica 8 passate piccole, mai una grossa."""
    a = np.asarray(img).astype(np.float64) / 255.0
    h, w, _ = a.shape
    yy, xx = np.mgrid[0:h, 0:w]
    for i in range(8):  # 1 dettaglio multi-scala (unsharp piccolo)
        blur = np.asarray(Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(1 + i % 3))).astype(np.float64) / 255.0
        a = np.clip(a + (a - blur) * 0.06, 0, 1)
    for i in range(8):  # 2 saturazione selettiva micro
        mx, mn = a.max(2, keepdims=True), a.min(2, keepdims=True)
        a = np.clip((a - (mx + mn) / 2) * 1.012 + (mx + mn) / 2, 0, 1)
    for i in range(8):  # 3 curva S contrasto micro
        a = np.clip(a + np.sin((a - 0.5) * np.pi) * 0.006, 0, 1)
    for i in range(8):  # 4 bloom selettivo alte luci
        lum = a.mean(2, keepdims=True)
        glow = np.asarray(Image.fromarray((np.clip(a - 0.65, 0, 1) * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(6))).astype(np.float64) / 255.0
        a = np.clip(a + glow * 0.05 * (lum > 0.5), 0, 1)
    for i in range(8):  # 5 vignetta micro
        d = ((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2
        a = np.clip(a * (1 - 0.008 * np.clip(d - 0.6, 0, 1))[..., None], 0, 1)
    rng = np.random.default_rng(50)
    for i in range(8):  # 6 grana/dither micro anti-banding
        a = np.clip(a + rng.normal(0, 0.0015, a.shape), 0, 1)
    for i in range(8):  # 7 bilanciamento oro/teal micro
        a[..., 0] = np.clip(a[..., 0] * 1.003, 0, 1); a[..., 2] = np.clip(a[..., 2] * 0.998, 0, 1)
    for i in range(8):  # 8 limiter anti-clipping micro
        a = np.clip(a, 0.004, 0.996)
    return Image.fromarray((a * 255).astype(np.uint8))

def font(n):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()

def main():
    src = Image.open(ROOT / "aion-emissive-maps1/prima-dopo.png").convert("RGB")
    plate = src.crop((src.width // 2, 0, src.width, src.height)).resize((540, 960))
    dopo = stack64(plate)
    m0, m1 = metriche(plate), metriche(dopo)
    score, passi, costo = piano_ottimo()
    attuale = {n: s for n, s, *_ in ASSI}
    # prima/dopo: plate | plate ottimizzata | barre piano
    W, H = 1620, 1080
    out = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(out)
    out.paste(plate.resize((405, 720)), (30, 120)); out.paste(dopo.resize((405, 720)), (465, 120))
    d.text((30, 40), "PRIMA (plate arena)", font=font(34), fill=(230, 230, 245))
    d.text((465, 40), "DOPO stack 64", font=font(34), fill=(255, 205, 40))
    d.text((30, 860), f"sat {m0['saturazione']} det {m0['dettaglio']} con {m0['contrasto']}", font=font(26), fill=(200, 200, 225))
    d.text((465, 860), f"sat {m1['saturazione']} det {m1['dettaglio']} con {m1['contrasto']}", font=font(26), fill=(255, 205, 40))
    d.text((30, 920), "Benchmark Mecha Cat: sat 0.337 det 0.0562 con 0.155", font=font(24), fill=(170, 170, 200))
    x = 930
    d.text((x, 40), f"PIANO OTTIMO -> {livello(score)}/100", font=font(34), fill=(255, 205, 40))
    d.text((x, 90), f"ora {livello(attuale)}  obiettivo {OBIETTIVO}  costo {costo} ore-agente", font=font(22), fill=(200, 200, 225))
    yy = 150
    for n, s, w, *_ in ASSI:
        d.text((x, yy), f"{n} {s}->{score[n]}", font=font(24), fill=(230, 230, 245))
        d.rounded_rectangle([x, yy + 34, x + 620, yy + 58], 12, fill=(38, 34, 66))
        d.rounded_rectangle([x, yy + 34, x + 620 * s / 100, yy + 58], 12, fill=(120, 90, 255))
        d.rounded_rectangle([x + 620 * s / 100, yy + 34, x + 620 * score[n] / 100, yy + 58], 12, fill=(255, 140, 30))
        yy += 86
    d.text((x, yy + 10), "Arancio = guadagno pianificato (non ancora misurato)", font=font(22), fill=(255, 170, 90))
    d.text((x, yy + 48), "Monitor film-3D FAIL finche' forme/acting < 85", font=font(22), fill=(255, 120, 120))
    out.save(HERE / "prima-dopo.png")
    gate = {
        "livello_attuale": livello(attuale), "obiettivo": OBIETTIVO, "livello_piano": livello(score),
        "score_piano": score, "passi": len(passi), "costo_modello_ore_agente": costo,
        "pixel_prima": m0, "pixel_dopo_stack64": m1,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "check": {
            "piano_ge_66_4": livello(score) >= OBIETTIVO,
            "dettaglio_migliora": m1["dettaglio"] > m0["dettaglio"],
            "saturazione_sopra_benchmark": m1["saturazione"] >= 0.337,
            "contrasto_sopra_benchmark": m1["contrasto"] >= 0.155,
            "assi_deboli_pavimenti": all(score[n] >= p for n, *_, p in ASSI),
        },
        "monitor_film3d": "FAIL (forme/acting < 85): piano intermedio 66,4, non film-3D",
        "nota_onesta": "livello reale 58,6 finche' Monitor rimisura proof fusa; 66,4 e' piano ottimizzato + proof pixel stack64",
    }
    gate["gate_pass"] = all(gate["check"].values())
    (HERE / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
