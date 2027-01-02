#!/usr/bin/env python3
"""
AION LightVault — precompute luci/ombre che sostituisce lavoro GPU.
Idea originale per il motore AION (zero spend, CPU leggera):
 1) Scomposizione in 3 layer di luce bakeati a 1/4 risoluzione:
    KEY+OMBRE statiche, LAVA (bounce emissivo), AMBIENT+AO.
 2) Flicker lava / ruggito oro = modulazione scalare dei layer gia' bakeati,
    mai ricalcolo per-pixel delle 16 luci puntiformi.
 3) Personaggi dinamici: irradiance probe campionata dalla lightmap +
    gradiente/rim precalcolati + blob-shadow sprite spostata (niente shadow ray).
 4) Dirty-tile: si ri-bakea solo la tile statica cambiata (qui: bake una volta,
    riuso su tutti i frame; costo ammortizzato misurato nel gate).
Proof: stessa scena arena, riferimento = lighting completo per-pixel ogni frame
(16 luci lava + ombre morbide analitiche), LightVault = bake + composite.
"""
import json, math, time
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 540, 960
rng = np.random.default_rng(20270102)

# ---------- albedo scena statica (arena vulcano stilizzata) ----------
def static_albedo(w=W, h=H):
    img = Image.new("RGB", (w, h), (24, 16, 54))
    d = ImageDraw.Draw(img, "RGBA")
    sx, sy = w / W, h / H
    def S(*pts):
        return [(pts[i] * sx, pts[i + 1] * sy) for i in range(0, len(pts), 2)]
    # cielo tramonto
    for y in range(h):
        t = y / h
        d.line([(0, y), (w, y)], fill=(int(24 + 90 * t), int(16 + 40 * t), int(54 + 30 * (1 - t))))
    d.ellipse(S(400, 60, 500, 160), fill=(245, 220, 170))          # luna
    # vulcano
    d.polygon(S(60, 430, 270, 150, 480, 430), fill=(74, 52, 66))
    d.polygon(S(225, 215, 270, 150, 318, 215), fill=(255, 110, 30))  # cratere lava
    d.polygon(S(258, 200, 282, 200, 300, 430, 240, 430), fill=(255, 140, 40))
    # tribune + pubblico mostruoso (punti colorati deterministici)
    d.rectangle(S(0, 430, 540, 540), fill=(46, 34, 74))
    cols = [(255, 90, 120), (90, 220, 200), (255, 200, 80), (150, 120, 255), (120, 255, 140)]
    for i in range(220):
        x = rng.uniform(8, 532); y = rng.uniform(442, 528); r = rng.uniform(4, 9)
        d.ellipse(S(x - r, y - r, x + r, y + r), fill=cols[i % len(cols)])
    # fossato turchese + esattamente 1 megalodonte (pinna)
    d.ellipse(S(-60, 520, 600, 900), fill=(20, 150, 165))
    d.polygon(S(96, 640, 140, 560, 168, 645), fill=(70, 90, 110))
    # piattaforma basalto
    d.ellipse(S(45, 585, 495, 905), fill=(58, 50, 66))
    d.ellipse(S(45, 585, 495, 905), outline=(255, 190, 60), width=max(1, int(5 * sx)))
    for i in range(26):  # crepe lava
        x = rng.uniform(90, 450); y = rng.uniform(640, 860)
        d.line(S(x, y, x + rng.uniform(-46, 46), y + rng.uniform(-14, 22)),
               fill=(255, 120, 35), width=max(1, int(3 * sx)))
    # torce lava perimetrali (sorgenti delle 16 luci)
    torches = []
    for i in range(16):
        a = i / 16 * 2 * math.pi
        x, y = 270 + 228 * math.cos(a), 745 + 152 * math.sin(a)
        torches.append((x * sx, y * sy))
        d.ellipse(S(x - 9, y - 9, x + 9, y + 9), fill=(255, 170, 60))
    return np.asarray(img).astype(np.float32) / 255.0, torches

def height_map(w=W, h=H):
    img = Image.new("L", (w, h), 40)
    d = ImageDraw.Draw(img)
    sx, sy = w / W, h / H
    def S(*pts):
        return [(pts[i] * sx, pts[i + 1] * sy) for i in range(0, len(pts), 2)]
    d.polygon(S(60, 430, 270, 150, 480, 430), fill=200)
    d.rectangle(S(0, 430, 540, 540), fill=110)
    d.ellipse(S(45, 585, 495, 905), fill=80)
    return np.asarray(img.filter(ImageFilter.GaussianBlur(6 * sx))).astype(np.float32) / 255.0

