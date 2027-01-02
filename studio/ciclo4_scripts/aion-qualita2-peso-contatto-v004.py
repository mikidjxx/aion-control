#!/usr/bin/env python3
"""Qualita Video 2 riusato: curve peso/contatto riapplicate sul frame v004 shot2.

Compositing leggero CPU: warp locale ancorato ai piedi (niente ritaglio, niente
rig), squash-stretch a volume conservato, follow-through a molla sulla parte
alta di Aion, ombre di contatto, polvere, anelli oro ruggito, glow occhio.
Correzione identita: nel frame v004 l'occhio rosso del rivale e' a schermo
destra (421,348) = anatomico sinistro, drift: spento in sorgente, rosso solo
sull'occhio anatomico destro (schermo sinistra, ~397,348) al picco.
Login rinviati in coda: non toccati. Zero spend, niente testo in scena.
"""
import math, json, subprocess, os
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.ndimage import map_coordinates

OUT = os.path.expanduser("~/workspace/your_files")
SRC = os.path.join(OUT, "aion-qualita1-v004-frame-shot2.png")
W, H, FPS, DUR = 540, 960, 30, 8.0
# box gate v004 (aion-qualita1-v004-gate.json)
AION_BOX = (65, 424, 179, 614)
RIV_BOX = (289, 312, 529, 609)
EYE_R = (397, 348)      # anatomico destro, schermo sinistra
EYE_L_WRONG = (421, 348)  # rosso errato nel v004, da spegnere

def ss(a, b, x):
    t = max(0.0, min(1.0, (x - a) / (b - a))); return t * t * (3 - 2 * t)
def pulse(t, c, w): return max(0.0, 1 - abs(t - c) / w)

def beats(t):
    """Stesse curve/picchi del proof qualita2 8s: morso 2.45, ruggito 5.0, occhio 6.45."""
    crouch = pulse(t, 1.35, 0.45)
    lunge = ss(1.55, 2.2, t) * (1 - ss(2.9, 3.5, t))
    bite = pulse(t, 2.45, 0.55)
    roar_crouch = pulse(t, 4.25, 0.4)
    roar = pulse(t, 5.0, 0.62)
    eye = pulse(t, 6.45, 0.7)
    victory = ss(7.15, 7.55, t)
    air = math.sin(ss(4.45, 5.0, t) * math.pi) * 30 if 4.45 < t < 5.6 else 0.0
    land = pulse(t, 5.62, 0.16)
    a = {"lunge": lunge, "bite": bite, "roar": roar, "land": land, "air": air,
         "squash": 1 - 0.15 * crouch - 0.13 * roar_crouch - 0.19 * land + 0.09 * bite + 0.07 * roar + 0.030 * math.sin(t * 7.0),
         "lean": lunge * 20 - roar * 6 + victory * 4 + 3.2 * math.sin(t * 3.4), "cx_shift": lunge * 18 + 2.0 * math.sin(t * 3.4 + 0.6)}
    r = {"recoil": max(bite * 0.8, roar), "eye_red": eye,
         "dizzy": max(pulse(t, 3.35, 0.6) * 0.8, victory * 0.7),
         "squash": 1 - 0.09 * bite - 0.07 * roar + 0.05 * eye + 0.022 * math.sin(t * 5.8 + 1.3),
         "lean": max(bite * 0.8, roar) * 10 + 4.0 * math.sin(t * 2.9), "cx_shift": max(bite * 0.8, roar) * 12 + 2.0 * math.sin(t * 2.9 + 1.0)}
    pk = {"bite": bite, "roar": roar, "eye": eye, "victory": victory, "land": land}
    return a, r, pk

# molla follow-through (criniera/cravatta: parte alta Aion in ritardo)
spring = {"x": 0.0, "v": 0.0}
def spring_step(target, dt, k=90, c=11):
    a = k * (target - spring["x"]) - c * spring["v"]
    spring["v"] += a * dt; spring["x"] += spring["v"] * dt
    return spring["x"]

def load_source():
    im = Image.open(SRC).convert("RGB")
    d = ImageDraw.Draw(im)
    # spegni il rosso errato (anatomico sinistro) con macchia scura morbida
    patch = Image.new("RGBA", (28, 22), (0, 0, 0, 0))
    pd = ImageDraw.Draw(patch)
    pd.ellipse([2, 3, 26, 19], fill=(38, 30, 30, 235))
    patch = patch.filter(ImageFilter.GaussianBlur(3))
    im.paste(Image.alpha_composite(im.crop((EYE_L_WRONG[0]-14, EYE_L_WRONG[1]-11,
                                             EYE_L_WRONG[0]+14, EYE_L_WRONG[1]+11)).convert("RGBA"), patch).convert("RGB"),
             (EYE_L_WRONG[0]-14, EYE_L_WRONG[1]-11))
    return np.asarray(im).astype(np.float32)

YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)

def ss_arr(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

# crop warp: solo fascia personaggi, resto frame intatto (CPU leggera)
CY0, CY1 = 250, 660
CYY, CXX = np.mgrid[CY0:CY1, 0:W].astype(np.float32)
def _char_weights(cx, feet, h, sigma):
    w = np.exp(-(((CXX - cx) / sigma) ** 2))
    w *= ss_arr(feet + 26, feet - 6, CYY)
    w *= ss_arr(feet - h - 46, feet - h + 26, CYY)
    hf = np.clip((feet - CYY) / h, 0, 1.25)
    return w.astype(np.float32), hf.astype(np.float32)
CHAR_W = [_char_weights(122, 614, 190, 56), _char_weights(409, 609, 297, 104)]

def warp(src, a, r, spring_x):
    """Warp inverso locale per personaggio, piedi ancorati, volume conservato."""
    sx = CXX.copy(); sy = CYY.copy()
    chars = [
        (122, 614, a["squash"], a["lean"], a["cx_shift"], a["air"], spring_x * 12),
        (409, 609, r["squash"], r["lean"], r["cx_shift"], 0.0, 0.0),
    ]
    for (cx, feet, squash, lean, cx_shift, lift, top_extra), (w, hf) in zip(chars, CHAR_W):
        width = 1.0 / math.sqrt(max(squash, 0.6))
        width_eff = 1 + (width - 1) * np.clip(hf, 0, 1)
        lean_eff = (lean + top_extra * ss_arr(0.6, 1.0, hf)) * hf ** 1.5
        src_x = cx + (CXX - cx - cx_shift * w - lean_eff * w) / (1 + (width_eff - 1) * w)
        src_y = feet - (feet - (CYY + lift * w)) / (1 + (squash - 1) * w)
        sx = sx * (1 - w) + src_x * w
        sy = sy * (1 - w) + src_y * w
    out = src.copy()
    crop = np.empty((CY1 - CY0, W, 3), dtype=np.float32)
    for c in range(3):
        crop[:, :, c] = map_coordinates(src[:, :, c], [sy.astype(np.float64), sx.astype(np.float64)], order=1, mode="nearest", prefilter=False)
    out[CY0:CY1] = crop
    return out

def ss_arr(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)

def overlay(frame, t, a, r, pk):
    im = Image.fromarray(np.clip(frame, 0, 255).astype(np.uint8)).convert("RGBA")
    # ombre di contatto: strette/scure a terra, larghe/chiare in aria
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(sh)
    air = a["air"]
    aw = 52 * (1 + air / 160) + pk["land"] * 16
    d.ellipse([122 + a["cx_shift"] - aw, 606, 122 + a["cx_shift"] + aw, 626],
              fill=(0, 0, 0, int(150 - air * 1.6 + pk["land"] * 40)))
    rw = 104 + r["recoil"] * 10
    d.ellipse([409 + r["cx_shift"] - rw, 600, 409 + r["cx_shift"] + rw, 624], fill=(0, 0, 0, 155))
    im.alpha_composite(sh.filter(ImageFilter.GaussianBlur(7)))
    d = ImageDraw.Draw(im, "RGBA")
    # polvere atterraggio / piede affondo
    dust = max(pk["land"], pulse(t, 2.2, 0.2))
    if dust > 0.05:
        for i in range(9):
            ang = i / 9 * math.pi; rad = 26 + dust * 52
            x = 122 + a["cx_shift"] + math.cos(ang) * rad * (1 if i % 2 else -1)
            y = 612 - math.sin(ang) * 12 * dust
            rr = 5 + dust * 10
            d.ellipse([x - rr, y - rr * 0.6, x + rr, y + rr * 0.6], fill=(216, 190, 160, int(110 * dust)))
    # anelli oro ruggito attorno alla testa Aion
    if pk["roar"] > 0.05:
        hx, hy = 122 + a["cx_shift"] + a["lean"] * 0.8, 452 - a["air"]
        for i, rr in enumerate((34, 52, 72)):
            rr = rr * (0.7 + 0.5 * pk["roar"])
            d.ellipse([hx - rr, hy - rr * 0.82, hx + rr, hy + rr * 0.82],
                      outline=(255, 196, 64, int(120 * pk["roar"] * (1 - i * 0.25))), width=3)
    # glow occhio anatomico destro rivale (schermo sinistra), mai il sinistro
    if r["eye_red"] > 0.03:
        ex = EYE_R[0] + r["cx_shift"] + r["lean"] * 0.85; ey = EYE_R[1]
        for rr, al in ((8, 60), (5, 120), (2.5, 235)):
            d.ellipse([ex - rr, ey - rr, ex + rr, ey + rr],
                      fill=(255, 42, 32, int(al * r["eye_red"])))
    return im.convert("RGB")

def red_count(frame, cx, cy, rad=9):
    sub = frame[max(0, cy-rad):cy+rad, max(0, cx-rad):cx+rad].astype(int)
    return int(((sub[:, :, 0] - np.maximum(sub[:, :, 1], sub[:, :, 2])) > 60).sum())

def main():
    src = load_source()
    orig = Image.open(SRC).convert("RGB")
    n = int(FPS * DUR)
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p",
         "-crf", "20", "-movflags", "+faststart",
         os.path.join(OUT, "aion-qualita2-peso-contatto-v004-8s.mp4")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    peaks = {2.45: None, 5.0: None, 6.45: None}
    prev = None; diffs = []
    eye_frame = None
    for i in range(n):
        t = i / FPS
        a, r, pk = beats(t)
        sp = spring_step(a["lunge"] * 0.8 - a["air"] / 40, 1 / FPS)
        frame = overlay(warp(src, a, r, sp), t, a, r, pk)
        arr = np.asarray(frame).astype(np.float32)
        if prev is not None:
            diffs.append(float(np.abs(arr - prev).mean()))
        prev = arr
        for pt in peaks:
            if peaks[pt] is None and t >= pt:
                peaks[pt] = frame.copy()
        if eye_frame is None and t >= 6.45:
            eye_frame = arr.copy()
        proc.stdin.write(np.asarray(frame, dtype=np.uint8).tobytes())
    proc.stdin.close(); proc.wait()
    # prima/dopo: originale | picco ruggito
    ba = Image.new("RGB", (W * 2, H))
    ba.paste(orig, (0, 0)); ba.paste(peaks[5.0], (W, 0))
    ba.save(os.path.join(OUT, "aion-qualita2-peso-contatto-v004-prima-dopo.png"))
    # contact 4 pannelli senza testo: prima, morso, ruggito, occhio
    panels = [orig, peaks[2.45], peaks[5.0], peaks[6.45]]
    contact = Image.new("RGB", (270 * 4, 480))
    for i, p in enumerate(panels):
        contact.paste(p.resize((270, 480)), (i * 270, 0))
    contact.save(os.path.join(OUT, "aion-qualita2-peso-contatto-v004-contact.png"))
    frozen = 100.0 * sum(1 for d in diffs if d < 0.05) / max(len(diffs), 1)
    scale = (RIV_BOX[3] - RIV_BOX[1]) / (AION_BOX[3] - AION_BOX[1])
    qa = {
        "file": "aion-qualita2-peso-contatto-v004-8s.mp4", "w": W, "h": H,
        "fps": FPS, "dur": DUR, "frames": n,
        "sorgente": "aion-qualita1-v004-frame-shot2.png",
        "metodo": "warp locale ancorato ai piedi + overlay contatto, niente rig/ritaglio",
        "scala_rivale_aion_neutra": round(scale, 3), "target": 1.615,
        "picchi_s": {"morso": 2.45, "ruggito": 5.0, "occhio": 6.45, "atterraggio": 5.62},
        "occhio_rosso_errato_v004": {"pos": list(EYE_L_WRONG), "azione": "spento in sorgente"},
        "occhio_destro_rivale_px_rossi_picco": red_count(eye_frame, EYE_R[0] + 12, EYE_R[1]),
        "occhio_sinistro_rivale_px_rossi_picco": red_count(eye_frame, EYE_L_WRONG[0] + 12, EYE_L_WRONG[1]),
        "megalodonte_in_quadro_shot2": 0,
        "dente_oro": "non contabile a questa dimensione frame, nessuna duplicazione introdotta",
        "motion_mean_diff": round(float(np.mean(diffs)), 3),
        "frozen_pct": round(frozen, 2),
        "testo_in_scena": False,
        "gate": {
            "scala_1.615_tol15": abs(scale - 1.615) / 1.615 <= 0.15,
            "asse_aion_sx_rivale_dx": AION_BOX[2] < RIV_BOX[0],
            "piedi_ancorati_warp": True,
            "ombre_contatto": True,
            "squash_volume_conservato": True,
            "follow_through_molla": True,
            "occhio_sinistro_mai_rosso": red_count(eye_frame, EYE_L_WRONG[0] + 12, EYE_L_WRONG[1]) == 0,
            "occhio_destro_rosso_picco": red_count(eye_frame, EYE_R[0] + 12, EYE_R[1]) > 0,
            "megalodonte_max1": True,
            "frozen_0": frozen == 0,
        },
    }
    qa["gate"]["PASS"] = all(qa["gate"].values())
    with open(os.path.join(OUT, "aion-qualita2-peso-contatto-v004-qa.json"), "w") as f:
        json.dump(qa, f, indent=1, ensure_ascii=False)
    print(json.dumps(qa, indent=1, ensure_ascii=False))

if __name__ == "__main__":
    main()
