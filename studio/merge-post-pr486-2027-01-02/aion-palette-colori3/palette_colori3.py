#!/usr/bin/env python3
"""PaletteColori3 — libreria palette complete dentro AION (originale, stdlib+numpy/Pillow).
12 famiglie x 20 varianti = 240 palette x 8 ruoli. Generazione deterministica in HSV
con armonie (analoga/complementare/triade/split/tetrade/monocroma), controllo contrasto
WCAG, saturazione media, unicita'. Export JSON/CSS/GPL. Nessun asset esterno."""
import colorsys, json, math, os
import numpy as np
from PIL import Image, ImageDraw

RUOLI = ["fondo", "ombra", "medio", "materiale", "accento", "accento2", "luce", "emissivo"]
FAMIGLIE = {  # nome: (hue base, sat, val, uso)
    "arena-vulcano": (0.78, .55, .55, "arena 1v1 notte viola/lava"),
    "aion-identita": (0.52, .60, .65, "Aion squalo/criniera/smoking"),
    "rivale-gorilla": (0.08, .45, .45, "gorilla, petto tan, occhio rosso"),
    "orbit-pianeti": (0.35, .65, .70, "pianeti assurdi AION ORBIT"),
    "oceano-turchese": (0.50, .70, .65, "fossato, megalodonte, acqua"),
    "lava-fuoco": (0.05, .85, .80, "lava, torce, poteri fuoco"),
    "oro-lusso": (0.12, .75, .80, "dente oro, cravatta, anello"),
    "notte-cinema": (0.68, .50, .40, "notte film-3D, luna, nebbia"),
    "anime-cel": (0.90, .70, .85, "cel shading, impact, speed lines"),
    "caramella-pop": (0.85, .75, .90, "citta caramella, gag pop"),
    "horror-ombra": (0.62, .35, .30, "Uomo Ombra, horror"),
    "ui-cockpit": (0.75, .60, .60, "sito navy/viola/giallo"),
}
ARMONIE = {"analoga": [0, .04, -.04, .08, -.08, .12, 0, .02],
           "complementare": [0, .02, -.02, .5, .52, .48, 0, .5],
           "triade": [0, .33, .66, .02, .35, .68, 0, .33],
           "split": [0, .42, .58, .02, .44, .56, 0, .42],
           "tetrade": [0, .25, .5, .75, .02, .27, .52, .77],
           "monocroma": [0, .01, -.01, .02, -.02, .03, 0, .01]}
# scala valore/saturazione per ruolo: fondo scuro -> emissivo brillante
SCALA = [(.55, .35), (.70, .45), (.65, .60), (.55, .72), (.85, .85), (.80, .95), (.25, 1.0), (.95, 1.0)]

def hsv_rgb(h, s, v):
    r, g, b = colorsys.hsv_to_rgb(h % 1.0, max(0, min(1, s)), max(0, min(1, v)))
    return tuple(round(x * 255) for x in (r, g, b))

def hexs(c): return "#%02X%02X%02X" % c

def luminanza(c):
    def f(x):
        x /= 255.0
        return x / 12.92 if x <= .03928 else ((x + .055) / 1.055) ** 2.4
    r, g, b = (f(x) for x in c); return .2126 * r + .7152 * g + .0722 * b

def contrasto(a, b):
    la, lb = sorted([luminanza(a), luminanza(b)], reverse=True)
    return (la + .05) / (lb + .05)

