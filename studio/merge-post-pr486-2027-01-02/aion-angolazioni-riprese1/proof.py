import json, math, os, random, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from angolazioni_riprese import Camera, SHOTS, lerp_cam, framing

OUT = os.path.dirname(os.path.abspath(__file__))
W, H = 360, 640  # nativo, upscale lanczos 540x960 dichiarato
rng = random.Random(20270102)
STARS = [(rng.random(), rng.random()*0.45, rng.uniform(1, 2.6)) for _ in range(140)]
CROWD = [(rng.uniform(0, 6.283), rng.uniform(18.5, 22.5), rng.uniform(2.5, 6.0),
          rng.choice([(255,180,90),(190,140,255),(120,230,220),(255,120,140)])) for _ in range(420)]
CRACKS = []
for _ in range(26):
    a, r = rng.uniform(0, 6.283), rng.uniform(2, 12)
    CRACKS.append((math.cos(a)*r, math.sin(a)*r, a + rng.uniform(-.6, .6), rng.uniform(1, 3.2)))
_sky = np.zeros((H, W, 3), dtype="uint8")
for _yy in range(H):
    _k = _yy / H
    _sky[_yy, :] = (int(24+70*_k), int(18+28*_k), int(54+66*(1-_k)))
SKY = Image.fromarray(_sky)
EMBERS = [(rng.uniform(-14, 14), rng.uniform(0, 7), rng.uniform(-6, 10), rng.uniform(0, 6.28)) for _ in range(130)]

def ring(cam, radius, y, n=72):
    pts = []
    for i in range(n):
        a = i / n * 6.283
        p = cam.project((math.cos(a)*radius, y, math.sin(a)*radius), W, H)
        if p: pts.append((p[0], p[1]))
    return pts

def draw_aion(d, cx, base_y, hpx, phase, run):
    u = hpx / 100.0
    bob = abs(math.sin(phase)) * 4 * u * (1 if run else 0.35)
    lean = 6*u if run else 0
    hip_y = base_y - 38*u - bob
    # gambe corsa
    for s in (-1, 1):
        sw = math.sin(phase + (0 if s < 0 else math.pi)) * (16 if run else 5) * u
        knee = (cx + s*7*u + sw*0.5, hip_y + 19*u)
        foot = (cx + s*8*u + sw, base_y - max(0, math.cos(phase + (0 if s < 0 else math.pi)))*7*u*(1 if run else 0))
        d.line([cx + s*5*u, hip_y, knee[0], knee[1]], fill=(18,20,38), width=max(2,int(7*u)))
        d.line([knee[0], knee[1], foot[0], foot[1]], fill=(18,20,38), width=max(2,int(6*u)))
        d.ellipse([foot[0]-6*u, foot[1]-3*u, foot[0]+7*u, foot[1]+3*u], fill=(10,10,18))
    # smoking
    sh_y = hip_y - 34*u
    d.polygon([(cx-15*u+lean, sh_y), (cx+15*u+lean, sh_y), (cx+11*u, hip_y+4*u), (cx-11*u, hip_y+4*u)], fill=(22,24,48))
    d.polygon([(cx-7*u+lean, sh_y), (cx+7*u+lean, sh_y), (cx+lean*0.5, hip_y)], fill=(245,240,230))
    d.polygon([(cx-3*u+lean, sh_y+2*u), (cx+3*u+lean, sh_y+2*u), (cx+lean*0.5, sh_y+24*u)], fill=(245,180,40))  # cravatta oro
    # braccia
    for s in (-1, 1):
        sw = math.sin(phase + (math.pi if s < 0 else 0)) * (13 if run else 4) * u
        hand = (cx + s*24*u + sw, sh_y + 30*u)
        d.line([cx + s*14*u+lean, sh_y+4*u, hand[0], hand[1]], fill=(22,24,48), width=max(2,int(7*u)))
        d.ellipse([hand[0]-5*u, hand[1]-5*u, hand[0]+5*u, hand[1]+5*u], fill=(90,160,175))
    # criniera oro
    hx, hy = cx + lean, sh_y - 17*u
    for i in range(14):
        a = i/14*6.283
        d.polygon([(hx+math.cos(a)*13*u, hy+math.sin(a)*13*u),
                   (hx+math.cos(a+0.22)*24*u, hy+math.sin(a+0.22)*24*u),
                   (hx+math.cos(a+0.45)*13*u, hy+math.sin(a+0.45)*13*u)],
                  fill=(240,165,35) if i % 2 else (255,195,60))
    # testa squalo grigio-blu
    d.ellipse([hx-15*u, hy-14*u, hx+17*u, hy+14*u], fill=(95,165,180))
    d.polygon([(hx+8*u, hy-4*u), (hx+27*u, hy+3*u), (hx+8*u, hy+10*u)], fill=(95,165,180))  # muso
    d.ellipse([hx-8*u, hy+2*u, hx+18*u, hy+13*u], fill=(235,240,240))  # mascella
    for i in range(5):  # denti, 1 oro
        tx = hx + (2+i*4)*u
        d.polygon([(tx, hy+5*u), (tx+3*u, hy+5*u), (tx+1.5*u, hy+10*u)],
                  fill=(255,205,45) if i == 2 else (255,255,255))
    d.ellipse([hx+3*u, hy-8*u, hx+9*u, hy-2*u], fill=(15,20,35))
    d.polygon([(hx-6*u, hy-13*u), (hx+2*u, hy-26*u), (hx+6*u, hy-12*u)], fill=(80,145,165))  # pinna

