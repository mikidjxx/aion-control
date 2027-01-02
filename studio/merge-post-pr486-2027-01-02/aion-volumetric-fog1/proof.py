import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from volumetric_fog1 import volumetric_fog, fbm

W, H = 540, 960
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(7)

def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))

def scene(t=0.0):
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img, "RGBA")
    dep = Image.new("F", (W, H), 60.0); dd = ImageDraw.Draw(dep)
    # cielo
    for y in range(H):
        f = y / H
        c = lerp((16, 10, 48), (74, 28, 92), f) if f < .62 else lerp((74, 28, 92), (30, 16, 44), (f - .62) / .38)
        d.line([(0, y), (W, y)], fill=c)
    # aurora + stelle + luna
    for i in range(3):
        pts = [(x, 90 + i * 34 + 26 * math.sin(x / 90 + i + t * .7)) for x in range(0, W + 20, 20)]
        d.line(pts, fill=(60, 255, 190, 46 - i * 11), width=17 - i * 4)
    for _ in range(130):
        x, y = rng.uniform(0, W), rng.uniform(0, 430); r = rng.uniform(.7, 2.1)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 255, 240, int(rng.uniform(90, 230))))
    d.ellipse([408, 52, 492, 136], fill=(245, 240, 210)); d.ellipse([430, 70, 452, 92], fill=(214, 206, 178))
    d.ellipse([455, 98, 472, 115], fill=(220, 212, 185))
    # vulcani
    for cx, base, hh, col in [(70, 560, 300, (44, 26, 66)), (478, 560, 340, (38, 22, 60)), (270, 545, 210, (52, 30, 76))]:
        d.polygon([(cx - 150, base), (cx, base - hh), (cx + 150, base)], fill=col)
        dd.polygon([(cx - 150, base), (cx, base - hh), (cx + 150, base)], fill=45.0)
        for k in range(5):
            x0 = cx + (k - 2) * 9
            d.line([(x0, base - hh + 8), (x0 + (k - 2) * 13, base - hh + 92)], fill=(255, 96, 20, 150), width=3)
        d.ellipse([cx - 26, base - hh - 7, cx + 26, base - hh + 9], fill=(255, 140, 30))
    # tribune + pubblico mostruoso
    d.rectangle([0, 500, W, 640], fill=(34, 22, 58)); dd.rectangle([0, 500, W, 640], fill=35.0)
    cols = [(255, 180, 60), (90, 220, 200), (240, 110, 170), (150, 200, 255), (190, 240, 120), (255, 130, 90)]
    for row in range(5):
        for i in range(26):
            x = 12 + i * 20.5 + (row % 2) * 9; y = 522 + row * 24 + 3 * math.sin(t * 4 + i * 1.3 + row)
            c = cols[(i + row * 3) % len(cols)]
            d.ellipse([x - 7, y - 7, x + 7, y + 7], fill=c)
            d.ellipse([x - 3, y - 3, x - .5, y - .5], fill=(20, 16, 30)); d.ellipse([x + 1, y - 3, x + 3.5, y - .5], fill=(20, 16, 30))
    # fossato turchese + 1 megalodonte (pinna)
    d.rectangle([0, 640, W, 960], fill=(10, 90, 110)); dd.rectangle([0, 640, W, 960], fill=22.0)
    for i in range(46):
        x, y = rng.uniform(0, W), rng.uniform(655, 945); ln = rng.uniform(14, 52)
        d.line([(x, y), (x + ln, y)], fill=(120, 240, 235, int(rng.uniform(50, 150))), width=3)
    fx = 452 + 16 * math.sin(t * 1.4)
    d.polygon([(fx - 26, 858), (fx + 4, 800), (fx + 30, 858)], fill=(70, 90, 110))
    d.arc([fx - 70, 838, fx + 76, 884], 8, 172, fill=(190, 250, 245, 170), width=3)
    # piattaforma arena
    d.ellipse([-70, 668, W + 70, 922], fill=(58, 46, 66)); dd.ellipse([-70, 668, W + 70, 922], fill=18.0)
    d.ellipse([-30, 690, W + 30, 900], fill=(76, 60, 82))
    d.ellipse([38, 714, W - 38, 874], outline=(255, 190, 50), width=6)
    for i in range(9):  # crepe lava
        x = 60 + i * 52; y = 838 + 18 * math.sin(i * 2.1)
        d.line([(x, y), (x + 26, y + 9), (x + 44, y - 3)], fill=(255, 110, 25), width=4)
    # torce
    for tx in (42, 498):
        d.rectangle([tx - 5, 560, tx + 5, 660], fill=(90, 58, 34))
        fl = 1 + .16 * math.sin(t * 19 + tx)
        d.ellipse([tx - 17 * fl, 512, tx + 17 * fl, 566], fill=(255, 130, 25, 215))
        d.ellipse([tx - 9, 528, tx + 9, 562], fill=(255, 205, 80, 235))
    bob_a = 5 * math.sin(t * 5.2); bob_r = 4 * math.sin(t * 3.4 + 1)
    draw_rival(d, dd, 382, 792 + bob_r)
    draw_aion(d, dd, 158, 792 + bob_a, t)
    # braci foreground
    for i in range(70):
        x = (i * 67.3 + 22 * math.sin(t * 2 + i)) % W
        y = H - ((i * 43.7 + t * 90) % 560)
        r = 1.4 + (i % 4)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 170, 60, 190))
    return np.asarray(img).astype(np.float32) / 255.0, np.asarray(dep).astype(np.float32)

