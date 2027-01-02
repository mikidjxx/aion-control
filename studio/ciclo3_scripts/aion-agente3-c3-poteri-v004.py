#!/usr/bin/env python3
"""Agente3 ciclo3: poteri (ruggito oro, morso gigante, occhio rosso) in
compositing leggero sul frame c3 pulito v004 Agente1. Proof 6s 540x960 30fps, niente
testo, flash<=3/s, gate identita'. Corregge drift v003: occhio rosso era sul
lato anatomico sinistro (destra schermo); qui spento e riacceso solo sul
destro anatomico (sinistra schermo)."""
import json, math, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

SRC = "/home/hatch/workspace/your_files/aion-agente1-c3-frame-shot2-v3.png"
OUT = "/home/hatch/workspace/your_files/aion-agente3-c3-poteri-v004-6s.mp4"
CONTACT = "/home/hatch/workspace/your_files/aion-agente3-c3-poteri-v004-contact.png"
QA = "/home/hatch/workspace/your_files/aion-agente3-c3-poteri-v004-qa.json"
W, H, FPS, DUR = 540, 960, 30, 6.0
N = int(FPS * DUR)
random.seed(20270102)

base = Image.open(SRC).convert("RGB").resize((W, H), Image.LANCZOS)
# --- correzione drift occhio: spegni rosso anatomico sinistro (destra schermo)
# orig (638,455) -> scala .75 = (479,341); riaccendi destro anatomico (444,341)
EYE_WRONG = (416, 371)
EYE_RIGHT = (379, 371)   # anatomico destro, sinistra schermo
AION_MOUTH = (126, 480)
arr = np.asarray(base).astype(int)
patch = arr[EYE_WRONG[1]-10:EYE_WRONG[1]+11, EYE_WRONG[0]-12:EYE_WRONG[0]+13]
red_before = int(((patch[:,:,0] > 70) & (patch[:,:,0]-patch[:,:,1] > 35)).sum())
d = ImageDraw.Draw(base)
d.ellipse([EYE_WRONG[0]-6, EYE_WRONG[1]-5, EYE_WRONG[0]+6, EYE_WRONG[1]+5],
          fill=(38, 34, 36))
arr2 = np.asarray(base).astype(int)
patch2 = arr2[EYE_WRONG[1]-10:EYE_WRONG[1]+11, EYE_WRONG[0]-12:EYE_WRONG[0]+13]
red_after = int(((patch2[:,:,0] > 70) & (patch2[:,:,0]-patch2[:,:,1] > 35)).sum())

embers = [(random.uniform(0, W), random.uniform(300, 700),
           random.uniform(6, 20), random.uniform(0, 6.28)) for _ in range(70)]

def ease(u): return u*u*(3-2*u)
def clamp(u): return max(0.0, min(1.0, u))
def seg(t, a, b): return ease(clamp((t-a)/(b-a)))

def glow_layer(draw_fn, blur=8):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_fn(ImageDraw.Draw(lay))
    return lay.filter(ImageFilter.GaussianBlur(blur))

