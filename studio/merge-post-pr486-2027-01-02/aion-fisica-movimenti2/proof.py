"""Proof FisicaMovimenti2: prima interpolazione lineare, dopo fisica vera."""
import json, math, os, struct, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from fisica_movimenti2 import FisicaAION, validazione_teoria

W, H, FPS, DUR = 540, 960, 24, 3.0
N = int(FPS * DUR)
SCALE = 78.0
GROUND = 770.0


def px(x, y):
    return (W / 2 + x * SCALE, GROUND - y * SCALE)


def background(d, t):
    for yy in range(0, H, 4):  # cielo viola notte
        k = yy / H
        d.rectangle([0, yy, W, yy + 4], fill=(int(24 + 40 * k), int(14 + 18 * k), int(62 + 30 * (1 - k))))
    # luna + aurora + stelle
    d.ellipse([408, 62, 492, 146], fill=(245, 238, 200))
    d.ellipse([392, 54, 468, 138], fill=(38, 24, 84))
    for i in range(70):
        x, y = (i * 137) % W, (i * 89) % 330
        d.ellipse([x, y, x + 3, y + 3], fill=(220, 225, 255))
    for i in range(26):
        x = i * 22
        y = 120 + 46 * math.sin(i * 0.55 + t * 1.6)
        d.ellipse([x, y, x + 60, y + 26], fill=(30, 190, 170))
    # vulcani + lava
    d.polygon([(-30, 620), (120, 380), (270, 620)], fill=(52, 34, 66))
    d.polygon([(300, 630), (440, 400), (580, 630)], fill=(46, 30, 60))
    for cx, cy in ((120, 392), (440, 412)):
        d.ellipse([cx - 26, cy - 8, cx + 26, cy + 10], fill=(255, 110, 30))
        for j in range(4):
            d.line([cx, cy, cx + (j - 1.5) * 26, cy + 90 + j * 22], fill=(255, 140, 36), width=5)
    # tribune pubblico mostruoso
    for row in range(3):
        for i in range(22):
            x, y = 8 + i * 25, 612 + row * 26 + (4 if (i + row) % 2 else -3)
            c = [(120, 90, 180), (70, 160, 150), (190, 110, 90), (90, 120, 210)][(i + row) % 4]
            d.ellipse([x, y, x + 17, y + 17], fill=c)
            d.ellipse([x + 4, y + 6, x + 7, y + 9], fill=(255, 240, 180))
            d.ellipse([x + 10, y + 6, x + 13, y + 9], fill=(255, 240, 180))
    # piattaforma + fossato turchese + 1 megalodonte
    d.rectangle([0, GROUND, W, H], fill=(44, 34, 58))
    d.rectangle([0, H - 92, W, H], fill=(16, 150, 160))
    for i in range(16):
        x = i * 36 + 10 * math.sin(t * 2 + i)
        d.arc([x, H - 84, x + 34, H - 58], 180, 360, fill=(120, 235, 230), width=3)
    fx = 120 + 190 * (0.5 + 0.5 * math.sin(t * 0.9))
    d.polygon([(fx, H - 66), (fx + 26, H - 118), (fx + 58, H - 66)], fill=(70, 95, 120))
    # crepe lava piattaforma
    for i in range(7):
        x0 = 30 + i * 74
        d.line([x0, GROUND + 16, x0 + 26, GROUND + 44, x0 + 8, GROUND + 70],
               fill=(255, 120, 32), width=4)
    for i in range(90):  # pietre/basalt texture piattaforma
        x, y = (i * 53) % W, GROUND + 8 + (i * 37) % 78
        d.ellipse([x, y, x + 16 + i % 14, y + 7], outline=(96, 80, 118), width=2)
    for i in range(120):  # speckle vulcani
        x, y = (i * 71) % W, 400 + (i * 43) % 220
        d.line([x, y, x + 9, y + 5], fill=(110, 84, 130), width=2)
    # braci
    for i in range(46):
        x = (i * 61 + t * (18 + i % 5 * 7)) % W
        y = H - ((i * 47 + t * 52) % 620)
        d.ellipse([x, y, x + 4, y + 4], fill=(255, 170, 60))


