import json, math, os, subprocess, hashlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from cloth_simulation2 import ClothGrid

W, H, FPS, N = 540, 960, 12, 36
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20270102)

# ---------- sfondo arena (plate cachata) ----------
def background():
    img = Image.new("RGB", (W, H))
    px = np.zeros((H, W, 3), dtype=float)
    top = np.array([16, 10, 48.]); mid = np.array([52, 22, 92.]); bot = np.array([24, 12, 40.])
    for y in range(H):
        t = y / H
        px[y, :] = top * (1 - t) + mid * t if t < 0.55 else mid * (1 - (t - .55) / .45) + bot * ((t - .55) / .45)
    img = Image.fromarray(px.astype(np.uint8))
    d = ImageDraw.Draw(img, "RGBA")
    for _ in range(260):  # stelle
        x, y = rng.uniform(0, W), rng.uniform(0, 430)
        r = rng.uniform(0.6, 2.0); a = int(rng.uniform(90, 255))
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 244, 200, a))
    for i in range(46):   # aurora
        x = i * 12; y = 92 + 34 * math.sin(i * 0.32)
        d.line([x, y, x + 26, y + 130], fill=(60, 255, 205, 26), width=9)
    d.ellipse([428, 52, 502, 126], fill=(245, 238, 205))          # luna
    d.ellipse([448, 66, 472, 90], fill=(222, 212, 182))
    d.ellipse([466, 92, 486, 112], fill=(228, 218, 190))
    for cx, hh, ww in [(70, 300, 210), (478, 340, 230), (272, 210, 170)]:  # vulcani
        d.polygon([(cx-ww/2, 660), (cx-26, 660-hh), (cx+26, 660-hh), (cx+ww/2, 660)], fill=(38, 26, 58))
        d.ellipse([cx-30, 652-hh, cx+30, 668-hh], fill=(255, 92, 26))
        for k in range(7):
            x0 = cx + rng.uniform(-20, 20)
            d.line([x0, 660-hh, x0 + rng.uniform(-46, 46), 660], fill=(255, 110, 30, 190), width=3)
    # tribune + pubblico mostruoso
    d.polygon([(0, 560), (W, 560), (W, 706), (0, 706)], fill=(30, 18, 54))
    cols = [(255,90,90),(90,220,255),(255,205,70),(170,120,255),(110,255,170),(255,140,220)]
    for _ in range(2100):
        x, y = rng.uniform(4, W-4), rng.uniform(566, 696)
        r = rng.uniform(2.2, 4.6); c = cols[rng.integers(0, len(cols))]
        d.ellipse([x-r, y-r, x+r, y+r], fill=c + (235,))
        d.ellipse([x-1, y-1.6, x+1, y+0.4], fill=(20, 16, 30, 255))
    # fossato turchese + 1 megalodonte (pinna)
    d.rectangle([0, 700, W, 772], fill=(14, 148, 158))
    for _ in range(240):
        x, y = rng.uniform(0, W), rng.uniform(704, 766)
        d.line([x, y, x + rng.uniform(8, 30), y], fill=(120, 240, 235, 120), width=2)
    d.polygon([(452, 742), (478, 706), (486, 744)], fill=(52, 74, 96))
    d.arc([430, 728, 510, 762], 0, 180, fill=(210, 250, 248), width=3)
    # piattaforma basalto
    d.ellipse([-70, 742, W+70, 940], fill=(44, 34, 58))
    d.ellipse([-40, 752, W+40, 922], fill=(58, 46, 74))
    for _ in range(90):   # crepe lava
        x, y = rng.uniform(10, W-10), rng.uniform(770, 900)
        pts = [(x, y)]
        for _ in range(4):
            x += rng.uniform(-26, 26); y += rng.uniform(2, 14); pts.append((x, y))
        d.line(pts, fill=(255, 96, 24, 200), width=2)
    for _ in range(2800):
        x, y = rng.uniform(0, W), rng.uniform(758, 915)
        d.point((x, y), fill=(int(rng.uniform(70, 150)), int(rng.uniform(58, 110)), int(rng.uniform(90, 160)), 255))
    for yy in range(780, 910, 16):  # fughe basalto
        d.arc([-40, yy-60, W+40, yy+60], 15, 165, fill=(30, 24, 44, 200), width=2)
    for xx in range(-200, 760, 54):
        d.line([270, 772, xx, 918], fill=(30, 24, 44, 170), width=2)
    for yy in range(576, 700, 18):  # gradinate tribune
        d.line([0, yy, W, yy], fill=(16, 10, 34, 190), width=3)
    d.ellipse([36, 764, W-36, 902], outline=(255, 196, 48), width=5)
    for _ in range(160):  # braci
        x, y = rng.uniform(0, W), rng.uniform(430, 900)
        r = rng.uniform(0.8, 2.4)
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, int(rng.uniform(120, 210)), 40, 220))
    return img

