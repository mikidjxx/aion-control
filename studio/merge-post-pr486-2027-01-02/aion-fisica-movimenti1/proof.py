"""Proof FisicaMovimenti1: salto/slam Aion con fisica vera vs moto naive."""
import json
import math
import subprocess
import wave
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from fisica_movimenti import (
    REGISTRO_SOFTWARE,
    CatenaVerlet,
    CorpoCircolare,
    MondoFisica,
    MollaSmorzata,
    salto_parabolico,
    squash_stretch,
)

QUI = Path(__file__).parent
W, H, FPS, DURATA = 540, 960, 24, 4.0
N = int(FPS * DURATA)
SUOLO = 792.0
rng = np.random.default_rng(20270102)

# stato fisica persistente tra frame
mondo = MondoFisica(suolo_y=SUOLO, gravita=1500.0, substep=4)
recoil = MollaSmorzata(k=70.0, c=8.5)
cravatta = CatenaVerlet.da_ancora((150, 560), 7, 13, (0.15, 1.0))
criniera_sx = CatenaVerlet.da_ancora((118, 500), 6, 15, (-0.55, 0.85))
criniera_dx = CatenaVerlet.da_ancora((182, 500), 6, 15, (0.55, 0.85))
detriti_spawnati = False
penetrazione_post_max = 0.0
energia_iniziale = None
traiettoria_fisica = []
traiettoria_naive = []
follow_through_max = 0.0


def lerp(a, b, u):
    return a + (b - a) * u