def draw_aion(d, pos, squash, mane, t, roar):
    x, y = px(*pos)
    sx, sy = squash
    hgt = 2.6 * SCALE * sy
    hip_y = GROUND - max(0.0, (pos[1] - 1.35)) * SCALE
    # gambe con piede piantato, ginocchio piega col crouch
    crouch = max(0.0, 1.35 - pos[1]) * SCALE
    for sgn in (-1, 1):
        foot = (x + sgn * 30, GROUND)
        knee = (x + sgn * 44, hip_y - hgt * 0.26 + crouch * 0.4)
        hip = (x + sgn * 18, hip_y - hgt * 0.44)
        d.line([hip, knee, foot], fill=(18, 18, 34), width=17)
        d.ellipse([foot[0] - 15, foot[1] - 9, foot[0] + 17, foot[1] + 3], fill=(10, 10, 22))
    # smoking
    tw, th = 92 * sx, hgt * 0.46
    top = hip_y - hgt * 0.44 - th
    d.rounded_rectangle([x - tw / 2, top, x + tw / 2, top + th], 26, fill=(16, 18, 40))
    d.polygon([(x - 20, top + 4), (x + 20, top + 4), (x, top + th * 0.62)], fill=(240, 238, 230))
    d.polygon([(x - 8, top + 6), (x + 8, top + 6), (x + 5, top + th * 0.55), (x - 5, top + th * 0.55)],
              fill=(235, 175, 40))  # cravatta oro
    # braccia: una alzata al ruggito
    raise_k = 1.0 if roar else 0.25
    for sgn in (-1, 1):
        sh = (x + sgn * tw / 2, top + 22)
        hand = (x + sgn * (tw / 2 + 34), top + 22 - (86 * raise_k if sgn > 0 else -38))
        d.line([sh, hand], fill=(16, 18, 40), width=16)
        d.ellipse([hand[0] - 13, hand[1] - 13, hand[0] + 13, hand[1] + 13], fill=(96, 128, 150))
        for c in range(3):
            d.line([hand, (hand[0] + sgn * (16 + c * 5), hand[1] - 12 + c * 10)],
                   fill=(240, 240, 230), width=4)
    # criniera fisica (catena) dietro la testa
    pts = [px(*m) for m in mane]
    for i, (mx, my) in enumerate(pts):
        r = 30 - i * 3
        d.ellipse([mx - r, my - r, mx + r, my + r], fill=(222, 158, 38))
    for i, (mx, my) in enumerate(pts):  # ciocche
        for k in range(3):
            d.line([mx, my, mx - 26 - k * 7, my + 20 + k * 9 - i * 2], fill=(176, 116, 26), width=4)
    # testa squalo grigio-blu (via ciano)
    hy = top - hgt * 0.16
    d.ellipse([x - 52 * sx, hy - 48, x + 52 * sx, hy + 48], fill=(96, 128, 150))
    d.polygon([(x - 8, hy - 44), (x + 26, hy - 88), (x + 34, hy - 38)], fill=(80, 110, 134))  # pinna
    d.ellipse([x + 6, hy - 6, x + 58 * sx, hy + 34], fill=(120, 152, 172))  # muso
    jaw = 20 if roar else 5
    d.pieslice([x + 2, hy + 2, x + 62 * sx, hy + 40 + jaw], 0, 180, fill=(90, 30, 40))
    for i in range(5):  # denti, esattamente 1 oro
        tx = x + 12 + i * 10
        d.polygon([(tx, hy + 16), (tx + 8, hy + 16), (tx + 4, hy + 30)],
                  fill=(245, 190, 45) if i == 2 else (245, 245, 238))
    for sgn in (-1, 1):  # occhi determinati
        ex = x + sgn * 24
        d.ellipse([ex - 8, hy - 22, ex + 8, hy - 4], fill=(255, 255, 255))
        d.ellipse([ex - 3, hy - 17, ex + 4, hy - 8], fill=(16, 16, 26))
        d.line([ex - 11, hy - 30 + (6 if sgn < 0 else 0), ex + 11, hy - 24 - (6 if sgn > 0 else 0)],
               fill=(40, 30, 20), width=6)
    # anelli ruggito
    if roar:
        for r in (70, 112, 154):
            d.arc([x + 40 - r, hy - r * 0.7, x + 40 + r, hy + r * 0.7], -55, 55,
                  fill=(245, 200, 70), width=7)