# ---------- personaggi dinamici (albedo + alpha) ----------
def characters(bob_a=0.0, bob_r=0.0):
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ay, ry = 700 + bob_a, 665 + bob_r
    # AION sinistra 2,6m: criniera oro, testa squalo grigio-blu, smoking, cravatta oro
    for i in range(14):
        a = i / 14 * 2 * math.pi
        d.polygon([(150 + 46 * math.cos(a), ay - 120 + 52 * math.sin(a)),
                   (150 + 78 * math.cos(a + .22), ay - 120 + 86 * math.sin(a + .22)),
                   (150 + 46 * math.cos(a + .45), ay - 120 + 52 * math.sin(a + .45))],
                  fill=(240, 170, 40, 255))
    d.polygon([(105, ay - 165), (205, ay - 130), (110, ay - 78)], fill=(70, 120, 145, 255))  # muso squalo
    d.ellipse([112, ay - 168, 196, ay - 76], fill=(86, 140, 165, 255))
    d.ellipse([150, ay - 140, 166, ay - 124], fill=(255, 190, 60, 255))   # occhio ambra
    d.polygon([(168, ay - 96), (182, ay - 96), (175, ay - 80)], fill=(255, 205, 60, 255))  # 1 dente oro
    d.rounded_rectangle([108, ay - 78, 198, ay + 92], 34, fill=(18, 20, 38, 255))           # smoking
    d.polygon([(146, ay - 78), (164, ay - 78), (155, ay + 30)], fill=(240, 180, 50, 255))   # cravatta oro
    d.rounded_rectangle([84, ay - 60, 116, ay + 60], 16, fill=(18, 20, 38, 255))
    d.rounded_rectangle([192, ay - 60, 224, ay + 60], 16, fill=(18, 20, 38, 255))
    d.ellipse([76, ay + 52, 122, ay + 92], fill=(86, 140, 165, 255))      # mani
    d.ellipse([188, ay + 52, 234, ay + 92], fill=(86, 140, 165, 255))
    d.rounded_rectangle([116, ay + 86, 146, ay + 168], 12, fill=(18, 20, 38, 255))
    d.rounded_rectangle([162, ay + 86, 192, ay + 168], 12, fill=(18, 20, 38, 255))
    # RIVALE destra 4,2m (scala 1,615): gorilla originale, solo occhio destro rosso
    d.ellipse([300, ry - 215, 470, ry + 40], fill=(96, 66, 48, 255))      # torso pelo
    d.ellipse([338, ry - 120, 432, ry + 30], fill=(196, 158, 118, 255))   # petto tan
    d.ellipse([330, ry - 300, 442, ry - 185], fill=(84, 58, 42, 255))     # testa
    d.ellipse([348, ry - 262, 424, ry - 196], fill=(150, 112, 84, 255))   # muso
    d.ellipse([356, ry - 272, 376, ry - 252], fill=(255, 40, 40, 255))    # occhio destro anatomico rosso
    d.line([(398, ry - 268), (416, ry - 254)], fill=(40, 26, 20), width=6)  # sinistro cicatrice chiusa
    d.rounded_rectangle([268, ry - 190, 330, ry + 90], 30, fill=(84, 58, 42, 255))
    d.rounded_rectangle([442, ry - 190, 504, ry + 90], 30, fill=(84, 58, 42, 255))
    d.ellipse([258, ry + 78, 338, ry + 138], fill=(110, 78, 56, 255))
    d.ellipse([436, ry + 78, 516, ry + 138], fill=(110, 78, 56, 255))
    d.rounded_rectangle([322, ry + 30, 368, ry + 185], 16, fill=(84, 58, 42, 255))
    d.rounded_rectangle([402, ry + 30, 448, ry + 185], 16, fill=(84, 58, 42, 255))
    arr = np.asarray(img).astype(np.float32) / 255.0
    return arr[..., :3], arr[..., 3]

_STATIC = {}
def cached_static():
    if "alb" not in _STATIC:
        alb, torches = static_albedo()
        _STATIC.update(alb=alb, torches=torches, hgt=height_map())
    return _STATIC["alb"], _STATIC["torches"], _STATIC["hgt"]

_SPRITE = {}
def char_sprite():
    """Sprite personaggi ritagliata una volta; runtime = shift intero del bob."""
    if "rgb" not in _SPRITE:
        ca, alpha = characters(0, 0)
        ys, xs = np.where(alpha > 0.01)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        _SPRITE.update(rgb=ca[y0:y1, x0:x1], alpha=alpha[y0:y1, x0:x1],
                       box=(int(y0), int(y1), int(x0), int(x1)))
    return _SPRITE["rgb"], _SPRITE["alpha"], _SPRITE["box"]

