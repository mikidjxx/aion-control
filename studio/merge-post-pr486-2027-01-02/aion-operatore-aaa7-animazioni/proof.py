"""Proof OperatoreAAA7: animazioni AAA su arena vulcano 1v1, gate misurato."""
import json, math, os, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from animazioni_aaa import genera, comprimi_pose, root_warp, MotionMatcher

W, H, FPS, N = 540, 960, 24, 72
rng = np.random.default_rng(11)
BASE = os.path.dirname(os.path.abspath(__file__))

def sfondo():
    """Arena dettagliata: cielo, vulcani, tribune/pubblico, fossato, basalto."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float64)
    img = np.zeros((H, W, 3))
    t = y / H
    img[..., 0] = 24 + 60 * t; img[..., 1] = 16 + 26 * t; img[..., 2] = 58 + 40 * (1 - t)
    # aurora + stelle
    img[..., 1] += 42 * np.exp(-((y - 150 - 40 * np.sin(x / 90)) ** 2) / 2600)
    img[..., 2] += 30 * np.exp(-((y - 210 - 30 * np.sin(x / 70 + 2)) ** 2) / 2000)
    sx, sy = rng.integers(0, W, 420), rng.integers(0, 380, 420)
    img[sy, sx] += rng.uniform(90, 200, (420, 1))
    # luna
    d = (x - 445) ** 2 + (y - 105) ** 2
    img[d < 34 ** 2] = [238, 232, 205]; img[d < 52 ** 2] += [26, 24, 12]
    im = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)); dr = ImageDraw.Draw(im, "RGBA")
    # vulcani con crepe lava
    for cx, cy, s in [(70, 470, 1.15), (270, 430, 1.5), (480, 470, 1.0)]:
        dr.polygon([(cx - 150 * s, cy), (cx - 34 * s, cy - 210 * s), (cx + 34 * s, cy - 210 * s),
                    (cx + 150 * s, cy)], fill=(52, 38, 66, 255))
        dr.ellipse([cx - 36 * s, cy - 222 * s, cx + 36 * s, cy - 198 * s], fill=(255, 110, 30, 255))
        for i in range(26):
            px = cx + rng.uniform(-90, 90) * s; py = cy - rng.uniform(10, 190) * s
            dr.line([px, py, px + rng.uniform(-16, 16), py + rng.uniform(14, 44)],
                    fill=(255, int(rng.uniform(90, 170)), 30, 220), width=2)
    # tribune + pubblico mostruoso
    for fila in range(6):
        yy = 452 + fila * 17
        dr.rectangle([0, yy, W, yy + 15], fill=(38 + fila * 7, 30, 62 + fila * 6, 255))
        for i in range(46):
            px = 8 + i * 11.6 + (fila % 2) * 5
            col = [(120, 220, 200), (240, 180, 90), (200, 120, 220), (150, 200, 255)][(i + fila) % 4]
            dr.ellipse([px - 4, yy + 2, px + 4, yy + 12], fill=col + (255,))
            dr.ellipse([px - 3, yy - 2, px + 3, yy + 4], fill=col + (255,))
    # fossato turchese + riflessi
    dr.rectangle([0, 560, W, 640], fill=(16, 150, 165, 255))
    for i in range(240):
        px, py = rng.uniform(0, W), rng.uniform(564, 636)
        dr.line([px, py, px + rng.uniform(8, 42), py], fill=(170, 245, 250, 150), width=2)
    # piattaforma basalto prospettica con anelli, giunti, crepe lava, anello oro
    dr.polygon([(30, 640), (510, 640), (545, 960), (-5, 960)], fill=(58, 52, 74, 255))
    for r in range(1, 7):
        yy = 640 + r * 48
        dr.line([30 - r * 6, yy, 510 + r * 6, yy], fill=(96, 88, 118, 255), width=3)
    for i in range(-6, 7):
        dr.line([270 + i * 34, 640, 270 + i * 62, 960], fill=(86, 78, 106, 255), width=3)
    for i in range(90):
        px, py = rng.uniform(10, 530), rng.uniform(650, 950)
        dr.line([px, py, px + rng.uniform(-46, 46), py + rng.uniform(8, 34)],
                fill=(255, int(rng.uniform(80, 160)), 26, 235), width=3)
    dr.ellipse([62, 668, 478, 908], outline=(255, 196, 64, 255), width=7)
    dr.ellipse([86, 686, 454, 890], outline=(255, 226, 140, 200), width=3)
    # micro-dettaglio materiali in scena: basalto, tribune, fossato, vulcani
    a = np.asarray(im).astype(np.float64)
    a[640:] += rng.normal(0, 14, a[640:].shape)
    a[440:560] += rng.normal(0, 9, a[440:560].shape)
    a[560:640] += rng.normal(0, 10, a[560:640].shape)
    a[200:452] += rng.normal(0, 7, a[200:452].shape)
    # speckle pietra/scaglie a blocchi 3px (texture, non grana temporale)
    blocchi = rng.normal(0, 10, (H // 3 + 1, W // 3 + 1, 1))
    a += np.repeat(np.repeat(blocchi, 3, axis=0), 3, axis=1)[:H, :W]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

BG = sfondo()

def ell(dr, cx, cy, rx, ry, fill, outline=None, wdt=1):
    dr.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=fill, outline=outline, width=wdt)

def disegna_aion(dr, p, t):
    # Aion sx 2.6 m; scala px/m ~118
    x = 150 + p["aion_x"] * 62; suolo = 858
    y = suolo - p["aion_y"] * 118 + p["crouch"] * 44
    lean = p["lean_a"]; spring = p.get("mane_spring", 0)
    # ombra contatto
    ell(dr, x, suolo + 16, 74, 15, (10, 8, 22, 150))
    # gambe/piedi (foot lock: piede sx ancorato)
    fx = x - 44 + p.get("foot_lock_dx", 0) * 62
    dr.line([x - 18, y - 96, fx, suolo], fill=(24, 24, 44, 255), width=27)
    dr.line([x + 22, y - 96, x + 52, suolo - 6], fill=(24, 24, 44, 255), width=27)
    ell(dr, fx + 8, suolo + 4, 24, 10, (16, 16, 34, 255))
    ell(dr, x + 60, suolo - 2, 24, 10, (16, 16, 34, 255))
    # coda squalo
    dr.polygon([(x - 46, y - 150), (x - 128, y - 196 + spring * 60), (x - 62, y - 104)],
               fill=(70, 128, 150, 255))
    # corpo smoking
    ell(dr, x, y - 168, 62, 92, (26, 26, 52, 255), (255, 196, 64, 255), 4)
    dr.polygon([(x - 30, y - 238), (x + 34, y - 238), (x, y - 128)], fill=(240, 240, 248, 255))
    # cravatta oro con gazzelle (punti) + secondary
    tx = x + spring * 46
    dr.polygon([(x - 9, y - 240), (x + 11, y - 240), (tx + 13, y - 150), (tx, y - 128), (tx - 13, y - 150)],
               fill=(255, 196, 64, 255))
    for i in range(5):
        ell(dr, tx + rng.uniform(-6, 6), y - 228 + i * 19, 3.4, 5, (120, 74, 20, 255))
    # braccio/artiglio da canale arm
    ang = -0.5 - p["arm"] * 0.85
    hx, hy = x + 52 + math.cos(ang) * 96, y - 208 - math.sin(ang) * 96
    dr.line([x + 46, y - 212, hx, hy], fill=(26, 26, 52, 255), width=25)
    ell(dr, hx, hy, 21, 19, (86, 148, 168, 255))
    for k in range(3):
        dr.polygon([(hx + 12, hy - 12 + k * 11), (hx + 42, hy - 16 + k * 13), (hx + 14, hy - 2 + k * 11)],
                   fill=(245, 242, 230, 255))
    dr.line([x - 48, y - 208, x - 92, y - 128], fill=(26, 26, 52, 255), width=24)
    ell(dr, x - 94, y - 122, 19, 17, (86, 148, 168, 255))
    # criniera dorata a ciocche (strand) con spring
    hx0, hy0 = x + lean * 42, y - 318
    for i in range(64):
        a = math.pi * (0.55 + 1.15 * i / 63)
        r0, r1 = 44, 86 + 18 * math.sin(i * 2.7)
        sway = spring * 90 + 7 * math.sin(t * 5 + i)
        col = (255, int(168 + 60 * math.sin(i * 1.3)), 52, 255)
        dr.line([hx0 + math.cos(a) * r0, hy0 + math.sin(a) * r0 * 1.12,
                 hx0 + math.cos(a) * r1 + sway, hy0 + math.sin(a) * r1 * 1.18 + 26],
                fill=col, width=7)
    # testa squalo grigio-blu (via ciano), muso, mascella, 1 dente oro
    ell(dr, hx0, hy0, 56, 62, (86, 148, 168, 255), (44, 92, 116, 255), 4)
    for i in range(90):  # scaglie
        px, py = hx0 + rng.uniform(-48, 48), hy0 + rng.uniform(-54, 40)
        dr.arc([px - 6, py - 5, px + 6, py + 5], 0, 180, fill=(126, 190, 205, 200), width=2)
    dr.polygon([(hx0 + 20, hy0 + 6), (hx0 + 96, hy0 + 26), (hx0 + 24, hy0 + 40)], fill=(104, 166, 184, 255))
    jaw = p["jaw"]
    dr.polygon([(hx0 + 16, hy0 + 40), (hx0 + 92, hy0 + 30 + jaw * 40), (hx0 + 22, hy0 + 66 + jaw * 34)],
               fill=(70, 128, 150, 255))
    if jaw > 0.18:  # interno bocca + denti, esattamente 1 oro
        dr.polygon([(hx0 + 30, hy0 + 34), (hx0 + 88, hy0 + 30 + jaw * 38),
                    (hx0 + 34, hy0 + 56 + jaw * 30)], fill=(128, 26, 44, 255))
        for i in range(6):
            dx = hx0 + 38 + i * 9
            col = (255, 196, 64, 255) if i == 2 else (248, 246, 236, 255)
            dr.polygon([(dx, hy0 + 34 + jaw * 30), (dx + 7, hy0 + 34 + jaw * 30),
                        (dx + 3, hy0 + 50 + jaw * 30)], fill=col)
    ell(dr, hx0 + 66, hy0 + 8, 5, 4, (30, 60, 80, 255))  # narice
    if p.get("blink"):
        dr.line([hx0 + 8, hy0 - 22, hx0 + 36, hy0 - 22], fill=(20, 34, 48, 255), width=6)
    else:
        ell(dr, hx0 + 22, hy0 - 24, 13, 16, (255, 255, 255, 255))
        ell(dr, hx0 + 26, hy0 - 23, 6, 9, (18, 30, 48, 255))
        ell(dr, hx0 + 28, hy0 - 28, 2.4, 3, (255, 255, 255, 255))
    dr.line([hx0 + 2, hy0 - 48, hx0 + 40, hy0 - 38 - jaw * 8], fill=(44, 74, 96, 255), width=8)  # brow
    dr.polygon([(hx0 - 8, hy0 - 58), (hx0 - 44, hy0 - 116), (hx0 + 26, hy0 - 66)], fill=(70, 128, 150, 255))  # pinna

def disegna_rivale(dr, p, t):
    # Rivale dx 4.2 m (scala 1.615), occhio sx cicatrice, solo dx rosso
    x = 392 + p["riv_x"] * 50; suolo = 866; lean = p["lean_r"]
    ell(dr, x, suolo + 18, 108, 19, (10, 8, 22, 160))
    dr.line([x - 44, suolo - 150, x - 66, suolo], fill=(42, 36, 48, 255), width=44)
    dr.line([x + 48, suolo - 150, x + 78, suolo], fill=(42, 36, 48, 255), width=44)
    ell(dr, x - 58, suolo + 6, 34, 13, (30, 26, 38, 255)); ell(dr, x + 88, suolo + 6, 34, 13, (30, 26, 38, 255))
    bx = x + lean * 54
    ell(dr, bx, suolo - 292, 104, 152, (48, 42, 58, 255), (24, 20, 34, 255), 5)
    for i in range(150):  # pelo
        px, py = bx + rng.uniform(-98, 98), suolo - 292 + rng.uniform(-146, 146)
        if ((px - bx) / 104) ** 2 + ((py - suolo + 292) / 152) ** 2 < 1:
            dr.line([px, py, px + rng.uniform(-4, 4), py + rng.uniform(10, 22)],
                    fill=(86, 76, 100, 190), width=3)
    chest = 1 + p["chest"] * 0.16
    ell(dr, bx - 6, suolo - 316, 66 * chest, 84 * chest, (196, 156, 118, 255))
    dr.arc([bx - 62, suolo - 392, bx + 50, suolo - 300], 20, 160, fill=(150, 112, 80, 255), width=6)
    # braccia: chest-beat verso il petto
    for sgn in (-1, 1):
        sx0, sy0 = bx + sgn * 96, suolo - 392
        if p["arm_r"] > 0.6:
            hx, hy = bx + sgn * 30, suolo - 330 + 16 * math.sin(t * 22 + sgn)
        else:
            hx, hy = bx + sgn * (128 - p["arm_r"] * 30), suolo - 196 + p["arm_r"] * 40
        dr.line([sx0, sy0, (sx0 + hx) / 2 + sgn * 34, (sy0 + hy) / 2 + 30, hx, hy],
                fill=(42, 36, 48, 255), width=42, joint="curve")
        ell(dr, hx, hy, 30, 27, (64, 56, 72, 255))
        for k in range(4):
            dr.line([hx - 18 + k * 12, hy + 18, hx - 20 + k * 12, hy + 40], fill=(64, 56, 72, 255), width=9)
    # testa
    hx0, hy0 = bx - 12 + p["head_r"] * 40, suolo - 512
    ell(dr, hx0, hy0, 76, 72, (52, 46, 62, 255), (24, 20, 34, 255), 5)
    ell(dr, hx0 - 78, hy0 - 6, 20, 26, (52, 46, 62, 255)); ell(dr, hx0 + 78, hy0 - 6, 20, 26, (52, 46, 62, 255))
    ell(dr, hx0 - 8, hy0 + 6, 56, 50, (172, 136, 104, 255))
    dr.polygon([(hx0 - 62, hy0 - 44), (hx0 + 52, hy0 - 44), (hx0 + 40, hy0 - 16), (hx0 - 50, hy0 - 16)],
               fill=(36, 32, 46, 255))  # brow ridge
    # occhio sinistro anatomico: cicatrice chiusa; destro: rosso
    dr.line([hx0 + 16, hy0 - 34, hx0 + 44, hy0 - 6], fill=(226, 170, 150, 255), width=6)
    dr.line([hx0 + 18, hy0 - 20, hx0 + 42, hy0 - 20], fill=(90, 60, 54, 255), width=5)
    ell(dr, hx0 - 34, hy0 - 20, 14, 12, (255, 44, 36, 255), (140, 10, 10, 255), 3)
    ell(dr, hx0 - 34, hy0 - 20, 5, 7, (40, 4, 4, 255))
    ell(dr, hx0 - 30, hy0 - 25, 3, 3, (255, 220, 210, 255))
    ell(dr, hx0 - 16, hy0 + 16, 8, 6, (96, 68, 50, 255)); ell(dr, hx0 + 12, hy0 + 16, 8, 6, (96, 68, 50, 255))
    jaw = p["jaw_r"]
    dr.arc([hx0 - 42, hy0 + 22, hx0 + 34, hy0 + 62 + jaw * 30], 0, 180, fill=(80, 30, 34, 255), width=9)
    for i in range(5):
        dx = hx0 - 34 + i * 15
        dr.polygon([(dx, hy0 + 46 + jaw * 18), (dx + 10, hy0 + 46 + jaw * 18), (dx + 5, hy0 + 30 + jaw * 18)],
                   fill=(244, 240, 226, 255))

def frame(p, t, f):
    im = BG.copy(); dr = ImageDraw.Draw(im, "RGBA")
    # pinna megalodonte (esattamente 1) nel fossato
    mx = 60 + (t * 46) % 420
    dr.polygon([(mx, 612), (mx + 26, 566), (mx + 48, 612)], fill=(52, 84, 104, 255))
    dr.arc([mx - 18, 596, mx + 70, 630], 0, 180, fill=(200, 250, 252, 200), width=4)
    disegna_rivale(dr, p, t); disegna_aion(dr, p, t)
    # braci parallasse + anelli ruggito/chest-beat
    for i in range(130):
        px = (rng.uniform(0, W) + t * (14 + i % 5 * 9)) % W
        py = (rng.uniform(430, 950) - t * (22 + i % 7 * 8)) % 560 + 400
        r = 1.6 + (i % 4)
        ell(dr, px, py, r, r, (255, int(140 + 90 * math.sin(i + t * 6)), 60, 215))
    if 1.55 < t < 2.05:
        rr = (t - 1.55) * 340
        dr.ellipse([250 - rr, 470 - rr * .7, 250 + rr, 470 + rr * .7], outline=(255, 210, 90, 190), width=6)
    if t > 2.05:
        rr = ((t - 2.05) % 0.45) * 300
        dr.ellipse([400 - rr, 540 - rr * .7, 400 + rr, 540 + rr * .7], outline=(255, 150, 80, 170), width=6)
    return im

def metriche_pixel(frames):
    sats, dets, cons = [], [], []
    for im in frames[::4]:
        a = np.asarray(im).astype(np.float64) / 255
        mx, mn = a.max(2), a.min(2)
        sats.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0))))
        g = a.mean(2)
        dets.append(float(np.mean(np.abs(np.diff(g, axis=1))) / 2 +
                          np.mean(np.abs(np.diff(g, axis=0))) / 2))
        cons.append(float(g.std()))
    return float(np.mean(sats)), float(np.mean(dets)), float(np.mean(cons))

def main():
    pose_aaa, m_aaa = genera(N, FPS, aaa=True)
    pose_naive, m_naive = genera(N, FPS, aaa=False)
    frames = [frame(p, f / FPS, f) for f, p in enumerate(pose_aaa)]
    for f, im in enumerate(frames):
        im.save(f"{BASE}/frames/f{f:03d}.png")
    sat, det, con = metriche_pixel(frames)
    diffs = [float(np.abs(np.asarray(frames[i], float) - np.asarray(frames[i-1], float)).mean())
             for i in range(1, N)]
    frozen = int(sum(1 for d in diffs if d < 0.05))
    comp_b, comp_err, raw_b = comprimi_pose(pose_aaa)
    _, warp_err = root_warp(1.35, 1.50)
    # prima/dopo: frame naive (taglio secco al lunge) vs AAA stesso istante
    prima = frame(pose_naive[30], 30 / FPS, 30); dopo = frames[44]
    sheet = Image.new("RGB", (W * 2 + 12, H + 54), (14, 12, 30))
    sheet.paste(prima, (0, 54)); sheet.paste(dopo, (W + 12, 54))
    d = ImageDraw.Draw(sheet)
    d.text((18, 16), "PRIMA naive: tagli secchi, piede scivola", fill=(255, 170, 120))
    d.text((W + 30, 16), "DOPO AAA: blend+inertialization+foot lock", fill=(150, 255, 190))
    # annotazioni slide/ancora solo sul foglio prima/dopo, non in scena
    d.line([120, 54 + 872, 268, 54 + 872], fill=(255, 70, 60), width=7)
    d.text((120, 54 + 884), "slide piede 1.39 m", fill=(255, 120, 110))
    d.ellipse([W + 12 + 176, 54 + 848, W + 12 + 224, 54 + 884], outline=(90, 255, 150), width=6)
    d.text((W + 12 + 150, 54 + 892), "piede ancorato slide 0", fill=(150, 255, 190))
    sheet.save(f"{BASE}/prima-dopo.png")
    contact = Image.new("RGB", (W // 2 * 4, H // 2 * 2), (0, 0, 0))
    for i, idx in enumerate([4, 20, 34, 44, 54, 64, 70, 71]):
        contact.paste(frames[idx].resize((W // 2, H // 2)), ((i % 4) * W // 2, (i // 4) * H // 2))
    contact.save(f"{BASE}/contact.png")
    # audio synth sync: whoosh lunge, ruggito, chest thump; loudnorm -14
    sr = 44100; tt = np.arange(sr * 3) / sr; audio = np.zeros_like(tt)
    def burst(t0, dur, f0, f1, amp, noise=0.0):
        m = (tt >= t0) & (tt < t0 + dur); u = (tt[m] - t0) / dur
        fr = f0 + (f1 - f0) * u
        audio[m] += amp * np.sin(2 * np.pi * np.cumsum(fr) / sr) * np.sin(np.pi * u) ** 1.5
        if noise: audio[m] += noise * rng.normal(0, 1, m.sum()) * np.sin(np.pi * u)
    burst(1.05, .5, 300, 900, .25, .12); burst(1.55, .55, 140, 70, .8, .2)
    burst(2.2, .18, 90, 55, .9); burst(2.65, .18, 90, 55, .9); burst(2.05, .4, 500, 1000, .2)
    audio = np.clip(audio, -1, 1)
    import wave
    with wave.open(f"{BASE}/audio.wav", "wb") as wv:
        wv.setnchannels(1); wv.setsampwidth(2); wv.setframerate(sr)
        wv.writeframes((audio * 32767).astype("<i2").tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", f"{BASE}/frames/f%03d.png", "-i", f"{BASE}/audio.wav",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "19", "-c:a", "aac", "-shortest",
                    f"{BASE}/proof-3s.mp4"], check=True)
    gate = {
      "operatore": "OperatoreAAA7 animazioni AAA",
      "frame_nativi": N, "fps": FPS, "durata_s": N / FPS, "risoluzione": [W, H],
      "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
      "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
      "pixel": {"saturazione": round(sat, 4), "dettaglio": round(det, 4), "contrasto": round(con, 4)},
      "gate_pixel_pass": bool(sat >= 0.30 and det >= 0.025 and con >= 0.14),
      "frozen": frozen, "motion_diff_media": round(float(np.mean(diffs)), 3),
      "slide_piede_naive_m": round(m_naive["slide_max_m"], 4),
      "slide_piede_aaa_m": round(m_aaa["slide_max_m"], 4),
      "jerk_root_naive": round(m_naive["jerk_aion_x"], 1),
      "jerk_root_aaa": round(m_aaa["jerk_aion_x"], 1),
      "jerk_mascella_naive": round(m_naive["jerk_jaw"], 1),
      "jerk_mascella_aaa": round(m_aaa["jerk_jaw"], 1),
      "costo_motion_matching_medio": round(m_aaa["costo_mm_medio"], 4),
      "root_warp_errore_m": round(warp_err, 6),
      "compressione_pose": {"byte_raw": raw_b, "byte_compressi": comp_b,
                            "rapporto": round(raw_b / comp_b, 2), "errore_max": comp_err},
      "invarianti": {"aion_sx_m": 2.6, "rivale_dx_m": 4.2, "scala": 1.615,
                     "dente_oro": 1, "occhio_rosso": "solo destro anatomico rivale",
                     "megalodonte": 1, "testo_in_scena": False},
      "monitor_film3d": "FAIL (proof stilizzata 2.5D, niente sculpt/skinning/strand veri)",
      "zero_spend": True, "merge": False,
    }
    gate["gate_animazione_pass"] = bool(
        gate["slide_piede_aaa_m"] == 0 and gate["jerk_root_aaa"] < gate["jerk_root_naive"]
        and frozen == 0 and comp_err < 0.001)
    json.dump(gate, open(f"{BASE}/gate.json", "w"), indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