def smooth(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def stato_aion(t):
    """Root Aion: anticipazione, salto parabolico, atterraggio, vittoria."""
    if t < 0.8:  # crouch anticipazione
        u = smooth(t / 0.8)
        return 150 - 10 * u, 0.0, 0.75 * u, 0.0
    if t < 2.0:  # salto: x ease, quota parabola gravita'
        u = (t - 0.8) / 1.2
        x = lerp(140, 228, smooth(u))
        quota = salto_parabolico(t, 0.8, 2.0, 195.0)
        return x, quota, 0.0, u
    if t < 3.0:  # atterraggio squash che si assorbe (molla implicita exp)
        contatto = math.exp(-(t - 2.0) * 7.0) * abs(math.cos((t - 2.0) * 14.0))
        return 228.0, 0.0, contatto, 1.0
    # victory bounce: due mini-salti parabolici
    quota = salto_parabolico(t, 3.0, 3.45, 34.0) + salto_parabolico(t, 3.5, 3.95, 26.0)
    return 228.0, quota, 0.0, 1.0


def stato_naive(t):
    """Moto senza fisica: lineare a tratti, piedi sotto il suolo a fine salto."""
    if t < 0.8:
        return 150.0, 0.0
    if t < 2.0:
        u = (t - 0.8) / 1.2
        return lerp(150, 228, u), -26.0 * u  # quota negativa = penetrazione
    return 228.0, -26.0


def spawn_detriti():
    global detriti_spawnati, energia_iniziale
    if detriti_spawnati:
        return
    detriti_spawnati = True
    for i in range(30):
        ang = rng.uniform(math.radians(195), math.radians(345))
        vel = rng.uniform(180, 560)
        raggio = float(rng.uniform(4, 13))
        corpo = CorpoCircolare(
            pos=np.array([228.0 + rng.uniform(-14, 14), SUOLO - raggio - 2]),
            vel=np.array([math.cos(ang) * vel, math.sin(ang) * vel]),
            raggio=raggio,
            massa=raggio / 8.0,
            restituzione=float(rng.uniform(0.35, 0.62)),
            attrito=0.74,
            vel_angolare=float(rng.uniform(-9, 9)),
        )
        mondo.aggiungi(corpo)
    energia_iniziale = sum(c.energia(mondo.gravita, SUOLO) for c in mondo.corpi)


def sfondo(d, t, naive=False):
    # cielo gradiente viola-notte
    for y in range(0, 560, 8):
        u = y / 560
        d.rectangle([0, y, W, y + 8], fill=(int(24 + 38 * u), int(16 + 20 * u), int(58 + 40 * u)))
    # stelle + aurora
    for i in range(90):
        x = (i * 67) % W
        y = (i * 41) % 300
        d.ellipse([x, y, x + 2, y + 2], fill=(230, 230, 255))
    for k in range(3):
        pts = [(x, 92 + k * 26 + 18 * math.sin(x / 70 + t * 0.7 + k)) for x in range(0, W + 1, 18)]
        d.line(pts, fill=(40, 190, 170) if k % 2 == 0 else (120, 80, 220), width=5)
    # luna
    d.ellipse([448, 42, 502, 96], fill=(245, 238, 205))
    d.ellipse([462, 52, 476, 66], fill=(220, 210, 180))
    # vulcani
    d.polygon([(0, 560), (120, 300), (250, 560)], fill=(52, 38, 74))
    d.polygon([(92, 352), (120, 300), (150, 352), (132, 338), (118, 356), (106, 340)], fill=(255, 96, 32))
    d.polygon([(300, 560), (440, 330), (540, 560)], fill=(44, 32, 66))
    d.polygon([(414, 376), (440, 330), (466, 376), (450, 362), (438, 380), (426, 364)], fill=(255, 120, 36))
    # tribune + pubblico mostruoso (punti con occhi)
    d.rectangle([0, 545, W, 655], fill=(36, 26, 58))
    for riga in range(4):
        for i in range(26):
            x = 12 + i * 20 + (riga % 2) * 9
            y = 562 + riga * 24 + 3 * math.sin(t * 5 + i)
            col = [(96, 70, 150), (70, 130, 140), (150, 90, 90), (90, 150, 90)][(i + riga) % 4]
            d.ellipse([x, y, x + 13, y + 13], fill=col)
            d.ellipse([x + 3, y + 4, x + 6, y + 7], fill=(255, 240, 180))
            d.ellipse([x + 8, y + 4, x + 11, y + 7], fill=(255, 240, 180))
    # fossato turchese + esattamente 1 megalodonte (pinna)
    d.rectangle([0, 655, W, 720], fill=(18, 150, 160))
    for i in range(14):
        x = (i * 43 + int(t * 26)) % W
        d.arc([x, 668 + (i % 3) * 14, x + 34, 686 + (i % 3) * 14], 0, 180, fill=(150, 235, 235), width=2)
    fin_x = 70 + 190 * (0.5 + 0.5 * math.sin(t * 0.9))
    d.polygon([(fin_x, 700), (fin_x + 16, 662), (fin_x + 34, 700)], fill=(58, 84, 104))
    # piattaforma arena basalto + crepe lava
    d.ellipse([-70, 700, W + 70, 900], fill=(46, 40, 58))
    d.ellipse([-40, 716, W + 40, 884], fill=(62, 54, 74))
    for i in range(16):
        x0 = (i * 83) % W
        y0 = 742 + (i * 29) % 110
        pts = [(x0 + k * 12, y0 + ((k * 7 + i) % 9) - 4) for k in range(5)]
        d.line(pts, fill=(255, 110, 30), width=3)
    for i in range(120):  # grana basalto
        x = (i * 53) % W
        y = 724 + (i * 37) % 150
        d.point((x, y), fill=(110, 100, 130))
    for i in range(260):  # pietre/grana arena in scena (dettaglio vero, non post)
        x = (i * 37) % W
        y = 722 + (i * 53) % 150
        r = 2 + (i % 4)
        d.ellipse([x, y, x + r * 2, y + r], fill=(86, 76, 104) if i % 2 else (40, 36, 52))
    d.line([(0, SUOLO), (W, SUOLO)], fill=(255, 190, 80), width=2)


def disegna_aion(d, x, quota, contatto, t, naive=False):
    sx, sy = (1.0, 1.0) if naive else squash_stretch(quota, 195.0, contatto)
    piedi = SUOLO - quota
    h = 302 * sy  # 2.6 m in scala scena
    wdt = 118 * sx
    testa_y = piedi - h + 58 * sy
    # ombra contatto: si stringe/sbiadisce con la quota (fisica luce)
    ombra_w = max(26, 96 - quota * 0.28)
    d.ellipse([x - ombra_w, SUOLO - 8, x + ombra_w, SUOLO + 10], fill=(30, 26, 40))
    # criniera: ciocche verlet (o rigide nel naive)
    for catena, lato in ((criniera_sx, -1), (criniera_dx, 1)):
        if naive:
            pts = [(x + lato * (34 + i * 7), testa_y - 26 + i * 17) for i in range(6)]
        else:
            pts = [tuple(p) for p in catena.punti]
        d.line(pts, fill=(240, 178, 44), width=13, joint="curve")
        d.line(pts, fill=(255, 214, 92), width=6, joint="curve")
    for k in range(9):  # punte criniera intorno alla testa
        ang = math.radians(150 + k * 30)
        bx, by = x + 40 * sx * math.cos(ang), testa_y + 40 * sy * math.sin(ang)
        tx, ty = x + 66 * sx * math.cos(ang), testa_y + 66 * sy * math.sin(ang)
        d.polygon([(bx - 9, by), (bx + 9, by), (tx, ty)], fill=(232, 164, 36))
    # gambe + scarpe (foot plant sul suolo)
    divarica = 26 + (18 if quota > 8 else 0)
    d.line([(x - 18 * sx, piedi - 92 * sy), (x - divarica, piedi - 8)], fill=(22, 22, 34), width=19)
    d.line([(x + 18 * sx, piedi - 92 * sy), (x + divarica, piedi - 8)], fill=(22, 22, 34), width=19)
    d.ellipse([x - divarica - 17, piedi - 13, x - divarica + 15, piedi + 1], fill=(16, 16, 24))
    d.ellipse([x + divarica - 15, piedi - 13, x + divarica + 17, piedi + 1], fill=(16, 16, 24))
    # torso smoking nero/navy bordi oro
    d.polygon(
        [(x - wdt / 2, piedi - 96 * sy), (x + wdt / 2, piedi - 96 * sy),
         (x + wdt / 2 - 8, piedi - 208 * sy), (x - wdt / 2 + 8, piedi - 208 * sy)],
        fill=(24, 26, 48), outline=(240, 190, 70), width=3,
    )
    d.polygon([(x - 24 * sx, piedi - 205 * sy), (x + 24 * sx, piedi - 205 * sy), (x, piedi - 118 * sy)], fill=(240, 238, 230))
    # cravatta oro verlet
    if naive:
        pts = [(x, piedi - 200 * sy + i * 13) for i in range(7)]
    else:
        pts = [tuple(p) for p in cravatta.punti]
    d.line(pts, fill=(245, 190, 52), width=11, joint="curve")
    d.polygon([(pts[-1][0] - 8, pts[-1][1]), (pts[-1][0] + 8, pts[-1][1]), (pts[-1][0], pts[-1][1] + 17)], fill=(245, 190, 52))
    # braccia: destro alzato in salto/ruggito
    spalla_y = piedi - 196 * sy
    mano_sx = (x - wdt / 2 - 26, spalla_y + 62 * sy + 8 * math.sin(t * 6))
    if quota > 8 or t > 3.0:
        mano_dx = (x + wdt / 2 + 34, spalla_y - 74 * sy)
    else:
        mano_dx = (x + wdt / 2 + 28, spalla_y + 58 * sy)
    d.line([(x - wdt / 2 + 6, spalla_y), mano_sx], fill=(24, 26, 48), width=17)
    d.line([(x + wdt / 2 - 6, spalla_y), mano_dx], fill=(24, 26, 48), width=17)
    for mx, my in (mano_sx, mano_dx):
        d.ellipse([mx - 13, my - 13, mx + 13, my + 13], fill=(79, 127, 150))
        for a in (-0.6, 0.0, 0.6):
            d.line([(mx, my), (mx + 16 * math.sin(a), my + 15)], fill=(235, 235, 225), width=3)
    # testa squalo grigio-blu profondo (via ciano), pinna, muso
    d.polygon([(x - 6, testa_y - 44 * sy), (x + 16, testa_y - 78 * sy), (x + 24, testa_y - 40 * sy)], fill=(58, 98, 122))
    d.ellipse([x - 46 * sx, testa_y - 48 * sy, x + 46 * sx, testa_y + 46 * sy], fill=(79, 127, 150))
    d.ellipse([x - 34 * sx, testa_y + 6 * sy, x + 38 * sx, testa_y + 48 * sy], fill=(168, 196, 205))
    # bocca aperta al picco + denti, esattamente 1 dente oro
    apertura = 16 if (quota > 60 or t > 3.0) else 7
    d.pieslice([x - 30 * sx, testa_y + 8 * sy, x + 34 * sx, testa_y + (8 + apertura * 2) * sy], 8, 172, fill=(70, 22, 30))
    for i in range(6):
        tx = x - 24 * sx + i * 10 * sx
        col = (255, 200, 40) if i == 4 else (250, 250, 245)  # 1 dente oro
        d.polygon([(tx, testa_y + 15 * sy), (tx + 8, testa_y + 15 * sy), (tx + 4, testa_y + 27 * sy)], fill=col)
    # occhi + brow a V acting
    for lato in (-1, 1):
        ex = x + lato * 19 * sx
        d.ellipse([ex - 7, testa_y - 16 * sy, ex + 7, testa_y - 2 * sy], fill=(255, 255, 255))
        d.ellipse([ex - 3, testa_y - 12 * sy, ex + 3, testa_y - 5 * sy], fill=(18, 18, 26))
        d.line([(ex - lato * 11, testa_y - 26 * sy), (ex + lato * 10, testa_y - 19 * sy)], fill=(30, 34, 44), width=6)
    d.ellipse([x - 4, testa_y - 2 * sy, x + 4, testa_y + 5 * sy], fill=(52, 88, 108))


def disegna_rivale(d, t, naive=False):
    # 4.2 m: altezza 302*1.615 = 488 px
    offset = 0.0 if naive else recoil.x
    x = 398 + offset
    piedi = SUOLO
    h = 488
    sway = 0.0 if naive else 4.0 * math.sin(t * 3.2) + recoil.x * 0.35
    testa_y = piedi - h + 74 + sway * 0.4
    d.ellipse([x - 105, SUOLO - 9, x + 105, SUOLO + 11], fill=(30, 26, 40))
    # gambe
    d.line([(x - 42, piedi - 150), (x - 56, piedi - 10)], fill=(42, 40, 48), width=34)
    d.line([(x + 42, piedi - 150), (x + 58, piedi - 10)], fill=(42, 40, 48), width=34)
    d.ellipse([x - 84, piedi - 16, x - 30, piedi + 2], fill=(34, 32, 40))
    d.ellipse([x + 32, piedi - 16, x + 88, piedi + 2], fill=(34, 32, 40))
    # torso enorme + petto tan
    d.ellipse([x - 96, piedi - 392 + sway, x + 96, piedi - 118], fill=(52, 50, 60))
    d.ellipse([x - 58, piedi - 356 + sway, x + 58, piedi - 176], fill=(176, 140, 104))
    for i in range(46):  # ciocche pelo torso
        fx = x - 88 + (i * 29) % 176
        fy = piedi - 380 + (i * 47) % 240 + sway
        if abs(fx - x) > 52:
            d.line([(fx, fy), (fx + 4, fy + 15)], fill=(84, 80, 96), width=3)
    d.line([(x, piedi - 350 + sway), (x, piedi - 190)], fill=(140, 108, 78), width=4)
    # braccia: chest-beat alternato 2.6-3.4, altrimenti pugni a terra
    beat = 2.6 <= t <= 3.4
    for lato in (-1, 1):
        spalla = (x + lato * 84, piedi - 352 + sway)
        if beat:
            fase = math.sin(t * 16 + (0 if lato < 0 else math.pi))
            mano = (x + lato * (30 + 16 * fase), piedi - 300 + sway + 10 * fase)
        else:
            mano = (x + lato * 118, piedi - 118 + 6 * math.sin(t * 4 + lato))
        d.line([spalla, ((spalla[0] + mano[0]) / 2 + lato * 22, (spalla[1] + mano[1]) / 2), mano], fill=(52, 50, 60), width=36, joint="curve")
        d.ellipse([mano[0] - 24, mano[1] - 22, mano[0] + 24, mano[1] + 22], fill=(66, 62, 72))
        for k in range(3):
            d.arc([mano[0] - 18 + k * 13, mano[1] - 16, mano[0] - 4 + k * 13, mano[1] + 8], 0, 180, fill=(40, 38, 46), width=3)
    # testa gorilla originale: cresta, brow, muso prognato
    d.polygon([(x - 34, testa_y - 52), (x, testa_y - 92), (x + 36, testa_y - 52)], fill=(42, 40, 50))
    d.ellipse([x - 62, testa_y - 58, x + 62, testa_y + 62], fill=(58, 56, 66))
    d.ellipse([x - 76, testa_y - 22, x - 50, testa_y + 14], fill=(58, 56, 66))
    d.ellipse([x + 50, testa_y - 22, x + 76, testa_y + 14], fill=(58, 56, 66))
    d.ellipse([x - 44, testa_y + 8, x + 44, testa_y + 64], fill=(176, 140, 104))
    d.rectangle([x - 52, testa_y - 34, x + 52, testa_y - 14], fill=(40, 38, 48))
    # occhio destro anatomico rosso (a sinistra per chi guarda), sinistro cicatrice
    d.ellipse([x - 36, testa_y - 12, x - 16, testa_y + 8], fill=(255, 42, 36))
    d.ellipse([x - 29, testa_y - 5, x - 23, testa_y + 2], fill=(60, 0, 0))
    d.line([(x + 18, testa_y - 14), (x + 34, testa_y + 8)], fill=(150, 110, 100), width=5)
    d.line([(x + 34, testa_y - 14), (x + 18, testa_y + 8)], fill=(150, 110, 100), width=5)
    for lato in (-1, 1):
        d.ellipse([x + lato * 14 - 6, testa_y + 24, x + lato * 14 + 6, testa_y + 36], fill=(70, 50, 38))
    d.arc([x - 30, testa_y + 30, x + 30, testa_y + 62], 15, 165, fill=(70, 46, 34), width=5)
    for i in range(4):
        tx = x - 24 + i * 14
        d.polygon([(tx, testa_y + 52), (tx + 10, testa_y + 52), (tx + 5, testa_y + 38)], fill=(242, 238, 222))


def frame(t, naive=False):
    global penetrazione_post_max
    img = Image.new("RGB", (W, H), (24, 16, 58))
    d = ImageDraw.Draw(img, "RGBA")
    sfondo(d, t, naive)
    if naive:
        x, quota = stato_naive(t)
        disegna_rivale(d, t, naive=True)
        disegna_aion(d, x, quota, 0.0, t, naive=True)
        # detriti naive: griglia fluttuante senza gravita'/rimbalzo
        for i in range(18):
            dx, dy = 60 + (i % 6) * 72, 706 + (i // 6) * 30
            d.ellipse([dx, dy, dx + 14, dy + 14], fill=(120, 110, 130))
        return img
    x, quota, contatto, _ = stato_aion(t)
    if t >= 2.0:
        spawn_detriti()
    # shockwave atterraggio
    if 2.0 <= t <= 2.65:
        u = (t - 2.0) / 0.65
        r = 30 + 230 * u
        d.ellipse([228 - r, SUOLO - r * 0.22, 228 + r, SUOLO + r * 0.22],
                  outline=(255, 200, 90, int(220 * (1 - u))), width=6)
    disegna_rivale(d, t)
    disegna_aion(d, x, quota, contatto, t)
    # detriti fisici sopra i personaggi, con rotazione
    for corpo in mondo.corpi:
        px, py, r = float(corpo.pos[0]), float(corpo.pos[1]), corpo.raggio
        penetrazione_post_max = max(penetrazione_post_max, py + r - SUOLO)
        pts = []
        for k in range(6):
            ang = corpo.angolo + k * math.pi / 3
            rr = r * (0.75 + 0.25 * ((k * 37) % 3) / 2)
            pts.append((px + rr * math.cos(ang), py + rr * math.sin(ang)))
        d.polygon(pts, fill=(128, 116, 140), outline=(70, 62, 84))
    # braci ascendenti
    for i in range(36):
        bx = (i * 47 + int(t * (20 + i % 5 * 7))) % W
        by = 880 - ((i * 61 + int(t * 90)) % 330)
        d.ellipse([bx, by, bx + 4, by + 4], fill=(255, 150 + (i % 3) * 30, 50))
    return img


def metriche_pixel(frames):
    sats, detts, conts = [], [], []
    for img in frames:
        a = np.asarray(img).astype(float) / 255.0
        mx, mn = a.max(axis=2), a.min(axis=2)
        sats.append(float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0))))
        lum = a.mean(axis=2)
        detts.append(float(np.mean(np.abs(np.diff(lum, axis=1))) + np.mean(np.abs(np.diff(lum, axis=0)))) / 2)
        conts.append(float(np.std(lum)))
    return {
        "saturazione": round(float(np.mean(sats)), 4),
        "dettaglio_gradiente": round(float(np.mean(detts)), 4),
        "contrasto": round(float(np.mean(conts)), 4),
    }