BG = background()

# ---------- cloth setup ----------
def make(cols, rows, origin, spacing, **kw):
    g = ClothGrid(cols, rows, origin, spacing, **kw)
    g.spacing = spacing
    return g

def pin_row(g, anchor, tilt=0.0):
    sx = g.spacing[0]
    for c in range(g.cols):
        g.set_pin(0, c, (anchor[0] + (c - (g.cols-1)/2) * sx * math.cos(tilt),
                         anchor[1] + (c - (g.cols-1)/2) * sx * math.sin(tilt), 0.0))

tie    = make(4, 10, (160, 548), (7, 11), stiffness=1.0, bend=0.5, damping=0.99)
coat_l = make(6, 10, (118, 648), (8, 12), stiffness=1.0, bend=0.3)
coat_r = make(6, 10, (196, 648), (8, 12), stiffness=1.0, bend=0.3)
skirt  = make(11, 7, (332, 612), (12, 13), stiffness=1.0, bend=0.25)
ban_l  = make(6, 11, (16, 196), (9, 13), stiffness=1.0, bend=0.4)
ban_r  = make(6, 11, (472, 196), (9, 13), stiffness=1.0, bend=0.4)
CLOTHS = [tie, coat_l, coat_r, skirt, ban_l, ban_r]
REST_TIP = {id(g): g.tip().copy() for g in CLOTHS}

def body_pose(t):
    """beat: attesa -> crouch -> ruggito (gust) -> recoil rivale -> settle"""
    crouch = math.exp(-((t-0.75)/0.22)**2)
    roar = math.exp(-((t-1.35)/0.42)**2)
    recoil = math.exp(-((t-1.75)/0.5)**2)
    aion = (170 + 16*roar, 0 + 14*crouch - 20*roar)
    rival = (392 + 18*recoil, 6*recoil)
    wind_x = 240 + 1080*roar + 500*math.sin(t*2.2)
    return aion, rival, roar, recoil, wind_x

def simulate_frame(t, dt):
    (ax, ay), (rx, ry), roar, recoil, wind_x = body_pose(t)
    pin_row(tie, (ax, 548+ay), tilt=0.12*roar)
    pin_row(coat_l, (ax-38, 648+ay)); pin_row(coat_r, (ax+38, 648+ay))
    pin_row(skirt, (rx, 612+ry), tilt=0.06*recoil)
    pin_row(ban_l, (38, 196)); pin_row(ban_r, (494, 196))
    wind = (wind_x, -260*roar, 140*math.sin(t*3.1))
    tie.step(dt, wind=wind, gravity=700, t=t, turbulence=60)
    coat_l.step(dt, wind=wind, gravity=900, colliders=[((ax-24, 724+ay), 21)], t=t, turbulence=40)
    coat_r.step(dt, wind=wind, gravity=900, colliders=[((ax+24, 724+ay), 21)], t=t, turbulence=40)
    skirt.step(dt, wind=(wind_x*0.55, 0, 90*math.sin(t*2.6)), gravity=980,
               colliders=[((rx, 518+ry), 68)], t=t, turbulence=35)
    ban_l.step(dt, wind=(wind_x*0.8, 0, 160*math.sin(t*3.4)), gravity=860, t=t, turbulence=70)
    ban_r.step(dt, wind=(wind_x*0.8, 0, 160*math.cos(t*3.0)), gravity=860, t=t, turbulence=70)
    return (ax, ay), (rx, ry), roar, recoil

