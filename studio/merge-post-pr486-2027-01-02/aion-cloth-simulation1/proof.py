"""Proof ClothSimulation1: cravatta+criniera Aion e panno rivale con XPBD."""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cloth_simulation import ClothGrid

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, N = 540, 960, 12, 36
rng = np.random.default_rng(20270102)
stars = [(rng.uniform(0, W), rng.uniform(0, 420), rng.uniform(0.6, 2.2)) for _ in range(140)]
embers = [(rng.uniform(0, W), rng.uniform(300, H), rng.uniform(1, 3), rng.uniform(0.4, 1.4)) for _ in range(90)]


def lerp(a, b, t): return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def background(t):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img, "RGBA")
    for y in range(0, H, 4):
        d.rectangle([0, y, W, y + 4], fill=lerp((16, 10, 48), (74, 24, 84), y / H))
    for x, y, r in stars:
        tw = 0.55 + 0.45 * math.sin(t * 3 + x)
        d.ellipse([x - r, y - r, x + r, y + r], fill=(255, 244, 200, int(200 * tw)))
    # aurora
    for k in range(3):
        pts = [(x, 90 + k * 26 + 34 * math.sin(x / 90 + t * 1.4 + k)) for x in range(0, W + 20, 20)]
        d.line(pts, fill=(40, 230, 190, 60 - k * 14), width=16 - k * 4)
    d.ellipse([408, 52, 492, 136], fill=(245, 238, 210))  # luna
    d.ellipse([430, 74, 452, 96], fill=(214, 204, 178))
    # vulcani
    for cx, base, hgt in [(70, 700, 330), (470, 700, 380), (270, 690, 240)]:
        d.polygon([(cx - 150, base), (cx, base - hgt), (cx + 150, base)], fill=(38, 26, 58))
        pulse = 0.7 + 0.3 * math.sin(t * 5 + cx)
        d.polygon([(cx - 26, base - hgt + 34), (cx, base - hgt), (cx + 26, base - hgt + 34),
                   (cx + 8, base - hgt + 60), (cx - 8, base - hgt + 60)],
                  fill=(255, int(110 * pulse), 30))
        for s in (-1, 1):
            d.line([(cx + s * 6, base - hgt + 40), (cx + s * 44, base - 90)],
                   fill=(255, 90, 24, 190), width=5)
    # tribune + pubblico
    d.rectangle([0, 640, W, 716], fill=(30, 20, 54))
    for i in range(160):
        x = (i * 37) % W; y = 652 + (i * 23) % 52
        bob = 2.5 * math.sin(t * 6 + i * 1.7)
        col = [(150, 90, 200), (60, 190, 180), (230, 150, 60), (200, 80, 120)][i % 4]
        d.ellipse([x, y + bob, x + 9, y + 11 + bob], fill=col)
        d.ellipse([x + 2, y - 4 + bob, x + 7, y + 2 + bob], fill=lerp(col, (255, 255, 255), 0.35))
    # piattaforma + fossato
    d.ellipse([-90, 700, W + 90, 900], fill=(24, 120, 140))
    for i in range(26):
        x = (i * 61 + t * 40) % W; y = 742 + (i * 29) % 110
        d.line([(x, y), (x + 26, y)], fill=(140, 240, 235, 120), width=2)
    d.ellipse([36, 706, W - 36, 876], fill=(52, 44, 66))
    d.ellipse([36, 706, W - 36, 876], outline=(240, 180, 60), width=4)
    for i in range(14):  # crepe lava
        x = 70 + i * 30; y = 800 + (i * 17) % 46
        d.line([(x, y), (x + 16, y + 8), (x + 30, y + 2)], fill=(255, 100, 26, 200), width=3)
    # pinna megalodonte (esattamente 1)
    fx = 90 + 330 * (0.5 + 0.5 * math.sin(t * 0.9))
    d.polygon([(fx, 892), (fx + 26, 852), (fx + 44, 892)], fill=(70, 96, 120))
    d.line([(fx - 30, 894), (fx + 76, 894)], fill=(170, 245, 240, 160), width=3)
    return img