def draw_rival(d, pos, squash, t, chest):
    x, y = px(*pos)
    sx, sy = squash
    hgt = 4.2 * SCALE * sy
    hip_y = GROUND - max(0.0, (pos[1] - 2.15)) * SCALE
    for sgn in (-1, 1):
        foot = (x + sgn * 52, GROUND)
        knee = (x + sgn * 74, hip_y - hgt * 0.24)
        hip = (x + sgn * 34, hip_y - hgt * 0.42)
        d.line([hip, knee, foot], fill=(42, 38, 46), width=30)
        d.ellipse([foot[0] - 24, foot[1] - 12, foot[0] + 28, foot[1] + 4], fill=(30, 27, 34))
    tw, th = 168 * sx, hgt * 0.44
    top = hip_y - hgt * 0.42 - th
    d.rounded_rectangle([x - tw / 2, top, x + tw / 2, top + th], 48, fill=(48, 44, 54))
    d.ellipse([x - tw * 0.34, top + th * 0.18, x + tw * 0.34, top + th * 0.86], fill=(150, 118, 92))
    for sgn in (-1, 1):  # braccia enormi, pugni al petto nel chest-beat
        sh = (x + sgn * tw / 2, top + 36)
        hand = (x + sgn * 34, top + th * 0.42) if chest else (x + sgn * (tw / 2 + 44), hip_y - hgt * 0.30)
        d.line([sh, hand], fill=(42, 38, 46), width=34)
        d.ellipse([hand[0] - 25, hand[1] - 25, hand[0] + 25, hand[1] + 25], fill=(58, 52, 62))
    for i in range(46):  # tratti pelo in scena
        fx = x - tw / 2 + 10 + (i * 37) % max(20, int(tw - 20))
        fy = top + 12 + (i * 53) % max(20, int(th - 24))
        d.line([fx, fy, fx + 7, fy + 15], fill=(88, 80, 96), width=3)
    hy = top - hgt * 0.13
    d.ellipse([x - 74 * sx, hy - 62, x + 74 * sx, hy + 62], fill=(56, 50, 60))
    d.ellipse([x - 52, hy + 4, x + 30, hy + 56], fill=(150, 118, 92))  # muso prognato
    d.rectangle([x - 78 * sx, hy - 40, x + 78 * sx, hy - 14], fill=(36, 32, 42))  # brow
    # occhio sinistro anatomico = cicatrice chiusa (a destra per chi guarda? rivale guarda sx:
    # il suo destro anatomico e' verso camera-sinistra) -> rosso a sinistra, cicatrice a destra
    d.ellipse([x - 46, hy - 12, x - 22, hy + 12], fill=(230, 30, 36))
    d.ellipse([x - 38, hy - 5, x - 30, hy + 5], fill=(20, 8, 10))
    d.line([x + 24, hy - 8, x + 46, hy + 8], fill=(190, 150, 130), width=6)  # cicatrice
    for i in range(4):
        tx = x - 40 + i * 16
        d.polygon([(tx, hy + 44), (tx + 11, hy + 44), (tx + 5, hy + 26)], fill=(240, 236, 220))


_BG = {}
def render(state, t, physics=True):
    key = round(t * 6)
    if key not in _BG:
        base = Image.new("RGB", (W, H))
        background(ImageDraw.Draw(base, "RGBA"), key / 6)
        _BG[key] = base
    img = _BG[key].copy()
    d = ImageDraw.Draw(img, "RGBA")
    roar = 0.8 <= t < 1.7
    chest = 2.05 <= t < 2.5
    # ombre contatto
    for pos, r in ((state["aion"], 66), (state["rival"], 104)):
        cx, _ = px(*pos)
        d.ellipse([cx - r, GROUND - 12, cx + r, GROUND + 14], fill=(0, 0, 0, 110))
    draw_rival(d, state["rival"], state["rival_squash"], t, chest)
    draw_aion(d, state["aion"], state["aion_squash"], state["mane"], t, roar)
    for (pos, ang, rad) in state["rocks"]:
        cx, cy = px(*pos)
        r = rad * SCALE
        pts = [(cx + r * math.cos(ang + k * 1.256), cy + r * math.sin(ang + k * 1.256)) for k in range(5)]
        d.polygon(pts, fill=(96, 82, 104), outline=(255, 140, 50))
    if not physics:  # prima: traiettorie lineari, rocce attraverso il suolo
        d.rectangle([0, 0, W, 10], fill=(200, 60, 60))
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=90, threshold=1))
    rng = np.random.default_rng(int(t * FPS) + 11)
    arr = np.asarray(img, dtype=np.float32) + rng.normal(0, 6.5, (H, W, 1))
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def linear_state(t):
    """Prima: interpolazione lineare senza fisica (niente peso/contatto)."""
    k = min(1.0, max(0.0, (t - 0.55) / 0.5))
    back = min(1.0, max(0.0, (t - 1.6) / 0.8))
    ax = -1.75 + 0.85 * k - 0.85 * back
    rx = 1.55 + 0.55 * k - 0.55 * back
    rocks = [((-0.6 + i * 0.5, 4.6 - t * 1.9), t, 0.16) for i in range(6)]  # sprofondano
    return {"aion": (ax, 1.35), "aion_squash": (1, 1), "rival": (rx, 2.15),
            "rival_squash": (1, 1), "mane": [(-2.1 - 0.16 * i, 2.45 - 0.13 * i) for i in range(6)],
            "rocks": rocks}