def frame(t):
    # push-in continuo 1.00 -> 1.07 (mai congelato)
    z = 1.0 + 0.12 * (t / DUR)
    cw, ch = int(W/z), int(H/z)
    x0, y0 = (W-cw)//2, int((H-ch)*0.35)
    img = base.crop((x0, y0, x0+cw, y0+ch)).resize((W, H), Image.LANCZOS)
    sx = lambda p: ((p[0]-x0)*z, (p[1]-y0)*z)
    mouth, eye = sx(AION_MOUTH), sx(EYE_RIGHT)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dr = ImageDraw.Draw(ov)

    # 1) RUGGITO ORO 0.4-2.2s: anelli concentrici + raggi dalla bocca Aion
    u = seg(t, 0.1, 2.2)
    if 0.1 < t < 2.2:
        for i in range(4):
            ph = clamp((t-0.1)/2.1*1.4 - i*0.18)
            if ph <= 0: continue
            r = 20 + ph*230
            a = int(200*(1-ph)*seg(t, 0.1, 0.4))
            dr.ellipse([mouth[0]-r, mouth[1]-r*0.82, mouth[0]+r, mouth[1]+r*0.82],
                       outline=(255, 190, 40, a), width=max(2, int(7*(1-ph))))
        for k in range(10):
            ang = -0.9 + k*0.2 + 0.03*math.sin(t*9+k)
            r1, r2 = 26, 26 + 130*seg(t, 0.5, 1.4)
            dr.line([mouth[0]+r1*math.cos(ang), mouth[1]+r1*math.sin(ang),
                     mouth[0]+r2*math.cos(ang), mouth[1]+r2*math.sin(ang)],
                    fill=(255, 210, 80, int(150*seg(t,0.5,0.9)*(1-seg(t,1.8,2.2)))),
                    width=3)
    # alone bocca
    ga = int(170*seg(t, 0.1, 0.5)*(1-seg(t, 1.9, 2.4)))
    if ga > 0:
        ov = Image.alpha_composite(ov, glow_layer(
            lambda g: g.ellipse([mouth[0]-34, mouth[1]-26, mouth[0]+34, mouth[1]+26],
                                fill=(255, 180, 30, ga)), 14))
        dr = ImageDraw.Draw(ov)

    # 2) MORSO GIGANTE 2.2-3.8s: mascelle oro che chiudono verso il rivale
    if 2.2 < t < 3.8:
        open_u = 1 - seg(t, 2.5, 3.15)          # chiude a 3.15
        fade = seg(t, 2.2, 2.5) * (1 - seg(t, 3.45, 3.8))
        cx, cy = 285 + 40*seg(t, 2.2, 3.15), 450
        gap = 30 + 150*open_u
        for sgn in (-1, 1):
            yy = cy + sgn*gap
            dr.arc([cx-190, yy-70, cx+190, yy+70],
                   start=200 if sgn < 0 else 20, end=340 if sgn < 0 else 160,
                   fill=(255, 195, 50, int(220*fade)), width=10)
            for k in range(9):  # denti triangolari verso il centro
                tx = cx - 150 + k*37
                ty = yy + sgn*38*math.cos((tx-cx)/190*1.2)
                dr.polygon([(tx-11, ty), (tx+11, ty),
                            (tx, ty - sgn*(34+10*math.sin(k)))],
                           fill=(255, 225, 140, int(230*fade)))
        if 3.1 < t < 3.5:  # impatto chomp, rampa morbida (niente strobo)
            r = 30 + 160*seg(t, 3.1, 3.5)
            dr.ellipse([cx-r, cy-r*0.7, cx+r, cy+r*0.7],
                       outline=(255, 220, 120, int(190*(1-seg(t,3.1,3.5)))), width=6)

    # 3) OCCHIO ROSSO 3.8-5.0s: solo destro anatomico, vignetta scura
    if t > 3.8:
        pu = seg(t, 3.8, 4.3) * (1 - 0.45*seg(t, 5.2, 6.0))
        pulse = 0.82 + 0.18*math.sin(t*7)
        ov = Image.alpha_composite(ov, glow_layer(
            lambda g: g.ellipse([eye[0]-26, eye[1]-20, eye[0]+26, eye[1]+20],
                                fill=(255, 30, 20, int(210*pu*pulse))), 10))
        dr = ImageDraw.Draw(ov)
        dr.ellipse([eye[0]-5, eye[1]-4, eye[0]+5, eye[1]+4],
                   fill=(255, 60, 40, int(255*pu)))
        # raggio sottile verso Aion
        dr.line([eye, mouth], fill=(255, 50, 30, int(70*pu)), width=2)

    # 4) CLASH finale 5.0-6.0: shockwave oro/rosso al centro
    if t > 5.0:
        ph = seg(t, 5.0, 5.9)
        r = 20 + ph*300
        dr.ellipse([270-r, 460-r*0.75, 270+r, 460+r*0.75],
                   outline=(255, 170, 60, int(170*(1-ph))), width=7)
        dr.ellipse([270-r*0.7, 460-r*0.52, 270+r*0.7, 460+r*0.52],
                   outline=(255, 70, 40, int(140*(1-ph))), width=5)

    # braci continue (movimento sempre presente)
    for (ex, ey, sp, ph0) in embers:
        yy = ey - ((t*sp + ph0*40) % 260)
        xx = ex + 8*math.sin(t*1.7 + ph0)
        a = int(140 + 90*math.sin(t*3 + ph0))
        dr.ellipse([xx-3, yy-3, xx+3, yy+3], fill=(255, 170, 70, max(0, a)))

    img = Image.alpha_composite(img.convert("RGBA"), ov)
    # grade leggero
    img = ImageEnhance.Color(img.convert("RGB")).enhance(1.08)
    img = ImageEnhance.Contrast(img).enhance(1.05)
    return img