def paste_shift(img, rgb, alpha, box, dy):
    y0, y1, x0, x1 = box
    dy = int(round(dy))
    ys, ye = max(0, y0 + dy), min(H, y1 + dy)
    sy0 = ys - (y0 + dy)
    sub_a = alpha[sy0:sy0 + (ye - ys)][..., None]
    img[ys:ye, x0:x1] = img[ys:ye, x0:x1] * (1 - sub_a) + rgb[sy0:sy0 + (ye - ys)] * sub_a
    return img

# ---------- lighting completo per-pixel (riferimento "GPU-style") ----------
def seg_dist(xx, yy, ax, ay, bx, by):
    vx, vy = bx - ax, by - ay
    t = np.clip(((xx - ax) * vx + (yy - ay) * vy) / (vx * vx + vy * vy), 0, 1)
    return np.hypot(xx - (ax + t * vx), yy - (ay + t * vy))

def full_lighting(albedo, height, torches, flicker=1.0, occluders=()):
    h, w = height.shape
    gy, gx = np.gradient(height)
    nx, ny, nz = -gx * 3.0, -gy * 3.0, np.ones_like(height)
    inv = 1.0 / np.sqrt(nx * nx + ny * ny + nz * nz)
    nx, ny, nz = nx * inv, ny * inv, nz * inv
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    # KEY calda da luna/alto-destra + ombre morbide analitiche
    diff = np.clip(nx * 0.45 + ny * -0.55 + nz * 0.72, 0, 1)
    shadow = np.ones_like(height)
    for (ax, ay, bx, by, r) in occluders:
        shadow *= np.clip(seg_dist(xx, yy, ax, ay, bx, by) / r, 0.25, 1.0)
    key = (diff * shadow)[..., None] * np.array([1.0, 0.88, 0.72], np.float32) * 0.95
    # LAVA: 16 luci puntiformi per-pixel (il costo che LightVault elimina)
    lava = np.zeros((h, w, 3), np.float32)
    for (tx, ty) in torches:
        d2 = (xx - tx) ** 2 + (yy - ty) ** 2
        att = 2600.0 / (2600.0 + d2)
        lava += att[..., None] * np.array([1.0, 0.45, 0.16], np.float32)
    lava *= 0.16 * flicker
    # AMBIENT cielo + AO da altezza
    amb = (np.linspace(0.30, 0.12, h, dtype=np.float32)[:, None, None]
           * np.array([0.55, 0.6, 1.0], np.float32) * (0.55 + 0.45 * height[..., None]))
    return key, lava, amb

def render_reference(frame):
    bob = 8 * math.sin(frame / 9.0)
    flicker = 1.0 + 0.18 * math.sin(frame / 3.7)
    alb, torches, hgt = cached_static()
    occ = [(270, 150, 270, 430, 150)]
    key, lava, amb = full_lighting(alb, hgt, torches, flicker, occ)
    img = alb * (key + lava + amb)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    for cx, cy, rx, ry in [(165, 885 + bob * .3, 105, 26), (392, 872 + bob * .3, 140, 32)]:
        g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
        img *= (1 - 0.42 * g[..., None])
    ca, alpha, box = char_sprite()
    y0, y1, x0, x1 = box
    tor_c = [(tx - x0, ty - y0) for tx, ty in torches]
    k2, l2, a2 = full_lighting(ca, alpha * 0.8, tor_c, flicker, [])
    return np.clip(paste_shift(img, ca * (k2 + l2 + a2), alpha, box, bob), 0, 1)

