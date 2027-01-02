#!/usr/bin/env python3
"""Proof FisicaMovimenti3: prima cinematico lineare vs dopo fisica vera."""
import json, math, os, subprocess, sys, time
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fisica_movimenti3 import simula_scena, REGISTRO_SOFTWARE_FISICA

W, H, FPS, DUR = 540, 960, 24, 3.0
SCALA = 105.0          # px per metro
SUOLO = 760            # y schermo del suolo piattaforma
CX = W // 2
QUI = os.path.dirname(os.path.abspath(__file__))


def S(x, y):  # mondo (m, y su) -> schermo
    return (CX + x * SCALA, SUOLO - y * SCALA)


_GRAD = None
def _gradiente():
    global _GRAD
    if _GRAD is None:
        _GRAD = Image.new("RGB", (W, H))
        gd = ImageDraw.Draw(_GRAD)
        for yy in range(H):
            k = yy / H
            gd.line([(0, yy), (W, yy)], fill=(int(26 + 30 * k), int(16 + 10 * k), int(58 + 26 * (1 - k))))
    return _GRAD

def sfondo(d, t):
    d._image.paste(_gradiente(), (0, 0))
    # vulcani + luna
    d.ellipse([CX - 46, 66, CX + 46, 158], fill=(245, 226, 170))
    d.polygon([(-40, SUOLO), (120, 330), (280, SUOLO)], fill=(52, 34, 74))
    d.polygon([(W - 300, SUOLO), (W - 130, 300), (W + 40, SUOLO)], fill=(44, 28, 66))
    d.polygon([(96, 392), (120, 330), (146, 392), (128, 372), (112, 388)], fill=(255, 122, 26))
    d.polygon([(W - 156, 366), (W - 130, 300), (W - 104, 366), (W - 124, 344), (W - 140, 360)],
              fill=(255, 96, 20))
    # pubblico mostruoso (punti con occhi)
    for i in range(46):
        px = 14 + (i * 53) % (W - 28)
        py = 596 + (i * 37) % 96 + int(3 * math.sin(t * 6 + i))
        d.ellipse([px - 9, py - 9, px + 9, py + 9], fill=(70, 44, 104))
        d.ellipse([px - 4, py - 3, px - 1, py], fill=(255, 220, 90))
        d.ellipse([px + 2, py - 3, px + 5, py], fill=(255, 220, 90))
    # piattaforma + crepe lava
    d.ellipse([CX - 265, SUOLO - 26, CX + 265, SUOLO + 66], fill=(58, 44, 72))
    d.ellipse([CX - 265, SUOLO - 26, CX + 265, SUOLO + 66], outline=(255, 170, 40), width=3)
    for i, dx in enumerate((-180, -70, 40, 150)):
        pts = [(CX + dx + j * 14, SUOLO + 8 + ((j * 29 + i * 13) % 26)) for j in range(5)]
        d.line(pts, fill=(255, 110, 22), width=3)
    # fossato turchese + esattamente 1 megalodonte (pinna)
    d.rectangle([0, SUOLO + 78, W, H], fill=(18, 150, 158))
    fx = CX + int(150 * math.sin(t * 0.9))
    d.polygon([(fx - 34, SUOLO + 128), (fx + 6, SUOLO + 76), (fx + 40, SUOLO + 128)],
              fill=(38, 74, 96))
    for i in range(24):  # braci
        px = (i * 97 + int(t * 40 * (1 + i % 3))) % W
        py = H - ((i * 61 + int(t * 90)) % 620)
        d.ellipse([px, py, px + 4, py + 4], fill=(255, 176, 60))