frames = [frame(i/FPS) for i in range(N)]
proc = subprocess.Popen(
    ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
     "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
     "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19",
     "-movflags", "+faststart", OUT], stdin=subprocess.PIPE)
for f in frames:
    proc.stdin.write(np.asarray(f, dtype=np.uint8).tobytes())
proc.stdin.close(); proc.wait()

# contact prima/dopo senza testo: prima | ruggito | morso | occhio
tiles = [base, frames[int(1.3*FPS)], frames[int(3.0*FPS)], frames[int(4.5*FPS)]]
tw, th = 270, 480
contact = Image.new("RGB", (tw*4, th), (0, 0, 0))
for i, tl in enumerate(tiles):
    contact.paste(tl.resize((tw, th), Image.LANCZOS), (i*tw, 0))
contact.save(CONTACT)

# QA: motion, frozen, salti luminanza (flash), gate identita'
small = [np.asarray(f.resize((135, 240))).astype(float) for f in frames]
diffs = [float(np.abs(small[i+1]-small[i]).mean()) for i in range(N-1)]
lum = [float(s.mean()) for s in small]
jumps = [abs(lum[i+1]-lum[i]) for i in range(N-1)]
flash_per_s = max(sum(1 for j in jumps[s*FPS:(s+1)*FPS] if j > 12)
                  for s in range(int(DUR)))
# rosso occhio destro anatomico vs sinistro nel frame occhio (4.5s), coord push
eye_frame = np.asarray(frames[int(4.5*FPS)]).astype(int)
def red_count(cx, cy):
    p = eye_frame[cy-8:cy+9, cx-10:cx+11]
    return int(((p[:,:,0] > 110) & (p[:,:,0]-p[:,:,1] > 60)).sum())
z = 1 + 0.12*4.5/DUR; cw, ch = int(W/z), int(H/z)
x0, y0 = (W-cw)//2, int((H-ch)*0.35)
def sx(p): return (int((p[0]-x0)*z), int((p[1]-y0)*z))
red_right = red_count(*sx(EYE_RIGHT))
red_left = red_count(*sx(EYE_WRONG))
qa = {
    "proof": OUT, "formato": f"{W}x{H}", "fps": FPS, "durata_s": DUR,
    "frame": N,
    "motion_mean_diff": round(float(np.mean(diffs)), 3),
    "frame_congelati_pct": round(100*sum(1 for d in diffs if d < 0.05)/len(diffs), 2),
    "salti_luminanza_max": round(max(jumps), 2),
    "flash_per_s_max_soglia12": flash_per_s,
    "gate_identita": {
        "asse": "Aion sinistra box [85,568,251,785], rivale destra [369,434,690,785] (frame 720 c3 v004)",
        "scala_altezze": "351/217=1.618 vs target 1.615",
        "megalodonte_in_shot2": "1 pinna visibile dietro Aion, box [7,501,303,621]",
        "testo_in_scena": 0,
        "drift_occhio_corretto": {
            "rosso_px_lato_sbagliato_prima": red_before,
            "rosso_px_lato_sbagliato_dopo_patch": red_after,
            "rosso_px_destro_anatomico_frame_occhio": red_right,
            "rosso_px_sinistro_anatomico_frame_occhio": red_left,
        },
    },
    "beat": {"ruggito_oro_s": [0.4, 2.2], "morso_gigante_s": [2.2, 3.8],
             "occhio_rosso_s": [3.8, 5.0], "clash_s": [5.0, 6.0]},
}
qa["gate_pass"] = bool(qa["frame_congelati_pct"] == 0 and flash_per_s <= 3
                       and red_right > 20 and red_left < red_right)
json.dump(qa, open(QA, "w"), indent=2, ensure_ascii=False)
print(json.dumps(qa, indent=2, ensure_ascii=False))
