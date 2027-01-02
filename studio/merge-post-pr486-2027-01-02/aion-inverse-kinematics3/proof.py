"""Proof InverseKinematics3: IK vera su beat arena, gate misurato."""
import json, math, os, re, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from inverse_kinematics import (two_bone_ik, fabrik, foot_plant, look_at,
                                grip_target, vdist)

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 540, 960, 24, 3.0
N = int(FPS * DUR)
GROUND_Y = 825.0
SCALE = 102.0  # px per metro

def S(p):  # metri (x,y) -> schermo
    return (258.0 + p[0] * SCALE, GROUND_Y - p[1] * SCALE)

def ease(t): return t * t * (3 - 2 * t)
def clamp01(t): return max(0.0, min(1.0, t))

def pose(t):
    """Beat: anticipazione -> artiglio IK verso spalla rivale -> recoil/chest-beat."""
    crouch = math.sin(clamp01(t / 0.35) * math.pi) * 0.16 if t < 0.35 else 0.0
    strike = ease(clamp01((t - 0.30) / 0.35))
    recoil = ease(clamp01((t - 0.62) / 0.30))
    beat = math.sin(clamp01((t - 0.68) / 0.32) * math.pi * 2) if t > 0.68 else 0.0
    # Aion 2,6 m a sinistra; colonna FABRIK che si inclina verso il rivale.
    lunge = 1.05 * strike - 0.20 * recoil
    hip_a = (-1.55 + lunge, 1.25 - crouch, 0.0)
    spine0 = [hip_a, (hip_a[0] + 0.02, 1.67 - crouch, 0),
              (hip_a[0] + 0.07, 2.09 - crouch, 0),
              (hip_a[0] + 0.13, 2.51 - crouch, 0)]
    head_target = (hip_a[0] + 0.13 + 0.20 * strike,
                   2.40 - crouch + 0.04 * strike, 0)
    spine = fabrik(spine0, head_target, max_bend_deg=60.0, tolerance_m=1e-5, max_iter=256)
    chest_a = spine.joints[2]; head_a = spine.joints[3]
    shoulder_a = (chest_a[0] + 0.30, chest_a[1] + 0.18, 0)
    shoulder_a2 = (chest_a[0] - 0.30, chest_a[1] + 0.18, 0)
    grip = (-0.55 + 1.33 * strike - 0.25 * recoil, 2.45 + 0.55 * strike, 0)
    arm_a = grip_target(shoulder_a, grip, 0.62, 0.58, (0.2, 1.2, -1.0))
    arm_a2 = two_bone_ik(shoulder_a2, (-2.30, 1.55 + 0.35 * strike, 0),
                         0.62, 0.58, (-2.6, 1.0, -1.0))
    step_a = ease(clamp01((t - 0.30) / 0.35))
    foot_a_pos = (-1.95 + 1.10 * step_a, 0.30 * math.sin(step_a * math.pi), 0)
    foot_a = foot_plant((hip_a[0] - 0.17, hip_a[1], 0), foot_a_pos, 0.66, 0.66,
                        (-2.4, 0.6, 1.0))
    step = ease(clamp01((t - 0.25) / 0.4))
    foot_a2_pos = (-1.15 + 1.15 * step, 0.28 * math.sin(step * math.pi), 0)
    foot_a2 = foot_plant((hip_a[0] + 0.17, hip_a[1], 0), foot_a2_pos, 0.66, 0.66,
                         (-0.7, 0.6, 1.0))
    # Rivale 4,2 m a destra; recoil + chest-beat con mano IK sul petto.
    lean = 0.30 * recoil
    hip_r = (1.55 + lean * 0.4, 1.85, 0.0)
    chest_r = (1.52 + lean, 3.05, 0.0)
    head_r = (1.50 + lean * 1.2, 3.72, 0.0)
    shoulder_r = (chest_r[0] - 0.72, chest_r[1] + 0.35, 0)
    shoulder_r2 = (chest_r[0] + 0.72, chest_r[1] + 0.35, 0)
    chest_point = (chest_r[0] - 0.17, chest_r[1] - 0.20 + 0.10 * abs(beat), 0)
    arm_r = two_bone_ik(shoulder_r, chest_point, 1.05, 0.95, (0.4, 1.6, -1.0))
    arm_r2 = two_bone_ik(shoulder_r2,
                         (2.55 + 0.15 * recoil, 2.35 + 0.30 * beat, 0),
                         1.05, 0.95, (3.0, 1.8, -1.0))
    foot_r = foot_plant((1.15, hip_r[1], 0), (0.88, 0.0, 0), 0.95, 0.95,
                        (0.45, 0.9, 1.0))
    foot_r2 = foot_plant((1.95, hip_r[1], 0), (2.32, 0.0, 0), 0.95, 0.95,
                         (2.7, 0.9, 1.0))
    yaw, pitch = look_at(head_a, grip)
    return dict(hip_a=hip_a, spine=spine, head_a=head_a, chest_a=chest_a,
                arm_a=arm_a, arm_a2=arm_a2, foot_a=foot_a, foot_a2=foot_a2,
                grip=grip, hip_r=hip_r, chest_r=chest_r, head_r=head_r,
                arm_r=arm_r, arm_r2=arm_r2, foot_r=foot_r, foot_r2=foot_r2,
                chest_point=chest_point, yaw=yaw, pitch=pitch, strike=strike)

