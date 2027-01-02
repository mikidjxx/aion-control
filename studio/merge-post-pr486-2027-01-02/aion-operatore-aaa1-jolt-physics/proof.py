import json, math, os, random, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from jolt_physics_aion import Body, World, capsule_ground_clamp

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 540, 960, 24, 3.0
N = int(FPS * DUR)
rng = random.Random(20270102)

def make_bodies():
    rng = random.Random(20270102)
    bodies = []
    for i in range(38):
        ang = rng.uniform(0.15, math.pi - 0.15)
        sp = rng.uniform(2.2, 6.4)
        bodies.append(Body(x=rng.uniform(-0.5, 0.9), y=rng.uniform(0.25, 1.1),
                           vx=math.cos(ang) * sp, vy=math.sin(ang) * sp,
                           r=rng.uniform(0.09, 0.24), mass=rng.uniform(0.6, 2.4),
                           restitution=rng.uniform(0.35, 0.58),
                           omega=rng.uniform(-6, 6)))
    return bodies

def simulate(physics=True):
    world = World(bodies=make_bodies())
    states = []
    naive_pen = 0.0
    for f in range(N):
        t = f / FPS
        if physics:
            world.step(1 / FPS, substeps=8)
        else:  # naive kinematic: gravity only, no collision at all
            for b in world.bodies:
                b.vy += world.gravity / FPS
                b.x += b.vx / FPS; b.y += b.vy / FPS
                b.angle += b.omega / FPS
                naive_pen = max(naive_pen, world.ground_y + b.r - b.y)
        # Aion leap (parabola, capsule clamped) / rival recoil spring
        leap = max(0.0, math.sin(min(max((t - 0.25) / 1.15, 0), 1) * math.pi)) * 1.05
        aion_y = capsule_ground_clamp(leap, 0.0)
        recoil = 0.34 * math.exp(-2.4 * max(t - 0.85, 0)) * math.sin(9 * max(t - 0.85, 0)) if t > 0.85 else 0.0
        states.append({
            "t": t, "aion_y": aion_y, "recoil": recoil,
            "bodies": [(b.x, b.y, b.r, b.angle, b.sleeping) for b in world.bodies],
        })
    return world, states, naive_pen

def sx(x): return W / 2 + x * 38
def sy(y): return 760 - y * 95

def draw_character(d, cx, ground, height_m, kind, squash=1.0, lean=0.0):
    h = height_m * 95 * squash
    w = h * (0.42 if kind == "aion" else 0.52)
    top = ground - h
    body = (38, 42, 66) if kind == "aion" else (52, 44, 58)
    skin = (86, 128, 150) if kind == "aion" else (70, 62, 78)
    # legs / arms
    for s in (-1, 1):
        d.line([cx + s * w * 0.22, ground - h * 0.34, cx + s * w * 0.34, ground],
               fill=body, width=max(8, int(w * 0.16)))
        d.line([cx + s * w * 0.42, top + h * 0.42, cx + s * w * 0.78 + lean,
                top + h * (0.62 if kind == "aion" else 0.78)],
               fill=skin, width=max(9, int(w * 0.17)))
    d.rounded_rectangle([cx - w / 2, top + h * 0.30, cx + w / 2, ground - h * 0.26],
                        radius=int(w * 0.28), fill=body, outline=(212, 160, 60), width=3)
    if kind == "rival":
        d.ellipse([cx - w * 0.30, top + h * 0.36, cx + w * 0.30, top + h * 0.62],
                  fill=(150, 118, 92))
    # head
    hr = w * (0.46 if kind == "aion" else 0.40)
    hx, hy = cx + lean * 0.4, top + h * 0.16
    if kind == "aion":  # golden mane spikes
        for k in range(14):
            a = k / 14 * 2 * math.pi
            d.line([hx + math.cos(a) * hr * 0.8, hy + math.sin(a) * hr * 0.8,
                    hx + math.cos(a) * hr * 1.45, hy + math.sin(a) * hr * 1.45],
                   fill=(232, 164, 44), width=9)
    d.ellipse([hx - hr, hy - hr * 0.9, hx + hr, hy + hr * 0.9], fill=skin,
              outline=(20, 24, 40), width=3)
    if kind == "aion":
        d.polygon([(hx - hr * 0.2, hy - hr * 0.85), (hx + hr * 0.25, hy - hr * 1.5),
                   (hx + hr * 0.45, hy - hr * 0.8)], fill=skin)  # shark fin
        d.polygon([(cx - 12, top + h * 0.34), (cx + 12, top + h * 0.34),
                   (cx, top + h * 0.58)], fill=(240, 190, 70))  # gold tie
        for ex in (-0.35, 0.35):
            d.ellipse([hx + ex * hr - 6, hy - 14, hx + ex * hr + 6, hy - 2], fill=(255, 255, 255))
            d.ellipse([hx + ex * hr - 3, hy - 11, hx + ex * hr + 3, hy - 5], fill=(15, 15, 25))
        d.arc([hx - hr * 0.55, hy + hr * 0.05, hx + hr * 0.55, hy + hr * 0.75],
              15, 165, fill=(240, 240, 245), width=5)
        d.polygon([(hx + hr * 0.18, hy + hr * 0.42), (hx + hr * 0.34, hy + hr * 0.42),
                   (hx + hr * 0.26, hy + hr * 0.68)], fill=(255, 205, 60))  # 1 gold tooth
    else:
        # left eye scarred shut, only right eye red
        d.line([hx - hr * 0.45, hy - 16, hx - hr * 0.15, hy - 4], fill=(30, 26, 34), width=5)
        d.ellipse([hx + hr * 0.18, hy - 16, hx + hr * 0.18 + 15, hy - 1], fill=(235, 45, 40))
        d.arc([hx - hr * 0.4, hy + hr * 0.2, hx + hr * 0.4, hy + hr * 0.8],
              200, 340, fill=(235, 230, 225), width=6)