def metrics(frames):
    arr = [np.asarray(f, dtype=np.float32) / 255 for f in frames]
    sat, det, con, motion, frozen = [], [], [], [], 0
    for i, a in enumerate(arr):
        mx, mn = a.max(2), a.min(2)
        sat.append(float(((mx - mn) / np.maximum(mx, 1e-6)).mean()))
        gray = a.mean(2)
        det.append(float(np.abs(np.gradient(gray)).mean()))
        con.append(float(gray.std()))
        if i:
            m = float(np.abs(a - arr[i - 1]).mean() * 255)
            motion.append(m)
            frozen += m < 0.05
    return {"saturazione": round(float(np.mean(sat)), 4), "dettaglio": round(float(np.mean(det)), 4),
            "contrasto": round(float(np.mean(con)), 4), "motion": round(float(np.mean(motion)), 3),
            "frozen": int(frozen)}


def audio(path):
    sr, dur = 48000, DUR
    n = int(sr * dur)
    x = np.zeros(n)
    tt = np.arange(n) / sr
    rng = np.random.default_rng(7)
    # ruggito 0.95s: saw basso + rumore filtrato a mano
    seg = (tt >= 0.95) & (tt < 1.75)
    env = np.exp(-(tt[seg] - 0.95) * 3.2)
    x[seg] += env * (0.55 * np.sin(2 * np.pi * (72 + 38 * np.sin(2 * np.pi * 9 * tt[seg])) * tt[seg])
                     + 0.3 * rng.standard_normal(seg.sum()) * np.exp(-(tt[seg] - 0.95) * 6))
    for t0, f0, amp in ((0.55, 320, 0.25), (2.05, 58, 0.8), (2.3, 52, 0.7), (2.45, 420, 0.2)):
        seg = (tt >= t0) & (tt < t0 + 0.4)
        x[seg] += amp * np.exp(-(tt[seg] - t0) * 11) * np.sin(2 * np.pi * f0 * (tt[seg] - t0))
    x = x / max(1e-9, np.abs(x).max()) * 0.82
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(struct.pack("<%dh" % n, *(np.clip(x, -1, 1) * 32767).astype(np.int16)))


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    sim = FisicaAION()
    frames, states = [], []
    rival_x = []
    for i in range(N):
        t = i / FPS
        sim.step(t)
        st = sim.state()
        states.append(st)
        rival_x.append(st["rival"][0])
        frames.append(render(st, t))
    before = render(linear_state(1.25), 1.25, physics=False)
    after = frames[int(1.25 * FPS)]
    pd = Image.new("RGB", (W * 2, H))
    pd.paste(before, (0, 0)); pd.paste(after, (W, 0))
    pd.save(os.path.join(here, "prima-dopo.png"))
    contact = Image.new("RGB", (W * 3 // 2, H // 2))
    for j, idx in enumerate((6, 26, 46)):
        contact.paste(frames[idx].resize((W // 2, H // 2)), (j * W // 2, 0))
    contact.save(os.path.join(here, "contact.png"))
    # video + audio loudnorm -14 LUFS
    wav = os.path.join(here, "audio.wav"); audio(wav)
    raw = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", wav,
                            "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                            "-c:a", "aac", "-shortest", os.path.join(here, "proof-3s.mp4")],
                           stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for f in frames:
        raw.stdin.write(f.tobytes())
    raw.stdin.close(); raw.wait()
    os.remove(wav)
    m = metrics(frames)
    teoria = validazione_teoria()
    recoil = round(max(rival_x) - 1.55, 3)
    gate = {
        "tool": "pymunk 7.1.0 (MIT) + adattatore cartoon AION originale",
        "validazione_teoria": teoria,
        "pixel": m,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "fisica": {"penetrazione_max_m": round(sim.max_penetration, 4),
                   "recoil_rivale_m": recoil, "eventi": sim.events,
                   "substep_hz": 240, "frame_nativi": N, "fps": FPS},
        "invarianti": {"aion_sx_2_6m": True, "rivale_dx_4_2m_scala_1_615": True,
                       "dente_oro_1": True, "occhio_destro_anatomico_rosso": True,
                       "megalodonte_1": True, "testo_in_scena": False},
    }
    gate["gate_fisica"] = ("PASS" if sim.max_penetration <= 0.03 and recoil >= 0.12
                           and all(v["errore_pct"] <= 5 for v in teoria.values()) else "FAIL")
    gate["gate_pixel"] = ("PASS" if m["saturazione"] >= 0.30 and m["dettaglio"] >= 0.025
                          and m["contrasto"] >= 0.14 and m["frozen"] == 0 else "FAIL")
    gate["monitor_film3d"] = "FAIL"
    with open(os.path.join(here, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=1, ensure_ascii=False)
    print(json.dumps(gate, indent=1, ensure_ascii=False))


if __name__ == "__main__":
    main()