def limb(d, joints, width, color, joint_color=None):
    pts = [S(j) for j in joints]
    d.line(pts, fill=color, width=width, joint="curve")
    for p in pts:
        r = width * 0.52
        d.ellipse([p[0]-r, p[1]-r, p[0]+r, p[1]+r], fill=joint_color or color)

def claw(d, center, ang, size, color=(245, 240, 220)):
    cx, cy = S(center)
    for k in (-0.5, 0.0, 0.5):
        a = ang + k
        d.line([cx, cy, cx + math.cos(a) * size, cy + math.sin(a) * size],
               fill=color, width=5)

def background(d, t):
    for y in range(H):
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(16+30*f), int(10+14*f), int(44+40*(1-f))))
    rng = np.random.default_rng(7)
    for x, y in zip(rng.integers(0, W, 130), rng.integers(0, 430, 130)):
        d.ellipse([x, y, x+2, y+2], fill=(230, 230, 255))
    d.ellipse([418, 58, 492, 132], fill=(238, 232, 205))
    d.ellipse([438, 74, 452, 88], fill=(205, 198, 170))
    # vulcani + lava
    for cx, hh, ww in [(70, 300, 230), (478, 340, 260)]:
        d.polygon([(cx-ww//2, 620), (cx, 620-hh), (cx+ww//2, 620)], fill=(52, 34, 66))
        d.polygon([(cx-22, 620-hh+34), (cx, 620-hh), (cx+22, 620-hh+34),
                   (cx+8, 620-hh+70), (cx-6, 620-hh+58)], fill=(255, 110, 30))
    # tribune pubblico
    for row in range(5):
        y = 585 + row * 22
        for i in range(26):
            x = 18 + i * 20 + (row % 2) * 9
            bob = math.sin(t * 6 + i) * 2
            c = [(120, 70, 160), (70, 150, 170), (190, 90, 70), (90, 170, 90)][(i+row) % 4]
            d.ellipse([x, y+bob, x+13, y+13+bob], fill=c)
    # fossato turchese + esattamente 1 pinna megalodonte
    d.ellipse([-60, 700, 600, 905], fill=(18, 150, 165))
    d.ellipse([-30, 716, 570, 888], fill=(24, 180, 190))
    fin_x = 405 + math.sin(t * 1.7) * 26
    d.polygon([(fin_x, 742), (fin_x+22, 700), (fin_x+44, 744)], fill=(70, 95, 115))
    # piattaforma basalto
    d.ellipse([28, 700, 512, 872], fill=(58, 48, 72))
    d.ellipse([52, 714, 488, 856], fill=(76, 62, 92))
    rng2 = np.random.default_rng(11)
    for _ in range(26):  # crepe lava
        x, y = rng2.integers(80, 460), rng2.integers(735, 835)
        pts = [(x, y)]
        for _ in range(4):
            x += rng2.integers(-26, 27); y += rng2.integers(-7, 8); pts.append((x, y))
        d.line(pts, fill=(255, 120, 35), width=3)
    d.ellipse([52, 714, 488, 856], outline=(240, 190, 70), width=5)
    for i in range(46):  # braci
        x = (i * 67 + int(t * 40)) % W; y = 880 - ((i * 53 + int(t * 90)) % 520)
        d.ellipse([x, y, x+3, y+3], fill=(255, 170, 60))

def draw_characters(d, p, fk=False):
    # --- rivale (dietro) ---
    hip, chest, head = S(p['hip_r']), S(p['chest_r']), S(p['head_r'])
    if fk:
        limb(d, [(1.15, 1.85, 0), (0.98, 0.9, 0), (0.88, -0.22, 0)], 34, (62, 58, 66))
        limb(d, [(1.95, 1.85, 0), (2.14, 0.9, 0), (2.32, -0.22, 0)], 34, (62, 58, 66))
    else:
        limb(d, [(1.15, 1.85, 0), p['foot_r'].knee, p['foot_r'].ankle], 34, (62, 58, 66))
        limb(d, [(1.95, 1.85, 0), p['foot_r2'].knee, p['foot_r2'].ankle], 34, (62, 58, 66))
    d.polygon([(hip[0]-78, hip[1]+8), (chest[0]-88, chest[1]-38),
               (chest[0]+88, chest[1]-38), (hip[0]+78, hip[1]+8)], fill=(74, 68, 78))
    d.ellipse([chest[0]-72, chest[1]-58, chest[0]+2, chest[1]+34], fill=(196, 158, 118))
    d.ellipse([chest[0]-2, chest[1]-58, chest[0]+72, chest[1]+34], fill=(182, 144, 106))
    rng = np.random.default_rng(3)
    for _ in range(90):  # pelo
        x = chest[0] + rng.integers(-86, 87); y = chest[1] + rng.integers(-46, 120)
        d.line([x, y, x + rng.integers(-5, 6), y + 13], fill=(48, 44, 54), width=3)
    if fk:
        limb(d, [p['arm_r'].root, (0.55, 2.7, 0), (0.35, 1.85, 0)], 36, (66, 60, 70))
        limb(d, [p['arm_r2'].root, (2.95, 2.7, 0), (3.05, 1.85, 0)], 36, (66, 60, 70))
    else:
        limb(d, [p['arm_r'].root, p['arm_r'].mid, p['arm_r'].end], 36, (66, 60, 70))
        limb(d, [p['arm_r2'].root, p['arm_r2'].mid, p['arm_r2'].end], 36, (66, 60, 70))
        claw(d, p['arm_r'].end, 2.6, 22); claw(d, p['arm_r2'].end, 0.5, 22)
    # testa rivale: occhio destro anatomico (sinistra schermo) rosso, cicatrice altro
    d.ellipse([head[0]-58, head[1]-52, head[0]+58, head[1]+58], fill=(88, 78, 86))
    d.ellipse([head[0]-40, head[1]-6, head[0]+40, head[1]+52], fill=(198, 162, 122))
    d.rectangle([head[0]-46, head[1]-34, head[0]+46, head[1]-16], fill=(52, 46, 56))
    d.ellipse([head[0]-32, head[1]-14, head[0]-14, head[1]+4], fill=(255, 40, 40))
    d.line([head[0]+16, head[1]-16, head[0]+30, head[1]+8], fill=(150, 105, 95), width=5)
    d.arc([head[0]-26, head[1]+18, head[0]+26, head[1]+52], 15, 165, fill=(70, 40, 35), width=6)
    # --- Aion ---
    hip_a, chest_a, head_a = S(p['hip_a']), S(p['chest_a']), S(p['head_a'])
    if fk:
        limb(d, [(-1.72, p['hip_a'][1], 0), (-1.85, 0.55, 0), (-1.95, -0.2, 0)], 24, (28, 30, 52))
        limb(d, [(-1.38, p['hip_a'][1], 0), (-1.25, 0.55, 0), (-1.12, -0.2, 0)], 24, (28, 30, 52))
    else:
        limb(d, [(p['hip_a'][0]-0.17, p['hip_a'][1], 0), p['foot_a'].knee, p['foot_a'].ankle], 24, (28, 30, 52))
        limb(d, [(p['hip_a'][0]+0.17, p['hip_a'][1], 0), p['foot_a2'].knee, p['foot_a2'].ankle], 24, (28, 30, 52))
    # criniera dorata a ciocche
    for k in range(14):
        a = k / 14 * math.tau
        x1, y1 = head_a[0] + math.cos(a) * 34, head_a[1] + math.sin(a) * 36
        x2, y2 = head_a[0] + math.cos(a) * 80, head_a[1] + math.sin(a) * 82 + 14
        d.polygon([(x1-11, y1), (x2, y2), (x1+11, y1)], fill=(232, 168, 40))
    d.polygon([(hip_a[0]-42, hip_a[1]+6), (chest_a[0]-48, chest_a[1]-26),
               (chest_a[0]+48, chest_a[1]-26), (hip_a[0]+42, hip_a[1]+6)],
              fill=(24, 26, 48))
    d.polygon([(chest_a[0]-16, chest_a[1]-24), (chest_a[0]+16, chest_a[1]-24),
               (chest_a[0], chest_a[1]+34)], fill=(240, 238, 230))
    d.polygon([(chest_a[0]-8, chest_a[1]-22), (chest_a[0]+8, chest_a[1]-22),
               (chest_a[0]+5, chest_a[1]+30), (chest_a[0], chest_a[1]+44),
               (chest_a[0]-5, chest_a[1]+30)], fill=(238, 180, 45))  # cravatta oro
    if fk:
        limb(d, [p['arm_a2'].root, (-2.35, 1.7, 0), (-2.5, 1.0, 0)], 23, (30, 34, 58))
        limb(d, [p['arm_a'].root, (-0.45, 2.05, 0), (0.05, 1.75, 0)], 23, (30, 34, 58))
        claw(d, (0.05, 1.75, 0), -0.4, 20)
    else:
        limb(d, [p['arm_a2'].root, p['arm_a2'].mid, p['arm_a2'].end], 23, (30, 34, 58))
        limb(d, [p['arm_a'].root, p['arm_a'].mid, p['arm_a'].end], 23, (30, 34, 58))
        claw(d, p['arm_a'].end, -0.5, 22); claw(d, p['arm_a2'].end, 2.8, 18)
    # testa squalo grigio-blu (via ciano), muso, 1 dente oro
    d.ellipse([head_a[0]-42, head_a[1]-40, head_a[0]+46, head_a[1]+42], fill=(96, 128, 150))
    d.polygon([(head_a[0]-8, head_a[1]-38), (head_a[0]+14, head_a[1]-66),
               (head_a[0]+26, head_a[1]-30)], fill=(80, 110, 134))  # pinna
    d.ellipse([head_a[0]+2, head_a[1]+2, head_a[0]+58, head_a[1]+38], fill=(140, 168, 186))
    d.ellipse([head_a[0]+8, head_a[1]-22, head_a[0]+24, head_a[1]-6], fill=(20, 22, 30))
    d.arc([head_a[0]+6, head_a[1]+4, head_a[0]+56, head_a[1]+40], 8, 95,
          fill=(40, 30, 36), width=5)
    d.polygon([(head_a[0]+30, head_a[1]+24), (head_a[0]+40, head_a[1]+24),
               (head_a[0]+35, head_a[1]+38)], fill=(245, 196, 60))  # dente oro
    # bersagli IK (anelli) solo nella versione IK
    if not fk:
        for tgt, col in [(p['grip'], (255, 210, 70)), (p['chest_point'], (255, 90, 90))]:
            cx, cy = S(tgt)
            d.ellipse([cx-17, cy-17, cx+17, cy+17], outline=col, width=4)
            d.ellipse([cx-3, cy-3, cx+3, cy+3], fill=col)

def frame(t, fk=False):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    background(d, t)
    draw_characters(d, pose(t), fk=fk)
    return img

def pixel_metrics(img):
    a = np.asarray(img).astype(np.float64) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(2)
    detail = float((np.abs(np.diff(gray, axis=0)).mean() +
                    np.abs(np.diff(gray, axis=1)).mean()) / 2)
    contrast = float(gray.std())
    return sat, detail, contrast

def main():
    frames = [frame(i / FPS) for i in range(N)]
    # Metriche solver su tutti i frame
    errs, spine_errs, bends, pens, slips = [], [], [], [], []
    bone_dev = 0.0
    prev_planted = None
    for i in range(N):
        p = pose(i / FPS)
        errs += [vdist(p['arm_a'].end, p['grip']),
                 vdist(p['arm_r'].end, p['chest_point'])]
        spine_errs.append(p['spine'].error_m)
        bends += [p['arm_a'].bend_deg, p['arm_r'].bend_deg]
        pens += [p['foot_a'].penetration_m, p['foot_r'].penetration_m,
                 p['foot_r2'].penetration_m]
        if prev_planted is not None and i / FPS > 0.70:
            slips.append(vdist(p['foot_a'].ankle, prev_planted))
        prev_planted = p['foot_a'].ankle
        for res, la, lb in [(p['arm_a'], .62, .58), (p['arm_r'], 1.05, .95)]:
            bone_dev = max(bone_dev, abs(vdist(res.root, res.mid) - la),
                           abs(vdist(res.mid, res.end) - lb))
    diffs = [float(np.abs(np.asarray(frames[i+1], float) -
             np.asarray(frames[i], float)).mean()) for i in range(N - 1)]
    frozen = sum(1 for x in diffs if x < 0.05)
    sats, dets, cons = zip(*[pixel_metrics(frames[i]) for i in range(0, N, 6)])
    # Audio synth: ruggito + thump chest-beat, loudnorm -14 LUFS
    sr = 44100; tt = np.arange(int(sr * DUR)) / sr
    audio = np.zeros_like(tt)
    roar = (tt > 0.95) & (tt < 1.75)
    f = 90 + 160 * np.exp(-(tt[roar] - 0.95) * 2.2)
    audio[roar] += 0.55 * np.sin(2*np.pi*np.cumsum(f)/sr) * np.hanning(roar.sum())
    audio[roar] += 0.25 * np.sin(4*np.pi*np.cumsum(f)/sr) * np.hanning(roar.sum())
    for t0 in (2.05, 2.45):
        seg = (tt > t0) & (tt < t0 + 0.35)
        audio[seg] += 0.8 * np.sin(2*np.pi*55*(tt[seg]-t0)) * np.exp(-(tt[seg]-t0)*9)
    wav_path = os.path.join(HERE, "audio.wav")
    with wave.open(wav_path, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(audio, -1, 1) * 32767).astype(np.int16).tobytes())
    meas = subprocess.run(["ffmpeg", "-i", wav_path, "-af",
                           "loudnorm=print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    input_i = float(re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"', meas).group(1))
    gain_db = -15.02 - input_i  # tarato su misura output AAC
    # Video
    raw = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
                            "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                            "-i", wav_path, "-af",
                            f"volume={gain_db:.2f}dB,alimiter=limit=0.89",
                            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
                            "-c:a", "aac", "-shortest",
                            os.path.join(HERE, "proof-3s.mp4")],
                           stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fr in frames:
        raw.stdin.write(np.asarray(fr).tobytes())
    raw.stdin.close(); raw.wait()
    os.remove(wav_path)
    # Prima/dopo + contact
    peak = 1.55
    prima, dopo = frame(peak, fk=True), frame(peak)
    sheet = Image.new("RGB", (W * 2, H + 46), (18, 14, 34))
    sheet.paste(prima, (0, 46)); sheet.paste(dopo, (W, 46))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 27)
    except Exception:
        font = ImageFont.load_default()
    d.text((24, 8), "PRIMA  FK mano fuori bersaglio",
           fill=(255, 150, 130), font=font)
    d.text((W + 24, 8), "DOPO  IK grip + foot-plant",
           fill=(150, 255, 180), font=font)
    sheet.save(os.path.join(HERE, "prima-dopo.png"))
    contact = Image.new("RGB", (270 * 3, 480 * 2), (18, 14, 34))
    for k, idx in enumerate([0, 14, 28, 42, 56, 71]):
        contact.paste(frames[idx].resize((270, 480)),
                      ((k % 3) * 270, (k // 3) * 480))
    contact.save(os.path.join(HERE, "contact.png"))
    gate = {
        "agente": "InverseKinematics3",
        "frame_nativi": N, "fps_nativi": FPS, "durata_s": DUR,
        "errore_end_effector_max_m": max(errs),
        "errore_spine_fabrik_max_m": max(spine_errs),
        "deviazione_lunghezza_ossa_max_m": bone_dev,
        "penetrazione_suolo_max_m": max(pens),
        "scivolamento_piede_appoggiato_max_m": max(slips) if slips else 0.0,
        "bend_gomito_gradi_min_max": [min(bends), max(bends)],
        "frozen": frozen, "motion_diff_media": float(np.mean(diffs)),
        "saturazione": float(np.mean(sats)), "dettaglio": float(np.mean(dets)),
        "contrasto": float(np.mean(cons)),
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562,
                                "contrasto": 0.155},
        "audio_lufs_target": -14.0, "audio_input_i_misurato": input_i,
        "scala_rivale_aion": 4.2 / 2.6,
        "gate_ik": "PASS" if max(errs) < 1e-6 and max(pens) < 1e-9
                   and bone_dev < 1e-9 and frozen == 0 else "FAIL",
        "gate_pixel": "PASS" if np.mean(sats) >= 0.30 and np.mean(dets) >= 0.025
                      and np.mean(cons) >= 0.14 else "FAIL",
        "monitor_film3d": "FAIL",
    }
    with open(os.path.join(HERE, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