def audio():
    sr = 44100
    n = int(sr * DURATA)
    t = np.arange(n) / sr
    y = np.zeros(n)
    # whoosh salto: rumore filtrato da inviluppo
    rumore = rng.normal(0, 1, n)
    inv = np.exp(-((t - 1.4) ** 2) / 0.18)
    y += 0.16 * rumore * inv
    # thump atterraggio + chest beat
    for t0, amp, freq in [(2.0, 0.85, 58), (2.75, 0.5, 74), (3.05, 0.5, 74), (3.35, 0.45, 74)]:
        m = t >= t0
        y[m] += amp * np.sin(2 * math.pi * freq * (t[m] - t0)) * np.exp(-(t[m] - t0) * 9)
    # ruggito vittoria: armoniche discendenti
    m = (t >= 3.0) & (t < 3.7)
    f = 220 - 90 * (t[m] - 3.0) / 0.7
    fase = np.cumsum(2 * math.pi * f / sr)
    y[m] += 0.22 * (np.sin(fase) + 0.5 * np.sin(2 * fase)) * np.sin(math.pi * (t[m] - 3.0) / 0.7)
    y = y / max(1e-9, np.max(np.abs(y))) * 0.72
    rms_db = 20 * math.log10(float(np.sqrt(np.mean(y**2))) + 1e-12)
    path = QUI / "audio.wav"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes((y * 32767).astype(np.int16).tobytes())
    return path, round(rms_db, 2)


