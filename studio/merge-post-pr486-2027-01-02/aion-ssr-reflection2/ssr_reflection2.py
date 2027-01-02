"""SSRReflection2 - screen-space reflection dentro AION (codice originale).

Meccanismo generico ricostruito da zero (nessun codice/asset esterno):
per ogni pixel riflettente (fossato turchese + basalto lucido piattaforma)
si riflette il raggio vista sulla normale perturbata da increspature,
si marcia in screen-space confrontando la profondita del raggio con il
depth buffer della scena, si raffina l'hit con ricerca binaria e si
campiona il colore colpito con blur da rugosita (multi-tap) e peso
Fresnel Schlick. Fallback onesto: fuori schermo / nessun hit = colore
base con tinta ambiente (limite noto SSR: riflette solo cio che e a schermo).

Riferimenti solo per ruolo/licenza, nessun codice copiato:
three.js SSRPass (MIT), Godot SSR (MIT), Unreal SSR (proprietario, solo
concetto generico), Filament (Apache-2.0).
"""
import numpy as np
from PIL import Image, ImageDraw

W, H = 270, 480


def _lerp(a, b, t):
    return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))


def scena(t):
    """Rende colore, depth, riflettivita, rugosita della arena 1v1 al tempo t.

    Depth (unita scena, piu grande = piu lontano): cielo 80, vulcani 42,
    tribune 31, personaggi 24/25, piattaforma 21-23, fossato 19-21.
    Invarianti: Aion sinistra 2.6m 1 dente oro, rivale destra 4.2m
    (scala 1.615) solo occhio destro anatomico rosso, 1 megalodonte.
    """
    img = Image.new("RGB", (W, H))
    dep = Image.new("F", (W, H), 80.0)
    d = ImageDraw.Draw(img)
    dd = ImageDraw.Draw(dep)
    rng = np.random.default_rng(7)

    # cielo + aurora + stelle + luna
    for y in range(0, 230):
        d.line([(0, y), (W, y)], fill=_lerp((16, 10, 48), (64, 24, 96), y / 230))
    for i in range(90):
        x, y = rng.uniform(0, W), rng.uniform(0, 190)
        b = int(rng.uniform(90, 255))
        d.point((x, y), fill=(b, b, min(255, b + 30)))
    for k in range(3):
        pts = [(x, 46 + k * 16 + 14 * np.sin(x * 0.045 + t * 0.9 + k * 1.7))
               for x in range(0, W, 6)]
        d.line(pts, fill=[(40, 220, 180), (60, 160, 255), (150, 80, 255)][k], width=5)
    d.ellipse([208, 26, 244, 62], fill=(245, 240, 210))
    d.ellipse([216, 34, 226, 44], fill=(215, 208, 180))

    # vulcani con lava
    for cx, hgt, depv in [(38, 120, 42), (238, 140, 44), (140, 84, 46)]:
        d.polygon([(cx - 62, 232), (cx, 232 - hgt), (cx + 62, 232)], fill=(38, 26, 58))
        dd.polygon([(cx - 62, 232), (cx, 232 - hgt), (cx + 62, 232)], fill=float(depv))
        pulse = 0.75 + 0.25 * np.sin(t * 3 + cx)
        lava = (int(255 * pulse), int(110 * pulse), 20)
        d.polygon([(cx - 9, 232 - hgt + 16), (cx, 232 - hgt), (cx + 9, 232 - hgt + 16)],
                  fill=lava)
        for s in (-1, 1):
            d.line([(cx, 232 - hgt + 14), (cx + s * 20, 232 - hgt // 2),
                    (cx + s * 30, 228)], fill=lava, width=3)

    # tribune + pubblico mostruoso
    d.rectangle([0, 226, W, 282], fill=(30, 18, 62))
    dd.rectangle([0, 226, W, 282], fill=31.0)
    for i in range(340):
        x = rng.uniform(2, W - 2)
        row = int(rng.integers(0, 5))
        y = 234 + row * 10 + 2.2 * np.sin(t * 4 + x * 0.22 + row)
        c = [(120, 80, 200), (60, 190, 170), (220, 120, 60), (90, 200, 90),
             (200, 70, 140)][int(rng.integers(0, 5))]
        d.ellipse([x - 2.6, y - 2.6, x + 2.6, y + 2.6], fill=c)
        if rng.random() < 0.4:
            d.point((x - 1, y - 1), fill=(255, 240, 180))
    d.rectangle([0, 226, W, 230], fill=(230, 170, 40))

    # fossato turchese (riflettente) tutto il basso, poi isola piattaforma
    for y in range(282, H):
        d.line([(0, y), (W, y)], fill=_lerp((10, 120, 140), (6, 70, 105), (y - 282) / 198))
    dd.rectangle([0, 282, W, H], fill=20.0)

    # piattaforma basalto lucido (riflettente) con fughe e crepe lava
    d.ellipse([-24, 297, W + 24, 433], fill=(78, 64, 108))
    dd.ellipse([-24, 297, W + 24, 433], fill=22.0)
    d.ellipse([-24, 297, W + 24, 433], outline=(235, 175, 45), width=3)
    for r in (0.32, 0.55, 0.78):
        rx, ry = (W / 2 + 24) * r, 68 * r
        d.ellipse([135 - rx, 365 - ry, 135 + rx, 365 + ry], outline=(34, 28, 56), width=2)
    for a in range(0, 360, 24):
        x2 = 135 + 150 * np.cos(np.radians(a))
        y2 = 365 + 66 * np.sin(np.radians(a))
        d.line([(135, 365), (x2, y2)], fill=(34, 28, 56), width=1)
    for i in range(7):
        x0 = 30 + i * 34 + 8 * np.sin(i * 2.3)
        pts = [(x0 + 6 * np.sin(y * 0.09 + i), y) for y in range(330, 428, 8)]
        pulse = 0.7 + 0.3 * np.sin(t * 2.6 + i * 1.3)
        d.line(pts, fill=(int(255 * pulse), int(95 * pulse), 15), width=2)

    bounce = abs(np.sin(t * 3.4)) * 7
    sway = np.sin(t * 2.2) * 3

    # --- rivale gorilla gigante destra 4.2m (altezza px 242) ---
    rx, feet = 188 + sway, 356
    dd.ellipse([rx - 52, feet - 242, rx + 52, feet], fill=25.0)
    d.ellipse([rx - 34, feet - 66, rx - 6, feet - 2], fill=(34, 30, 44))   # gamba sx
    d.ellipse([rx + 8, feet - 66, rx + 38, feet - 2], fill=(34, 30, 44))   # gamba dx
    d.ellipse([rx - 54, feet - 196, rx + 54, feet - 52], fill=(66, 56, 84))  # torso
    d.ellipse([rx - 32, feet - 182, rx + 32, feet - 96], fill=(196, 152, 104))  # petto tan
    d.arc([rx - 32, feet - 182, rx + 32, feet - 96], 20, 160, fill=(150, 110, 70), width=3)
    beat = np.sin(t * 6.0) * 10
    for s in (-1, 1):  # braccia chest-beat
        hx, hy = rx + s * (30 - abs(beat) * 0.4), feet - 148 + (beat if s < 0 else -beat)
        d.line([(rx + s * 48, feet - 184), (rx + s * 58, feet - 140), (hx, hy)],
               fill=(44, 38, 58), width=17)
        d.ellipse([hx - 13, hy - 13, hx + 13, hy + 13], fill=(58, 50, 72))
    d.ellipse([rx - 33, feet - 246, rx + 33, feet - 178], fill=(74, 63, 92))  # testa
    d.ellipse([rx - 24, feet - 212, rx + 24, feet - 178], fill=(196, 152, 104))  # muso
    d.rectangle([rx - 30, feet - 238, rx + 30, feet - 224], fill=(36, 30, 48))  # brow
    glow = 0.75 + 0.25 * np.sin(t * 5)
    d.ellipse([rx - 21, feet - 222, rx - 9, feet - 210],
              fill=(int(255 * glow), 30, 25))  # occhio destro anatomico rosso
    d.line([(rx + 10, feet - 224), (rx + 22, feet - 208)], fill=(150, 110, 90), width=3)
    d.line([(rx + 22, feet - 224), (rx + 10, feet - 208)], fill=(150, 110, 90), width=3)
    d.arc([rx - 16, feet - 200, rx + 16, feet - 180], 15, 165, fill=(90, 55, 40), width=3)
    for i in range(5):  # ciuffo
        d.polygon([(rx - 20 + i * 10, feet - 242), (rx - 14 + i * 10, feet - 262),
                   (rx - 6 + i * 10, feet - 242)], fill=(74, 63, 92))

    # --- Aion sinistra 2.6m (altezza px 150, scala 1.615) ---
    ax, af = 76, 356 - bounce
    dd.ellipse([ax - 36, af - 150, ax + 36, af], fill=24.0)
    d.polygon([(ax - 16, af - 52), (ax - 4, af - 52), (ax - 6, af), (ax - 18, af)],
              fill=(18, 18, 34))
    d.polygon([(ax + 4, af - 52), (ax + 16, af - 52), (ax + 20, af), (ax + 8, af)],
              fill=(18, 18, 34))
    d.polygon([(ax - 24, af - 108), (ax + 24, af - 108), (ax + 18, af - 46),
               (ax - 18, af - 46)], fill=(16, 16, 38))  # smoking
    d.polygon([(ax - 11, af - 108), (ax + 11, af - 108), (ax, af - 62)],
              fill=(240, 238, 230))  # camicia
    d.polygon([(ax - 4, af - 108), (ax + 4, af - 108), (ax + 2, af - 66), (ax, af - 58),
               (ax - 2, af - 66)], fill=(240, 180, 40))  # cravatta oro
    wave = np.sin(t * 3.4) * 8
    d.line([(ax - 22, af - 100), (ax - 38, af - 66)], fill=(16, 16, 38), width=11)
    d.ellipse([ax - 46, af - 74, ax - 30, af - 58], fill=(70, 150, 165))
    d.line([(ax + 22, af - 100), (ax + 40, af - 128 + wave)], fill=(16, 16, 38), width=11)
    d.ellipse([ax + 32, af - 140 + wave, ax + 50, af - 122 + wave], fill=(70, 150, 165))
    for i in range(3):
        d.polygon([(ax + 36 + i * 6, af - 138 + wave), (ax + 39 + i * 6, af - 150 + wave),
                   (ax + 42 + i * 6, af - 138 + wave)], fill=(240, 240, 230))
    for i in range(9):  # criniera oro a ciocche
        a = np.radians(140 - i * 35)
        x1, y1 = ax + 24 * np.cos(a), af - 128 + 24 * np.sin(a)
        x2, y2 = ax + 47 * np.cos(a), af - 128 + 47 * np.sin(a)
        d.polygon([(x1 - 6, y1), (x2, y2), (x1 + 6, y1)], fill=(238, 172, 38))
    d.ellipse([ax - 25, af - 154, ax + 25, af - 104], fill=(72, 152, 168))  # testa squalo
    d.polygon([(ax - 6, af - 154), (ax + 4, af - 176), (ax + 12, af - 152)],
              fill=(60, 132, 150))  # pinna
    d.ellipse([ax - 18, af - 128, ax + 20, af - 104], fill=(150, 205, 210))  # muso
    d.ellipse([ax - 17, af - 142, ax - 5, af - 130], fill=(255, 255, 255))
    d.ellipse([ax - 13, af - 139, ax - 7, af - 133], fill=(10, 10, 20))
    d.ellipse([ax + 6, af - 142, ax + 18, af - 130], fill=(255, 255, 255))
    d.ellipse([ax + 10, af - 139, ax + 16, af - 133], fill=(10, 10, 20))
    d.line([(ax - 18, af - 146), (ax - 4, af - 140)], fill=(30, 60, 75), width=3)
    d.line([(ax + 18, af - 146), (ax + 4, af - 140)], fill=(30, 60, 75), width=3)
    d.pieslice([ax - 15, af - 122, ax + 17, af - 100], 0, 180, fill=(110, 25, 35))
    for i in range(5):
        d.polygon([(ax - 12 + i * 7, af - 112), (ax - 9 + i * 7, af - 103),
                   (ax - 6 + i * 7, af - 112)], fill=(245, 245, 240))
    d.polygon([(ax + 2, af - 112), (ax + 5, af - 101), (ax + 8, af - 112)],
              fill=(250, 195, 45))  # esattamente 1 dente oro

    # pinna megalodonte (esattamente 1) nel fossato foreground
    fx = 60 + (t * 26) % 170
    d.polygon([(fx - 15, 470), (fx + 2, 440), (fx + 17, 470)], fill=(52, 84, 104))
    dd.polygon([(fx - 15, 470), (fx + 2, 440), (fx + 17, 470)], fill=19.5)
    d.arc([fx - 30, 458, fx + 34, 478], 10, 170, fill=(170, 235, 240), width=2)

    # braci
    for i in range(46):
        x = (rng.uniform(0, W) + t * (6 + i % 5)) % W
        y = (rng.uniform(0, H) - t * 22) % H
        d.ellipse([x - 1.4, y - 1.4, x + 1.4, y + 1.4], fill=(255, 160, 60))

    color = np.asarray(img).astype(np.float32) / 255.0
    depth = np.asarray(dep).astype(np.float32)

    # maschere riflettenti: fossato forte, piattaforma media
    yy, xx = np.mgrid[0:H, 0:W]
    in_island = ((xx - 135) / 159.0) ** 2 + ((yy - 365) / 68.0) ** 2 <= 1.0
    refl = np.zeros((H, W), np.float32)
    rough = np.ones((H, W), np.float32)
    moat = (yy >= 400) & ~in_island & (depth < 23.5)
    refl[moat] = 0.85
    rough[moat] = 0.16
    plat = in_island & (yy >= 330) & (depth < 23.5)
    refl[plat] = 0.78
    rough[plat] = 0.34
    # depth piattaforma/fossato con gradiente prospettico
    depth = np.where(moat, 19.0 + (yy - 400) / 80.0 * 1.6, depth)
    depth = np.where(plat, 21.5 + (yy - 330) / 118.0 * 1.8, depth)
    # micro-dettaglio deterministico su superfici riflettenti
    tex = (np.sin(xx * 1.7 + np.sin(yy * 0.9) * 3) * 0.5 + 0.5) * 0.05
    color += (tex * (refl > 0))[..., None]
    hitmask = depth > 23.5  # niente auto-riflessione superfici riflettenti
    return np.clip(color, 0, 1), depth, refl, rough, hitmask


def ssr(color, depth, refl, rough, hitmask, t, passi=56, passo_px=2.4):
    """Screen-space reflection: ray marching nel depth buffer.

    Restituisce (composito, statistiche hit)."""
    ys, xs = np.nonzero(refl > 0)
    n = len(xs)
    # normale pavimento perturbata da increspature animate
    amp = 0.02 + rough[ys, xs] * 0.06
    nx = amp * np.sin(xs * 0.32 + t * 3.1 + ys * 0.21)
    ny = -0.98 + amp * 0.6 * np.sin(ys * 0.45 - t * 2.4 + xs * 0.08)
    nz = -0.20 + amp * 0.4 * np.cos(xs * 0.18 - t * 2.0)
    nl = np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx / nl, ny / nl, nz / nl
    # raggio vista per pixel
    dx = (xs - W / 2) / 340.0
    dy = (ys - H / 2) / 340.0 + 0.30
    dz = np.ones(n)
    dl = np.sqrt(dx * dx + dy * dy + dz * dz)
    dx, dy, dz = dx / dl, dy / dl, dz / dl
    dn = dx * nx + dy * ny + dz * nz
    rx, ry, rz = dx - 2 * dn * nx, dy - 2 * dn * ny, dz - 2 * dn * nz
    # passo screen-space normalizzato in pixel, depth scalata in unita scena
    rl = np.sqrt(rx * rx + ry * ry) + 1e-6
    sx, sy = rx / rl * passo_px, ry / rl * passo_px
    sz = np.abs(rz) / rl * passo_px * 0.110
    px, py, pz = xs.astype(np.float32), ys.astype(np.float32), depth[ys, xs].copy()
    z0 = pz.copy()
    hit = np.zeros(n, bool)
    hx, hy = px.copy(), py.copy()
    passi_usati = np.full(n, passi)
    attivo = np.ones(n, bool)
    for s in range(passi):
        qx, qy, qz = px + sx, py + sy, pz + sz
        dentro = attivo & (qx >= 0) & (qx < W - 1) & (qy >= 0) & (qy < H - 1)
        ix = np.clip(qx.astype(int), 0, W - 1)
        iy = np.clip(qy.astype(int), 0, H - 1)
        dep_s = depth[iy, ix]
        colpito = dentro & hitmask[iy, ix] & (qz > dep_s) & (qz - dep_s < 7.0) & (dep_s > z0 + 0.6)
        # raffinamento binario tra punto precedente e hit
        if colpito.any():
            ax_, ay_, az_ = px[colpito], py[colpito], pz[colpito]
            bx, by, bz = qx[colpito], qy[colpito], qz[colpito]
            for _ in range(4):
                mx, my, mz = (ax_ + bx) / 2, (ay_ + by) / 2, (az_ + bz) / 2
                dm = depth[np.clip(my.astype(int), 0, H - 1),
                           np.clip(mx.astype(int), 0, W - 1)]
                dietro = mz > dm
                bx, by, bz = np.where(dietro, mx, bx), np.where(dietro, my, by), \
                    np.where(dietro, mz, bz)
                ax_, ay_, az_ = np.where(dietro, ax_, mx), np.where(dietro, ay_, my), \
                    np.where(dietro, az_, mz)
            hx[colpito], hy[colpito] = bx, by
            hit[colpito] = True
            passi_usati[colpito] = s + 1
        attivo = dentro & ~colpito
        px, py, pz = np.where(attivo, qx, px), np.where(attivo, qy, py), \
            np.where(attivo, qz, pz)
        if not attivo.any():
            break
    # campionamento colore hit con blur da rugosita (4 tap)
    riflesso = np.zeros((n, 3), np.float32)
    if hit.any():
        spread = rough[ys, xs] * 2.5
        for ox, oy in [(0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)]:
            ix = np.clip((hx + ox * spread).astype(int), 0, W - 1)
            iy = np.clip((hy + oy * spread).astype(int), 0, H - 1)
            riflesso += color[iy, ix]
        riflesso /= 5.0
    # Fresnel Schlick + fade bordi schermo + fade passi
    f0 = 0.04
    fres = f0 + (1 - f0) * (1 - np.clip(-dn, 0, 1)) ** 5
    bordo = np.clip(np.minimum(np.minimum(hx, W - hx), np.minimum(hy, H - hy)) / 26.0, 0, 1)
    peso = refl[ys, xs] * (0.85 + 0.90 * fres) * bordo * hit  # boost cartoon dichiarato
    peso *= np.clip(1.30 - passi_usati / passi, 0.35, 1.0)
    peso = np.clip(peso, 0, 0.88)
    out = color.copy()
    base = out[ys, xs]
    out[ys, xs] = base * (1 - peso[:, None]) + riflesso * peso[:, None]
    glint = np.clip(np.sin(xs * 1.9 + np.sin(ys * 1.3 + t * 4.0) * 4.0 + t * 6.0), 0, 1) ** 18
    out[ys, xs] += (glint * refl[ys, xs] * 0.30)[:, None] * np.array([0.7, 0.95, 1.0], np.float32)
    stats = {
        "pixel_riflettenti": int(n),
        "hit_rate": round(float(hit.mean()), 4),
        "passi_medi_hit": round(float(passi_usati[hit].mean()), 2) if hit.any() else 0.0,
        "fresnel_medio": round(float(fres.mean()), 4),
        "peso_medio": round(float(peso[hit].mean()), 4) if hit.any() else 0.0,
    }
    return np.clip(out, 0, 1), stats


def metrics(a):
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)))
    lum = a @ np.array([.299, .587, .114], np.float32)
    det = float((np.abs(np.diff(lum, axis=1)).mean() +
                 np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(float(lum.std()), 4)}


def frame(t):
    color, depth, refl, rough, hitmask = scena(t)
    dopo, stats = ssr(color, depth, refl, rough, hitmask, t)
    return color, dopo, stats