def genera():
    palette = []
    for fam, (h0, s0, v0, uso) in FAMIGLIE.items():
        for i in range(20):
            arm = list(ARMONIE)[i % len(ARMONIE)]
            dh = (i // len(ARMONIE)) * 0.018 - 0.027  # varianti hue
            colori = []
            for j, ruolo in enumerate(RUOLI):
                sm, vm = SCALA[j]
                h = h0 + dh + ARMONIE[arm][j]
                s = min(1.0, s0 * sm + (0.08 if ruolo in ("accento", "emissivo") else 0))
                v = min(1.0, v0 * vm + (0.25 if ruolo in ("luce", "emissivo") else 0))
                colori.append(hsv_rgb(h, s, v))
            palette.append({"id": f"{fam}-{i+1:02d}", "famiglia": fam, "armonia": arm,
                            "uso": uso, "colori": {r: hexs(c) for r, c in zip(RUOLI, colori)},
                            "_rgb": colori})
    # palette canoniche identità (fisse, non generate)
    canoniche = [
        ("aion-canonica", "aion-identita", [(26,18,54),(18,42,66),(52,110,140),(96,160,180),(242,183,64),(255,120,40),(255,240,200),(255,200,60)]),
        ("arena-canonica", "arena-vulcano", [(16,10,38),(38,24,66),(74,52,96),(64,58,72),(32,200,190),(255,90,30),(255,226,160),(255,140,30)]),
        ("rivale-canonica", "rivale-gorilla", [(20,16,20),(44,36,34),(86,70,60),(196,150,110),(220,40,40),(255,140,60),(240,220,190),(255,30,30)]),
    ]
    for nome, fam, cols in canoniche:
        palette.append({"id": nome, "famiglia": fam, "armonia": "canonica", "uso": "identita fissa",
                        "colori": {r: hexs(c) for r, c in zip(RUOLI, cols)}, "_rgb": cols})
    return palette

def metriche(palette):
    tutti = [c for p in palette for c in p["_rgb"]]
    sat = [colorsys.rgb_to_hsv(r/255, g/255, b/255)[1] for r, g, b in tutti]
    contr = [contrasto(p["_rgb"][0], p["_rgb"][6]) for p in palette]  # fondo vs luce
    return {"palette": len(palette), "colori_totali": len(tutti),
            "colori_unici": len(set(tutti)),
            "saturazione_media": round(float(np.mean(sat)), 4),
            "contrasto_fondo_luce_medio": round(float(np.mean(contr)), 2),
            "contrasto_min": round(float(np.min(contr)), 2),
            "palette_contrasto_aa": int(sum(c >= 4.5 for c in contr))}

def esporta(palette, cartella):
    pulite = [{k: v for k, v in p.items() if not k.startswith("_")} for p in palette]
    json.dump(pulite, open(os.path.join(cartella, "palette.json"), "w"), indent=1, ensure_ascii=False)
    with open(os.path.join(cartella, "palette.css"), "w") as f:
        f.write(":root{\n")
        for p in pulite:
            for ruolo, hx in p["colori"].items():
                f.write(f"  --{p['id']}-{ruolo}:{hx};\n")
        f.write("}\n")
    with open(os.path.join(cartella, "palette.gpl"), "w") as f:
        f.write("GIMP Palette\nName: AION PaletteColori3\nColumns: 8\n#\n")
        for p in palette:
            for ruolo, c in zip(RUOLI, p["_rgb"]):
                f.write(f"{c[0]:3d} {c[1]:3d} {c[2]:3d}\t{p['id']}-{ruolo}\n")

# ---------- proof visiva: stessa scena arena, palette applicata ----------
def scena(pal, W=540, H=960, t=0.0):
    c = pal["_rgb"] if isinstance(pal, dict) else pal
    img = Image.new("RGB", (W, H), c[0]); d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):  # cielo gradiente fondo->ombra
        k = y / H
        d.line([(0, y), (W, y)], fill=tuple(int(c[0][i] + (c[1][i]-c[0][i]) * k) for i in range(3)))
    d.ellipse([W*.68, H*.06, W*.86, H*.16], fill=c[6])  # luna
    for i in range(140):  # stelle
        x, y = (i * 97) % W, (i * 53) % int(H * .4)
        d.ellipse([x, y, x+3, y+3], fill=c[6] + (180,))
    for i in range(220):  # pubblico tribune a punti colorati palette
        x = (i * 37) % W; y = int(H * .47) + (i * 29) % int(H * .07)
        d.ellipse([x, y, x+7, y+7], fill=c[2 + (i % 5)] + (220,))
    for cx, s in [(W*.18, 1.0), (W*.82, .8)]:  # vulcani + lava emissiva pulsante
        d.polygon([(cx-W*.30*s, H*.52), (cx, H*.20*s), (cx+W*.30*s, H*.52)], fill=c[1])
        pulso = .75 + .25 * math.sin(t * 4 + cx)
        d.polygon([(cx-W*.05*s, H*.24*s), (cx+W*.05*s, H*.24*s), (cx+W*.015*s, H*.46), (cx-W*.02*s, H*.46)],
                  fill=tuple(min(255, int(x * pulso)) for x in c[7]))
    d.ellipse([-W*.25, H*.55, W*1.25, H*.95], fill=c[4])          # fossato accento (acqua)
    d.ellipse([W*.08, H*.58, W*.92, H*.90], fill=c[3])            # piattaforma materiale
    d.ellipse([W*.08, H*.58, W*.92, H*.90], outline=c[5], width=6)  # anello
    for i in range(46):  # crepe lava piattaforma + scintillio acqua
        x0, y0 = W*.14 + (i*83) % int(W*.72), H*.64 + (i*41) % int(H*.22)
        d.line([(x0, y0), (x0+18-(i%5)*7, y0+12)], fill=c[7], width=3)
        x1, y1 = (i*67 + int(t*40)) % W, H*.56 + (i*31) % int(H*.36)
        d.line([(x1, y1), (x1+14, y1)], fill=c[6] + (160,), width=2)
    for i in range(90):  # braci emissive in movimento
        x = (i * 61 + t * (30 + i % 40)) % W; y = H - ((i * 47 + t * 60) % (H * .55))
        d.ellipse([x, y, x+4, y+4], fill=c[7] + (200,))
    # Aion sinistra 2.6m (testa materiale, criniera accento2, smoking ombra, dente oro)
    ax, ay, s = W*.30, H*.72, 1.0
    d.ellipse([ax-52*s, ay-150*s, ax+52*s, ay-46*s], fill=c[5])       # criniera
    d.ellipse([ax-38*s, ay-138*s, ax+38*s, ay-58*s], fill=c[4])       # testa accento turchese
    d.polygon([(ax-44*s, ay-58*s), (ax+44*s, ay-58*s), (ax+34*s, ay+70*s), (ax-34*s, ay+70*s)], fill=c[1])  # smoking
    d.polygon([(ax-8*s, ay-58*s), (ax+8*s, ay-58*s), (ax, ay-6*s)], fill=c[6])  # cravatta luce/oro
    d.ellipse([ax+16*s, ay-104*s, ax+26*s, ay-94*s], fill=(20, 20, 20))  # occhio
    d.rectangle([ax+8*s, ay-78*s, ax+18*s, ay-64*s], fill=(255, 200, 60))  # 1 dente oro
    # Rivale destra 4.2m scala 1.615, solo occhio destro rosso
    rx, ry, s2 = W*.72, H*.72, 1.615
    d.ellipse([rx-46*s2, ry-140*s2, rx+46*s2, ry-48*s2], fill=c[2])   # testa/pelo
    d.ellipse([rx-30*s2, ry-118*s2, rx+30*s2, ry-58*s2], fill=c[3])   # muso tan
    d.polygon([(rx-52*s2, ry-56*s2), (rx+52*s2, ry-56*s2), (rx+42*s2, ry+46*s2), (rx-42*s2, ry+46*s2)], fill=c[1])
    d.ellipse([rx-26*s2, ry-46*s2, rx+26*s2, ry+30*s2], fill=c[3])    # petto tan
    d.ellipse([rx-24*s2, ry-108*s2, rx-12*s2, ry-96*s2], fill=(60, 40, 40))  # cicatrice sinistra
    d.ellipse([rx+12*s2, ry-108*s2, rx+24*s2, ry-96*s2], fill=(255, 30, 30))  # occhio destro rosso
    return img