def draw_cloth(d, cloth, base, dark, spots=False):
    C, R = cloth.cols, cloth.rows
    P = cloth.pos.reshape(R, C, 3)
    for r in range(R - 1):
        for c in range(C - 1):
            quad = [P[r, c], P[r, c + 1], P[r + 1, c + 1], P[r + 1, c]]
            z = float(np.mean([q[2] for q in quad]))
            shade = max(0.45, min(1.25, 0.85 + z / 26.0))
            col = tuple(min(255, int(base[i] * shade)) for i in range(3))
            d.polygon([(q[0], q[1]) for q in quad], fill=col,
                      outline=tuple(int(dark[i] * shade) for i in range(3)))
            if spots and (r * 3 + c) % 4 == 0:
                cx, cy = float(np.mean([q[0] for q in quad])), float(np.mean([q[1] for q in quad]))
                d.ellipse([cx - 3, cy - 2, cx + 3, cy + 3], fill=(120, 70, 10))
    # bordo inferiore
    d.line([(P[-1, c][0], P[-1, c][1]) for c in range(C)], fill=dark, width=3)


def characters(d, t, ax, ay, lean, rx, ry, recoil):
    # ombre contatto
    d.ellipse([ax - 78, 806, ax + 78, 836], fill=(0, 0, 0, 110))
    d.ellipse([rx - 108, 812, rx + 108, 846], fill=(0, 0, 0, 120))
    # RIVALE (destra, 4.2m)
    d.ellipse([rx - 92, ry - 40, rx + 92, ry + 250], fill=(44, 38, 46))          # torso
    d.ellipse([rx - 58, ry + 30, rx + 58, ry + 190], fill=(196, 158, 116))       # petto tan
    for s in (-1, 1):  # braccia
        d.line([(rx + s * 78, ry + 30), (rx + s * 118, ry + 150 + recoil * 30)],
               fill=(44, 38, 46), width=44)
        d.ellipse([rx + s * 118 - 26, ry + 128 + recoil * 30, rx + s * 118 + 26, ry + 182 + recoil * 30],
                  fill=(60, 52, 58))
        d.line([(rx - 40, ry + 235), (rx - 52, 822)], fill=(44, 38, 46), width=40)
        d.line([(rx + 40, ry + 235), (rx + 52, 822)], fill=(44, 38, 46), width=40)
    d.ellipse([rx - 62, ry - 128, rx + 62, ry - 6], fill=(58, 50, 58))           # testa
    d.ellipse([rx - 44, ry - 84, rx + 44, ry - 18], fill=(120, 98, 88))          # muso
    d.arc([rx - 48, ry - 108, rx + 48, ry - 58], 180, 360, fill=(30, 26, 32), width=16)  # brow
    # occhio destro anatomico rosso = lato viewer-sinistro; sinistro cicatrice
    glow = 0.7 + 0.3 * math.sin(t * 7)
    d.ellipse([rx - 38, ry - 88, rx - 16, ry - 66], fill=(255, int(40 * glow), 30))
    d.ellipse([rx - 31, ry - 81, rx - 23, ry - 73], fill=(255, 220, 200))
    d.line([(rx + 18, ry - 92), (rx + 38, ry - 62)], fill=(210, 170, 150), width=5)  # cicatrice
    d.arc([rx - 30, ry - 52, rx + 30, ry - 14], 15, 165, fill=(40, 30, 30), width=6)  # bocca
    for s in (-1, 1):
        d.polygon([(rx + s * 24, ry - 30), (rx + s * 32, ry - 30), (rx + s * 28, ry - 12)],
                  fill=(245, 240, 220))
    # AION (sinistra, 2.6m) smoking
    d.line([(ax - 26, ay + 168), (ax - 36, 824)], fill=(18, 20, 38), width=30)
    d.line([(ax + 26, ay + 168), (ax + 38, 824)], fill=(18, 20, 38), width=30)
    d.polygon([(ax - 56, ay + 30), (ax + 56, ay + 30), (ax + 44, ay + 190), (ax - 44, ay + 190)],
              fill=(22, 24, 48))
    d.polygon([(ax - 56, ay + 30), (ax - 8, ay + 66), (ax - 20, ay + 190), (ax - 44, ay + 190)],
              fill=(34, 38, 72))
    d.line([(ax - 50, ay + 44), (ax - 92, ay + 130 - lean * 70)], fill=(22, 24, 48), width=26)
    d.line([(ax + 50, ay + 44), (ax + 88, ay + 96 - lean * 110)], fill=(22, 24, 48), width=26)
    d.ellipse([ax + 76, ay + 82 - lean * 110, ax + 102, ay + 110 - lean * 110], fill=(96, 140, 160))
    # testa squalo grigio-blu
    d.ellipse([ax - 52, ay - 96, ax + 56, ay + 34], fill=(96, 140, 160))
    d.polygon([(ax - 6, ay - 98), (ax + 22, ay - 140), (ax + 30, ay - 92)], fill=(80, 122, 142))  # pinna
    d.ellipse([ax - 40, ay - 30, ax + 52, ay + 34], fill=(150, 186, 196))         # muso
    roar = max(0.0, lean)
    d.pieslice([ax - 26, ay - 26, ax + 48, ay + 34 + roar * 26], 0, 180, fill=(120, 30, 40))
    for i in range(6):  # denti
        x = ax - 18 + i * 11
        d.polygon([(x, ay + 2), (x + 8, ay + 2), (x + 4, ay + 16)], fill=(250, 248, 235))
    d.rectangle([ax + 14, ay + 2, ax + 24, ay + 18], fill=(245, 190, 40))         # 1 dente oro
    for s, ex in [(-1, ax - 26), (1, ax + 26)]:                                   # occhi + brow V
        d.ellipse([ex - 9, ay - 66, ex + 9, ay - 46], fill=(20, 16, 24))
        d.ellipse([ex - 3, ay - 62, ex + 3, ay - 54], fill=(255, 255, 255))
        d.line([(ex - 14, ay - 78 + roar * 6), (ex + 12, ay - 68 - roar * 8)], fill=(30, 24, 20), width=7)


