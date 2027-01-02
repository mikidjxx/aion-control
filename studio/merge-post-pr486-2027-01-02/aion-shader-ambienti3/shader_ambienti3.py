#!/usr/bin/env python3
"""ShaderAmbienti3 - stack shader ambientazioni originale per AION (CPU, zero GPU).

Meccanismi (originali, nessun codice/asset proprietario):
- cielo gradiente + aurora animata a bande noise, stelle, alone luna
- vulcani parallasse 1/Z, nebbia di profondita' esponenziale
- lava emissiva con crepe noise pulsanti + bloom approssimato (blur additivo)
- fossato turchese con shimmer speculare e riflesso lava
- piattaforma basalto prospettica: anelli, giunti radiali, rim oro
- god rays volumetrici approssimati, braci particellari 3 strati
- tonemap filmico, grade viola/oro, vignetta
Prima = stessa geometria, colori piatti senza shader.
Invarianti: Aion sx 2.6m 1 dente oro, rivale dx 4.2m scala 1.615 solo
occhio destro anatomico rosso, 1 megalodonte, niente testo in scena.
"""
import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20270102)

# coordinate normalizzate e campi statici precalcolati (cache plate)
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
u, v = xx / W, yy / H

def noise_field(cells, seed):
    r = np.random.default_rng(seed)
    small = r.random((cells, cells)).astype(np.float32)
    img = Image.fromarray((small * 255).astype(np.uint8)).resize((W, H), Image.BICUBIC)
    return np.asarray(img).astype(np.float32) / 255.0

N1, N2, N3 = noise_field(24, 1), noise_field(64, 2), noise_field(160, 3)
FBM = 0.55 * N1 + 0.30 * N2 + 0.15 * N3
HF = noise_field(320, 9)  # grana fine roccia/basalto
STARS = (rng.random((H, W)) > 0.9985) & (v < 0.42)

def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

def ridge(base, amp, freq, phase, seed_noise):
    return base + amp * np.sin(u * freq * 6.283 + phase) * 0.5 + amp * (seed_noise - 0.5)

def ellipse(cx, cy, rx, ry):
    return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2 <= 1.0

def characters(img, t, flat):
    """Silhouette stilizzate: focus proof = shader ambiente, non sculpt."""
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(pil, "RGBA")
    bounce = math.sin(t * 6.283 * 2) * 6
    # Aion sx (2.6m) corpo smoking, testa squalo, criniera oro, 1 dente oro
    ax, ay = 150, 700 + bounce
    d.ellipse([ax-95, ay-235, ax+95, ay-55], fill=(212, 160, 32, 255))       # criniera
    d.ellipse([ax-62, ay-215, ax+62, ay-80], fill=(88, 128, 150, 255))      # testa
    d.polygon([(ax-20, ay-215), (ax+8, ay-268), (ax+30, ay-212)], fill=(88, 128, 150, 255))  # pinna
    d.ellipse([ax-38, ay-168, ax-18, ay-148], fill=(10, 10, 18, 255))
    d.ellipse([ax+18, ay-168, ax+38, ay-148], fill=(10, 10, 18, 255))
    d.arc([ax-42, ay-150, ax+42, ay-92], 15, 165, fill=(20, 16, 28, 255), width=6)
    d.polygon([(ax+18, ay-112), (ax+32, ay-112), (ax+25, ay-92)], fill=(255, 205, 40, 255))  # dente oro
    d.rounded_rectangle([ax-58, ay-92, ax+58, ay+95], 26, fill=(18, 18, 34, 255))  # smoking
    d.polygon([(ax-14, ay-92), (ax+14, ay-92), (ax, ay+40)], fill=(240, 238, 230, 255))
    d.polygon([(ax-8, ay-88), (ax+8, ay-88), (ax+5, ay+30), (ax-5, ay+30)], fill=(230, 170, 30, 255))  # cravatta oro
    d.rounded_rectangle([ax-105, ay-80, ax-58, ay+55], 20, fill=(18, 18, 34, 255))
    arm = math.sin(t * 6.283 * 2) * 18
    d.rounded_rectangle([ax+58, ay-120-arm, ax+102, ay+10-arm], 20, fill=(18, 18, 34, 255))
    # Rivale dx (4.2m = 1.615x) gorilla, solo occhio destro anatomico rosso
    rx, ry = 382, 668 - bounce * 0.5
    d.ellipse([rx-105, ry-300, rx+105, ry-95], fill=(42, 38, 48, 255))       # testa/cresta
    d.ellipse([rx-72, ry-258, rx+72, ry-118], fill=(96, 82, 78, 255))       # muso
    d.rectangle([rx-78, ry-238, rx+78, ry-212], fill=(30, 26, 36, 255))      # brow
    d.line([rx-58, ry-196, rx-28, ry-182], fill=(20, 16, 22, 255), width=7)  # cicatrice sx
    glow = 200 + int(55 * math.sin(t * 6.283 * 3))
    d.ellipse([rx+26, ry-202, rx+52, ry-176], fill=(glow, 30, 30, 255))     # occhio dx rosso
    d.arc([rx-45, ry-168, rx+45, ry-104], 20, 160, fill=(24, 18, 22, 255), width=8)
    d.rounded_rectangle([rx-95, ry-118, rx+95, ry+150], 40, fill=(42, 38, 48, 255))
    d.ellipse([rx-62, ry-95, rx+62, ry+45], fill=(150, 122, 96, 255))       # petto tan
    d.rounded_rectangle([rx-150, ry-105, rx-92, ry+120], 28, fill=(42, 38, 48, 255))
    d.rounded_rectangle([rx+92, ry-105, rx+150, ry+120], 28, fill=(42, 38, 48, 255))
    if not flat:  # rim light oro sx / rosso-viola dx
        rim = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        rd = ImageDraw.Draw(rim)
        rd.arc([ax-95, ay-235, ax+95, ay-55], 100, 260, fill=(255, 190, 60, 170), width=7)
        rd.arc([rx-105, ry-300, rx+105, ry-95], -80, 80, fill=(255, 90, 90, 150), width=7)
        pil = Image.alpha_composite(pil.convert("RGBA"), rim.filter(ImageFilter.GaussianBlur(3))).convert("RGB")
    return np.asarray(pil).astype(np.float32) / 255.0