# ---------- rendering ----------
def draw_cloth(d, g, base, edge=None, spots=False):
    for r in range(g.rows-1):
        for c in range(g.cols-1):
            pts = [tuple(g.pos[r, c][:2]), tuple(g.pos[r, c+1][:2]),
                   tuple(g.pos[r+1, c+1][:2]), tuple(g.pos[r+1, c][:2])]
            shade = 0.72 + 0.5*abs(math.sin((g.pos[r+1, c][2]-g.pos[r, c][2])*0.06 + r*0.35))
            col = tuple(min(255, int(v*shade)) for v in base)
            if spots and (r*7+c*3) % 5 == 0:
                col = tuple(min(255, int(v*0.45)) for v in base)
            if edge and r == g.rows-2:
                col = edge
            d.polygon(pts, fill=col)
    for r in range(g.rows):  # trama tessuto
        d.line([tuple(g.pos[r, c][:2]) for c in range(g.cols)], fill=(0, 0, 0, 70), width=1)
    for c in range(g.cols):
        d.line([tuple(g.pos[r, c][:2]) for r in range(g.rows)], fill=(255, 255, 255, 46), width=1)
    # bordo
    outline = [tuple(g.pos[r, 0][:2]) for r in range(g.rows)] + \
              [tuple(g.pos[-1, c][:2]) for c in range(g.cols)] + \
              [tuple(g.pos[r, -1][:2]) for r in reversed(range(g.rows))]
    d.line(outline, fill=tuple(min(255, int(v*1.25)) for v in base), width=2)

def draw_aion(d, ax, ay, roar):
    feet = 772
    # gambe + scarpe
    d.polygon([(ax-34, 648+ay), (ax-8, 648+ay), (ax-14, feet), (ax-40, feet)], fill=(18, 20, 44))
    d.polygon([(ax+8, 648+ay), (ax+34, 648+ay), (ax+44, feet), (ax+16, feet)], fill=(22, 24, 52))
    d.ellipse([ax-52, feet-12, ax-8, feet+4], fill=(10, 10, 18))
    d.ellipse([ax+10, feet-12, ax+56, feet+4], fill=(10, 10, 18))
    # braccio sinistro giu', destro alzato al ruggito
    d.line([ax-40, 566+ay, ax-76, 640+ay], fill=(96, 118, 140), width=24)
    hx, hy = ax+66+30*roar, 620+ay-120*roar
    d.line([ax+40, 566+ay, hx, hy], fill=(104, 126, 148), width=24)
    for k in range(4):  # artigli
        d.line([hx, hy, hx+16+6*k, hy-16+7*k], fill=(238, 232, 210), width=5)
    # torso smoking
    d.polygon([(ax-52, 540+ay), (ax+52, 540+ay), (ax+40, 664+ay), (ax-40, 664+ay)], fill=(16, 18, 42))
    d.polygon([(ax-20, 540+ay), (ax+20, 540+ay), (ax, 640+ay)], fill=(240, 238, 230))
    d.line([ax-52, 540+ay, ax, 640+ay], fill=(255, 196, 48), width=4)
    d.line([ax+52, 540+ay, ax, 640+ay], fill=(255, 196, 48), width=4)
    # criniera oro a ciocche
    for k in range(18):
        ang = math.radians(150 + k*13)
        x0, y0 = ax + 46*math.cos(ang), 486+ay + 52*math.sin(ang)
        x1, y1 = ax + 86*math.cos(ang), 486+ay + 96*math.sin(ang) + 16
        d.polygon([(x0-11, y0), (x1, y1), (x0+11, y0)], fill=(232, 158, 28) if k % 2 else (255, 196, 48))
    # testa squalo grigio-blu (via ciano)
    d.ellipse([ax-54, 430+ay, ax+58, 548+ay], fill=(96, 118, 140))
    d.ellipse([ax-30, 492+ay, ax+66, 548+ay], fill=(126, 146, 164))   # muso
    d.polygon([(ax-6, 436+ay), (ax+16, 392+ay), (ax+30, 442+ay)], fill=(82, 104, 128))  # pinna
    d.ellipse([ax+16, 462+ay, ax+34, 482+ay], fill=(16, 18, 28))      # occhio
    d.ellipse([ax+21, 466+ay, ax+28, 474+ay], fill=(255, 255, 255))
    d.line([ax+8, 456+ay, ax+40, 466+ay], fill=(40, 48, 62), width=7)  # brow a V
    # mascella aperta al ruggito, 1 dente oro
    jaw = 12 + 30*roar
    d.polygon([(ax-8, 522+ay), (ax+62, 518+ay), (ax+52, 522+jaw+ay), (ax+2, 528+jaw+ay)], fill=(88, 26, 34))
    for i, tx in enumerate(range(2, 56, 11)):
        col = (255, 196, 48) if i == 2 else (245, 242, 232)
        d.polygon([(ax+tx, 520+ay), (ax+tx+8, 520+ay), (ax+tx+4, 536+ay)], fill=col)

