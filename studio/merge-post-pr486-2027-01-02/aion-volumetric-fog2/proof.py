import json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
from volumetric_fog2 import volumetric_fog, fbm

W, H, N = 360, 640, 24
OUT = os.path.dirname(os.path.abspath(__file__))

def scene(t):
    img = Image.new("RGB", (W, H)); d = ImageDraw.Draw(img, "RGBA")
    for y in range(H):  # cielo viola-notte
        f = y / H
        d.line([(0, y), (W, y)], fill=(int(18+40*f), int(10+18*f), int(48+30*f)))
    d.ellipse([W*0.74, 30, W*0.74+52, 82], fill=(235, 240, 255))  # luna
    for cx, hh in [(40, 210), (320, 240), (180, 150)]:  # vulcani + lava
        d.polygon([(cx-90, 430), (cx, 430-hh), (cx+90, 430)], fill=(42, 30, 58))
        d.polygon([(cx-16, 430-hh+26), (cx, 430-hh), (cx+16, 430-hh+26)], fill=(255, 90, 20))
    d.ellipse([-60, 430, W+60, 700], fill=(52, 44, 66))          # piattaforma
    d.ellipse([-60, 430, W+60, 700], outline=(255, 170, 30), width=5)
    d.ellipse([-40, 520, W+40, 690], fill=(20, 140, 150))        # fossato turchese
    d.polygon([(300, 585), (318, 548), (330, 588)], fill=(30, 60, 80))  # 1 megalodonte
    # Aion sinistra 2.6m: testa squalo grigio-blu, criniera oro, smoking, cravatta oro
    bob = int(4*np.sin(t*6))
    for a in range(0, 360, 24):
        import math
        x, y = 105+34*math.cos(math.radians(a)), 330+bob+34*math.sin(math.radians(a))
        d.ellipse([x-15, y-15, x+15, y+15], fill=(240, 175, 30))
    d.ellipse([78, 300+bob, 132, 362+bob], fill=(90, 140, 165))
    d.polygon([(128, 322+bob), (152, 334+bob), (128, 346+bob)], fill=(90, 140, 165))
    d.ellipse([112, 318+bob, 122, 328+bob], fill=(10, 10, 20))
    d.rectangle([126, 340+bob, 134, 352+bob], fill=(255, 200, 40))  # 1 dente oro
    d.rounded_rectangle([80, 360+bob, 132, 470+bob], 18, fill=(16, 16, 34))
    d.polygon([(100, 366+bob), (112, 366+bob), (106, 420+bob)], fill=(240, 180, 40))
    # Rivale destra 4.2m (scala 1.615): gorilla carbone, solo occhio destro rosso
    rb = int(3*np.sin(t*6+1))
    d.rounded_rectangle([215, 300+rb, 325, 500+rb], 42, fill=(38, 34, 44))
    d.ellipse([238, 238+rb, 312, 318+rb], fill=(52, 46, 56))
    d.ellipse([252, 330+rb, 302, 420+rb], fill=(150, 115, 85))   # petto tan
    d.ellipse([288, 268+rb, 300, 280+rb], fill=(255, 40, 30))    # occhio dx rosso
    d.line([(250, 272+rb), (262, 280+rb)], fill=(20, 18, 24), width=4)  # cicatrice sx
    rng = np.random.default_rng(7)
    for _ in range(500):  # stelle
        x, y = rng.integers(0, W), rng.integers(0, 300)
        d.point((x, y), fill=(220, 225, 255))
    for _ in range(900):  # pubblico tribune + speckle basalto
        x, y = rng.integers(0, W), rng.integers(400, 560)
        c = tuple(int(v) for v in rng.integers(60, 230, 3))
        d.ellipse([x, y, x+3, y+3], fill=c)
    for _ in range(160):  # braci
        x, y = rng.integers(0, W), rng.integers(200, H)
        d.ellipse([x, y, x+2, y+2], fill=(255, int(rng.integers(120, 200)), 40))
    depth = np.full((H, W), 1.0, np.float32)
    depth[430:, :] = 0.45; depth[520:, :] = 0.55
    depth[290:480, 60:160] = 0.22; depth[230:510, 210:330] = 0.28
    return np.asarray(img, np.float32)/255.0, depth

def metrics(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-6), 0).mean())
    g = a.mean(2); det = float(np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean())/2
    return sat, det, float(g.std())

frames, before_m, after_m, trans_l = [], [], [], []
for i in range(N):
    t = i/12.0
    img, depth = scene(t)
    small_i = np.asarray(Image.fromarray((img*255).astype(np.uint8)).resize((180, 320)), np.float32)/255
    small_d = np.asarray(Image.fromarray((depth*255).astype(np.uint8)).resize((180, 320)), np.float32)/255
    fog, tr = volumetric_fog(small_i, small_d, t)
    fog = np.asarray(Image.fromarray((fog*255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32)/255
    # dettaglio fine preservato: fog guida solo la luce, micro-contrasto dalla scena
    blur = np.asarray(Image.fromarray((img*255).astype(np.uint8)).resize((90, 160)).resize((W, H), Image.BILINEAR), np.float32)/255
    out = np.clip(fog + (img - blur) * 1.25, 0, 1)
    before_m.append(metrics(img)); after_m.append(metrics(out)); trans_l.append(tr)
    frames.append((out*255).astype(np.uint8))

bm = np.mean(before_m, 0); am = np.mean(after_m, 0)
diffs = [float(np.abs(frames[i].astype(int)-frames[i-1].astype(int)).mean()) for i in range(1, N)]
frozen = sum(1 for x in diffs if x < 0.05)
img0, _ = scene(0.4)
pd = Image.new("RGB", (W*2, H))
pd.paste(Image.fromarray((img0*255).astype(np.uint8)), (0, 0))
pd.paste(Image.fromarray(frames[5]), (W, 0)); pd.save(f"{OUT}/prima-dopo.png")
ct = Image.new("RGB", (W*3//2, H//2))
for k, idx in enumerate([0, 8, 16]):
    ct.paste(Image.fromarray(frames[idx]).resize((W//2, H//2)), (k*W//2, 0))
ct.save(f"{OUT}/contact.png")
for i, fr in enumerate(frames):
    Image.fromarray(fr).resize((540, 960), Image.BILINEAR).save(f"/tmp/vf2_{i:03d}.png")
subprocess.run(["ffmpeg", "-y", "-framerate", "12", "-i", "/tmp/vf2_%03d.png",
                "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                f"{OUT}/proof-2s.mp4"], capture_output=True)
gate = {
 "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
 "prima": {"saturazione": round(float(bm[0]),4), "dettaglio": round(float(bm[1]),4), "contrasto": round(float(bm[2]),4)},
 "dopo": {"saturazione": round(float(am[0]),4), "dettaglio": round(float(am[1]),4), "contrasto": round(float(am[2]),4)},
 "transmittanza_media": round(float(np.mean(trans_l)),4),
 "frame_nativi": N, "fps_nativi": 12, "output": "540x960 24fps duplicazione dichiarata",
 "motion_media": round(float(np.mean(diffs)),3), "frozen": frozen,
 "invarianti": "Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro rosso; 1 megalodonte; niente testo",
 "gate_pixel": "PASS" if am[0]>=0.30 and am[1]>=0.025 and am[2]>=0.14 else "FAIL (vedi assi)",
 "monitor_film3d": "FAIL — fog volumetrica vera su scena proof stilizzata, niente sculpt/skinning/strand",
}
json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