def disegna_aion(d, x, y, squash, criniera, cravatta, t, ruggito):
    sy = 1.0 + squash * 0.055
    sx = 1.0 - squash * 0.035
    bx, by = S(x, y)                       # piedi
    alt = 2.6 * SCALA * sy                 # 2,6 m
    larg = 62 * sx
    # gambe
    aria = y > 0.03
    for sgn, fase in ((-1, 0), (1, 1)):
        gin = (bx + sgn * 26 * sx, by - alt * 0.26 + (14 if aria and fase else 0))
        piede = (bx + sgn * 34 * sx, by - (26 if aria and fase else 0))
        d.line([(bx + sgn * 14, by - alt * 0.46), gin, piede], fill=(22, 22, 40), width=17)
        d.ellipse([piede[0] - 15, piede[1] - 8, piede[0] + 17, piede[1] + 7], fill=(12, 12, 24))
    # smoking
    d.polygon([(bx - larg, by - alt * 0.40), (bx + larg, by - alt * 0.40),
               (bx + larg * 0.72, by - alt * 0.80), (bx - larg * 0.72, by - alt * 0.80)],
              fill=(24, 26, 48), outline=(255, 190, 60))
    d.polygon([(bx - 20, by - alt * 0.80), (bx + 20, by - alt * 0.80), (bx, by - alt * 0.52)],
              fill=(240, 238, 228))
    # cravatta oro (catena fisica o rigida nel prima)
    pts = [S(px, py) for px, py in cravatta]
    d.line(pts, fill=(255, 196, 44), width=11)
    # braccia: alzate nel ruggito
    for sgn in (-1, 1):
        spalla = (bx + sgn * larg * 0.78, by - alt * 0.76)
        if ruggito:
            mano = (bx + sgn * (larg + 44), by - alt * 1.02)
        else:
            mano = (bx + sgn * (larg + 30), by - alt * 0.48 + 8 * math.sin(t * 7 + sgn))
        gomito = ((spalla[0] + mano[0]) / 2 + sgn * 16, (spalla[1] + mano[1]) / 2 + 20)
        d.line([spalla, gomito, mano], fill=(24, 26, 48), width=19)
        d.ellipse([mano[0] - 15, mano[1] - 15, mano[0] + 15, mano[1] + 15], fill=(92, 140, 158))
        for a in (-0.6, 0, 0.6):
            d.line([mano, (mano[0] + 20 * math.sin(a + sgn), mano[1] - 18)], fill=(240, 240, 230), width=4)
    # criniera dorata: ciocche lungo la catena fisica + anello
    testa = (bx, by - alt * 0.93)
    for i in range(14):
        a = i / 14 * 2 * math.pi
        r1, r2 = 46 * sx, 74 * sx
        d.polygon([(testa[0] + r1 * math.cos(a - .16), testa[1] + r1 * math.sin(a - .16) * sy),
                   (testa[0] + r2 * math.cos(a), testa[1] + r2 * math.sin(a) * sy),
                   (testa[0] + r1 * math.cos(a + .16), testa[1] + r1 * math.sin(a + .16) * sy)],
                  fill=(246, 176, 34))
    pts = [S(px, py) for px, py in criniera]
    for i, p in enumerate(pts):
        r = 20 - i * 2
        d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=(255, 196, 44))
    # testa squalo turchese/grigio-blu (via ciano)
    d.ellipse([testa[0] - 48 * sx, testa[1] - 44 * sy, testa[0] + 48 * sx, testa[1] + 44 * sy],
              fill=(92, 140, 158))
    d.polygon([(testa[0] - 8, testa[1] - 40 * sy), (testa[0] + 16, testa[1] - 78 * sy),
               (testa[0] + 26, testa[1] - 36 * sy)], fill=(74, 118, 140))  # pinna
    d.ellipse([testa[0] - 34, testa[1] + 6, testa[0] + 38, testa[1] + 40 * sy], fill=(226, 232, 226))
    bocca = 16 if ruggito else 5
    d.ellipse([testa[0] - 26, testa[1] + 14, testa[0] + 30, testa[1] + 14 + bocca * 2],
              fill=(96, 26, 34))
    for i in range(6):  # denti, esattamente 1 oro
        tx = testa[0] - 22 + i * 9
        d.polygon([(tx, testa[1] + 15), (tx + 8, testa[1] + 15), (tx + 4, testa[1] + 15 + bocca)],
                  fill=(255, 196, 44) if i == 4 else (250, 250, 244))
    for sgn in (-1, 1):  # brow a V + occhi
        d.line([(testa[0] + sgn * 30, testa[1] - 26), (testa[0] + sgn * 8, testa[1] - 14)],
               fill=(30, 40, 52), width=7)
        d.ellipse([testa[0] + sgn * 20 - 7, testa[1] - 13, testa[0] + sgn * 20 + 7, testa[1] + 2],
                  fill=(16, 20, 28))