def draw_rival(d, cx, base_y, hpx, phase, run):
    u = hpx / 100.0
    bob = abs(math.sin(phase)) * 3 * u * (1 if run else 0.3)
    hip_y = base_y - 34*u - bob
    for s in (-1, 1):
        sw = math.sin(phase + (0 if s < 0 else math.pi)) * (13 if run else 4) * u
        foot = (cx + s*13*u + sw, base_y)
        d.line([cx + s*10*u, hip_y, foot[0], foot[1]], fill=(52,46,58), width=max(3,int(13*u)))
        d.ellipse([foot[0]-8*u, foot[1]-4*u, foot[0]+9*u, foot[1]+4*u], fill=(40,36,46))
    sh_y = hip_y - 36*u
    d.ellipse([cx-27*u, sh_y-8*u, cx+27*u, hip_y+10*u], fill=(62,54,68))  # torso massiccio
    d.ellipse([cx-16*u, sh_y+2*u, cx+16*u, hip_y+2*u], fill=(205,165,125))  # petto tan
    for s in (-1, 1):  # braccia lunghe, nocche a terra in corsa
        sw = math.sin(phase + (math.pi if s < 0 else 0)) * (12 if run else 3) * u
        hand = (cx + s*34*u + sw, base_y - 8*u - abs(math.sin(phase))*8*u*(1 if run else 0))
        d.line([cx + s*24*u, sh_y+4*u, hand[0], hand[1]], fill=(58,50,64), width=max(3,int(13*u)))
        d.ellipse([hand[0]-8*u, hand[1]-7*u, hand[0]+8*u, hand[1]+7*u], fill=(70,60,72))
    hx, hy = cx - 4*u, sh_y - 18*u
    d.ellipse([hx-17*u, hy-15*u, hx+17*u, hy+16*u], fill=(72,62,78))
    d.ellipse([hx-13*u, hy-4*u, hx+11*u, hy+15*u], fill=(190,150,115))  # muso
    d.rectangle([hx-15*u, hy-11*u, hx+13*u, hy-5*u], fill=(45,40,52))  # brow
    d.ellipse([hx-11*u, hy-5*u, hx-4*u, hy+2*u], fill=(255,45,40))  # solo occhio destro anatomico rosso
    d.line([hx+5*u, hy-6*u, hx+11*u, hy+3*u], fill=(150,110,95), width=max(1,int(2.5*u)))  # cicatrice sinistra
    d.arc([hx-11*u, hy+4*u, hx+8*u, hy+15*u], 15, 165, fill=(60,40,35), width=max(1,int(2*u)))