# ---------- LightVault: bake una volta, composite economico ----------
class LightVault:
    """Bake una volta: immagine statica gia' illuminata + layer delta-lava +
    sprite personaggi pre-shaded + patch blob-shadow. Runtime: 1 madd + paste."""
    def __init__(self):
        t0 = time.perf_counter()
        qw, qh = W // 2, H // 2
        alb_q, torches_q = static_albedo(qw, qh)
        hgt_q = height_map(qw, qh)
        occ = [(270 / 2, 150 / 2, 270 / 2, 430 / 2, 150 / 2)]
        key, lava, amb = full_lighting(alb_q, hgt_q, torches_q, 1.0, occ)
        alb, torches, _ = cached_static()
        def up(layer):
            return np.asarray(Image.fromarray(np.clip(layer * 255, 0, 255).astype(np.uint8))
                              .resize((W, H), Image.BILINEAR), dtype=np.float32) / 255.0
        key, lava, amb = up(key), up(lava), up(amb)
        # quantizzati uint8: memoria minima, come texture compresse su GPU debole
        self.static_baked = np.clip(alb * (key + lava + amb) * 255, 0, 255).astype(np.uint8)
        self.lava_delta = np.clip(alb * lava * 255, 0, 255).astype(np.uint8)
        # sprite personaggi pre-shaded con lighting completo UNA volta (cache per posa)
        ca, alpha, box = char_sprite()
        y0, y1, x0, x1 = box
        tor_c = [(tx - x0, ty - y0) for tx, ty in torches]
        k2, l2, a2 = full_lighting(ca, alpha * 0.8, tor_c, 1.0, [])
        self.char_rgb, self.char_alpha, self.char_box = ca * (k2 + l2 + a2), alpha, box
        # patch blob-shadow precalcolate (solo bbox locale, niente mgrid full-frame)
        self.blobs = []
        for cx, cy, rx, ry in [(165, 885, 105, 26), (392, 872, 140, 32)]:
            y_lo, x_lo = max(0, int(cy - ry * 2)), max(0, int(cx - rx * 2))
            yy, xx = np.mgrid[y_lo:min(H, int(cy + ry * 2)), x_lo:min(W, int(cx + rx * 2))].astype(np.float32)
            g = np.exp(-(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2))
            self.blobs.append((y_lo, x_lo, (1 - 0.42 * g)[..., None]))
        self.bake_s = time.perf_counter() - t0
        self.mem_mb = (self.static_baked.nbytes + self.lava_delta.nbytes) / 1e6

    def render(self, frame):
        bob = 8 * math.sin(frame / 9.0)
        flicker = 1.0 + 0.18 * math.sin(frame / 3.7)
        img = (self.static_baked.astype(np.float32) + self.lava_delta * (flicker - 1.0)) / 255.0
        for by, bx, patch in self.blobs:
            dy = int(round(bob * .3))
            img[by + dy:by + dy + patch.shape[0], bx:bx + patch.shape[1]] *= patch
        shaded = self.char_rgb * (0.97 + 0.03 * flicker)
        return np.clip(paste_shift(img, shaded, self.char_alpha, self.char_box, bob), 0, 1)

def bench(fn, frames):
    ts = []
    out = None
    for f in frames:
        t0 = time.perf_counter(); out = fn(f); ts.append(time.perf_counter() - t0)
    return float(np.median(ts)), out

if __name__ == "__main__":
    frames = list(range(0, 240, 20))          # campione di un corto 10s/24fps
    vault = LightVault()
    t_ref, ref = bench(render_reference, frames)
    t_vault, got = bench(vault.render, frames)
    ref_f, got_f = render_reference(36), vault.render(36)
    mae = float(np.abs(ref_f - got_f).mean() * 255)
    mse = float(((ref_f - got_f) ** 2).mean())
    psnr = float(10 * math.log10(1.0 / max(mse, 1e-12)))
    speedup = t_ref / t_vault
    amortized = (vault.bake_s + 240 * t_vault) / (240 * t_ref)
    gate = {
        "sistema": "AION LightVault precompute luci/ombre (layer bake 1/2 quantizzati uint8 + sprite pre-shaded + blob-shadow)",
        "frame_campione": len(frames), "corto_equivalente_frame": 240,
        "bake_una_volta_s": round(vault.bake_s, 4),
        "memoria_layer_MB": round(vault.mem_mb, 3),
        "tempo_riferimento_ms_frame": round(t_ref * 1000, 2),
        "tempo_lightvault_ms_frame": round(t_vault * 1000, 2),
        "speedup_runtime_x": round(speedup, 2),
        "costo_totale_240f_vs_riferimento": round(amortized, 4),
        "mae_255": round(mae, 3), "psnr_db": round(psnr, 2),
        "luci_puntiformi_eliminate_per_frame": 16,
        "gate": {
            "speedup>=8x": speedup >= 8,
            "mae<=8": mae <= 8,
            "psnr>=26dB": psnr >= 26,
            "bake_ammortizzato_240f<25%": amortized < 0.25,
            "memoria_layer<8MB": vault.mem_mb < 8,
        },
    }
    gate["PASS"] = all(gate["gate"].values())
    # prima/dopo stessa scena/frame
    sheet = Image.new("RGB", (W * 2 + 16, H), (10, 8, 24))
    sheet.paste(Image.fromarray((ref_f * 255).astype(np.uint8)), (0, 0))
    sheet.paste(Image.fromarray((got_f * 255).astype(np.uint8)), (W + 16, 0))
    d = ImageDraw.Draw(sheet)
    d.rectangle([0, 0, 330, 44], fill=(10, 8, 24)); d.text((12, 12), "PRIMA: lighting completo/frame", fill=(255, 220, 120))
    d.rectangle([W + 16, 0, W + 380, 44], fill=(10, 8, 24)); d.text((W + 28, 12), "DOPO: LightVault precompute", fill=(140, 255, 200))
    sheet.save("workspace/your_files/aion-gpualt5-precompute-luci-prima-dopo.png")
    with open("workspace/your_files/aion-gpualt5-precompute-luci-gate.json", "w") as f:
        json.dump(gate, f, indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))