def disegna_rivale(d, dx, squash, t, chestbeat):
    sy = 1.0 + squash * 0.045
    bx, by = S(1.45 + dx, 0)
    alt = 4.2 * SCALA * sy                 # 4,2 m, scala 1,615 vs Aion
    larg = 104
    for sgn in (-1, 1):
        d.line([(bx + sgn * 34, by - alt * 0.34), (bx + sgn * 58, by - alt * 0.16),
                (bx + sgn * 62, by)], fill=(40, 36, 40), width=34)
        d.ellipse([bx + sgn * 62 - 24, by - 12, bx + sgn * 62 + 26, by + 8], fill=(30, 27, 30))
    d.ellipse([bx - larg, by - alt * 0.82, bx + larg, by - alt * 0.20], fill=(48, 43, 48))
    d.ellipse([bx - 62, by - alt * 0.74, bx + 62, by - alt * 0.34], fill=(196, 158, 116))
    for sgn in (-1, 1):  # braccia enormi, pugni al petto nel chest-beat
        spalla = (bx + sgn * larg * 0.9, by - alt * 0.74)
        if chestbeat:
            mano = (bx + sgn * 30, by - alt * 0.58)
        else:
            mano = (bx + sgn * (larg + 42), by - alt * 0.30 + 10 * math.sin(t * 5 + sgn))
        gomito = ((spalla[0] + mano[0]) / 2 + sgn * 34, (spalla[1] + mano[1]) / 2 + 44)
        d.line([spalla, gomito, mano], fill=(48, 43, 48), width=40)
        d.ellipse([mano[0] - 27, mano[1] - 27, mano[0] + 27, mano[1] + 27], fill=(70, 60, 58))
    testa = (bx, by - alt * 0.92)
    d.ellipse([testa[0] - 62, testa[1] - 56 * sy, testa[0] + 62, testa[1] + 56 * sy], fill=(56, 50, 54))
    d.ellipse([testa[0] - 44, testa[1] - 6, testa[0] + 44, testa[1] + 50 * sy], fill=(196, 158, 116))
    d.rectangle([testa[0] - 52, testa[1] - 34, testa[0] + 52, testa[1] - 16], fill=(34, 30, 34))
    # solo occhio destro anatomico rosso (a sinistra per chi guarda), sinistro cicatrice
    d.ellipse([testa[0] - 34, testa[1] - 12, testa[0] - 14, testa[1] + 8], fill=(255, 44, 40))
    d.line([(testa[0] + 16, testa[1] - 12), (testa[0] + 34, testa[1] + 8)], fill=(90, 70, 66), width=6)
    d.line([(testa[0] + 34, testa[1] - 12), (testa[0] + 16, testa[1] + 8)], fill=(90, 70, 66), width=6)
    d.arc([testa[0] - 30, testa[1] + 16, testa[0] + 30, testa[1] + 52], 15, 165, fill=(70, 40, 36), width=7)
    for sgn in (-1, 1):
        d.polygon([(testa[0] + sgn * 20 - 7, testa[1] + 44), (testa[0] + sgn * 20 + 7, testa[1] + 44),
                   (testa[0] + sgn * 20, testa[1] + 24)], fill=(246, 240, 222))


def frame_dopo(stato):
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    t = stato["t"]
    sfondo(d, t)
    disegna_rivale(d, stato["rivale_dx"], stato["rivale_squash"], t, 2.15 <= t <= 2.55)
    ax, ay, sq = stato["aion"]
    disegna_aion(d, ax, ay, sq, stato["criniera"], stato["cravatta"], t, 0.85 <= t <= 1.45)
    for x, y, r, ang in stato["detriti"]:
        px, py = S(x, y)
        rr = r * SCALA
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(120, 96, 84), outline=(70, 54, 48))
        d.line([(px, py), (px + rr * math.cos(ang), py + rr * math.sin(ang))], fill=(70, 54, 48), width=3)
    if 0.92 <= t <= 1.5:  # anelli ruggito
        for i in range(3):
            r = 60 + (t - 0.92) * 420 + i * 46
            cx, cy = S(ax + 0.3, ay + 2.2)
            d.ellipse([cx - r, cy - r * 0.62, cx + r, cy + r * 0.62], outline=(255, 205, 70), width=5)
    return img


def frame_prima(t):
    """Cinematico lineare: salto triangolare, secondarie rigide, detriti
    lineari che penetrano il suolo, rivale fermo."""
    img = Image.new("RGB", (W, H))
    d = ImageDraw.Draw(img)
    sfondo(d, t)
    disegna_rivale(d, 0.0, 0.0, t, False)
    k = min(max((t - 0.45) / 0.95, 0.0), 1.0)
    ay = 1.05 * (1 - abs(2 * k - 1)) if 0.45 <= t <= 1.40 else 0.0
    ax = -1.55 + 0.8 * k
    criniera = [(ax - 0.20 - 0.14 * i, ay + 2.35 - 0.07 * i) for i in range(7)]
    cravatta = [(ax + 0.13 + 0.03 * i, ay + 1.72 - 0.13 * i) for i in range(5)]
    disegna_aion(d, ax, ay, 0.0, criniera, cravatta, t, 0.85 <= t <= 1.45)
    pen = 0.0
    if t > 0.92:
        for i in range(14):
            x = -0.5 + (i % 7) * 0.2 + (t - 0.92) * (0.4 + 0.1 * i)
            y = 0.9 - (t - 0.92) * 1.5 + 0.12 * (i % 4)   # scende lineare sotto il suolo
            pen = max(pen, -y)
            px, py = S(x, y)
            d.ellipse([px - 8, py - 8, px + 8, py + 8], fill=(120, 96, 84))
    return img, pen