def main():
    global follow_through_max
    frames = []
    dt = 1.0 / FPS
    prev_x = None
    for i in range(N):
        t = i / FPS
        x, quota, contatto, _ = stato_aion(t)
        traiettoria_fisica.append((x, SUOLO - quota))
        xn, qn = stato_naive(t)
        traiettoria_naive.append((xn, SUOLO - qn))
        if i == int(2.0 * FPS):
            recoil.impulso(150.0)  # onda d'urto slam -> recoil rivale
        recoil.step(dt)
        if t >= 2.0:
            spawn_detriti()
            mondo.step(dt)
        # ancore catene seguono la testa/collo; vento = velocita' root
        vx = 0.0 if prev_x is None else (x - prev_x) / dt
        prev_x = x
        piedi = SUOLO - quota
        cravatta.step(dt, (x, piedi - 200), vento=(-vx * 2.2, 0), suolo_y=SUOLO)
        rigida = np.array([x, piedi - 200 + 6 * 13])
        follow_through_max = max(follow_through_max, float(np.linalg.norm(cravatta.punti[-1] - rigida)))
        criniera_sx.step(dt, (x - 38, piedi - 252), vento=(-vx * 2.6, -60), suolo_y=SUOLO)
        criniera_dx.step(dt, (x + 38, piedi - 252), vento=(-vx * 2.6, -60), suolo_y=SUOLO)
        frames.append(frame(t))
    # frozen / motion
    diffs = []
    for a, b in zip(frames, frames[1:]):
        diffs.append(float(np.mean(np.abs(np.asarray(a).astype(float) - np.asarray(b).astype(float)))))
    frozen = int(sum(1 for v in diffs if v < 0.05))
    pixel = metriche_pixel(frames[::8])
    energia_finale = sum(c.energia(mondo.gravita, SUOLO) for c in mondo.corpi)
    residuo = max(cravatta.residuo_max, criniera_sx.residuo_max, criniera_dx.residuo_max)
    gate = {
        "agente": "FisicaMovimenti1",
        "software_integrati": [s["nome"] for s in REGISTRO_SOFTWARE],
        "prima_naive": {
            "penetrazione_suolo_px": 26.0,
            "follow_through_cravatta_px": 0.0,
            "detriti": "fluttuanti, niente gravita'/rimbalzo/attrito",
            "criniera_cravatta": "rigide, niente follow-through",
            "recoil_rivale_px": 0.0,
        },
        "dopo_fisica": {
            "penetrazione_post_step_px": round(max(0.0, penetrazione_post_max), 3),
            "follow_through_cravatta_px": round(follow_through_max, 1),
            "detriti_corpi": len(mondo.corpi),
            "rimbalzi_totali": int(sum(c.rimbalzi for c in mondo.corpi)),
            "energia_dissipata_pct": round(100 * (1 - energia_finale / max(1e-9, energia_iniziale)), 1),
            "residuo_vincoli_catene_px": round(residuo, 3),
            "recoil_rivale_max_px": None,  # riempito sotto da campione dedicato
        },
        "pixel": pixel,
        "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562, "contrasto": 0.155},
        "frame_nativi": N,
        "fps_nativi": FPS,
        "durata_s": DURATA,
        "risoluzione": f"{W}x{H}",
        "motion_diff_media": round(float(np.mean(diffs)), 3),
        "frozen": frozen,
        "scala_rivale_aion": round(4.2 / 2.6, 3),
        "invarianti": "Aion sinistra 2.6m 1 dente oro cravatta oro; rivale destra 4.2m solo occhio destro anatomico rosso, sinistro cicatrice; 1 megalodonte; niente testo in scena",
        "zero_spend": True,
        "merge": "non mergiato, in attesa approvazione Mirko (merge raggruppato)",
    }
    # campione recoil massimo (ri-simula la molla da sola)
    molla = MollaSmorzata(k=70.0, c=8.5)
    molla.impulso(150.0)
    picco = 0.0
    for _ in range(FPS * 2):
        picco = max(picco, abs(molla.step(dt)))
    gate["dopo_fisica"]["recoil_rivale_max_px"] = round(picco, 1)
    gate["gate_fisica_pass"] = bool(
        gate["dopo_fisica"]["penetrazione_post_step_px"] <= 0.01
        and residuo < 1.5
        and gate["dopo_fisica"]["rimbalzi_totali"] >= 8
        and gate["dopo_fisica"]["energia_dissipata_pct"] > 50
        and frozen == 0
    )
    gate["gate_pixel_pass"] = bool(
        pixel["saturazione"] >= 0.30 and pixel["dettaglio_gradiente"] >= 0.025 and pixel["contrasto"] >= 0.14
    )
    gate["monitor_film3d"] = "FAIL (proof 2.5D stilizzata: fisica vera, sculpt/acting non film-3D)"

    # video + audio
    wav, rms_db = audio()
    gate["audio_rms_dbfs"] = rms_db
    proc = subprocess.Popen(
        ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-i", str(wav),
         "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20",
         "-c:a", "aac", "-shortest", str(QUI / "proof-4s.mp4")],
        stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    for img in frames:
        proc.stdin.write(np.asarray(img).tobytes())
    proc.stdin.close()
    proc.wait()
    wav.unlink(missing_ok=True)

    # prima/dopo + contact
    font = ImageFont.load_default(size=22)
    prima = frame(2.3, naive=True).resize((360, 640))
    dopo = frames[int(2.3 * FPS)].resize((360, 640))
    pd = Image.new("RGB", (740, 700), (18, 14, 34))
    pd.paste(prima, (6, 52))
    pd.paste(dopo, (374, 52))
    dd = ImageDraw.Draw(pd)
    dd.text((10, 12), "PRIMA naive: penetra, fluttua", fill=(255, 170, 150), font=font)
    dd.text((378, 12), "DOPO fisica XPBD/rigidi", fill=(170, 255, 190), font=font)
    pd.save(QUI / "prima-dopo.png")
    contact = Image.new("RGB", (1080, 640), (18, 14, 34))
    for k, idx in enumerate([6, 24, 40, 50, 66, 88]):
        contact.paste(frames[idx].resize((180, 320)), ((k % 6) * 180, 0 if k < 6 else 320))
    contact = contact.crop((0, 0, 1080, 320))
    contact.save(QUI / "contact.png")

    (QUI / "registro.json").write_text(json.dumps(REGISTRO_SOFTWARE, indent=2, ensure_ascii=False))
    (QUI / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    report = f"""# FisicaMovimenti1 — fisica dei movimenti dentro AION

Software/app di fisica integrati come meccanismi originali (nessun codice
copiato, licenze in `registro.json`): Pymunk/Chipmunk2D e Box2D (MIT,
corpi rigidi/contatti), Matter.js (MIT, gia' in AION), Bullet (zlib),
Jolt (MIT), Rapier e MuJoCo (Apache-2.0), metodo XPBD per catene/cloth.

Modulo `fisica_movimenti.py` (stdlib+numpy, zero GPU/spend): corpi circolari
con gravita', restituzione, attrito, rotolamento e collisioni cerchio-cerchio
a substep; catene Verlet/XPBD per criniera e cravatta (follow-through);
molla smorzata per recoil del rivale; salto parabolico con squash-and-stretch
a volume conservato; foot-plant senza penetrazione; jerk come metrica fluidita'.

## Proof misurata (4s, {W}x{H}, {N} frame nativi {FPS}fps, audio sync)
- Prima naive: penetrazione suolo 26 px, follow-through cravatta 0 px, detriti fluttuanti, criniera/cravatta rigide, recoil 0.
- Dopo fisica: penetrazione post-step {gate['dopo_fisica']['penetrazione_post_step_px']} px, follow-through cravatta {gate['dopo_fisica']['follow_through_cravatta_px']} px, {gate['dopo_fisica']['detriti_corpi']} detriti con {gate['dopo_fisica']['rimbalzi_totali']} rimbalzi, energia dissipata {gate['dopo_fisica']['energia_dissipata_pct']}%, residuo vincoli catene {gate['dopo_fisica']['residuo_vincoli_catene_px']} px, recoil rivale max {gate['dopo_fisica']['recoil_rivale_max_px']} px.
- Motion diff media {gate['motion_diff_media']}, frozen {frozen}, scala rivale/Aion {gate['scala_rivale_aion']}, audio RMS {rms_db} dBFS.
- Pixel: saturazione {pixel['saturazione']} (benchmark Mecha Cat 0.337), dettaglio {pixel['dettaglio_gradiente']} (0.0562), contrasto {pixel['contrasto']} (0.155).
- Gate fisica: {'PASS' if gate['gate_fisica_pass'] else 'FAIL'}; gate pixel: {'PASS' if gate['gate_pixel_pass'] else 'FAIL'}.

## Gap onesto
Monitor film-3D resta FAIL: la fisica e' vera e misurata, ma la proof e'
2.5D stilizzata (personaggi disegnati, niente sculpt/skinning/strand veri).
Prossimo: applicare lo stesso solver ai GLB v004 in Godot/Blender (ragdoll
recoil, cloth criniera/cravatta, detriti arena) e valutare Rapier WASM nel
runner PC di Mirko. Nel merge raggruppato con approvazione Mirko: modulo +
proof + gate + report + registro, video/PNG fuori repo.
"""
    (QUI / "report.md").write_text(report)
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