def draw_rival(d, dd, cx, ground):
    # altezza 517px = 4.2m (Aion 320px = 2.6m, scala 1.615)
    top = ground - 517
    dd.ellipse([cx - 118, top + 60, cx + 118, ground], fill=14.0)
    # gambe/piedi
    for s in (-1, 1):
        d.rounded_rectangle([cx + s * 62 - 34, ground - 150, cx + s * 62 + 34, ground - 18], 30, fill=(46, 42, 54))
        d.ellipse([cx + s * 62 - 44, ground - 34, cx + s * 62 + 48, ground - 2], fill=(64, 56, 66))
    # braccia lunghe, pugni nocche
    for s, lift in ((-1, 26), (1, -6)):
        d.line([(cx + s * 96, top + 190), (cx + s * 128, top + 330 - lift)], fill=(52, 48, 62), width=56)
        fx, fy = cx + s * 130, top + 352 - lift
        d.ellipse([fx - 42, fy - 38, fx + 42, fy + 42], fill=(58, 52, 66))
        for k in range(4):
            d.ellipse([fx - 34 + k * 19, fy - 44, fx - 16 + k * 19, fy - 22], fill=(74, 66, 80))
    # torso + petto tan
    d.ellipse([cx - 112, top + 128, cx + 112, ground - 92], fill=(56, 50, 66))
    d.ellipse([cx - 76, top + 168, cx + 76, ground - 150], fill=(196, 154, 112))
    d.arc([cx - 70, top + 190, cx + 4, top + 290], 20, 300, fill=(172, 132, 92), width=5)
    d.arc([cx - 4, top + 190, cx + 70, top + 290], 240, 160, fill=(172, 132, 92), width=5)
    # testa: cresta, brow, muso prognato
    d.ellipse([cx - 72, top, cx + 72, top + 158], fill=(62, 56, 72))
    d.polygon([(cx - 30, top + 16), (cx, top - 34), (cx + 34, top + 14)], fill=(48, 44, 58))
    d.rounded_rectangle([cx - 66, top + 52, cx + 66, top + 86], 16, fill=(40, 36, 50))
    d.ellipse([cx - 52, top + 88, cx + 54, top + 168], fill=(204, 164, 120))
    d.ellipse([cx - 24, top + 96, cx - 4, top + 116], fill=(120, 88, 62))
    d.ellipse([cx + 8, top + 96, cx + 28, top + 116], fill=(120, 88, 62))
    d.arc([cx - 40, top + 118, cx + 42, top + 172], 15, 165, fill=(90, 60, 44), width=7)
    for k in range(5):
        x = cx - 30 + k * 15
        d.polygon([(x, top + 150), (x + 7, top + 132), (x + 14, top + 150)], fill=(245, 240, 220))
    # occhio destro anatomico ROSSO (lato spettatore sx), sinistro cicatrice chiusa
    d.ellipse([cx - 46, top + 62, cx - 18, top + 86], fill=(255, 40, 40))
    d.ellipse([cx - 36, top + 69, cx - 27, top + 80], fill=(60, 0, 0))
    d.line([(cx + 20, top + 66), (cx + 46, top + 80)], fill=(150, 110, 96), width=6)
    d.line([(cx + 24, top + 60), (cx + 42, top + 88)], fill=(150, 110, 96), width=4)

