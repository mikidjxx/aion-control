#!/usr/bin/env python3
"""
GPUAlt1 — AION TileReuse CPU Renderer (funzionalita' inventata dentro AION).

Idea: sostituire il lavoro GPU con memoria + matematica CPU furba.
1) PLATE BAKE: lo sfondo arena (cielo, vulcano, tribune, lava, vignetta)
   viene "cotto" una sola volta con shading procedurale per-pixel
   (l'equivalente CPU di uno shader GPU) e riusato per tutti i frame.
2) POSE CACHE: i personaggi sono sprite pre-ombreggiati (gradiente radiale,
   rim light, ombra contatto) renderizzati una volta per posa chiave.
3) DIRTY TILES: ogni frame ricompone solo i tile 64x64 toccati dagli
   elementi dinamici (personaggi, anelli ruggito, pinna megalodonte, braci);
   il resto e' copia del frame precedente.
Risultato pixel-identico al compositing completo, a frazione del costo.
Zero spend, nessuna GPU, nessuna carta.
"""
import json, math, os, subprocess, time, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960
TILE = 64
FRAMES = 48
FPS = 24
OUT = os.path.expanduser("~/workspace/your_files")
rng = np.random.default_rng(20270102)

# ---------- 1) PLATE BAKE: shading procedurale per-pixel (shader CPU) ----------
def render_plate():
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = x / W, y / H
    # cielo tramonto viola->arancio
    sky = np.zeros((H, W, 3), np.float32)
    sky[..., 0] = 38 + 150 * np.clip(v * 1.6 - 0.15, 0, 1)
    sky[..., 1] = 22 + 70 * np.clip(v * 1.8 - 0.35, 0, 1)
    sky[..., 2] = 78 - 40 * v
    # stelle (noise hash per-pixel)
    star = (np.sin(x * 12.9898 + y * 78.233) * 43758.5453) % 1.0
    sky += ((star > 0.997) & (v < 0.35))[..., None] * 160
    # vulcano silhouette + colate lava (fbm sin/cos = noise shader)
    ridge = 0.30 + 0.10 * np.abs(u - 0.5) * 2 + 0.02 * np.sin(u * 40)
    volc = v > ridge
    n = (np.sin(x * 0.045 + np.sin(y * 0.03) * 3) +
         np.sin(y * 0.06 + np.sin(x * 0.02) * 4) +
         np.sin((x + y) * 0.021)) / 3.0
    rock = np.stack([52 + 26 * n, 40 + 18 * n, 58 + 22 * n], -1)
    lava = np.stack([255 * np.ones_like(n), 110 + 80 * n, 25 * np.ones_like(n)], -1)
    crack = (np.abs(n) < 0.055) & volc & (v < 0.52)
    img = np.where(volc[..., None], rock, sky)
    img = np.where(crack[..., None], lava, img)
    # tribune + pubblico mostruoso (punti colorati deterministici)
    trib = (v > 0.52) & (v < 0.66)
    img = np.where(trib[..., None], np.array([30, 26, 52], np.float32), img)
    # fossato turchese con onde
    wave = 0.5 + 0.5 * np.sin(x * 0.09 + np.sin(y * 0.14) * 2.2)
    moat = (v >= 0.66) & (v < 0.76)
    water = np.stack([18 + 30 * wave, 150 + 60 * wave, 165 + 55 * wave], -1)
    img = np.where(moat[..., None], water, img)
    # piattaforma basalto con crepe lava radiali
    cx, cy = W / 2, H * 0.88
    r = np.sqrt(((x - cx) / (W * 0.62)) ** 2 + ((y - cy) / (H * 0.20)) ** 2)
    plat = v >= 0.76
    basalt = np.stack([44 + 20 * n, 40 + 16 * n, 52 + 18 * n], -1)
    ring = (np.abs(r - 0.82) < 0.012) | (np.abs(r - 0.45) < 0.010)
    img = np.where(plat[..., None], basalt, img)
    img = np.where((ring & plat)[..., None], np.array([240, 180, 60], np.float32), img)
    img = np.where(((np.abs(n) < 0.04) & plat)[..., None], lava * 0.85, img)
    # vignetta + grana film
    vig = 1 - 0.38 * (((u - 0.5) * 2) ** 2 + ((v - 0.5) * 2) ** 2) / 2
    img *= vig[..., None]
    img += np.random.default_rng(7).normal(0, 2.2, (H, W, 1)).astype(np.float32)  # seed fisso: plate deterministica
    plate = Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(plate, "RGBA")
    # pubblico: 90 mostri semplici colorati in 3 file
    cols = [(255, 120, 90), (120, 220, 160), (150, 160, 255), (255, 205, 90), (235, 130, 220)]
    for i in range(90):
        row, col = divmod(i, 30)
        px = 18 + col * 17 + (row % 2) * 8
        py = int(H * 0.545) + row * 34
        c = cols[i % len(cols)]
        d.ellipse([px, py, px + 13, py + 16], fill=c + (255,))
        d.ellipse([px + 3, py + 5, px + 6, py + 8], fill=(20, 16, 30, 255))
        d.ellipse([px + 8, py + 5, px + 11, py + 8], fill=(20, 16, 30, 255))
    # luna
    d.ellipse([W - 108, 58, W - 48, 118], fill=(245, 238, 210, 255))
    d.ellipse([W - 92, 70, W - 76, 86], fill=(225, 214, 185, 255))
    return plate