def draw_rival(d, rx, ry, recoil):
    feet = 772
    d.polygon([(rx-58, 612+ry), (rx-14, 612+ry), (rx-24, feet), (rx-72, feet)], fill=(34, 30, 38))
    d.polygon([(rx+14, 612+ry), (rx+58, 612+ry), (rx+76, feet), (rx+26, feet)], fill=(40, 36, 44))
    d.ellipse([rx-92, feet-14, rx-16, feet+5], fill=(26, 24, 30))
    d.ellipse([rx+20, feet-14, rx+98, feet+5], fill=(26, 24, 30))
    # braccia enormi, pugni a terra / chest-beat
    beat = recoil
    d.line([rx-84, 430+ry, rx-118, 640+ry-70*beat], fill=(44, 40, 48), width=46)
    d.line([rx+84, 430+ry, rx+118, 640+ry-70*beat], fill=(50, 46, 54), width=46)
    d.ellipse([rx-146, 612+ry-84*beat, rx-88, 668+ry-84*beat], fill=(58, 52, 58))
    d.ellipse([rx+88, 612+ry-84*beat, rx+146, 668+ry-84*beat], fill=(58, 52, 58))
    # torso pelo carbone + petto tan
    d.ellipse([rx-104, 372+ry, rx+104, 640+ry], fill=(44, 40, 48))
    frng = np.random.default_rng(7)
    for _ in range(850):
        x = rx + frng.uniform(-96, 96); y = 392+ry + frng.uniform(0, 230)
        d.line([x, y, x+frng.uniform(-4, 4), y+12], fill=(66, 60, 70), width=2)
    d.ellipse([rx-64, 420+ry, rx-4, 512+ry], fill=(176, 138, 102))
    d.ellipse([rx+4, 420+ry, rx+64, 512+ry], fill=(188, 148, 110))
    # testa: brow pesante, occhio destro anatomico rosso (sx per chi guarda), cicatrice
    d.ellipse([rx-62, 252+ry, rx+62, 392+ry], fill=(52, 48, 56))
    d.ellipse([rx-44, 318+ry, rx+44, 392+ry], fill=(150, 116, 88))
    d.rectangle([rx-58, 292+ry, rx+58, 318+ry], fill=(36, 33, 40))
    d.ellipse([rx-40, 320+ry, rx-16, 344+ry], fill=(255, 36, 36))       # occhio rosso
    d.ellipse([rx-34, 326+ry, rx-27, 334+ry], fill=(255, 190, 190))
    d.line([rx+18, 318+ry, rx+42, 346+ry], fill=(210, 170, 150), width=5)  # cicatrice occhio sx
    d.ellipse([rx-14, 344+ry, rx+14, 362+ry], fill=(120, 90, 66))       # naso
    d.arc([rx-34, 352+ry, rx+34, 398+ry], 15, 165, fill=(60, 36, 30), width=7)
    for tx in (-24, 14):
        d.polygon([(rx+tx, 382+ry), (rx+tx+10, 382+ry), (rx+tx+5, 362+ry)], fill=(240, 234, 214))