def draw_aion(d, dd, cx, ground, t):
    top = ground - 320  # 2.6m
    dd.ellipse([cx - 86, top + 30, cx + 92, ground], fill=13.0)
    # gambe smoking + scarpe
    for s in (-1, 1):
        d.rounded_rectangle([cx + s * 30 - 20, ground - 108, cx + s * 30 + 20, ground - 14], 16, fill=(18, 20, 38))
        d.ellipse([cx + s * 30 - 26, ground - 26, cx + s * 30 + 34, ground - 2], fill=(10, 10, 18))
    # braccia: sx giu', dx alzato artiglio
    d.line([(cx - 52, top + 168), (cx - 88, top + 252)], fill=(22, 24, 44), width=34)
    d.ellipse([cx - 106, top + 238, cx - 66, top + 282], fill=(96, 170, 190))
    lift = 14 * math.sin(t * 5.2)
    d.line([(cx + 52, top + 164), (cx + 96, top + 92 - lift)], fill=(22, 24, 44), width=34)
    hx, hy = cx + 100, top + 86 - lift
    d.ellipse([hx - 24, hy - 24, hx + 24, hy + 24], fill=(96, 170, 190))
    for k in range(3):
        d.polygon([(hx + 8 + k * 9, hy - 18), (hx + 22 + k * 10, hy - 44), (hx + 20 + k * 9, hy - 12)], fill=(240, 245, 245))
    # torso smoking, camicia, cravatta oro gazzelle (punti)
    d.ellipse([cx - 66, top + 128, cx + 66, ground - 72], fill=(20, 22, 42))
    d.polygon([(cx - 30, top + 140), (cx + 30, top + 140), (cx, ground - 96)], fill=(246, 244, 238))
    d.polygon([(cx - 11, top + 146), (cx + 11, top + 146), (cx + 7, ground - 112), (cx, ground - 92), (cx - 7, ground - 112)], fill=(245, 180, 40))
    for i in range(4):
        y = top + 168 + i * 26
        d.ellipse([cx - 4, y, cx + 4, y + 9], fill=(120, 76, 20))
    d.line([(cx - 30, top + 140), (cx - 52, top + 220)], fill=(245, 190, 60), width=5)
    d.line([(cx + 30, top + 140), (cx + 52, top + 220)], fill=(245, 190, 60), width=5)
    # criniera dorata a ciocche
    hx0, hy0 = cx, top + 72
    for k in range(16):
        a = k / 16 * 2 * math.pi
        x1, y1 = hx0 + 58 * math.cos(a), hy0 + 62 * math.sin(a)
        x2, y2 = hx0 + 104 * math.cos(a + .18), hy0 + 110 * math.sin(a + .18) + 14
        d.polygon([(hx0 + 40 * math.cos(a - .2), hy0 + 44 * math.sin(a - .2)), (x2, y2),
                   (hx0 + 40 * math.cos(a + .2), hy0 + 44 * math.sin(a + .2))],
                  fill=(232, 164, 36) if k % 2 else (250, 196, 64))
    # testa squalo turchese/grigio-blu, muso verso rivale, pinna
    d.polygon([(hx0 - 18, hy0 - 58), (hx0 + 16, hy0 - 104), (hx0 + 30, hy0 - 52)], fill=(70, 140, 165))
    d.ellipse([hx0 - 58, hy0 - 60, hx0 + 66, hy0 + 62], fill=(96, 170, 190))
    d.ellipse([hx0 + 18, hy0 - 26, hx0 + 88, hy0 + 34], fill=(110, 184, 200))
    d.ellipse([hx0 - 6, hy0 + 18, hx0 + 74, hy0 + 58], fill=(225, 240, 240))
    # brow a V + occhio
    d.line([(hx0 + 2, hy0 - 34), (hx0 + 40, hy0 - 18)], fill=(30, 60, 80), width=9)
    d.ellipse([hx0 + 18, hy0 - 20, hx0 + 42, hy0 + 2], fill=(255, 255, 255))
    d.ellipse([hx0 + 27, hy0 - 14, hx0 + 39, hy0 - 2], fill=(16, 24, 40))
    # grin denti: esattamente 1 dente oro
    d.arc([hx0 + 6, hy0 + 2, hx0 + 84, hy0 + 56], 8, 120, fill=(40, 70, 90), width=6)
    for k in range(6):
        x = hx0 + 22 + k * 10; y = hy0 + 34 - abs(k - 2.5) * 3
        d.polygon([(x, y), (x + 5, y + 15), (x + 10, y)], fill=(255, 196, 40) if k == 3 else (250, 250, 246))