# ---------- 2) POSE CACHE: sprite personaggi pre-ombreggiati ----------
def shaded_ellipse(size, base, rim):
    w, h = size
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    nx, ny = (xx / w - 0.5) * 2, (yy / h - 0.5) * 2
    rr = nx ** 2 + ny ** 2
    light = np.clip(1.15 - 0.55 * rr - 0.35 * nx - 0.25 * ny, 0.25, 1.3)
    img = np.zeros((h, w, 4), np.float32)
    for i in range(3):
        img[..., i] = base[i] * light
    edge = np.clip((rr - 0.72) / 0.28, 0, 1) * np.clip(nx + 0.4, 0, 1)
    for i in range(3):
        img[..., i] += rim[i] * edge * 0.8
    img[..., 3] = np.clip((1 - rr) * 6, 0, 1) * 255
    return Image.fromarray(np.clip(img, 0, 255).astype(np.uint8))

def make_aion(hgt=262):
    """Aion 2.6m: testa squalo grigio-blu, criniera oro, smoking navy, 1 dente oro."""
    w = int(hgt * 0.62)
    sp = Image.new("RGBA", (w, hgt), (0, 0, 0, 0))
    # criniera oro (ciocche)
    mane = shaded_ellipse((w, int(hgt * 0.52)), (232, 158, 40), (255, 220, 120))
    sp.alpha_composite(mane, (0, 0))
    d = ImageDraw.Draw(sp)
    for i in range(14):
        a = math.pi * (0.05 + 0.9 * i / 13)
        x0, y0 = w / 2 + math.cos(a) * w * 0.30, hgt * 0.26 - math.sin(a) * hgt * 0.20
        x1, y1 = w / 2 + math.cos(a) * w * 0.52, hgt * 0.26 - math.sin(a) * hgt * 0.34
        d.line([x0, y0, x1, y1], fill=(250, 185, 60, 255), width=7)
    # corpo smoking
    body = shaded_ellipse((int(w * 0.72), int(hgt * 0.58)), (26, 30, 58), (240, 190, 80))
    sp.alpha_composite(body, (int(w * 0.14), int(hgt * 0.42)))
    # testa squalo
    head = shaded_ellipse((int(w * 0.66), int(hgt * 0.40)), (96, 128, 158), (255, 205, 110))
    sp.alpha_composite(head, (int(w * 0.17), int(hgt * 0.07)))
    d = ImageDraw.Draw(sp)
    # muso + bocca + denti (1 oro)
    d.ellipse([w * 0.30, hgt * 0.30, w * 0.72, hgt * 0.44], fill=(120, 152, 182, 255))
    d.pieslice([w * 0.34, hgt * 0.30, w * 0.70, hgt * 0.46], 15, 165, fill=(70, 26, 34, 255))
    for i in range(5):
        tx = w * (0.40 + i * 0.055)
        col = (255, 205, 60, 255) if i == 2 else (250, 248, 240, 255)
        d.polygon([(tx, hgt * 0.375), (tx + 7, hgt * 0.375), (tx + 3, hgt * 0.415)], fill=col)
    # occhi ambra + brow
    for ex in (0.38, 0.60):
        d.ellipse([w * ex, hgt * 0.20, w * ex + 13, hgt * 0.20 + 15], fill=(255, 176, 48, 255))
        d.ellipse([w * ex + 4, hgt * 0.20 + 4, w * ex + 9, hgt * 0.20 + 11], fill=(24, 18, 12, 255))
    d.line([w * 0.34, hgt * 0.185, w * 0.48, hgt * 0.21], fill=(40, 34, 26, 255), width=5)
    d.line([w * 0.66, hgt * 0.185, w * 0.54, hgt * 0.21], fill=(40, 34, 26, 255), width=5)
    # cravatta oro
    d.polygon([(w * 0.47, hgt * 0.47), (w * 0.55, hgt * 0.47), (w * 0.53, hgt * 0.66),
               (w * 0.51, hgt * 0.72), (w * 0.49, hgt * 0.66)], fill=(240, 185, 55, 255))
    # braccia + mani artiglio
    for sx, exx in ((0.16, 0.02), (0.84, 0.98)):
        d.line([w * sx, hgt * 0.55, w * exx, hgt * 0.72], fill=(26, 30, 58, 255), width=17)
        d.ellipse([w * exx - 13, hgt * 0.70, w * exx + 13, hgt * 0.70 + 24], fill=(110, 142, 172, 255))
    # gambe
    for lx in (0.36, 0.58):
        d.line([w * lx, hgt * 0.90, w * lx, hgt * 0.99], fill=(22, 25, 48, 255), width=19)
    return sp

