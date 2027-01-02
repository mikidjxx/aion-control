"""Proof InverseKinematics1: Aion reach/ruggito + rivale recoil/chest-beat.
Piedi piantati (foot-plant), mani su target (two-bone), spine FABRIK.
Prima = FK naive (arti dritti, piede penetra, mano manca il target).
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from inverse_kinematics import two_bone_ik, fabrik, foot_plant, smoothstep, ease_out_back, V

W, H, SS = 540, 960, 2
FRAMES, FPS = 36, 12
GROUND = 800.0
OUT = os.path.dirname(os.path.abspath(__file__))


def lerp(a, b, t):
    return a + (b - a) * t


def beat(t):
    """t 0..1 -> fasi: crouch, lunge reach, hold ruggito, recoil rivale, settle."""
    crouch = smoothstep(t / 0.22) if t < 0.22 else 1 - smoothstep((t - 0.22) / 0.18)
    lunge = ease_out_back((t - 0.22) / 0.25) if t > 0.22 else 0.0
    lunge = min(lunge, 1.0) if t < 0.72 else 1 - smoothstep((t - 0.72) / 0.28)
    recoil = smoothstep((t - 0.42) / 0.16) if t > 0.42 else 0.0
    recoil = recoil if t < 0.75 else 1 - smoothstep((t - 0.75) / 0.25)
    beat_chest = math.sin(max(0.0, t - 0.55) / 0.45 * math.pi * 3) ** 2 if t > 0.55 else 0.0
    return crouch, lunge, recoil, beat_chest


def skeleton(t, ik=True):
    """Ritorna giunti Aion+rivale e metriche. Scala: Aion 2.6m, rivale 4.2m (1.615x)."""
    crouch, lunge, recoil, chest = beat(t)
    m = {}
    # --- AION (sinistra) ---
    hip_a = V(138 + 42 * lunge, 640 + 42 * crouch - 26 * lunge)
    chest_a = hip_a + V(16 + 30 * lunge, -118 + 26 * crouch)
    head_a = chest_a + V(20 + 16 * lunge, -64)
    # spine FABRIK hip->chest->head target
    spine, serr = fabrik([hip_a, (hip_a + chest_a) / 2, chest_a, head_a],
                         [66, 66, 72], head_a)
    hip_a, chest_a, head_a = spine[0], spine[2], spine[3]
    foot_a1, foot_a2 = V(92, GROUND), V(198, GROUND)  # piantati
    if ik:
        knee1, f1, e1, b1, p1 = foot_plant(hip_a + V(-14, 6), foot_a1, 92, 92, GROUND)
        knee2, f2, e2, b2, p2 = foot_plant(hip_a + V(16, 6), foot_a2, 92, 92, GROUND)
    else:  # FK naive: gamba dritta verso il basso, penetra in crouch
        knee1, f1 = hip_a + V(-30, 92), hip_a + V(-42, 184)
        knee2, f2 = hip_a + V(28, 92), hip_a + V(66, 184)
        e1 = e2 = 0; p1 = max(0, f1[1] - GROUND); p2 = max(0, f2[1] - GROUND)
    shoulder_a = chest_a + V(10, -34)
    hand_target = V(lerp(224, 336, lunge), lerp(560, 452, lunge) - 30 * crouch)
    if ik:
        elbow_a, hand_a, herr, _ = two_bone_ik(shoulder_a, hand_target, 78, 74, pole=1.0)
    else:
        elbow_a = shoulder_a + V(52, 58); hand_a = elbow_a + V(60, 30)
        herr = float(np.linalg.norm(hand_a - hand_target))
    elbow_a2, hand_a2, _, _ = two_bone_ik(chest_a + V(-16, -30), hip_a + V(-58, 26), 74, 70, pole=1.0)
    # --- RIVALE (destra, 1.615x) ---
    hip_r = V(418 + 22 * recoil, 596 + 18 * recoil)
    chest_r = hip_r + V(-14 - 20 * recoil, -168 + 20 * recoil)
    head_r = chest_r + V(-16 - 12 * recoil, -88)
    spine_r, serr_r = fabrik([hip_r, (hip_r + chest_r) / 2, chest_r, head_r],
                             [96, 96, 100], head_r)
    hip_r, chest_r, head_r = spine_r[0], spine_r[2], spine_r[3]
    if ik:
        knee_r1, fr1, er1, br1, pr1 = foot_plant(hip_r + V(-24, 8), V(352, GROUND), 112, 112, GROUND)
        # foot_plant pole fisso: per rivale ginocchio va a sinistra -> specchia via two_bone
        knee_r1, fr1, er1, _ = two_bone_ik(hip_r + V(-24, 8), V(352, GROUND), 112, 112, pole=1.0)
        knee_r2, fr2, er2, _ = two_bone_ik(hip_r + V(26, 8), V(472, GROUND), 112, 112, pole=1.0)
        pr1 = max(0, fr1[1] - GROUND); pr2 = max(0, fr2[1] - GROUND)
    else:
        knee_r1, fr1 = hip_r + V(-40, 112), hip_r + V(-56, 224)
        knee_r2, fr2 = hip_r + V(42, 112), hip_r + V(64, 224)
        er1 = er2 = 0; pr1 = max(0, fr1[1] - GROUND); pr2 = max(0, fr2[1] - GROUND)
    shoulder_r = chest_r + V(-26, -44)
    # mano rivale: prima si difende verso la mano di Aion, poi chest-beat sul petto
    defend = V(336, 452)
    chest_hit = chest_r + V(-34, 6)
    hand_target_r = defend * (1 - chest) + chest_hit * chest if t > 0.55 else \
        V(lerp(316, 336, recoil), lerp(520, 452, recoil))
    if ik:
        elbow_r, hand_r, herr_r, _ = two_bone_ik(shoulder_r, hand_target_r, 104, 98, pole=-1.0)
    else:
        elbow_r = shoulder_r + V(-70, 76); hand_r = elbow_r + V(-40, 84)
        herr_r = float(np.linalg.norm(hand_r - hand_target_r))
    elbow_r2, hand_r2, _, _ = two_bone_ik(chest_r + V(30, -40),
                                          chest_r + V(66 - 30 * chest, 44), 100, 94, pole=-1.0)
    m = dict(hand_err_a=float(herr), hand_err_r=float(herr_r),
             foot_pen=max(p1, p2, pr1, pr2), spine_err=max(serr, serr_r),
             knee_bend_deg=float(math.degrees(abs(b1))) if ik else 0.0)
    return dict(hip_a=hip_a, chest_a=chest_a, head_a=head_a, knee1=knee1, f1=f1,
                knee2=knee2, f2=f2, shoulder_a=shoulder_a, elbow_a=elbow_a, hand_a=hand_a,
                elbow_a2=elbow_a2, hand_a2=hand_a2, hand_target=hand_target,
                hip_r=hip_r, chest_r=chest_r, head_r=head_r, knee_r1=knee_r1, fr1=fr1,
                knee_r2=knee_r2, fr2=fr2, shoulder_r=shoulder_r, elbow_r=elbow_r,
                hand_r=hand_r, elbow_r2=elbow_r2, hand_r2=hand_r2,
                hand_target_r=hand_target_r, crouch=crouch, lunge=lunge,
                recoil=recoil, chest=chest), m


def capsule(d, a, b, w, fill):
    a, b = tuple(a * SS), tuple(b * SS)
    d.line([a, b], fill=fill, width=int(w * SS))
    for p in (a, b):
        r = w * SS / 2
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=fill)


def render(t, ik=True):
    s, m = skeleton(t, ik)
    img = Image.new("RGB", (W * SS, H * SS), (24, 16, 54))
    d = ImageDraw.Draw(img, "RGBA")
    # cielo/aurora/luna/vulcani
    for y in range(0, 560, 8):
        c = (24 + y // 14, 16 + y // 22, 54 + y // 9)
        d.rectangle([0, y * SS, W * SS, (y + 8) * SS], fill=c)
    rng = np.random.default_rng(7)
    for x, y in rng.integers(0, [W, 380], size=(90, 2)):
        d.ellipse([x * SS, y * SS, x * SS + 3, y * SS + 3], fill=(230, 235, 255, 200))
    d.ellipse([430 * SS, 60 * SS, 492 * SS, 122 * SS], fill=(245, 240, 210))
    for cx, hh in [(60, 210), (480, 260), (270, 150)]:
        d.polygon([(cx - 120) * SS, 560 * SS, cx * SS, (560 - hh) * SS, (cx + 120) * SS, 560 * SS],
                  fill=(44, 30, 66))
        d.polygon([(cx - 16) * SS, (560 - hh + 34) * SS, cx * SS, (560 - hh) * SS,
                   (cx + 16) * SS, (560 - hh + 34) * SS], fill=(255, 110, 30))
    # tribune pubblico
    for i in range(130):
        x = (i * 37) % W; y = 566 + (i * 53) % 66
        col = [(255, 190, 60), (90, 220, 210), (240, 110, 160), (150, 200, 255)][i % 4]
        d.ellipse([(x - 5) * SS, (y - 5) * SS, (x + 5) * SS, (y + 5) * SS], fill=col + (210,))
    # fossato turchese + 1 megalodonte (pinna)
    d.rectangle([0, 828 * SS, W * SS, H * SS], fill=(16, 150, 160))
    for i in range(26):
        x = (i * 61 + int(t * 240)) % W
        d.line([x * SS, (856 + i % 5 * 18) * SS, (x + 34) * SS, (856 + i % 5 * 18) * SS],
               fill=(140, 240, 235), width=3 * SS)
    fin_x = 90 + 300 * t
    d.polygon([(fin_x - 26) * SS, 872 * SS, fin_x * SS, 824 * SS, (fin_x + 30) * SS, 872 * SS],
              fill=(70, 90, 110))
    # piattaforma
    d.ellipse([-60 * SS, 742 * SS, 600 * SS, 892 * SS], fill=(58, 48, 72))
    d.ellipse([-60 * SS, 742 * SS, 600 * SS, 892 * SS], outline=(255, 190, 60), width=5 * SS)
    for i in range(9):  # crepe lava
        x = 40 + i * 58
        d.line([x * SS, 812 * SS, (x + 22) * SS, 838 * SS, (x + 8) * SS, 858 * SS],
               fill=(255, 120, 30), width=3 * SS)
    # ombre contatto
    for cx, rx in [(160, 92), (412, 128)]:
        d.ellipse([(cx - rx) * SS, 792 * SS, (cx + rx) * SS, 826 * SS], fill=(0, 0, 0, 110))
    # target IK (anelli) — solo dopo, per mostrare il vincolo
    if ik:
        for tg in (s["hand_target"], s["hand_target_r"]):
            r = 17
            d.ellipse([(tg[0] - r) * SS, (tg[1] - r) * SS, (tg[0] + r) * SS, (tg[1] + r) * SS],
                      outline=(255, 220, 80), width=3 * SS)
    # ---- RIVALE gorilla ----
    fur, fur2, tan = (52, 46, 58), (74, 66, 82), (196, 160, 128)
    capsule(d, s["hip_r"] + V(26, 8), s["knee_r2"], 44, fur)
    capsule(d, s["knee_r2"], s["fr2"], 36, fur)
    capsule(d, s["hip_r"] + V(-24, 8), s["knee_r1"], 46, fur2)
    capsule(d, s["knee_r1"], s["fr1"], 38, fur2)
    for f in (s["fr1"], s["fr2"]):
        d.ellipse([(f[0] - 30) * SS, (f[1] - 13) * SS, (f[0] + 30) * SS, (f[1] + 9) * SS], fill=fur)
    capsule(d, s["hip_r"], s["chest_r"], 114, fur2)
    d.ellipse([(s["chest_r"][0] - 64) * SS, (s["chest_r"][1] - 56) * SS,
               (s["chest_r"][0] + 64) * SS, (s["chest_r"][1] + 88) * SS], fill=tan)
    capsule(d, s["chest_r"] + V(30, -40), s["elbow_r2"], 42, fur)
    capsule(d, s["elbow_r2"], s["hand_r2"], 36, fur)
    capsule(d, s["shoulder_r"], s["elbow_r"], 46, fur2)
    capsule(d, s["elbow_r"], s["hand_r"], 38, fur2)
    for hnd in (s["hand_r"], s["hand_r2"]):
        d.ellipse([(hnd[0] - 24) * SS, (hnd[1] - 24) * SS, (hnd[0] + 24) * SS, (hnd[1] + 24) * SS], fill=fur)
    hr = s["head_r"]
    d.ellipse([(hr[0] - 56) * SS, (hr[1] - 58) * SS, (hr[0] + 56) * SS, (hr[1] + 58) * SS], fill=fur2)
    d.ellipse([(hr[0] - 38) * SS, (hr[1] - 8) * SS, (hr[0] + 38) * SS, (hr[1] + 52) * SS], fill=tan)
    d.rectangle([(hr[0] - 44) * SS, (hr[1] - 34) * SS, (hr[0] + 44) * SS, (hr[1] - 14) * SS], fill=fur)
    # occhio anatomico destro rosso (lato spettatore sinistro, verso Aion); sinistro cicatrice
    d.ellipse([(hr[0] - 30) * SS, (hr[1] - 12) * SS, (hr[0] - 12) * SS, (hr[1] + 6) * SS], fill=(255, 40, 40))
    d.line([(hr[0] + 14) * SS, (hr[1] - 10) * SS, (hr[0] + 30) * SS, (hr[1] + 4) * SS],
           fill=(120, 80, 70), width=4 * SS)
    jaw = 10 + 16 * s["chest"]
    d.ellipse([(hr[0] - 26) * SS, (hr[1] + 26) * SS, (hr[0] + 26) * SS, (hr[1] + 26 + jaw) * SS], fill=(90, 40, 44))
    # ---- AION ----
    suit, skin, mane = (22, 24, 44), (96, 138, 168), (244, 178, 44)
    capsule(d, s["hip_a"] + V(-14, 6), s["knee1"], 30, suit)
    capsule(d, s["knee1"], s["f1"], 24, suit)
    capsule(d, s["hip_a"] + V(16, 6), s["knee2"], 32, (34, 38, 66))
    capsule(d, s["knee2"], s["f2"], 26, (34, 38, 66))
    for f in (s["f1"], s["f2"]):
        d.ellipse([(f[0] - 22) * SS, (f[1] - 10) * SS, (f[0] + 24) * SS, (f[1] + 8) * SS], fill=(14, 14, 26))
    capsule(d, s["hip_a"], s["chest_a"], 82, suit)
    d.polygon([(s["chest_a"][0] - 20) * SS, (s["chest_a"][1] - 52) * SS,
               (s["chest_a"][0] + 24) * SS, (s["chest_a"][1] - 52) * SS,
               s["chest_a"][0] * SS, (s["chest_a"][1] + 30) * SS], fill=(245, 242, 235))
    # cravatta oro con gazzelle (punti)
    capsule(d, s["chest_a"] + V(2, -46), s["chest_a"] + V(8, 34), 15, (250, 196, 40))
    for i in range(3):
        p = s["chest_a"] + V(3 + i * 2, -28 + i * 24)
        d.ellipse([(p[0] - 3) * SS, (p[1] - 3) * SS, (p[0] + 3) * SS, (p[1] + 3) * SS], fill=(120, 70, 20))
    capsule(d, s["chest_a"] + V(-16, -30), s["elbow_a2"], 27, suit)
    capsule(d, s["elbow_a2"], s["hand_a2"], 22, suit)
    capsule(d, s["shoulder_a"], s["elbow_a"], 29, (34, 38, 66))
    capsule(d, s["elbow_a"], s["hand_a"], 23, (34, 38, 66))
    for hnd in (s["hand_a"], s["hand_a2"]):
        d.ellipse([(hnd[0] - 17) * SS, (hnd[1] - 17) * SS, (hnd[0] + 17) * SS, (hnd[1] + 17) * SS], fill=skin)
        for k in range(3):  # artigli
            d.polygon([(hnd[0] + 12) * SS, (hnd[1] - 10 + k * 10) * SS,
                       (hnd[0] + 30) * SS, (hnd[1] - 5 + k * 10) * SS,
                       (hnd[0] + 12) * SS, (hnd[1] + k * 10) * SS], fill=(240, 240, 230))
    ha = s["head_a"]
    for k in range(14):  # criniera ciocche
        ang = math.radians(110 + k * 13)
        tip = ha + V(math.cos(ang) * 60, math.sin(ang) * 60 - 4)
        base = ha + V(math.cos(ang) * 34, math.sin(ang) * 34)
        d.polygon([tuple(base * SS), tuple(tip * SS),
                   tuple((ha + V(math.cos(ang + .22) * 38, math.sin(ang + .22) * 38)) * SS)],
                  fill=mane if k % 2 else (214, 144, 28))
    d.ellipse([(ha[0] - 40) * SS, (ha[1] - 44) * SS, (ha[0] + 46) * SS, (ha[1] + 42) * SS], fill=skin)
    d.polygon([(ha[0] + 18) * SS, (ha[1] - 6) * SS, (ha[0] + 74) * SS, (ha[1] + 10) * SS,
               (ha[0] + 16) * SS, (ha[1] + 30) * SS], fill=skin)  # muso squalo
    d.polygon([(ha[0] - 8) * SS, (ha[1] - 40) * SS, (ha[0] + 8) * SS, (ha[1] - 78) * SS,
               (ha[0] + 22) * SS, (ha[1] - 38) * SS], fill=(70, 110, 140))  # pinna
    roar = s["lunge"]
    d.ellipse([(ha[0] + 8) * SS, (ha[1] + 8) * SS, (ha[0] + 58) * SS,
               (ha[1] + 14 + 26 * roar) * SS], fill=(110, 36, 44))
    for k in range(4):  # denti, uno oro
        x = ha[0] + 18 + k * 11
        d.polygon([x * SS, (ha[1] + 10) * SS, (x + 5) * SS, (ha[1] + 22) * SS,
                   (x + 10) * SS, (ha[1] + 10) * SS],
                  fill=(255, 205, 40) if k == 1 else (245, 245, 240))
    d.ellipse([(ha[0] + 8) * SS, (ha[1] - 22) * SS, (ha[0] + 24) * SS, (ha[1] - 6) * SS], fill=(16, 20, 30))
    d.line([(ha[0] + 2) * SS, (ha[1] - 28) * SS, (ha[0] + 28) * SS, (ha[1] - 20) * SS],
           fill=(30, 40, 56), width=6 * SS)
    # anelli ruggito al picco
    if ik and s["lunge"] > 0.55:
        for r in (46, 78, 112):
            rr = r * s["lunge"]
            d.arc([(ha[0] + 40 - rr) * SS, (ha[1] - rr) * SS, (ha[0] + 40 + rr) * SS,
                   (ha[1] + rr) * SS], start=-52, end=52, fill=(255, 210, 80, 190), width=5 * SS)
    # braci
    rng2 = np.random.default_rng(int(t * 997) + 3)
    for x, y in rng2.integers(0, [W, H], size=(42, 2)):
        d.ellipse([x * SS, y * SS, x * SS + 5, y * SS + 5], fill=(255, 160, 60, 200))
    img = img.resize((W, H), Image.LANCZOS)
    return img, m


def pixel_metrics(img):
    a = np.asarray(img).astype(float) / 255
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)))
    gray = a.mean(2)
    detail = float(np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0)))) / 2
    contrast = float(gray.std())
    return sat, detail, contrast


def main():
    frames, mets, mets_fk = [], [], []
    for i in range(FRAMES):
        t = i / (FRAMES - 1)
        img, m = render(t, ik=True)
        frames.append(img); mets.append(m)
        _, mfk = skeleton(t, ik=False); mets_fk.append(mfk)
    # video + audio synth sync (ruggito/thump), loudnorm -14 LUFS
    tmp = os.path.join(OUT, "_frames"); os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        f.save(os.path.join(tmp, f"f{i:03d}.png"))
    sr = 44100; dur = FRAMES / FPS
    tt = np.arange(int(sr * dur)) / sr
    audio = np.zeros_like(tt)
    roar = np.exp(-((tt - 1.25) ** 2) / 0.09) * np.sin(2 * np.pi * (90 + 60 * tt) * tt)
    thump = np.exp(-((tt - 2.15) ** 2) / 0.02) * np.sin(2 * np.pi * 55 * tt)
    audio = 0.7 * roar + 0.8 * thump
    audio = (audio / max(1e-9, np.abs(audio).max()) * 0.89 * 32767).astype(np.int16)
    import wave
    with wave.open(os.path.join(tmp, "a.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", os.path.join(tmp, "f%03d.png"),
                    "-i", os.path.join(tmp, "a.wav"), "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-r", "24", "-af", "loudnorm=I=-14:TP=-1.5", "-shortest",
                    os.path.join(OUT, "proof-3s.mp4")], check=True, capture_output=True)
    # prima/dopo al picco lunge t=0.5
    prima, _ = render(0.5, ik=False); dopo, _ = render(0.5, ik=True)
    pd = Image.new("RGB", (W * 2, H), (10, 10, 20))
    pd.paste(prima, (0, 0)); pd.paste(dopo, (W, 0))
    pd.save(os.path.join(OUT, "prima-dopo.png"))
    contact = Image.new("RGB", (W * 3 // 2, H), (10, 10, 20))
    for k, idx in enumerate([2, 10, 18, 24, 30, 35]):
        contact.paste(frames[idx].resize((W // 2, H // 2)), ((k % 3) * W // 2, (k // 3) * H // 2))
    contact.save(os.path.join(OUT, "contact.png"))
    # metriche
    sat, det, con = pixel_metrics(frames[18])
    diffs = [float(np.mean(np.abs(np.asarray(frames[i]).astype(float) -
             np.asarray(frames[i - 1]).astype(float)))) for i in range(1, FRAMES)]
    gate = {
        "agente": "InverseKinematics1",
        "solver": ["two-bone analitica pole+limiti", "FABRIK spine", "foot-plant", "reach clamp"],
        "frame_nativi": FRAMES, "fps_nativi": FPS, "output_fps": 24,
        "duplicazione_dichiarata": True,
        "errore_mano_aion_px_max": round(max(m["hand_err_a"] for m in mets), 3),
        "errore_mano_rivale_px_max": round(max(m["hand_err_r"] for m in mets), 3),
        "errore_mano_fk_px_max": round(max(m["hand_err_a"] for m in mets_fk), 1),
        "penetrazione_piede_ik_px_max": round(max(m["foot_pen"] for m in mets), 3),
        "penetrazione_piede_fk_px_max": round(max(m["foot_pen"] for m in mets_fk), 1),
        "errore_spine_fabrik_px_max": round(max(m["spine_err"] for m in mets), 4),
        "frozen": int(sum(1 for d in diffs if d < 0.05)),
        "motion_medio": round(float(np.mean(diffs)), 3),
        "saturazione": round(sat, 4), "dettaglio": round(det, 4), "contrasto": round(con, 4),
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "scala_rivale_aion": 1.615, "megalodonti": 1, "testo_in_scena": False,
        "gate_ik": "PASS" if max(m["hand_err_a"] for m in mets) < 2 and
                   max(m["foot_pen"] for m in mets) == 0 else "FAIL",
        "gate_pixel": "PASS" if sat >= 0.30 and det >= 0.025 and con >= 0.14 else "FAIL",
        "monitor_film3d": "FAIL (proof schematica, niente sculpt/skinning/strand veri)",
        "spend": 0,
    }
    with open(os.path.join(OUT, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