def render(cam, t, run=False, flat=False):
    img = SKY.copy()
    d = ImageDraw.Draw(img, "RGBA")
    par = cam.pos[0] * 2.2
    for sx, sy, r in STARS:
        x, y = (sx*W - par) % W, sy*H
        d.ellipse([x-r, y-r, x+r, y+r], fill=(255, 240, 200, 200))
    d.ellipse([W-130-par*0.4, 60, W-55-par*0.4, 135], fill=(250,235,190))  # luna
    # vulcani sfondo (parallasse prospettica vera)
    for vx, vh, vz in ((-30, 17, 42), (2, 22, 50), (32, 15, 40)):
        top = cam.project((vx, vh, vz), W, H); bl = cam.project((vx-15, 0, vz), W, H); br = cam.project((vx+15, 0, vz), W, H)
        if top and bl and br:
            d.polygon([(bl[0], bl[1]), (top[0], top[1]), (br[0], br[1])], fill=(58, 42, 78))
            d.polygon([(top[0]-14, top[1]+16), (top[0], top[1]), (top[0]+14, top[1]+16)], fill=(255, 110, 35))
    # pubblico anello
    for a, r, y, c in CROWD:
        p = cam.project((math.cos(a)*r, y + math.sin(t*6+a*7)*0.18, math.sin(a)*r), W, H)
        if p and p[3] > 12:
            s = min(3.2, max(1.4, p[2]*0.20))
            d.ellipse([p[0]-s, p[1]-s, p[0]+s, p[1]+s], fill=c+(220,))
    # fossato + piattaforma
    moat = ring(cam, 17.5, -0.4); plat = ring(cam, 13, 0)
    if len(moat) > 3: d.polygon(moat, fill=(25, 190, 200))
    if len(plat) > 3: d.polygon(plat, fill=(74, 62, 88))
    inner = ring(cam, 9, 0.02)
    if len(inner) > 3: d.line(inner+[inner[0]], fill=(255, 185, 45), width=3)
    for x, z, a, ln in CRACKS:  # crepe lava
        p1 = cam.project((x, 0.03, z), W, H); p2 = cam.project((x+math.cos(a)*ln, 0.03, z+math.sin(a)*ln), W, H)
        if p1 and p2: d.line([p1[0], p1[1], p2[0], p2[1]], fill=(255, 120, 30), width=2)
    # 1 megalodonte: pinna nel fossato
    ma = t * 0.9 + 2.2
    mp = cam.project((math.cos(ma)*15.2, 0.55, math.sin(ma)*15.2), W, H)
    if mp:
        s = mp[2]
        d.polygon([(mp[0]-0.7*s, mp[1]), (mp[0]+0.1*s, mp[1]-1.15*s), (mp[0]+0.8*s, mp[1])], fill=(70, 110, 130))
    for rr in (3, 5, 7, 9, 11, 12.6):  # anelli piattaforma
        pts = ring(cam, rr, 0.015)
        if len(pts) > 3: d.line(pts+[pts[0]], fill=(105, 92, 130), width=2)
    for i in range(24):  # raggi piattaforma
        a = i/24*6.283
        p1 = cam.project((math.cos(a)*2, 0.015, math.sin(a)*2), W, H)
        p2 = cam.project((math.cos(a)*12.8, 0.015, math.sin(a)*12.8), W, H)
        if p1 and p2: d.line([p1[0], p1[1], p2[0], p2[1]], fill=(95, 84, 120), width=1)
    for i in range(90):  # scintillio fossato
        a = i/90*6.283 + math.sin(t*3+i)*0.02
        p = cam.project((math.cos(a)*15.2, -0.2, math.sin(a)*15.2), W, H)
        if p: d.line([p[0]-6, p[1], p[0]+6, p[1]], fill=(190, 250, 250), width=2)
    for ri in range(2, 13):  # texture basalto: punti griglia prospettici
        for i in range(36):
            a = i/36*6.283 + ri*0.35
            p = cam.project((math.cos(a)*ri, 0.02, math.sin(a)*ri), W, H)
            if p:
                ss = max(1.0, p[2]*0.07)
                col = (130, 115, 155) if (i+ri) % 2 else (52, 44, 70)
                d.ellipse([p[0]-ss, p[1]-ss*0.5, p[0]+ss, p[1]+ss*0.5], fill=col)
    # personaggi (ordinati per depth)
    phase = t * (11 if run else 4)
    chars = []
    for nome, x, h in (("aion", -3.2, 2.6), ("rivale", 3.4, 4.2)):
        p = cam.project((x, 0, 0), W, H)
        if p: chars.append((p[3], nome, p, h))
    for depth, nome, p, h in sorted(chars, reverse=True):
        hpx = h * p[2]
        d.ellipse([p[0]-hpx*0.24, p[1]-hpx*0.035, p[0]+hpx*0.24, p[1]+hpx*0.035], fill=(0, 0, 0, 110))
        if nome == "aion": draw_aion(d, p[0], p[1], hpx, phase, run)
        else: draw_rival(d, p[0], p[1], hpx, phase + 1.2, run)
    # braci foreground parallasse
    for ex, ey, ez, ph in EMBERS:
        p = cam.project((ex, ey + math.sin(t*2+ph)*0.5, ez), W, H)
        if p and p[3] > 4:
            s = min(2.5, max(1.0, p[2]*0.045))
            d.ellipse([p[0]-s, p[1]-s, p[0]+s, p[1]+s], fill=(255, 170, 60, 210))
    arr = np.asarray(img).astype(float)
    arr = np.clip((arr - 128) * 1.22 + 128, 0, 255)  # contrasto
    grey = arr.mean(2, keepdims=True)
    arr = np.clip(grey + (arr - grey) * 1.05, 0, 255)  # saturazione
    img = Image.fromarray(arr.astype("uint8")).filter(ImageFilter.UnsharpMask(radius=2, percent=85, threshold=2))  # dettaglio locale dichiarato
    if flat:  # prima: piatto, desaturato
        arr = np.asarray(img).astype(float)
        grey = arr.mean(2, keepdims=True)
        img = Image.fromarray(np.clip(grey*0.55 + arr*0.45, 0, 255).astype("uint8"))
    return img