def metrics(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    g = a.mean(2)
    detail = float((np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(detail, 4),
            "contrasto": round(float(g.std()), 4)}

def to_img(a): return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))

# frame centrale prima/dopo
base, depth = scene(1.0)
fog, tmean, cover = volumetric_fog(base, depth, t=1.0)
# grade leggero 64-strati spirit: micro-contrasto locale via unsharp semplice
blur = np.asarray(to_img(fog).resize((135, 240)).resize((W, H))).astype(np.float32) / 255
fog_g = np.clip(fog + (fog - blur) * 0.55, 0, 1)

font = ImageFont.load_default(size=30)
sheet = Image.new("RGB", (W * 2 + 24, H + 64), (14, 12, 28))
sheet.paste(to_img(base), (0, 64)); sheet.paste(to_img(fog_g), (W + 24, 64))
sd = ImageDraw.Draw(sheet)
sd.text((18, 16), "PRIMA: senza volume", fill=(255, 220, 120), font=font)
sd.text((W + 42, 16), "DOPO: volumetric fog", fill=(140, 240, 220), font=font)
sheet.save(f"{OUT}/prima-dopo.png")

# video 16 frame nativi 8fps = 2s (VM contesa), output 24fps duplicazione dichiarata
frames, prev, motions, frozen = [], None, [], 0
for i in range(16):
    t = i / 8.0
    b, dep = scene(t)
    f, _, _ = volumetric_fog(b, dep, t=t)
    bl = np.asarray(to_img(f).resize((135, 240)).resize((W, H))).astype(np.float32) / 255
    f = np.clip(f + (f - bl) * 0.55, 0, 1)
    frames.append(f)
    if prev is not None:
        m = float(np.abs(f - prev).mean() * 255); motions.append(m)
        if m < 0.05: frozen += 1
    prev = f
    to_img(f).save(f"{OUT}/frames/f{i:02d}.png")
contact = Image.new("RGB", (270 * 3 + 16, 480 * 2 + 8), (14, 12, 28))
for j, idx in enumerate([0, 3, 6, 9, 12, 15]):
    contact.paste(to_img(frames[idx]).resize((270, 480)), ((j % 3) * 278, (j // 3) * 488))
contact.save(f"{OUT}/contact.png")
subprocess.run(["ffmpeg", "-y", "-framerate", "8", "-i", f"{OUT}/frames/f%02d.png",
                "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-crf", "19",
                f"{OUT}/proof-2s.mp4"], check=True, capture_output=True)
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-show_entries", "stream=width,height,r_frame_rate,nb_frames",
                        "-of", "json", f"{OUT}/proof-2s.mp4"], capture_output=True, text=True)
mb, mf = metrics(base), metrics(fog_g)
bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
gate = {
    "prima": mb, "dopo": mf, "benchmark_mecha_cat": bench,
    "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
    "pass_pixel": {k: bool(mf[k] >= {"saturazione": .30, "dettaglio": .025, "contrasto": .14}[k]) for k in mf},
    "transmittanza_media": round(tmean, 4), "copertura_fog": round(cover, 4),
    "frame_nativi": "16 @8fps", "output": "540x960 24fps duplicazione dichiarata",
    "motion_media": round(float(np.mean(motions)), 3), "frozen": frozen,
    "scala_rivale_aion": round(517 / 320, 4),
    "invarianti": "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m solo occhio destro anatomico rosso, sinistro cicatrice; 1 megalodonte; niente testo in scena",
    "ffprobe": json.loads(probe.stdout),
    "monitor_film3d": "FAIL (plate stilizzata, niente sculpt/skinning/strand veri)",
}
json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