def simulate(cloth_on=True, only=None):
    tie = ClothGrid(5, 10, 11.0, (146, 486), bend_compliance=0.004)
    mane = [ClothGrid(2, 8, 13.0, (128 + i * 16, 400), bend_compliance=0.004) for i in range(6)]
    skirt = ClothGrid(8, 5, 15.0, (340, 634), bend_compliance=0.006)
    tie.pos[:, 2] = 62.0; tie.prev[:, 2] = 62.0      # davanti al torso
    skirt.pos[:, 2] = 92.0; skirt.prev[:, 2] = 92.0  # davanti al rivale
    for m in mane:
        m.pos[:, 2] = 34.0; m.prev[:, 2] = 34.0
    frames, stats = [], {"stretch_mean": [], "stretch_max": [], "pen": [], "tip": [], "kinetic": []}
    for f in range(N):
        t = f / FPS
        roar = math.exp(-((t - 1.25) ** 2) / 0.08)
        beat = math.exp(-((t - 2.05) ** 2) / 0.05)
        ax = 168 + 10 * math.sin(t * 2.2) + roar * 16
        ay = 452 - 8 * abs(math.sin(t * 3.1)) - roar * 10
        lean = roar
        rx = 392 + beat * 14 + 4 * math.sin(t * 1.8)
        ry = 438 - beat * 8
        # vento: base + ruggito verso destra + contraccolpo chest-beat
        wind = np.array([260 + 150 * math.sin(t * 2.6) + roar * 1500 - beat * 900,
                         -60 * math.sin(t * 3.4) - roar * 500, 300 * math.sin(t * 4.2)])
        gravity = np.array([0, 1500.0, 0])
        colliders = [(np.array([ax, ay + 110, 0.0]), 52.0),
                     (np.array([rx, ry + 110, 0.0]), 86.0)]
        # ancore
        neck = [(ax - 22 + c * 11, ay + 34, 62.0) for c in range(5)]
        tie.pin_row(0, neck)
        for i, m in enumerate(mane):
            ang = math.radians(200 - i * 32)
            px, py = ax + 50 * math.cos(ang), ay - 34 + 58 * math.sin(ang)
            m.pin_row(0, [(px, py, 34.0), (px + 12 * math.cos(ang + 1.2), py + 12 * math.sin(ang + 1.2), 34.0)])
        skirt.pin_row(0, [(rx - 52 + c * 15, ry + 196, 92.0) for c in range(8)])
        if cloth_on:
            sm, sx = tie.step(1 / FPS, gravity, wind, colliders[:1])
            for m in mane:
                a, b = m.step(1 / FPS, gravity, wind * 0.8, [(np.array([ax, ay - 30, 0.0]), 54.0)])
                sm, sx = max(sm, a), max(sx, b)
            a, b = skirt.step(1 / FPS, gravity, wind * 0.6, colliders[1:])
            sm, sx = max(sm, a), max(sx, b)
            pen = max(tie.penetration(colliders[:1]), skirt.penetration(colliders[1:]))
            tip = tie.pos.reshape(10, 5, 3)[-1, 2]
            stats["stretch_mean"].append(sm); stats["stretch_max"].append(sx)
            stats["pen"].append(pen); stats["tip"].append(float(tip[0] - ax))
            stats["kinetic"].append(tie.kinetic())
        if only is not None and f not in only:
            frames.append(None); continue
        img = background(t)
        d = ImageDraw.Draw(img, "RGBA")
        characters(d, t, ax, ay, lean, rx, ry, beat)
        if cloth_on:
            for m in mane:
                draw_cloth(d, m, (238, 178, 52), (150, 100, 20))
            draw_cloth(d, skirt, (96, 70, 52), (58, 42, 32))
            # nodo cravatta
            d.polygon([(ax - 13, ay + 28), (ax + 13, ay + 28), (ax + 7, ay + 52), (ax - 7, ay + 52)],
                      fill=(245, 190, 40), outline=(150, 100, 20))
            draw_cloth(d, tie, (248, 196, 48), (160, 108, 16), spots=True)
        else:
            # naive: criniera a casco rigido + cravatta rigida dritta
            d.arc([ax - 64, ay - 112, ax + 64, ay + 30], 150, 390, fill=(238, 178, 52), width=22)
            d.polygon([(ax - 13, ay + 28), (ax + 13, ay + 28), (ax + 9, ay + 140), (ax, ay + 158),
                       (ax - 9, ay + 140)], fill=(248, 196, 48), outline=(160, 108, 16))
            d.rectangle([rx - 56, ry + 196, rx + 56, ry + 252], fill=(96, 70, 52))
        for x, y, r, sp in embers:
            yy = (y - t * 60 * sp) % H
            d.ellipse([x, yy, x + r, yy + r], fill=(255, 160, 60, 170))
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=60, threshold=2))
        frames.append(img)
    return frames, stats