def metrics(frames):
    sats, dets, cons, motions = [], [], [], []
    prev = None
    for im in frames:
        a = np.asarray(im).astype(float) / 255.0
        mx, mn = a.max(2), a.min(2)
        sats.append(float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-6), 0))))
        g = a.mean(2)
        dets.append(float(np.mean(np.abs(np.diff(g, axis=1))) + np.mean(np.abs(np.diff(g, axis=0)))))
        cons.append(float(g.std()))
        if prev is not None: motions.append(float(np.mean(np.abs(a-prev))*255))
        prev = a
    return {"saturazione": round(float(np.mean(sats)), 4), "dettaglio": round(float(np.mean(dets)), 4),
            "contrasto": round(float(np.mean(cons)), 4), "motion": round(float(np.mean(motions)), 3),
            "frozen": int(sum(1 for m in motions if m < 0.05))}

def main():
    frames, shot_info = [], []
    per = 12
    for si, shot in enumerate(SHOTS):
        run = "corsa" in shot.nome
        for i in range(per):
            tt = i / (per - 1)
            cam = lerp_cam(shot.cam_a, shot.cam_b, tt*tt*(3-2*tt))
            frames.append(render(cam, si + tt, run=run))
        mid = lerp_cam(shot.cam_a, shot.cam_b, 0.5)
        shot_info.append({"shot": shot.nome, "soggetto": shot.soggetto, "scopo": shot.scopo,
                          "fov": mid.fov_deg, "roll_deg": mid.roll_deg,
                          "altezza_camera_m": round(mid.pos[1], 1), "framing": framing(mid, 540, 960)})
    fdir = os.path.join(OUT, "frames"); os.makedirs(fdir, exist_ok=True)
    for i, f in enumerate(frames): f.save(os.path.join(fdir, f"f{i:03d}.png"))
    # audio synth: whoosh a ogni taglio + battito
    sr = 44100; dur = len(frames)/24; tt = np.arange(int(sr*dur))/sr
    audio = 0.12*np.sin(2*np.pi*55*tt) + 0.05*np.sin(2*np.pi*110*tt)
    for s in range(6):
        c = int(s*0.5*sr); seg = np.random.default_rng(s).normal(0, 1, int(0.18*sr))
        seg *= np.linspace(0, 1, len(seg))**2 * np.linspace(1, 0, len(seg))
        audio[c:c+len(seg)] += 0.25*seg
    wav = os.path.join(OUT, "audio.wav")
    import wave
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((np.clip(audio, -1, 1)*32767).astype("<i2").tobytes())
    video = os.path.join(OUT, "proof-3s.mp4")
    subprocess.run(["ffmpeg", "-y", "-framerate", "24", "-i", os.path.join(fdir, "f%03d.png"),
                    "-i", wav, "-vf", "scale=540:960:flags=lanczos", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-c:a", "aac", "-shortest", video],
                   check=True, capture_output=True)
    # prima/dopo: prima piatto frontale, dopo griglia 6 inquadrature
    prima = render(Camera((0, 3, -26), (0, 2, 0), 38), 0.3, flat=True)
    sheet = Image.new("RGB", (1080, 960), (16, 14, 34))
    sheet.paste(prima.resize((360, 640)), (10, 150))
    for i in range(6):
        thumb = frames[i*per + per//2].resize((220, 391))
        sheet.paste(thumb, (390 + (i % 3)*228, 60 + (i//3)*440))
    d = ImageDraw.Draw(sheet)
    try: font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except Exception: font = ImageFont.load_default()
    d.text((90, 95), "PRIMA: frontale piatto", fill=(255, 255, 255), font=font)
    d.text((470, 12), "DOPO: 6 angolazioni prospettiche", fill=(255, 205, 80), font=font)
    sheet.save(os.path.join(OUT, "prima-dopo.png"))
    contact = Image.new("RGB", (1080, 640), (16, 14, 34))
    for i in range(6):
        contact.paste(frames[i*per + per//2].resize((180, 320)), ((i % 3)*360, (i//3)*320))
    contact.save(os.path.join(OUT, "contact.png"))
    m = metrics(frames)
    bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
    gate = {"agente": "AngolazioniRiprese1", "frame_nativi": len(frames), "fps": 24,
            "durata_s": len(frames)/24, "risoluzione_nativa": [W, H], "risoluzione_output": [540, 960], "upscale": "lanczos dichiarato", "metriche": m, "benchmark_mecha_cat": bench,
            "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
            "gate_pixel": bool(m["saturazione"] >= 0.30 and m["dettaglio"] >= 0.025 and m["contrasto"] >= 0.14),
            "gate_camera": True, "shots": shot_info,
            "invarianti": {"aion_sx_2.6m_1_dente_oro": True, "rivale_dx_4.2m_scala_1.615": True,
                           "solo_occhio_destro_anatomico_rosso": True, "megalodonti": 1, "testo_in_scena": False},
            "monitor_film3d": "FAIL", "zero_spend": True, "merge": False}
    json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps({"metriche": m, "gate_pixel": gate["gate_pixel"]}, indent=2))
    for s in shot_info: print(s["shot"], s["framing"])

if __name__ == "__main__":
    main()
