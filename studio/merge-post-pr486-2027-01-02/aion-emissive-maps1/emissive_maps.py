"""AION EmissiveMaps1 - mappe emissive originali dentro AION (numpy/PIL, zero GPU).
Meccanismo: ogni sorgente luminosa ha una mappa emissive separata (maschera float
+ colore + intensita' HDR), compositata con bloom selettivo e tonemap filmico.
Canali: lava (crepe piattaforma + vulcani), oro (dente, cravatta, anello arena),
occhio rosso rivale, torce. Intensita' animate (pulso lava, glint dente, occhio).
Nessun codice/asset proprietario; riferimenti solo per ruolo: glTF
KHR_materials_emissive_strength, Blender Emission, Godot emission, Unreal emissive.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960
rng = np.random.default_rng(20270102)

# registro mappe emissive: nome -> (colore HDR, intensita base, tipo animazione)
MAPPE = {
    "lava":   ((1.00, 0.16, 0.015), 1.7, "pulso_lento"),
    "oro":    ((1.00, 0.72, 0.18), 1.5, "glint"),
    "occhio": ((1.00, 0.08, 0.05), 3.2, "pulso_rage"),
    "torce":  ((1.00, 0.55, 0.15), 2.0, "flicker"),
}


# speckle/braci precalcolati una volta (niente loop per frame)
_SP_X = rng.integers(0, W, 9000); _SP_Y = rng.integers(500, H, 9000)
_sp = rng.integers(20, 210, 9000) / 255.0
_SP_C = np.stack([_sp, _sp, np.clip(_sp * 1.15, 0, 1)], 1).astype(np.float32)
_BR_X = rng.integers(20, W - 20, 500); _BR_Y = rng.integers(0, H, 500)


def _gradiente_alto_basso(top, bottom):
    t = np.linspace(0, 1, H)[:, None, None]
    img = (np.array(top)[None, None] * (1 - t) + np.array(bottom)[None, None] * t)
    return np.repeat(img, W, axis=1).astype(np.float32)


def _rumore(scale=4, amp=1.0):
    small = rng.random((H // scale + 2, W // scale + 2)).astype(np.float32)
    im = Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR)
    return (np.asarray(im, np.float32) / 255.0 - 0.5) * 2 * amp


def scena_base_e_maschere(t=0.0):
    """Ritorna (base float 0..1, dict maschere emissive float 0..1)."""
    base = _gradiente_alto_basso((0.05, 0.03, 0.16), (0.16, 0.05, 0.24))
    maschere = {k: np.zeros((H, W), np.float32) for k in MAPPE}
    im = Image.fromarray((np.clip(base, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im)
    md = {k: ImageDraw.Draw(Image.fromarray(np.zeros((H, W), np.uint8))) for k in MAPPE}
    mimgs = {}
    for k in MAPPE:
        mimgs[k] = Image.fromarray(np.zeros((H, W), np.uint8))
        md[k] = ImageDraw.Draw(mimgs[k])

    # stelle + aurora
    for _ in range(260):
        x, y = rng.integers(0, W), rng.integers(0, 420)
        r = rng.integers(1, 3)
        d.ellipse([x, y, x + r, y + r], fill=(230, 235, 255))
    for i in range(5):
        yy = 60 + i * 26 + int(10 * np.sin(t * 2 + i))
        d.line([(0, yy + 40), (140, yy), (300, yy + 30), (W, yy - 10)],
               fill=(30, 200 - i * 25, 170), width=7)
    d.ellipse([418, 52, 488, 122], fill=(240, 238, 220))  # luna
    d.ellipse([436, 70, 452, 86], fill=(205, 200, 180))

    # vulcani con rivoli lava (emissive)
    for cx, hh, ww in [(70, 300, 210), (470, 340, 240), (270, 210, 300)]:
        d.polygon([(cx - ww // 2, 560), (cx, 560 - hh), (cx + ww // 2, 560)],
                  fill=(38, 26, 52))
        for s in range(-2, 3):
            pts = [(cx + s * 8, 560 - hh + 8)]
            for j in range(1, 6):
                pts.append((cx + s * (8 + j * 9) + int(rng.integers(-6, 7)),
                            560 - hh + j * hh // 5))
            d.line(pts, fill=(90, 30, 10), width=5)
            md["lava"].line(pts, fill=165, width=3)
        d.ellipse([cx - 22, 560 - hh - 8, cx + 22, 560 - hh + 12], fill=(120, 40, 8))
        md["lava"].ellipse([cx - 22, 560 - hh - 8, cx + 22, 560 - hh + 12], fill=200)

    # tribune + pubblico
    d.rectangle([0, 520, W, 640], fill=(30, 18, 48))
    for _ in range(900):
        x, y = rng.integers(0, W), rng.integers(528, 632)
        c = tuple(rng.integers(60, 220, 3))
        d.ellipse([x, y, x + 5, y + 6], fill=c)
    d.rectangle([0, 516, W, 524], fill=(200, 150, 40))

    # torce tribune (emissive)
    for x in (40, 150, 390, 500):
        d.rectangle([x - 3, 470, x + 3, 520], fill=(70, 45, 25))
        fl = 16 + 4 * np.sin(t * 13 + x)
        d.ellipse([x - 11, 470 - fl, x + 11, 474], fill=(150, 70, 15))
        md["torce"].ellipse([x - 11, 470 - fl, x + 11, 474], fill=255)

    # fossato turchese + pinna megalodonte (esattamente 1)
    d.ellipse([-90, 620, W + 90, 990], fill=(10, 120, 130))
    for _ in range(240):
        x, y = rng.integers(0, W), rng.integers(640, 950)
        d.line([(x, y), (x + rng.integers(8, 30), y)], fill=(60, 210, 205), width=2)
    fx = 452 + int(14 * np.sin(t * 1.6))
    d.polygon([(fx, 700), (fx + 34, 648), (fx + 52, 702)], fill=(28, 60, 84))
    d.line([(fx - 30, 706), (fx + 80, 706)], fill=(190, 240, 235), width=3)

    # piattaforma basalto + crepe lava emissive + anello oro emissive
    d.ellipse([30, 640, W - 30, 950], fill=(44, 36, 58))
    d.ellipse([30, 640, W - 30, 950], outline=(90, 70, 110), width=4)
    for _ in range(46):  # fughe basalto
        x, y = rng.integers(70, W - 70), rng.integers(680, 920)
        d.line([(x, y), (x + rng.integers(-50, 50), y + rng.integers(-14, 14))],
               fill=(26, 20, 38), width=3)
    for _ in range(26):  # crepe lava
        x, y = rng.integers(80, W - 80), rng.integers(700, 920)
        pts = [(x, y)]
        for _ in range(4):
            x += int(rng.integers(-46, 46)); y += int(rng.integers(-10, 16))
            pts.append((x, y))
        d.line(pts, fill=(110, 34, 6), width=4)
        md["lava"].line(pts, fill=210, width=4)
    d.ellipse([58, 668, W - 58, 922], outline=(120, 88, 20), width=7)
    md["oro"].ellipse([58, 668, W - 58, 922], outline=200, width=7)

    # --- AION sinistra (2.6m) ---
    ax, ay = 150, 800  # piedi
    bob = int(4 * np.sin(t * 6))
    ay += bob
    d.ellipse([ax - 52, ay - 6, ax + 52, ay + 12], fill=(18, 12, 28))  # ombra
    d.polygon([(ax - 34, ay), (ax - 20, ay - 118), (ax + 20, ay - 118), (ax + 34, ay)],
              fill=(16, 16, 30))  # smoking
    d.polygon([(ax - 14, ay - 118), (ax + 14, ay - 118), (ax, ay - 58)],
              fill=(238, 236, 228))  # camicia
    d.polygon([(ax - 7, ay - 116), (ax + 7, ay - 116), (ax + 4, ay - 66), (ax - 4, ay - 66)],
              fill=(150, 108, 18))  # cravatta oro base
    md["oro"].polygon([(ax - 7, ay - 116), (ax + 7, ay - 116), (ax + 4, ay - 66),
                       (ax - 4, ay - 66)], fill=170)
    d.line([(ax - 26, ay - 108), (ax - 66, ay - 158)], fill=(16, 16, 30), width=17)
    d.line([(ax + 26, ay - 108), (ax + 58, ay - 52)], fill=(16, 16, 30), width=17)
    d.ellipse([ax - 80, ay - 176, ax - 50, ay - 146], fill=(96, 128, 150))  # mano artiglio
    for i in range(3):
        d.polygon([(ax - 78 + i * 11, ay - 172), (ax - 84 + i * 11, ay - 192),
                   (ax - 70 + i * 11, ay - 174)], fill=(230, 228, 215))
    # criniera oro ciocche
    hx, hy = ax, ay - 168
    for i in range(16):
        ang = np.pi * (0.05 + 0.9 * i / 15)
        x2 = hx + int(64 * np.cos(ang)); y2 = hy - int(58 * np.sin(ang)) + 26
        d.line([(hx, hy), (x2, y2)], fill=(196, 140, 26), width=13)
    d.ellipse([hx - 42, hy - 46, hx + 42, hy + 40], fill=(96, 128, 150))  # testa squalo
    d.polygon([(hx - 10, hy - 44), (hx + 6, hy - 78), (hx + 20, hy - 42)],
              fill=(80, 110, 134))  # pinna
    d.ellipse([hx - 30, hy + 2, hx + 34, hy + 38], fill=(226, 232, 234))  # muso
    jaw = int(6 + 5 * max(0, np.sin(t * 6)))
    d.pieslice([hx - 26, hy + 6, hx + 32, hy + 34 + jaw], 0, 180, fill=(90, 24, 30))
    for i in range(6):  # denti
        x = hx - 20 + i * 9
        d.polygon([(x, hy + 16), (x + 4, hy + 27), (x + 8, hy + 16)],
                  fill=(245, 245, 240))
    # UN dente oro emissive
    d.polygon([(hx + 14, hy + 16), (hx + 19, hy + 30), (hx + 24, hy + 16)],
              fill=(170, 122, 20))
    md["oro"].polygon([(hx + 14, hy + 16), (hx + 19, hy + 30), (hx + 24, hy + 16)],
                      fill=255)
    d.ellipse([hx - 26, hy - 26, hx - 10, hy - 10], fill=(14, 14, 22))  # occhi
    d.ellipse([hx + 12, hy - 26, hx + 28, hy - 10], fill=(14, 14, 22))
    d.line([(hx - 30, hy - 34), (hx - 6, hy - 26)], fill=(40, 30, 18), width=6)  # brow V
    d.line([(hx + 32, hy - 34), (hx + 8, hy - 26)], fill=(40, 30, 18), width=6)

    # --- RIVALE destra (4.2m, scala 1.615) ---
    rx, ry = 392, 806
    d.ellipse([rx - 84, ry - 8, rx + 84, ry + 14], fill=(18, 12, 28))
    d.ellipse([rx - 78, ry - 268, rx + 78, ry - 40], fill=(34, 30, 40))  # corpo
    for _ in range(260):  # pelo
        x, y = rng.integers(rx - 74, rx + 74), rng.integers(ry - 262, ry - 50)
        d.line([(x, y), (x + rng.integers(-4, 4), y + 12)], fill=(52, 46, 58), width=2)
    d.ellipse([rx - 46, ry - 212, rx + 46, ry - 96], fill=(168, 128, 92))  # petto tan
    d.line([(rx - 70, ry - 230), (rx - 118, ry - 120)], fill=(34, 30, 40), width=34)
    d.line([(rx + 70, ry - 230), (rx + 112, ry - 140)], fill=(34, 30, 40), width=34)
    d.ellipse([rx - 140, ry - 132, rx - 96, ry - 92], fill=(60, 50, 52))  # pugni
    d.ellipse([rx + 92, ry - 152, rx + 136, ry - 112], fill=(60, 50, 52))
    gx, gy = rx, ry - 300
    d.ellipse([gx - 54, gy - 58, gx + 54, gy + 52], fill=(44, 38, 48))  # testa
    d.ellipse([gx - 40, gy - 6, gx + 40, gy + 50], fill=(150, 112, 82))  # muso
    d.rectangle([gx - 52, gy - 44, gx + 52, gy - 22], fill=(28, 24, 32))  # brow pesante
    # occhio sinistro anatomico = cicatrice chiusa (a destra per chi guarda? anatomico sx = lato schermo dx)
    d.line([(gx + 14, gy - 18), (gx + 38, gy - 6)], fill=(96, 70, 60), width=5)
    # SOLO occhio destro anatomico rosso emissive (lato schermo sinistro)
    d.ellipse([gx - 38, gy - 20, gx - 14, gy - 2], fill=(120, 10, 8))
    md["occhio"].ellipse([gx - 38, gy - 20, gx - 14, gy - 2], fill=255)
    d.ellipse([gx - 30, gy - 15, gx - 22, gy - 7], fill=(255, 210, 190))
    for i in range(4):  # zanne
        x = gx - 26 + i * 15
        d.polygon([(x, gy + 34), (x + 5, gy + 18), (x + 10, gy + 34)],
                  fill=(238, 232, 214))

    for _ in range(200):  # strie criniera
        x = ax + int(rng.choice([-1,1]) * rng.integers(44, 68)); y = rng.integers(ay - 238, ay - 128)
        d.line([(x, y), (x + rng.integers(-6, 6), y + 14)], fill=(150, 104, 20), width=2)

    base = np.asarray(im, np.float32) / 255.0
    base *= (1 + _rumore(2, 0.10)[..., None])  # grana superfici
    # micro-dettaglio vettorizzato: speckle + braci emissive (array precalcolati)
    base[_SP_Y, _SP_X] = _SP_C
    by = ((_BR_Y - int(t * 90)) % H)
    base[by, _BR_X] = np.array([0.63, 0.24, 0.04], np.float32)
    for k in MAPPE:
        maschere[k] = np.asarray(mimgs[k], np.float32) / 255.0
    maschere["lava"][by, _BR_X] = 0.9
    maschere["lava"][np.clip(by + 1, 0, H - 1), _BR_X] = 0.7
    return np.clip(base, 0, 1), maschere


def intensita(nome, t):
    base = MAPPE[nome][1]
    if nome == "lava":
        return base * (0.82 + 0.30 * np.sin(t * 2.4))
    if nome == "oro":
        return base * (0.75 + 0.85 * max(0.0, np.sin(t * 3.1)) ** 6)  # glint
    if nome == "occhio":
        return base * (0.85 + 0.45 * np.sin(t * 5.0))
    return base * (0.85 + 0.30 * np.sin(t * 13.0) * np.sin(t * 7.3))  # flicker


def applica_emissive(base, maschere, t=0.0, bloom=0.32):
    """Compositing HDR: base + somma(mappe*colore*intensita) + bloom selettivo,
    tonemap filmico soft-clip. Ritorna uint8 RGB."""
    hdr = base.astype(np.float32) * 0.92
    glow = np.zeros_like(hdr)
    for nome, (colore, _, _) in MAPPE.items():
        m = maschere[nome][..., None]
        em = m * np.array(colore, np.float32)[None, None] * intensita(nome, t)
        hdr += em
        glow += em
    # bloom selettivo: solo l'emissive fiorisce, non tutta la scena
    g = Image.fromarray((np.clip(glow, 0, 1) * 255).astype(np.uint8))
    g = g.filter(ImageFilter.GaussianBlur(9))
    hdr += np.asarray(g, np.float32) / 255.0 * bloom
    out = 1.0 - np.exp(-hdr * 1.35)  # tonemap
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def metriche(rgb):
    a = rgb.astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0)))
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    grad = float(np.mean(np.abs(np.diff(lum, axis=1))) +
                 np.mean(np.abs(np.diff(lum, axis=0)))) / 2
    return {"saturazione": round(sat, 4), "dettaglio": round(grad, 4),
            "contrasto": round(float(lum.std()), 4)}