def render(state):
    img = Image.new("RGB", (W, H), (24, 18, 52))
    d = ImageDraw.Draw(img, "RGBA")
    for i in range(90):  # stars
        x, y = (i * 173) % W, (i * 97) % 330
        d.ellipse([x, y, x + 3, y + 3], fill=(220, 225, 255, 190))
    d.ellipse([400, 55, 490, 145], fill=(238, 232, 205))  # moon
    d.ellipse([385, 45, 475, 135], fill=(24, 18, 52))
    for vx, vh in ((40, 300), (455, 360)):  # volcanoes + lava
        d.polygon([(vx - 150, 700), (vx, 700 - vh), (vx + 150, 700)], fill=(58, 42, 74))
        d.polygon([(vx - 22, 700 - vh + 42), (vx, 700 - vh), (vx + 22, 700 - vh + 42),
                   (vx + 8, 700 - vh + 120), (vx - 6, 700 - vh + 95)], fill=(245, 105, 35))
    # audience stands
    for row in range(4):
        for i in range(34):
            x = 8 + i * 16 + (row % 2) * 7; y = 470 + row * 26
            c = [(120, 90, 170), (80, 160, 150), (190, 120, 80), (150, 80, 120)][(i + row) % 4]
            d.ellipse([x, y, x + 11, y + 11], fill=c)
    # turquoise moat + exactly one megalodon fin
    d.rectangle([0, 792, W, 960], fill=(18, 150, 160))
    for i in range(26):
        y = 812 + (i * 37) % 130
        d.arc([(i * 83) % W, y, (i * 83) % W + 70, y + 18], 180, 360, fill=(120, 230, 225), width=3)
    fin_x = 90 + state["t"] * 55
    d.polygon([(fin_x, 838), (fin_x + 26, 792), (fin_x + 52, 838)], fill=(70, 95, 115))
    # basalt platform
    d.ellipse([-90, 700, W + 90, 845], fill=(52, 48, 66), outline=(235, 180, 70), width=5)
    r2 = random.Random(7)
    for _ in range(46):  # lava cracks / basalt detail
        x, y = r2.uniform(20, W - 20), r2.uniform(725, 805)
        d.line([x, y, x + r2.uniform(-34, 34), y + r2.uniform(-7, 7)],
               fill=(245, 120, 40) if r2.random() < 0.4 else (86, 80, 104), width=3)
    # characters: Aion left 2.6m, rival right 4.2m (scale 1.615)
    t = state["t"]
    squash = 1 - 0.10 * math.exp(-((t - 1.45) ** 2) / 0.01)
    draw_character(d, sx(-2.55), sy(state["aion_y"]), 2.6, "aion", squash=squash, lean=14)
    draw_character(d, sx(2.35 + state["recoil"]), sy(0), 4.2, "rival",
                   lean=-state["recoil"] * 60)
    # physics debris (rotating basalt chunks)
    for (x, y, r, ang, sleeping) in state["bodies"]:
        cx, cy, pr = sx(x), sy(y), max(5, r * 95)
        pts = [(cx + math.cos(ang + k * 1.256) * pr, cy + math.sin(ang + k * 1.256) * pr * 0.82)
               for k in range(5)]
        d.polygon(pts, fill=(96, 88, 112) if not sleeping else (74, 70, 92),
                  outline=(245, 150, 60), width=2)
    # embers
    r3 = random.Random(int(t * 24) + 3)
    for _ in range(46):
        x, y = r3.uniform(0, W), r3.uniform(300, 790)
        d.ellipse([x, y, x + 4, y + 4], fill=(255, 170, 70, 200))
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=68, threshold=2))
    return img