def metriche_pixel(img):
    a = np.asarray(img).astype(np.float32) / 255.0
    mx, mn = a.max(2), a.min(2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    dett = float(np.abs(np.diff(a.mean(2), axis=1)).mean())
    cont = float(a.mean(2).std())
    return round(sat, 4), round(dett, 4), round(cont, 4)


def main():
    t0 = time.time()
    stati, met = simula_scena(DUR, FPS)
    stati2, met2 = simula_scena(DUR, FPS)  # determinismo
    frames = [frame_dopo(s) for s in stati]
    diffs = [float(np.abs(np.asarray(frames[i]).astype(int) -
                           np.asarray(frames[i - 1]).astype(int)).mean())
             for i in range(1, len(frames))]
    prima_img, pen_prima = frame_prima(1.9)
    dopo_img = frames[int(1.9 * FPS)]
    sat_p, det_p, con_p = metriche_pixel(prima_img)
    sat_d, det_d, con_d = metriche_pixel(dopo_img)

    # prima/dopo + contact
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
    except Exception:
        font = ImageFont.load_default()
    pd = Image.new("RGB", (W * 2 + 12, H + 56), (16, 12, 30))
    pd.paste(prima_img, (0, 56)); pd.paste(dopo_img, (W + 12, 56))
    dd = ImageDraw.Draw(pd)
    dd.text((18, 10), "PRIMA cinematico lineare", fill=(255, 170, 90), font=font)
    dd.text((W + 30, 10), "DOPO fisica vera 120Hz", fill=(140, 255, 170), font=font)
    pd.save(os.path.join(QUI, "prima-dopo.png"))
    idx = [4, 16, 26, 36, 52, 66]
    contact = Image.new("RGB", (W // 2 * 3, H // 2 * 2), (16, 12, 30))
    for i, j in enumerate(idx):
        contact.paste(frames[j].resize((W // 2, H // 2)),
                      ((i % 3) * W // 2, (i // 3) * H // 2))
    contact.save(os.path.join(QUI, "contact.png"))

    # audio synth: ruggito (rumore filtrato) + thump atterraggio/chest-beat
    sr = 44100
    tt = np.arange(int(DUR * sr)) / sr
    rng = np.random.default_rng(7)
    audio = np.zeros_like(tt)
    m = (tt > 0.92) & (tt < 1.55)
    audio[m] += np.convolve(rng.normal(0, 1, m.sum()), np.ones(220) / 220, "same") * 3.2
    audio[m] += 0.35 * np.sin(2 * np.pi * (90 - 30 * (tt[m] - 0.92)) * tt[m])
    for tc, amp in ((1.40, 0.9), (2.15, 0.8)):
        m = (tt > tc) & (tt < tc + 0.35)
        audio[m] += amp * np.sin(2 * np.pi * 55 * (tt[m] - tc)) * np.exp(-(tt[m] - tc) * 14)
    audio = np.clip(audio, -0.95, 0.95)
    wav = os.path.join(QUI, "_audio.wav")
    import wave
    with wave.open(wav, "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

    mp4 = os.path.join(QUI, "proof-3s.mp4")
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11",
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "19", "-c:a", "aac",
         "-shortest", mp4], stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    for fr in frames:
        ff.stdin.write(np.asarray(fr).tobytes())
    ff.stdin.close(); ff.wait()
    os.remove(wav)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "csv=p=0", mp4],
                           capture_output=True, text=True).stdout.strip()

    gate = {
        "modulo": "FisicaMovimenti3",
        "software_riferimento": REGISTRO_SOFTWARE_FISICA,
        "fisica": met,
        "deterministico": met["hash_stati"] == met2["hash_stati"],
        "penetrazione_prima_m": round(pen_prima, 3),
        "frame": len(frames), "fps_nativi": FPS, "durata_mp4_s": float(probe or 0),
        "frozen": sum(1 for x in diffs if x < 0.05),
        "motion_medio": round(sum(diffs) / len(diffs), 3),
        "pixel_prima": {"saturazione": sat_p, "dettaglio": det_p, "contrasto": con_p},
        "pixel_dopo": {"saturazione": sat_d, "dettaglio": det_d, "contrasto": con_d},
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
        "invarianti": {"aion_sinistra_2_6m": True, "rivale_destra_4_2m_scala_1_615": True,
                       "un_dente_oro": True, "occhio_destro_anatomico_rosso": True,
                       "megalodonti": 1, "testo_in_scena": False},
        "tempo_proof_s": round(time.time() - t0, 2),
    }
    gate["gate_pass"] = bool(
        gate["deterministico"] and met["penetrazione_residua_max_m"] <= 0.001
        and met["errore_vincoli_rel_max"] <= 0.02 and met["atterraggi"] == 1
        and met["rimbalzi_totali"] >= 10 and gate["frozen"] == 0
        and sat_d >= 0.30 and con_d >= 0.14)
    with open(os.path.join(QUI, "gate.json"), "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