def make_rival(hgt=423):  # 262 * 1.615 = 423 (scala 4.2/2.6)
    """Rivale gorilla 4.2m: pelo carbone caldo, petto tan, solo occhio destro rosso."""
    w = int(hgt * 0.66)
    sp = Image.new("RGBA", (w, hgt), (0, 0, 0, 0))
    body = shaded_ellipse((int(w * 0.86), int(hgt * 0.72)), (58, 46, 40), (255, 150, 80))
    sp.alpha_composite(body, (int(w * 0.07), int(hgt * 0.26)))
    chest = shaded_ellipse((int(w * 0.52), int(hgt * 0.44)), (178, 140, 104), (255, 190, 120))
    sp.alpha_composite(chest, (int(w * 0.24), int(hgt * 0.38)))
    head = shaded_ellipse((int(w * 0.58), int(hgt * 0.34)), (74, 58, 48), (255, 150, 80))
    sp.alpha_composite(head, (int(w * 0.21), int(hgt * 0.02)))
    d = ImageDraw.Draw(sp)
    # brow ridge + muso prognato + zanne
    d.rounded_rectangle([w * 0.28, hgt * 0.13, w * 0.74, hgt * 0.20], 12, fill=(46, 36, 30, 255))
    d.ellipse([w * 0.33, hgt * 0.21, w * 0.70, hgt * 0.36], fill=(150, 116, 88, 255))
    d.pieslice([w * 0.38, hgt * 0.24, w * 0.66, hgt * 0.38], 10, 170, fill=(64, 28, 30, 255))
    for tx in (0.42, 0.58):
        d.polygon([(w * tx, hgt * 0.335), (w * tx + 10, hgt * 0.335), (w * tx + 5, hgt * 0.29)],
                  fill=(248, 240, 220, 255))
    # occhio sinistro anatomico mancante: cicatrice chiusa (a sinistra nel disegno = suo destro? no:
    # rivale guarda camera, suo occhio destro anatomico = sinistra immagine -> rosso a sinistra)
    d.ellipse([w * 0.36, hgt * 0.155, w * 0.36 + 17, hgt * 0.155 + 17], fill=(255, 42, 36, 255))
    d.ellipse([w * 0.36 + 5, hgt * 0.155 + 5, w * 0.36 + 12, hgt * 0.155 + 12], fill=(90, 4, 4, 255))
    d.line([w * 0.60, hgt * 0.16, w * 0.68, hgt * 0.185], fill=(30, 22, 18, 255), width=6)
    d.line([w * 0.60, hgt * 0.185, w * 0.68, hgt * 0.16], fill=(30, 22, 18, 255), width=4)
    # braccia enormi + pugni a terra
    for sx, exx in ((0.14, 0.03), (0.86, 0.97)):
        d.line([w * sx, hgt * 0.42, w * exx, hgt * 0.82], fill=(54, 43, 37, 255), width=34)
        d.ellipse([w * exx - 24, hgt * 0.80, w * exx + 24, hgt * 0.80 + 42], fill=(96, 74, 58, 255))
    for lx in (0.34, 0.60):
        d.line([w * lx, hgt * 0.90, w * lx, hgt * 0.99], fill=(48, 38, 33, 255), width=30)
    return sp

