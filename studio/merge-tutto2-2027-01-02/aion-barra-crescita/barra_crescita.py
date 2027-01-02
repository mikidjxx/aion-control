#!/usr/bin/env python3
"""Barra di crescita AION: livello animazione vs obiettivo film-3D + agenti al lavoro.
Banale di proposito: un numero, barre per asse, traguardi, conteggio agenti.
Aggiorna i punteggi in ASSI quando il Monitor Qualita' consegna nuovi score.
Agenti al lavoro: proxy onesto = cartelle agente modificate negli ultimi 10 minuti
(il conteggio live vero lo sa solo la chat principale; passarlo con --agenti N)."""
import argparse, json, time
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

ROOT = Path.home() / "workspace/your_files"
OUT = ROOT / "aion-barra-crescita"

# Score Monitor/Supervisori 2027-01-02 (0-100 vs benchmark Mecha Cat film-3D)
ASSI = [
    ("Forme / sculpt", 45, 20),
    ("Acting facce/mani", 52, 20),
    ("Movimenti / peso", 58, 15),
    ("Shader / materiali", 62, 15),
    ("Ambienti / profondita'", 48, 10),
    ("Colori", 74, 10),
    ("Suoni / VFX", 55, 10),  # alzato da 20: audio -14 LUFS + VFX sincronizzati consegnati
]
# Pixel recenti (DettagliGrafica2) vs benchmark: dettaglio 0.0550/0.0562, sat e contrasto sopra
PIXEL = [("Dettaglio pixel", 98), ("Saturazione", 100), ("Contrasto", 100)]
TRAGUARDI = [(50, "primitive+"), (70, "cartoon 3D"),
             (85, "vicino bench."), (100, "FILM-3D"), (120, "assurdo")]

def livello():
    return round(sum(s * w for _, s, w in ASSI) / sum(w for _, _, w in ASSI), 1)

def agenti_proxy(minuti=10):
    ora = time.time(); attive = 0; totale = 0
    for p in ROOT.glob("aion-*"):
        if p.is_dir():
            totale += 1
            try:
                if ora - p.stat().st_mtime <= minuti * 60: attive += 1
            except OSError: pass
    return attive, totale

def font(n):
    for f in ("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, n)
        except OSError: pass
    return ImageFont.load_default()

def barra(d, x, y, w, h, pct, colore, sfondo=(38, 34, 66)):
    d.rounded_rectangle([x, y, x + w, y + h], h // 2, fill=sfondo)
    if pct > 0:
        d.rounded_rectangle([x, y, x + max(h, w * min(pct, 100) / 100), y + h], h // 2, fill=colore)

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--agenti", type=int, default=None)
    a = ap.parse_args()
    liv = livello(); proxy, totale = agenti_proxy()
    agenti = a.agenti if a.agenti is not None else proxy
    fonte = "live chat principale" if a.agenti is not None else "proxy: cartelle agente attive ultimi 10 min"
    W, H = 1080, 1400
    img = Image.new("RGB", (W, H), (16, 14, 38)); d = ImageDraw.Draw(img)
    d.text((60, 45), "AION — BARRA DI CRESCITA", font=font(52), fill=(255, 205, 40))
    d.text((60, 115), "Livello animazione verso film-3D (Mecha Cat = 100)", font=font(30), fill=(220, 220, 240))
    # barra principale con traguardi (scala 0-120)
    x, y, w, h = 60, 200, 960, 64
    d.rounded_rectangle([x, y, x + w, y + h], 32, fill=(38, 34, 66))
    d.rounded_rectangle([x, y, x + w * liv / 120, y + h], 32, fill=(255, 140, 30))
    for t, nome in TRAGUARDI:
        tx = x + w * t / 120
        d.line([tx, y - 8, tx, y + h + 8], fill=(255, 255, 255), width=3)
        d.text((tx - 18, y + h + 16), str(t), font=font(26), fill=(255, 255, 255))
        d.text((tx - 55, y + h + 52), nome, font=font(19), fill=(170, 170, 200))
    d.text((x + 24, y + 12), f"ORA: {liv}/100", font=font(38), fill=(20, 14, 38))
    # assi
    yy = 420
    d.text((60, yy), "Assi (score Monitor, pesati)", font=font(34), fill=(255, 205, 40)); yy += 60
    for nome, s, peso in ASSI:
        d.text((60, yy), f"{nome}  (peso {peso})", font=font(28), fill=(230, 230, 245))
        d.text((960, yy), str(s), font=font(28), fill=(255, 255, 255))
        barra(d, 60, yy + 38, 960, 26, s, (120, 90, 255) if s < 60 else (40, 200, 190))
        yy += 82
    yy += 6
    d.text((60, yy), "Pixel recenti vs benchmark (post, non sculpt)", font=font(30), fill=(255, 205, 40)); yy += 52
    for nome, s in PIXEL:
        d.text((60, yy), nome, font=font(26), fill=(200, 200, 225))
        barra(d, 420, yy + 2, 480, 22, s, (40, 200, 120))
        d.text((920, yy), f"{s}%", font=font(26), fill=(255, 255, 255)); yy += 44
    yy += 18
    d.rounded_rectangle([60, yy, 1020, yy + 150], 24, fill=(28, 24, 58))
    d.text((90, yy + 22), f"AGENTI AL LAVORO: {agenti}", font=font(44), fill=(255, 205, 40))
    d.text((90, yy + 84), f"({fonte}; cartelle agente totali: {totale})", font=font(24), fill=(190, 190, 215))
    img.save(OUT / "barra-crescita.png")
    gate = {"livello_animazione": liv, "obiettivo": 100, "oltre_obiettivo": 120,
            "assi": {n: s for n, s, _ in ASSI}, "pixel_vs_benchmark": dict(PIXEL),
            "agenti_al_lavoro": agenti, "fonte_agenti": fonte, "cartelle_agente_totali": totale,
            "prossimo_traguardo": next(t for t, _ in TRAGUARDI if t > liv),
            "monitor_film3d": "FAIL finche' forme/acting < 85 (pixel PASS non basta)",
            "pass": 0 < liv < 100 and agenti >= 0 and totale > 0}
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