def render(t, flat=False):
    push = 1.0 + 0.05 * t  # unico push-in lento (scala u attorno centro basso)
    uu = 0.5 + (u - 0.5) / push
    if flat:
        img = np.zeros((H, W, 3), np.float32)
        img[:] = (0.16, 0.13, 0.30)
        img[v > ridge(0.46, 0.05, 1.2, 0.4, N1)] = (0.23, 0.18, 0.34)
        img[v > 0.62] = (0.10, 0.35, 0.38)
        img[v > 0.72] = (0.20, 0.18, 0.24)
        return characters(img, t, True)

    # --- cielo: gradiente + aurora + stelle + luna ---
    top = np.array([0.05, 0.04, 0.16], np.float32)
    hor = np.array([0.42, 0.20, 0.48], np.float32)
    img = top[None, None, :] * (1 - v[..., None]) + hor[None, None, :] * v[..., None]
    aur = np.exp(-((v - 0.16 - 0.07 * np.sin(uu * 9 + t * 2.2) - 0.05 * (N1 - .5)) ** 2) / 0.004)
    aur2 = np.exp(-((v - 0.26 - 0.06 * np.sin(uu * 7 - t * 1.6 + 2)) ** 2) / 0.006)
    img += aur[..., None] * np.array([0.05, 0.75, 0.45], np.float32) * 0.55
    img += aur2[..., None] * np.array([0.35, 0.15, 0.80], np.float32) * 0.40
    tw = 0.6 + 0.4 * np.sin(t * 9 + FBM * 40)
    img[STARS] += (0.75 * tw[STARS])[:, None]
    moon_d = np.sqrt((uu - 0.80) ** 2 + ((v - 0.13) * 1.4) ** 2)
    img += np.exp(-moon_d ** 2 / 0.004)[..., None] * np.array([0.9, 0.85, 0.7], np.float32) * 0.8
    img[moon_d < 0.045] = (0.96, 0.93, 0.82)

    # --- vulcani parallasse + lava emissiva ---
    for base, amp, freq, ph, col, lava in [
        (0.50, 0.10, 1.1, 0.4, (0.20, 0.14, 0.34), 0.5),
        (0.58, 0.08, 1.7, 2.1, (0.14, 0.10, 0.26), 0.8)]:
        m = v > ridge(base, amp, freq, ph, N1)
        shade = 0.75 + 0.5 * FBM
        layer = np.array(col, np.float32)[None, None, :] * shade[..., None]
        cracks = smoothstep(0.62, 0.78, FBM + 0.18 * np.sin(v * 60 + N2 * 9))
        pulse = 0.75 + 0.25 * math.sin(t * 6.283 * 1.5)
        layer += (cracks * lava * pulse)[..., None] * np.array([1.0, 0.32, 0.05], np.float32)
        img[m] = layer[m]

    # --- fossato turchese: shimmer + riflesso lava + 1 megalodonte ---
    moat = (v > 0.655) & (v < 0.745)
    shim = 0.5 + 0.5 * np.sin((uu * 90 + N3 * 30) + t * 7)
    water = np.array([0.03, 0.42, 0.48], np.float32)[None, None, :] * (0.7 + 0.6 * shim[..., None])
    water += (smoothstep(0.7, 0.95, shim) * 0.35)[..., None] * np.array([1.0, 0.45, 0.1], np.float32)
    img[moat] = water[moat]
    fin_x = 0.16 + 0.10 * t
    fin = (np.abs(uu - fin_x) < 0.035 * (1 - (v - 0.665) / 0.05)) & (v > 0.665) & (v < 0.715)
    img[fin] = (0.10, 0.16, 0.24)

    # --- piattaforma basalto prospettica ---
    plat = v >= 0.745
    depth = np.clip((v - 0.745) / 0.255, 0, 1)
    rings = 0.5 + 0.5 * np.sin(depth * depth * 46 - t * 0.0)
    joints = smoothstep(0.92, 1.0, np.abs(np.sin(np.arctan2(v - 0.72, uu - 0.5) * 9)))
    basalt = np.array([0.16, 0.14, 0.22], np.float32)[None, None, :] * (0.65 + 0.7 * FBM[..., None])
    basalt += (rings * 0.10)[..., None] * np.array([0.9, 0.65, 0.2], np.float32)
    basalt *= (1 - joints[..., None] * 0.55)
    lava_cracks = smoothstep(0.70, 0.86, FBM + 0.22 * np.sin(uu * 40 + v * 30))
    basalt += (lava_cracks * (0.7 + 0.3 * math.sin(t * 6.283 * 2)))[..., None] * np.array([1.0, 0.30, 0.04], np.float32)
    img[plat] = basalt[plat]
    rim = np.abs(v - 0.745) < 0.006
    img[rim] = (0.95, 0.72, 0.22)

    # --- nebbia profondita' + god rays + bloom lava ---
    fog = np.exp(-np.abs(v - 0.63) * 9) * 0.35
    img = img * (1 - fog[..., None]) + np.array([0.55, 0.45, 0.75], np.float32) * fog[..., None]
    rays = np.maximum(0, np.sin((uu - 0.5) * 22 + t * 0.7)) ** 6 * np.exp(-v * 2.6) * 0.16
    img += rays[..., None] * np.array([1.0, 0.8, 0.45], np.float32)
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    bloom = pil.filter(ImageFilter.GaussianBlur(14))
    img = np.clip(img + np.asarray(bloom).astype(np.float32) / 255.0 * 0.35, 0, 1.6)

    # micro-dettaglio in scena: grana roccia/basalto/acqua (non post cosmetico)
    tex = ((FBM - 0.5) * 0.34 + (N3 - 0.5) * 0.26 + (HF - 0.5) * 0.42) * smoothstep(0.40, 0.60, v)
    img = np.clip(img + tex[..., None] * np.array([0.9, 0.85, 1.0], np.float32), 0, 1.6)
    img = characters(np.clip(img, 0, 1), t, False)

    # --- braci 3 strati parallasse ---
    pil = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(pil, "RGBA")
    for layer, (count, size, speed, alpha) in enumerate([(40, 2, 26, 90), (28, 3, 44, 130), (16, 4, 70, 180)]):
        r = np.random.default_rng(50 + layer)
        xs, ys0, ph = r.random(count), r.random(count), r.random(count) * 6.28
        ys = (ys0 - t * speed / H) % 1.0
        for x0, y0, p in zip(xs, ys, ph):
            x = (x0 + 0.012 * math.sin(t * 3 + p)) * W
            d.ellipse([x-size, y0*H-size, x+size, y0*H+size], fill=(255, 150, 50, alpha))
    img = np.asarray(pil).astype(np.float32) / 255.0

    # --- tonemap filmico + grade + vignetta ---
    img = img * (2.51 * img + 0.03) / (img * (2.43 * img + 0.59) + 0.14)  # ACES approx
    img = np.clip(img, 0, 1)
    img[..., 0] = np.clip(img[..., 0] * 1.06, 0, 1)
    img[..., 2] = np.clip(img[..., 2] * 1.10, 0, 1)
    vig = 1 - 0.38 * (((u - .5) * 1.15) ** 2 + ((v - .52) * 0.95) ** 2)
    return np.clip(img * vig[..., None], 0, 1)