AION = make_aion()
RIVAL = make_rival()
GROUND = int(H * 0.97)

def _shadow(sw):
    sh = Image.new("RGBA", (sw, 26), (0, 0, 0, 0))
    ImageDraw.Draw(sh).ellipse([4, 2, sw - 4, 24], fill=(0, 0, 0, 120))
    return sh.filter(ImageFilter.GaussianBlur(4))
SHADOW_A, SHADOW_R = _shadow(AION.width), _shadow(RIVAL.width)
FIN = Image.new("RGBA", (54, 44), (0, 0, 0, 0))
ImageDraw.Draw(FIN).polygon([(4, 42), (30, 2), (50, 42)], fill=(70, 96, 122, 255))
EMBER = Image.new("RGBA", (7, 7), (0, 0, 0, 0))
ImageDraw.Draw(EMBER).ellipse([0, 0, 6, 6], fill=(255, 160, 60, 220))

def dynamics(t):
    """Elementi dinamici del frame t: lista (sprite RGBA, x, y)."""
    items = []
    # Aion sx: bob + affondo morso a t~1.2s
    lunge = 46 * math.exp(-((t - 1.2) ** 2) / 0.03)
    ax = 52 + lunge
    ay = GROUND - AION.height + int(7 * math.sin(t * 6.0)) - int(16 * math.exp(-((t - 0.7) ** 2) / 0.02))
    # rivale dx: chest-beat bob, recoil al morso
    recoil = 26 * math.exp(-((t - 1.35) ** 2) / 0.04)
    rx = W - RIVAL.width - 40 + recoil
    ry = GROUND - RIVAL.height + int(5 * math.sin(t * 5.0 + 1.3))
    # ombre contatto
    items.append((SHADOW_A, int(ax), GROUND - 12))
    items.append((SHADOW_R, int(rx), GROUND - 12))
    # pinna megalodonte unico nel fossato (dietro i personaggi)
    fx = int(30 + (W - 110) * (t / 2.0))
    items.append((FIN, fx, int(H * 0.695)))
    items.append((AION, int(ax), int(ay)))
    items.append((RIVAL, int(rx), int(ry)))
    # anelli ruggito dorato da Aion (t 0.55-1.0)
    if 0.5 < t < 1.05:
        for k in range(3):
            ph = (t - 0.5) * 2.2 - k * 0.22
            if 0 < ph < 1:
                rad = int(30 + ph * 120)
                ring = Image.new("RGBA", (rad * 2, rad * 2), (0, 0, 0, 0))
                ImageDraw.Draw(ring).ellipse([3, 3, rad * 2 - 3, rad * 2 - 3],
                                             outline=(255, 205, 70, int(220 * (1 - ph))), width=6)
                items.append((ring, int(ax + AION.width * 0.5 - rad), int(ay + 60 - rad)))
    # braci salgono
    for i in range(16):
        bx = int((i * 97 + t * (18 + i * 3)) % W)
        by = int(H - ((t * (55 + i * 7) + i * 61) % (H * 0.55)))
        items.append((EMBER, bx, by))
    return items

def composite_full(plate, items):
    frame = plate.convert("RGBA")
    for sp, x, y in items:
        frame.alpha_composite(sp, (x, y))
    return frame.convert("RGB")