def render(t, sim=True):
    img = BG.copy(); d = ImageDraw.Draw(img, "RGBA")
    (ax, ay), (rx, ry), roar, recoil, _ = body_pose(t)
    # anelli ruggito
    if roar > 0.25:
        for k in range(3):
            r = 40 + k*46 + 30*roar
            d.ellipse([ax+60-r, 516+ay-r*0.72, ax+60+r, 516+ay+r*0.72],
                      outline=(255, 206, 64, int(190*roar)), width=5)
    # pali stendardi
    d.line([38, 170, 38, 700], fill=(70, 52, 30), width=7)
    d.line([494, 170, 494, 700], fill=(70, 52, 30), width=7)
    draw_cloth(d, ban_l, (96, 44, 168), edge=(255, 196, 48))
    draw_cloth(d, ban_r, (96, 44, 168), edge=(255, 196, 48))
    draw_cloth(d, coat_l, (20, 22, 52), edge=(255, 196, 48))
    draw_cloth(d, coat_r, (24, 26, 58), edge=(255, 196, 48))
    draw_rival(d, rx, ry, recoil)
    draw_cloth(d, skirt, (74, 58, 44), edge=(44, 36, 30))
    draw_aion(d, ax, ay, roar)
    draw_cloth(d, tie, (255, 196, 48), spots=True)
    # braci animate
    for i in range(70):
        x = (i*83 + t*130*(1+i % 5)) % W; y = 880 - ((i*47 + t*90) % 480)
        d.ellipse([x-2, y-2, x+2, y+2], fill=(255, 160, 50, 200))
    return img

# prima: cloth rigido dritto (stato iniziale) al picco del ruggito
prima = render(1.35)
frames, diffs = [], []
prev = None
peak_metrics = {}
for i in range(N):
    t = i / FPS
    simulate_frame(t, 1/FPS)
    fr = render(t)
    frames.append(fr)
    if prev is not None:
        diffs.append(float(np.abs(np.asarray(fr, float) - np.asarray(prev, float)).mean()))
    prev = fr
    if i == 20:  # picco gust ~1.67s
        peak_metrics = {name: {"max_stretch": g.max_stretch, "mean_stretch": g.mean_stretch,
                               "tip_disp_px": float(np.linalg.norm(g.tip()[:2] - REST_TIP[id(g)][:2])),
                               "area": g.area()}
                        for name, g in zip(["cravatta", "coat_sx", "coat_dx", "gonnellino", "stendardo_sx", "stendardo_dx"], CLOTHS)}
dopo = frames[20]
frames_dir = os.path.join(OUT, "frames"); os.makedirs(frames_dir, exist_ok=True)
for i, fr in enumerate(frames):
    fr.save(os.path.join(frames_dir, f"f{i:03d}.png"))