def pixel_metrics(img):
    a = np.asarray(img).astype(float) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean()
    gray = a.mean(2)
    det = (np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2
    return round(float(sat), 4), round(float(det), 4), round(float(gray.std()), 4)

if __name__ == "__main__":
    here = os.path.dirname(os.path.abspath(__file__))
    pal = genera(); m = metriche(pal); esporta(pal, here)
    grigia = {"_rgb": [(40,40,44),(60,60,64),(85,85,90),(110,110,115),(130,130,135),(150,150,155),(200,200,205),(170,170,175)]}
    hero = next(p for p in pal if p["id"] == "arena-canonica")
    prima, dopo = scena(grigia), scena(hero, t=0.6)
    pd = Image.new("RGB", (1080, 960)); pd.paste(prima, (0, 0)); pd.paste(dopo, (540, 0))
    pd.save(os.path.join(here, "prima-dopo.png"))
    # contact: 6 famiglie applicate alla stessa scena
    scelte = [next(p for p in pal if p["id"] == f"{f}-03") for f in
              ["arena-vulcano", "orbit-pianeti", "lava-fuoco", "anime-cel", "caramella-pop", "horror-ombra"]]
    contact = Image.new("RGB", (810, 960))
    for i, p in enumerate(scelte):
        contact.paste(scena(p, 270, 480, t=i*.4), ((i % 3) * 270, (i // 3) * 480))
    contact.save(os.path.join(here, "contact.png"))
    # swatch sheet prime 24 palette
    sw = Image.new("RGB", (960, 720), (18, 14, 30)); d = ImageDraw.Draw(sw)
    for i, p in enumerate(pal[:24]):
        for j, c in enumerate(p["_rgb"]):
            x, y = (i % 4) * 240 + j * 28, (i // 4) * 120
            d.rectangle([x+4, y+8, x+28, y+72], fill=c)
        d.text(((i % 4) * 240 + 6, (i // 4) * 120 + 80), p["id"], fill=(240, 235, 220))
    sw.save(os.path.join(here, "swatches.png"))
    # frame video: ciclo palette famiglie con transizione (12 nativi)
    os.makedirs(os.path.join(here, "frames"), exist_ok=True)
    ciclo = [hero] + scelte
    for f in range(24):
        p = ciclo[(f // 4) % len(ciclo)]
        scena(p, t=f / 12).save(os.path.join(here, "frames", f"f{f:03d}.png"))
    prev, frozen, motions = None, 0, []
    for f in range(24):
        a = np.asarray(Image.open(os.path.join(here, "frames", f"f{f:03d}.png"))).astype(float)
        if prev is not None:
            mm = float(np.abs(a - prev).mean()); motions.append(mm)
            frozen += mm < 0.01
        prev = a
    sat, det, con = pixel_metrics(dopo)
    gate = {**m, "proof_saturazione": sat, "proof_dettaglio": det, "proof_contrasto": con,
            "benchmark_mecha_cat": {"sat": .337, "dettaglio": .0562, "contrasto": .155},
            "gate_palette": "PASS" if m["palette"] >= 240 and m["contrasto_min"] >= 3 else "FAIL",
            "gate_pixel": "PASS" if sat >= .30 and det >= .025 and con >= .14 else "MISTO (dettaglio sotto soglia monitor 0.025)",
            "frozen": int(frozen), "motion_media": round(float(np.mean(motions)), 3),
            "monitor_film3d": "FAIL (palette su scena stilizzata, niente sculpt/acting)"}
    json.dump(gate, open(os.path.join(here, "gate.json"), "w"), indent=1, ensure_ascii=False)
    print(json.dumps(gate, indent=1))