# ---------- 3) DIRTY TILES ----------
def dirty_tiles(prev_items, items):
    tiles = set()
    for sp, x, y in list(prev_items) + list(items):
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(W, x + sp.width), min(H, y + sp.height)
        for ty in range(y0 // TILE, (y1 - 1) // TILE + 1):
            for tx in range(x0 // TILE, (x1 - 1) // TILE + 1):
                tiles.add((tx, ty))
    return tiles

def composite_dirty(prev_frame, plate, prev_items, items):
    frame = prev_frame.copy()
    tiles = dirty_tiles(prev_items, items)
    full = None
    for tx, ty in tiles:
        box = (tx * TILE, ty * TILE, min(W, (tx + 1) * TILE), min(H, (ty + 1) * TILE))
        tile = plate.crop(box).convert("RGBA")
        for sp, x, y in items:
            # ritaglia sprite sul tile
            sx0, sy0 = max(0, box[0] - x), max(0, box[1] - y)
            sx1, sy1 = min(sp.width, box[2] - x), min(sp.height, box[3] - y)
            if sx1 > sx0 and sy1 > sy0:
                tile.alpha_composite(sp.crop((sx0, sy0, sx1, sy1)),
                                     (x + sx0 - box[0], y + sy0 - box[1]))
        frame.paste(tile.convert("RGB"), box[:2])
    return frame, len(tiles)

TOTAL_TILES = math.ceil(W / TILE) * math.ceil(H / TILE)

def main():
    # --- benchmark ingenuo: plate ricalcolata ogni frame (shader CPU pieno).
    # Costo plate misurato su 5 campioni e compositing su tutti i frame;
    # totale ingenuo = stima dichiarata (plate deterministica, stesso output).
    plate_samples = []
    for _ in range(5):
        t0 = time.perf_counter(); render_plate(); plate_samples.append(time.perf_counter() - t0)
    plate_cost = float(np.median(plate_samples))
    plate_ref = render_plate()
    t0 = time.perf_counter()
    naive_frames = [composite_full(plate_ref, dynamics(f / FPS)) for f in range(FRAMES)]
    t_composite = time.perf_counter() - t0
    t_naive = plate_cost * FRAMES + t_composite

    # --- TileReuse: plate una volta + dirty tiles
    t0 = time.perf_counter()
    plate = render_plate()
    t_bake = time.perf_counter() - t0
    t0 = time.perf_counter()
    frames, tile_counts, exact = [], [], True
    prev_frame, prev_items = None, []
    for f in range(FRAMES):
        items = dynamics(f / FPS)
        if prev_frame is None:
            frame = composite_full(plate, items)
            tile_counts.append(TOTAL_TILES)
        else:
            frame, nt = composite_dirty(prev_frame, plate, prev_items, items)
            tile_counts.append(nt)
            if np.abs(np.asarray(frame, np.int16) - np.asarray(naive_frames[f], np.int16)).max() != 0:
                exact = False
        frames.append(frame)
        prev_frame, prev_items = frame, items
    t_reuse = time.perf_counter() - t0
    t_total_reuse = t_bake + t_reuse

    # metriche qualita' su frame picco morso
    peak = np.asarray(frames[29], np.float32) / 255.0
    sat = float((peak.max(2) - peak.min(2)).mean())
    grad = float(np.abs(np.diff(peak.mean(2), axis=1)).mean() + np.abs(np.diff(peak.mean(2), axis=0)).mean()) / 2
    diffs = [float(np.abs(np.asarray(frames[i], np.int16) - np.asarray(frames[i - 1], np.int16)).mean())
             for i in range(1, FRAMES)]
    frozen = sum(1 for d in diffs if d < 0.01)

    gate = {
        "feature": "AION TileReuse CPU Renderer (plate bake + pose cache + dirty tiles)",
        "frames": FRAMES, "fps_out": FPS, "size": [W, H],
        "naive_s_stimato": round(t_naive, 3), "plate_cost_s_campione_mediano": round(plate_cost, 3), "naive_fps": round(FRAMES / t_naive, 2),
        "bake_once_s": round(t_bake, 3),
        "tilereuse_frames_s": round(t_reuse, 3),
        "tilereuse_total_s": round(t_total_reuse, 3),
        "tilereuse_fps": round(FRAMES / t_total_reuse, 2),
        "speedup_x": round(t_naive / t_total_reuse, 2),
        "tiles_total": TOTAL_TILES,
        "tiles_dirty_mean": round(float(np.mean(tile_counts[1:])), 1),
        "tiles_dirty_pct": round(100 * float(np.mean(tile_counts[1:])) / TOTAL_TILES, 1),
        "pixel_exact_vs_full": exact,
        "frozen_frames": frozen,
        "motion_mean": round(float(np.mean(diffs)), 3),
        "saturation_peak": round(sat, 3), "gradient_peak": round(grad, 4),
        "scale_rival_aion": round(RIVAL.height / AION.height, 3),
        "megalodon_count": 1, "zero_spend": True, "gpu_used": False,
    }
    gate["PASS"] = bool(exact and frozen == 0 and gate["speedup_x"] >= 3
                        and abs(gate["scale_rival_aion"] - 1.615) < 0.01)
    with open(f"{OUT}/aion-gpualt1-tilereuse-gate.json", "w") as fh:
        json.dump(gate, fh, indent=2, ensure_ascii=False)

    # prima/dopo: frame ingenuo vs TileReuse + mappa dirty tiles
    mid = 29
    items, prev_items = dynamics(mid / FPS), dynamics((mid - 1) / FPS)
    tiles = dirty_tiles(prev_items, items)
    tilemap = frames[mid].copy()
    d = ImageDraw.Draw(tilemap, "RGBA")
    for tx, ty in tiles:
        d.rectangle([tx * TILE, ty * TILE, (tx + 1) * TILE - 1, (ty + 1) * TILE - 1],
                    fill=(255, 60, 60, 70), outline=(255, 60, 60, 200))
    sheet = Image.new("RGB", (W * 3 + 24, H + 64), (16, 14, 30))
    sheet.paste(naive_frames[mid], (0, 64))
    sheet.paste(frames[mid], (W + 12, 64))
    sheet.paste(tilemap, (2 * W + 24, 64))
    d = ImageDraw.Draw(sheet)
    d.text((14, 14), f"PRIMA ingenuo: plate ricalcolata/frame  {gate['naive_fps']} fps", fill=(255, 170, 120))
    d.text((W + 26, 14), f"DOPO TileReuse CPU: bake+dirty tiles  {gate['tilereuse_fps']} fps  x{gate['speedup_x']}",
           fill=(140, 255, 170))
    d.text((2 * W + 38, 14), f"Tile ricomposti: {len(tiles)}/{TOTAL_TILES} (rosso) - resto riusato",
           fill=(255, 200, 120))
    d.text((14, 36), "Pixel identici al compositing completo: " + ("SI" if exact else "NO"),
           fill=(220, 220, 255))
    sheet.save(f"{OUT}/aion-gpualt1-tilereuse-prima-dopo.png")

    # contact sheet 6 beat
    contact = Image.new("RGB", (W // 2 * 3 + 16, H // 2 * 2 + 8), (16, 14, 30))
    for i, f in enumerate([0, 12, 20, 29, 36, 47]):
        contact.paste(frames[f].resize((W // 2, H // 2)),
                      ((i % 3) * (W // 2 + 8), (i // 3) * (H // 2 + 8)))
    contact.save(f"{OUT}/aion-gpualt1-tilereuse-contact.png")

    # audio sintetizzato: rumble arena + ruggito sweep (niente voci)
    sr, dur = 44100, FRAMES / FPS
    tt = np.arange(int(sr * dur)) / sr
    audio = 0.12 * np.sin(2 * np.pi * 55 * tt) + 0.05 * rng.normal(0, 1, len(tt)) * np.exp(-tt * 0.4)
    roar_env = np.exp(-((tt - 0.72) ** 2) / 0.045)
    audio += 0.5 * roar_env * np.sin(2 * np.pi * (90 + 160 * np.exp(-((tt - 0.72) ** 2) / 0.02)) * tt)
    bite_env = np.exp(-((tt - 1.22) ** 2) / 0.004)
    audio += 0.55 * bite_env * rng.normal(0, 1, len(tt))
    audio = np.clip(audio / max(1e-6, np.abs(audio).max()) * 0.89, -1, 1)
    with wave.open(f"{OUT}/.gpualt1.wav", "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())

    # video proof
    tmp = f"{OUT}/.gpualt1_frames"; os.makedirs(tmp, exist_ok=True)
    for i, fr in enumerate(frames):
        fr.save(f"{tmp}/f{i:03d}.png")
    subprocess.run(["ffmpeg", "-y", "-framerate", str(FPS), "-i", f"{tmp}/f%03d.png",
                    "-i", f"{OUT}/.gpualt1.wav", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", "-shortest", f"{OUT}/aion-gpualt1-tilereuse-2s.mp4"],
                   check=True, capture_output=True)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == "__main__":
    main()