# audio synth: gust whoosh + thump, loudnorm -14 LUFS in mux
sr = 48000; tt = np.arange(sr*3)/sr
noise = rng.normal(0, 1, len(tt))
kernel = np.ones(240)/240
whoosh = np.convolve(noise, kernel, mode="same") * np.exp(-((tt-1.45)/0.45)**2) * 2.4
thump = np.sin(2*np.pi*(58-18*tt)*tt) * np.exp(-((tt-1.8)/0.16)**2) * 0.9
roar_a = np.sin(2*np.pi*(96+40*np.sin(2*np.pi*7*tt))*tt) * np.exp(-((tt-1.35)/0.4)**2) * 0.5
audio = whoosh + thump + roar_a
audio = audio / max(np.abs(audio).max(), 1e-9) * 0.89
pcm = (audio*32767).astype(np.int16)
import wave
with wave.open(os.path.join(OUT, "audio.wav"), "wb") as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr); wf.writeframes(pcm.tobytes())
subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                "-i", os.path.join(frames_dir, "f%03d.png"), "-i", os.path.join(OUT, "audio.wav"),
                "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,volume=-2.4dB", "-shortest",
                os.path.join(OUT, "proof-3s.mp4")], check=True)
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "json", os.path.join(OUT, "proof-3s.mp4")],
                       capture_output=True, text=True)
duration = float(json.loads(probe.stdout)["format"]["duration"])
loud = subprocess.run(["ffmpeg", "-i", os.path.join(OUT, "proof-3s.mp4"),
                       "-af", "loudnorm=print_format=json", "-f", "null", "-"],
                      capture_output=True, text=True)
lufs = None
try:
    js = loud.stderr[loud.stderr.rindex("{"):loud.stderr.rindex("}")+1]
    lufs = float(json.loads(js)["input_i"])
except Exception:
    pass

# prima/dopo + contact
pd = Image.new("RGB", (W*2, H))
pd.paste(prima, (0, 0)); pd.paste(dopo, (W, 0))
pd = pd.resize((720, 640))
pd.save(os.path.join(OUT, "prima-dopo.png"))
contact = Image.new("RGB", (W*3//2, H//2))
for j, idx in enumerate([0, 9, 16, 20, 27, 35]):
    th = frames[idx].resize((W//2, H//4))
    contact.paste(th, ((j % 3)*(W//2), (j//3)*(H//4)))
contact.save(os.path.join(OUT, "contact.png"))

# metriche pixel sul dopo
arr = np.asarray(dopo, float)/255.0
mx, mn = arr.max(2), arr.min(2)
sat = float(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-9), 0).mean())
gray = arr.mean(2)
detail = float((np.abs(np.diff(gray, axis=0)).mean() + np.abs(np.diff(gray, axis=1)).mean())/2)
contrast = float(gray.std())
frozen = sum(1 for x in diffs if x < 0.01)
max_stretch = max(v["max_stretch"] for v in peak_metrics.values())
mean_stretch = float(np.mean([v["mean_stretch"] for v in peak_metrics.values()]))
gate = {
    "cloth": peak_metrics,
    "max_stretch_pct": round(max_stretch*100, 3),
    "mean_stretch_pct": round(mean_stretch*100, 3),
    "tip_cravatta_px": round(peak_metrics["cravatta"]["tip_disp_px"], 1),
    "tip_coat_px": round(max(peak_metrics["coat_sx"]["tip_disp_px"], peak_metrics["coat_dx"]["tip_disp_px"]), 1),
    "pixel": {"saturazione": round(sat, 4), "dettaglio": round(detail, 4), "contrasto": round(contrast, 4)},
    "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
    "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
    "frame_nativi": N, "fps_nativi": FPS, "fps_output": 24, "duplicazione_dichiarata": True, "durata_s": round(duration, 2),
    "motion_diff_media": round(float(np.mean(diffs)), 3), "frozen": frozen,
    "lufs_misurati": lufs,
    "scala_rivale_aion": 1.615, "megalodonti": 1,
    "gate_cloth": bool(max_stretch < 0.08 and peak_metrics["cravatta"]["tip_disp_px"] > 35 and frozen == 0),
    "gate_pixel_monitor": bool(sat >= 0.30 and detail >= 0.025 and contrast >= 0.14),
    "monitor_film3d": "FAIL (proof stilizzata, niente sculpt/skinning/strand veri)",
}
with open(os.path.join(OUT, "gate.json"), "w") as f:
    json.dump(gate, f, indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