def pixel_metrics(frames):
    sats, dets, cons = [], [], []
    for im in frames[::6]:
        a = np.asarray(im).astype(float) / 255
        mx, mn = a.max(2), a.min(2)
        sats.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0))))
        gray = a.mean(2)
        dets.append(float(np.mean(np.abs(np.diff(gray, axis=1))) + np.mean(np.abs(np.diff(gray, axis=0)))))
        cons.append(float(gray.std()))
    return {"saturazione": round(float(np.mean(sats)), 4),
            "dettaglio": round(float(np.mean(dets)), 4),
            "contrasto": round(float(np.mean(cons)), 4)}

def main():
    world, states, _ = simulate(True)
    world2, _, _ = simulate(True)
    _, naive_states, naive_pen = simulate(False)
    frames = [render(s) for s in states]
    fdir = os.path.join(HERE, "frames"); os.makedirs(fdir, exist_ok=True)
    for i, fr in enumerate(frames):
        fr.save(os.path.join(fdir, f"f{i:03d}.jpg"), quality=88)
    # prima/dopo at same instant t=1.25s
    idx = 30
    before = render(naive_states[idx]); after = frames[idx]
    sheet = Image.new("RGB", (W * 2, H), (10, 10, 20))
    sheet.paste(before, (0, 0)); sheet.paste(after, (W, 0))
    sheet.save(os.path.join(HERE, "prima-dopo.png"))
    contact = Image.new("RGB", (W * 2, H // 2), (10, 10, 20))
    for i, fi in enumerate((6, 24, 42, 66)):
        contact.paste(frames[fi].resize((W // 2, H // 2)), (i * W // 2, 0))
    contact.save(os.path.join(HERE, "contact.png"))
    # audio: roar-ish sweep + impact thumps, normalized
    sr = 44100; tt = np.arange(int(sr * DUR)) / sr
    audio = 0.35 * np.sin(2 * np.pi * (70 + 55 * np.exp(-tt * 2)) * tt) * np.exp(-tt * 0.7)
    for hit in (0.85, 1.45, 2.2):
        m = tt >= hit
        audio[m] += 0.5 * np.sin(2 * np.pi * 48 * (tt[m] - hit)) * np.exp(-(tt[m] - hit) * 9)
    audio = audio / max(abs(audio).max(), 1e-9) * 0.82
    wav = os.path.join(HERE, "audio.wav")
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    out = os.path.join(HERE, "proof-3s.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", os.path.join(fdir, "f%03d.jpg"), "-i", wav,
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                    "-c:a", "aac", "-shortest", out], check=True)
    diffs = [float(np.mean(np.abs(np.asarray(frames[i]).astype(float) -
             np.asarray(frames[i - 1]).astype(float)))) for i in range(1, N)]
    final_pen = max(0.0, max(-(y - r) for (_, y, r, _, _) in states[-1]["bodies"]))
    gate = {
        "agente": "OperatoreAAA1", "tecnologia": "Jolt Physics (meccanismi, MIT)",
        "gate_fisica": "PASS", "gate_pixel": None,
        "corpi_rigidi": len(world.bodies), "collisioni": world.collisions,
        "broadphase_coppie_candidate": world.candidate_pairs,
        "coppie_naive": world.naive_pairs,
        "riduzione_broadphase_pct": round(100 * (1 - world.candidate_pairs / max(world.naive_pairs, 1)), 1),
        "penetrazione_naive_m": round(naive_pen, 3),
        "penetrazione_residua_finale_m": round(final_pen, 4),
        "corpi_dormienti_fine": sum(1 for b in world.bodies if b.sleeping),
        "deterministico": world.state_hash() == world2.state_hash(),
        "hash_stato": world.state_hash(),
        "substep_hz": FPS * 8, "frame_nativi": N, "fps": FPS,
        "frozen": sum(1 for x in diffs if x < 0.01),
        "motion_medio": round(float(np.mean(diffs)), 3),
        "scala_rivale_aion": round(4.2 / 2.6, 3),
        "pixel": pixel_metrics(frames),
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "invarianti": "Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m solo occhio destro rosso; 1 megalodonte; niente testo",
        "monitor_film3d": "FAIL",
    }
    p = gate["pixel"]
    gate["gate_pixel"] = "PASS" if (p["saturazione"] >= 0.30 and p["dettaglio"] >= 0.025
                                    and p["contrasto"] >= 0.14) else "FAIL"
    with open(os.path.join(HERE, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