def pixel_metrics(frames):
    sat, det, con = [], [], []
    for im in frames[::4]:
        a = np.asarray(im).astype(float) / 255.0
        mx, mn = a.max(2), a.min(2)
        sat.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0))))
        g = a.mean(2)
        det.append(float(np.mean(np.abs(np.gradient(g, axis=0))) + np.mean(np.abs(np.gradient(g, axis=1)))) / 2)
        con.append(float(g.std()))
    return {"saturazione": round(float(np.mean(sat)), 4),
            "dettaglio": round(float(np.mean(det)), 4),
            "contrasto": round(float(np.mean(con)), 4)}


def main():
    frames, st = simulate(True)
    naive, _ = simulate(False, only={8,15,20,28})
    os.makedirs(os.path.join(HERE, "frames"), exist_ok=True)
    for i, im in enumerate(frames):
        im.save(os.path.join(HERE, "frames", f"f{i:03d}.png"))
    # prima/dopo + contact
    pd = Image.new("RGB", (W * 2 + 12, H), (10, 8, 24))
    pd.paste(naive[15], (0, 0)); pd.paste(frames[15], (W + 12, 0))
    dd = ImageDraw.Draw(pd)
    dd.rectangle([8, 8, 150, 40], fill=(0, 0, 0)); dd.text((16, 16), "PRIMA rigido", fill=(255, 255, 255))
    dd.rectangle([W + 20, 8, W + 190, 40], fill=(0, 0, 0)); dd.text((W + 28, 16), "DOPO cloth XPBD", fill=(255, 220, 120))
    pd.save(os.path.join(HERE, "prima-dopo.png"))
    contact = Image.new("RGB", (W * 3 // 2, H), (10, 8, 24))
    for k, idx in enumerate([4, 15, 25, 33]):
        contact.paste(frames[idx].resize((W // 2, H // 2)), ((k % 2) * W // 2 + (W // 4 if k > 1 else 0), (k // 2) * H // 2))
    contact.save(os.path.join(HERE, "contact.png"))
    # audio synth: vento + ruggito + thump
    sr, dur = 44100, N / FPS
    tt = np.arange(int(sr * dur)) / sr
    noise = rng.standard_normal(len(tt))
    kern = np.ones(400) / 400
    wind_a = np.convolve(noise, kern, mode="same") * 2.2
    roar_env = np.exp(-((tt - 1.25) ** 2) / 0.06)
    roar_a = (np.sin(2 * np.pi * (85 + 40 * np.sin(2 * np.pi * 9 * tt)) * tt) * 0.8
              + np.convolve(noise, np.ones(60) / 60, mode="same")) * roar_env
    thump = np.sin(2 * np.pi * 55 * tt) * np.exp(-((tt - 2.05) ** 2) / 0.01) * 1.2
    audio = wind_a * 0.25 + roar_a * 0.9 + thump
    audio = audio / np.max(np.abs(audio)) * 0.8
    wav = os.path.join(HERE, "audio.wav")
    import wave
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    out = os.path.join(HERE, "proof-3s.mp4")
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames", "f%03d.png"),
                    "-i", wav, "-vf", "fps=24", "-af", "loudnorm=I=-14:TP=-1.5",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-shortest", out],
                   check=True, capture_output=True)
    # motion / frozen
    diffs = [float(np.mean(np.abs(np.asarray(frames[i]).astype(float) -
                                   np.asarray(frames[i - 1]).astype(float)))) for i in range(1, N)]
    pm, pm_naive = pixel_metrics(frames), pixel_metrics([naive[i] for i in (8,15,20,28)])
    tip = np.array(st["tip"])
    gate = {
        "cloth": "XPBD griglia strutturale+shear+bending, substep 3, iterazioni 34 passate sequenziali",
        "particelle": {"cravatta": 50, "criniera_6_ciocche": 96, "panno_rivale": 40},
        "stretch_medio_max": round(max(st["stretch_mean"]), 4),
        "stretch_picco": round(max(st["stretch_max"]), 4),
        "penetrazione_corpo_px_max": round(max(st["pen"]), 2),
        "oscillazione_punta_cravatta_px": round(float(tip.max() - tip.min()), 1),
        "oscillazione_naive_px": 0.0,
        "pixel_dopo": pm, "pixel_prima": pm_naive,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "motion_medio": round(float(np.mean(diffs)), 3),
        "frozen": int(sum(1 for x in diffs if x < 0.05)),
        "frame_nativi": N, "fps_nativi": FPS, "output": "540x960 24fps duplicazione dichiarata",
        "audio": "synth vento/ruggito/thump loudnorm -14 LUFS",
        "gate_cloth": "PASS" if max(st["stretch_mean"]) < 0.05 and max(st["pen"]) < 2.0
                      and float(tip.max() - tip.min()) > 25 else "FAIL",
        "monitor_film3d": "FAIL forme/acting primitivi, cloth vero ma plate stilizzata",
    }
    with open(os.path.join(HERE, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