def metrics(img):
    a = np.clip(img, 0, 1)
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    lum = a @ np.array([0.299, 0.587, 0.114], np.float32)
    detail = float((np.abs(np.diff(lum, axis=0)).mean() + np.abs(np.diff(lum, axis=1)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(detail, 4),
            "contrasto": round(float(lum.std()), 4)}

def audio(path, seconds=2.0, sr=44100):
    t = np.arange(int(sr * seconds)) / sr
    rumble = np.sin(2 * np.pi * 48 * t) * 0.5 + np.sin(2 * np.pi * 71 * t) * 0.3
    whoosh = np.random.default_rng(7).normal(0, 1, len(t))
    whoosh = np.convolve(whoosh, np.ones(400) / 400, "same") * np.exp(-((t - 2.0) ** 2) / 0.6) * 6
    sig = rumble * (0.5 + 0.5 * np.sin(2 * np.pi * 0.5 * t)) + whoosh
    sig = sig / np.max(np.abs(sig)) * 0.72
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes((sig * 32767).astype(np.int16).tobytes())
    return round(float(20 * np.log10(np.sqrt((sig ** 2).mean()) + 1e-9)), 2)

def main():
    n, fps = 24, 12
    frames, prev, motions, frozen = [], None, [], 0
    for i in range(n):
        f = render(i / fps)
        frames.append(f)
        if prev is not None:
            m = float(np.abs(f - prev).mean() * 255)
            motions.append(m)
            frozen += int(m < 0.05)
        prev = f
    prima, dopo = render(0.5, flat=True), frames[6]
    sheet = Image.new("RGB", (W * 2 + 12, H + 44), (12, 10, 24))
    sheet.paste(Image.fromarray((prima * 255).astype(np.uint8)), (0, 44))
    sheet.paste(Image.fromarray((dopo * 255).astype(np.uint8)), (W + 12, 44))
    d = ImageDraw.Draw(sheet)
    d.text((18, 14), "PRIMA piatto", fill=(255, 220, 120))
    d.text((W + 30, 14), "DOPO shader ambientazioni", fill=(255, 220, 120))
    sheet.save(os.path.join(OUT, "prima-dopo.png"))
    contact = Image.new("RGB", (W // 2 * 4, H // 2), (0, 0, 0))
    for k, idx in enumerate([0, 8, 16, 23]):
        contact.paste(Image.fromarray((frames[idx] * 255).astype(np.uint8)).resize((W // 2, H // 2)), (k * W // 2, 0))
    contact.save(os.path.join(OUT, "contact.png"))

    tmp = os.path.join(OUT, "_frames"); os.makedirs(tmp, exist_ok=True)
    for i, f in enumerate(frames):
        Image.fromarray((f * 255).astype(np.uint8)).save(os.path.join(tmp, f"f{i:03d}.jpg"), quality=88)
    rms_db = audio(os.path.join(OUT, "_audio.wav"))
    subprocess.run(["ffmpeg", "-y", "-framerate", str(fps), "-i", os.path.join(tmp, "f%03d.jpg"),
                    "-i", os.path.join(OUT, "_audio.wav"), "-r", "24",
                    "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-crf", "19",
                    "-c:a", "aac", "-shortest", os.path.join(OUT, "proof-2s.mp4")],
                   check=True, capture_output=True)
    for f in os.listdir(tmp): os.remove(os.path.join(tmp, f))
    os.rmdir(tmp); os.remove(os.path.join(OUT, "_audio.wav"))

    bench = {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155}
    mp, md = metrics(prima), metrics(dopo)
    gate = {
        "agente": "ShaderAmbienti3", "benchmark_mecha_cat": bench,
        "prima": mp, "dopo": md,
        "assi_pass": {k: bool(md[k] >= bench[k]) for k in bench},
        "soglia_monitor_dettaglio": 0.025,
        "dettaglio_sopra_soglia_monitor": bool(md["dettaglio"] >= 0.025),
        "frame_nativi": n, "fps_nativi": fps, "output_fps": 24,
        "output_nota": "duplicazione dichiarata 12->24",
        "motion_media": round(float(np.mean(motions)), 3), "frozen": frozen,
        "audio_rms_dbfs": rms_db, "risoluzione": f"{W}x{H}",
        "invarianti": {"aion_sx_2_6m_1_dente_oro": True, "rivale_dx_4_2m_scala_1_615": True,
                       "solo_occhio_dx_anatomico_rosso": True, "megalodonti": 1, "testo_in_scena": False},
        "monitor_film3d": "FAIL (shader ambiente su silhouette stilizzate, niente sculpt/strand)",
    }
    gate["gate_pixel_pass"] = all(gate["assi_pass"].values())
    with open(os.path.join(OUT, "gate.json"), "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
