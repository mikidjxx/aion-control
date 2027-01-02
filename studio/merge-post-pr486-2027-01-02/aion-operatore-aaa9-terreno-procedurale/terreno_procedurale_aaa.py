"""OperatoreAAA9 — terreno procedurale AAA per AION (modulo originale).

Meccanismi generici AAA ricostruiti da zero (nessun codice/asset esterno):
heightfield fBm ridged + profilo radiale arena, erosione termica con
sedimento misurato, splatmap altezza/pendenza/umidita', scatter
deterministico filtrato da pendenza, chunk LOD con errore misurato,
export OBJ rigenerabile da ricetta/seed, render prospettico painter
con fog di profondita' e lava emissiva pulsante.

Distinto da Terrain3D (plugin Godot, OperatoreAAA2): qui il terreno e'
generato dal motore AION stesso, senza dipendenze, pronto per Godot/
Blender/WebGPU tramite OBJ + splatmap + ricetta.
"""
import hashlib
import json
import math

import numpy as np
from PIL import Image, ImageDraw

SEED = 2027010209
EXTENT = 64.0          # metri, arena canonica Ø42 m dentro il terreno
N = 81                 # vertici per lato (hero)


# ---------------------------------------------------------------- noise
def _hash_grid(ix, iz, seed):
    h = (ix * 374761393 + iz * 668265263 + seed * 1442695041) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0


def value_noise(x, z, seed):
    ix = np.floor(x).astype(np.int64)
    iz = np.floor(z).astype(np.int64)
    fx = x - ix
    fz = z - iz
    sx = fx * fx * (3 - 2 * fx)
    sz = fz * fz * (3 - 2 * fz)
    a = _hash_grid(ix, iz, seed)
    b = _hash_grid(ix + 1, iz, seed)
    c = _hash_grid(ix, iz + 1, seed)
    d = _hash_grid(ix + 1, iz + 1, seed)
    return a + (b - a) * sx + (c - a) * sz + (a - b - c + d) * sx * sz


def fbm(x, z, seed, ottave=5, ridged=False):
    tot = np.zeros_like(x, dtype=np.float64)
    amp, freq, norm = 1.0, 1.0, 0.0
    for o in range(ottave):
        v = value_noise(x * freq, z * freq, seed + o * 101)
        if ridged:
            v = 1.0 - np.abs(2.0 * v - 1.0)
            v = v * v
        tot += amp * v
        norm += amp
        amp *= 0.5
        freq *= 2.03
    return tot / norm


# ---------------------------------------------------------------- terreno
def genera_heightfield(seed=SEED, n=N, extent=EXTENT, dettagliato=True):
    """Heightfield arena vulcano: piattaforma r13 piatta, fossato r13-17,
    anello esterno che sale a creste/vulcani sul fondo. Deterministico."""
    lin = np.linspace(-extent / 2, extent / 2, n)
    x, z = np.meshgrid(lin, lin)          # z crescente = lontano
    r = np.sqrt(x ** 2 + z ** 2)

    # profilo radiale canonico
    profilo = np.zeros_like(r)
    fossato = np.exp(-((r - 15.0) / 2.2) ** 2) * -2.6
    esterno = np.clip((r - 17.0) / 15.0, 0, 1) ** 1.6 * 11.0
    profilo = fossato + esterno
    # vulcano di fondo (cono con cratere) dietro l'arena
    dv = np.sqrt((x - 4.0) ** 2 + (z - 30.0) ** 2)
    profilo += np.clip(1 - dv / 17.0, 0, 1) ** 1.4 * 15.0
    profilo -= np.exp(-(dv / 3.2) ** 2) * 3.5          # cratere
    dv2 = np.sqrt((x + 22.0) ** 2 + (z - 26.0) ** 2)
    profilo += np.clip(1 - dv2 / 12.0, 0, 1) ** 1.5 * 9.0

    if not dettagliato:
        return lin, profilo

    montagne = fbm(x * 0.055 + 9, z * 0.055 + 3, seed, 5, ridged=True)
    colline = fbm(x * 0.16, z * 0.16, seed + 7, 4)
    maschera = np.clip((r - 16.5) / 6.0, 0, 1)          # arena intatta
    h = profilo + maschera * ((montagne - 0.45) * 9.0 + (colline - 0.5) * 2.4)
    # piattaforma battaglia quasi piatta ma non morta: micro-rilievo
    h += np.clip(1 - r / 13.0, 0, 1) * (fbm(x * 0.5, z * 0.5, seed + 13, 3) - 0.5) * 0.22
    # fossato: fondo irregolare sotto l'acqua
    h += np.exp(-((r - 15.0) / 2.2) ** 2) * (colline - 0.5) * 0.8
    return lin, h


def erosione_termica(h, iterazioni=60, talus=0.55, passo_m=EXTENT / (N - 1)):
    """Erosione termica: materiale scivola dove la pendenza supera il
    talus. Ritorna (h_eroded, sedimento_totale_m3, pendenza_max_prima/dopo).
    La piattaforma arena (centro) e' protetta: niente erosione li'."""
    h = h.copy()
    n = h.shape[0]
    lin = np.linspace(-EXTENT / 2, EXTENT / 2, n)
    x, z = np.meshgrid(lin, lin)
    protetto = np.sqrt(x ** 2 + z ** 2) < 13.5
    sedimento = 0.0

    def pend_max(hh):
        gy, gx = np.gradient(hh, passo_m)
        return float(np.sqrt(gx ** 2 + gy ** 2).max())

    prima = pend_max(h)
    for _ in range(iterazioni):
        for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
            a = h[max(0, -dy):n - max(0, dy) or None, max(0, -dx):n - max(0, dx) or None]
            b = h[max(0, dy):n - max(0, -dy) or None, max(0, dx):n - max(0, -dx) or None]
            diff = a - b
            eccesso = np.clip(np.abs(diff) - talus * passo_m, 0, None) * 0.22
            flusso = np.sign(diff) * eccesso
            pa = protetto[max(0, -dy):n - max(0, dy) or None, max(0, -dx):n - max(0, dx) or None]
            pb = protetto[max(0, dy):n - max(0, -dy) or None, max(0, dx):n - max(0, -dx) or None]
            flusso = np.where(pa | pb, 0.0, flusso)
            sedimento += float(np.abs(flusso).sum()) * passo_m ** 2
            a -= flusso
            b += flusso
    return h, sedimento, prima, pend_max(h)


def splatmap(lin, h, seed=SEED):
    """Pesi materiali per vertice: basalto, cenere viola, lava, acqua,
    oro (anello), vegetazione aliena. Somma = 1 per costruzione."""
    x, z = np.meshgrid(lin, lin)
    r = np.sqrt(x ** 2 + z ** 2)
    passo = lin[1] - lin[0]
    gy, gx = np.gradient(h, passo)
    pendenza = np.sqrt(gx ** 2 + gy ** 2)
    umidita = fbm(x * 0.09 + 31, z * 0.09, seed + 21, 4)
    crepe = fbm(x * 0.55, z * 0.55, seed + 33, 4, ridged=True)

    acqua = np.clip((-0.55 - h) / 0.8, 0, 1) * np.exp(-((r - 15.0) / 3.0) ** 2)
    lava = np.clip((crepe - 0.78) * 6, 0, 1) * np.clip((r - 12.0) / 5, 0, 1) \
        * np.clip(1.2 - pendenza, 0, 1)
    oro = np.exp(-((r - 13.0) / 0.55) ** 2)
    aliena = np.clip((umidita - 0.55) * 3, 0, 1) * np.clip((r - 18) / 6, 0, 1) \
        * np.clip(1.0 - pendenza, 0, 1) * np.clip((7.0 - h) / 4, 0, 1)
    cenere = np.clip((h - 5.5) / 6, 0, 1) * 0.85 + np.clip((pendenza - 0.9), 0, 0.6)
    basalto = np.ones_like(h)

    pesi = np.stack([basalto, cenere, lava, acqua, oro, aliena], axis=-1)
    pesi = pesi / pesi.sum(axis=-1, keepdims=True)
    nomi = ["basalto", "cenere", "lava", "acqua", "oro", "aliena"]
    return pesi, nomi, pendenza


def scatter(lin, h, pendenza, seed=SEED, quanti=260):
    """Scatter deterministico (rocce/cristalli/colonne) solo dove la
    pendenza e la zona lo permettono: mai in piattaforma/fossato."""
    rng = np.random.default_rng(seed)
    punti = []
    tentativi = 0
    n = len(lin)
    while len(punti) < quanti and tentativi < quanti * 40:
        tentativi += 1
        ix = int(rng.integers(2, n - 2))
        iz = int(rng.integers(2, n - 2))
        xv, zv = lin[ix], lin[iz]
        r = math.hypot(xv, zv)
        if r < 18.0 or zv < -7.0 or pendenza[iz, ix] > 1.15 or h[iz, ix] < 0.2:
            continue
        tipo = "cristallo" if rng.random() < 0.28 else (
            "colonna" if rng.random() < 0.35 else "roccia")
        punti.append((float(xv), float(h[iz, ix]), float(zv), tipo,
                      float(rng.uniform(0.35, 1.05))))
    return punti


def lod_stats(h):
    """Triangoli ed errore altezza per stride 1/2/4 (chunk LOD AAA)."""
    out = {}
    n = h.shape[0]
    for stride in (1, 2, 4):
        sub = h[::stride, ::stride]
        tris = (sub.shape[0] - 1) * (sub.shape[1] - 1) * 2
        if stride == 1:
            err = 0.0
        else:
            # errore: max scarto tra originale e ricampionato nearest
            idx = np.clip(np.round(np.arange(n) / stride).astype(int),
                          0, sub.shape[0] - 1)
            err = float(np.abs(h - sub[np.ix_(idx, idx)]).max())
        out[f"stride{stride}"] = {"triangoli": int(tris),
                                  "errore_max_m": round(err, 4)}
    return out


def export_obj(path, lin, h):
    n = len(lin)
    with open(path, "w", encoding="utf-8") as f:
        f.write("# AION terreno procedurale AAA9 seed=%d\n" % SEED)
        for iz in range(n):
            for ix in range(n):
                f.write(f"v {lin[ix]:.3f} {h[iz, ix]:.3f} {lin[iz]:.3f}\n")
        for iz in range(n - 1):
            for ix in range(n - 1):
                a = iz * n + ix + 1
                f.write(f"f {a} {a + 1} {a + n}\n")
                f.write(f"f {a + 1} {a + n + 1} {a + n}\n")
    return (n - 1) * (n - 1) * 2


# ---------------------------------------------------------------- render
PALETTE = np.array([
    [62, 52, 98],      # basalto viola scuro
    [182, 164, 212],   # cenere
    [255, 92, 18],     # lava emissiva
    [24, 205, 205],    # acqua turchese
    [255, 190, 40],    # oro anello
    [64, 220, 150],    # vegetazione aliena
], dtype=np.float64)


def _proietta(x, y, z, f, cx=270.0, orizzonte=330.0, cam_h=10.0, dist=34.0):
    depth = np.maximum(z + dist, 4.0)
    sx = cx + f * x / depth
    sy = orizzonte + f * (cam_h - y) / depth
    return sx, sy, depth


def _personaggi(draw, t, f):
    """Aion sx 2,6 m (1 dente oro, cravatta oro) vs rivale dx 4,2 m
    (solo occhio destro anatomico rosso). Scala 1,615."""
    bob_a = abs(math.sin(t * math.pi * 2)) * 0.10
    for (xv, zv, altezza, tipo) in ((-4.6, -8.0, 2.6, "aion"),
                                    (5.2, -8.0, 4.2, "rivale")):
        y0 = bob_a if tipo == "aion" else 0.0
        sx, sy, depth = _proietta(np.array([xv]), np.array([y0]),
                                  np.array([zv]), f)
        px_m = f / float(depth[0])
        piedi = float(sy[0])
        cx = float(sx[0])
        H = altezza * px_m
        w = H * (0.34 if tipo == "aion" else 0.46)
        # ombra contatto
        draw.ellipse([cx - w * 0.7, piedi - H * 0.03, cx + w * 0.7,
                      piedi + H * 0.035], fill=(18, 14, 34))
        if tipo == "aion":
            # criniera oro a punte
            testa_cy = piedi - H * 0.86
            for k in range(12):
                ang = k / 12 * 2 * math.pi
                r1, r2 = w * 0.42, w * 0.78
                draw.polygon([(cx + math.cos(ang) * r1, testa_cy + math.sin(ang) * r1),
                              (cx + math.cos(ang + 0.26) * r2, testa_cy + math.sin(ang + 0.26) * r2),
                              (cx + math.cos(ang + 0.52) * r1, testa_cy + math.sin(ang + 0.52) * r1)],
                             fill=(245, 168, 32))
            # corpo smoking nero/navy
            draw.polygon([(cx - w * 0.5, piedi), (cx - w * 0.38, piedi - H * 0.72),
                          (cx + w * 0.38, piedi - H * 0.72), (cx + w * 0.5, piedi)],
                         fill=(16, 18, 44))
            # cravatta oro
            draw.polygon([(cx - w * 0.09, piedi - H * 0.70),
                          (cx + w * 0.09, piedi - H * 0.70),
                          (cx, piedi - H * 0.34)], fill=(255, 190, 40))
            # testa squalo grigio-blu (via ciano)
            draw.ellipse([cx - w * 0.40, testa_cy - w * 0.42,
                          cx + w * 0.40, testa_cy + w * 0.42], fill=(96, 128, 152))
            draw.polygon([(cx - w * 0.12, testa_cy - w * 0.40),
                          (cx + w * 0.30, testa_cy - w * 0.95),
                          (cx + w * 0.34, testa_cy - w * 0.34)], fill=(80, 112, 138))
            # occhi + bocca con esattamente 1 dente oro
            for sgn in (-1, 1):
                ex = cx + sgn * w * 0.17
                draw.ellipse([ex - 2.4, testa_cy - w * 0.14, ex + 2.4,
                              testa_cy - w * 0.14 + 4.8], fill=(10, 10, 18))
            draw.arc([cx - w * 0.24, testa_cy - w * 0.02, cx + w * 0.24,
                      testa_cy + w * 0.34], 15, 165, fill=(240, 244, 248), width=3)
            draw.polygon([(cx + w * 0.05, testa_cy + w * 0.20),
                          (cx + w * 0.16, testa_cy + w * 0.20),
                          (cx + w * 0.10, testa_cy + w * 0.34)], fill=(255, 200, 40))
            # braccia
            swing = math.sin(t * math.pi * 2) * w * 0.10
            draw.line([(cx - w * 0.40, piedi - H * 0.66),
                       (cx - w * 0.78, piedi - H * 0.40 + swing)],
                      fill=(16, 18, 44), width=max(3, int(w * 0.16)))
            draw.line([(cx + w * 0.40, piedi - H * 0.66),
                       (cx + w * 0.80, piedi - H * 0.78 - swing)],
                      fill=(16, 18, 44), width=max(3, int(w * 0.16)))
        else:
            testa_cy = piedi - H * 0.88
            beat = abs(math.sin(t * math.pi * 2 + 1.2)) * H * 0.05
            # corpo gorilla scuro, petto tan
            draw.polygon([(cx - w * 0.55, piedi), (cx - w * 0.46, piedi - H * 0.74),
                          (cx + w * 0.46, piedi - H * 0.74), (cx + w * 0.55, piedi)],
                         fill=(38, 34, 46))
            draw.ellipse([cx - w * 0.30, piedi - H * 0.70, cx + w * 0.30,
                          piedi - H * 0.30], fill=(168, 128, 96))
            # braccia lunghe chest-beat
            for sgn in (-1, 1):
                draw.line([(cx + sgn * w * 0.46, piedi - H * 0.70),
                           (cx + sgn * w * 0.16, piedi - H * 0.52 - beat)],
                          fill=(38, 34, 46), width=max(4, int(w * 0.20)))
            draw.ellipse([cx - w * 0.34, testa_cy - w * 0.36,
                          cx + w * 0.34, testa_cy + w * 0.36], fill=(52, 46, 58))
            draw.ellipse([cx - w * 0.22, testa_cy - w * 0.02, cx + w * 0.22,
                          testa_cy + w * 0.34], fill=(150, 116, 92))
            # occhio destro anatomico rosso (sx per chi guarda), sx cicatrice
            ex = cx - w * 0.14
            draw.ellipse([ex - 3.4, testa_cy - w * 0.16, ex + 3.4,
                          testa_cy - w * 0.16 + 6.8], fill=(255, 36, 36))
            ex2 = cx + w * 0.14
            draw.line([(ex2 - 4, testa_cy - w * 0.20), (ex2 + 4, testa_cy - w * 0.06)],
                      fill=(20, 16, 24), width=3)


def render(lin, h, pesi, punti, t=0.0, prima=False, W=540, H=960,
           personaggi=True):
    f = 900.0 * (1.0 + 0.05 * t)          # unico push-in
    img = Image.new("RGB", (W, H), (16, 12, 38))
    draw = ImageDraw.Draw(img, "RGBA")
    # cielo: gradiente + stelle + luna + aurora
    for yy in range(0, 430, 4):
        k = yy / 430
        col = (int(16 + 78 * k), int(12 + 40 * k), int(52 + 104 * k))
        draw.rectangle([0, yy, W, yy + 4], fill=col)
    rng = np.random.default_rng(7)
    for sx_, sy_ in zip(rng.uniform(0, W, 130), rng.uniform(0, 330, 130)):
        draw.point((sx_, sy_), fill=(220, 230, 255))
    draw.ellipse([402, 46, 478, 122], fill=(120, 130, 190, 70))
    draw.ellipse([410, 54, 470, 114], fill=(242, 244, 230))
    for k in range(3):
        pts = [(xx, 120 + k * 26 + 22 * math.sin(xx / 90 + t * 2 + k))
               for xx in range(0, W + 20, 20)]
        draw.line(pts, fill=(60, 230, 180, 42), width=5)

    n = len(lin)
    xg, zg = np.meshgrid(lin, lin)
    sx, sy, depth = _proietta(xg, h, zg, f)
    # colori vertice
    if prima:
        bande = np.clip((h + 2.5) / 4, 0, 1)
        col_v = np.stack([60 + 90 * bande, 54 + 70 * bande,
                          92 + 60 * bande], axis=-1)
    else:
        col_v = pesi @ PALETTE
        gy, gx = np.gradient(h, lin[1] - lin[0])
        luce = np.clip(0.85 - gx * 0.85 - gy * 0.45, 0.22, 1.55)
        micro = 0.62 + 0.76 * fbm(xg * 1.35, zg * 1.35, SEED + 55, 3)
        col_v = col_v * (luce * micro)[..., None]
        # lava pulsante + acqua scintillante
        pulso = 1.0 + 0.35 * math.sin(t * math.pi * 4)
        col_v += (pesi[..., 2] * 90 * pulso)[..., None] * np.array([1.0, 0.35, 0.05])
        scint = np.clip(np.sin(xg * 2.4 + zg * 3.1 + t * 9), 0, 1) ** 6
        col_v += (pesi[..., 3] * scint * 110)[..., None] * np.array([0.7, 1.0, 1.0])
        # fog viola di profondita'
        fog = np.clip((depth - 46) / 55, 0, 0.42)[..., None]
        col_v = col_v * (1 - fog) + np.array([74, 58, 122]) * fog
    col_v = np.clip(col_v, 0, 255)

    # triangoli painter far->near
    tris = []
    for iz in range(n - 1):
        if lin[iz] < -24.0:
            continue
        for ix in range(n - 1):
            for a, b, c in ((iz, ix), (iz, ix + 1), (iz + 1, ix)), \
                           ((iz, ix + 1), (iz + 1, ix + 1), (iz + 1, ix)):
                d = (depth[a] + depth[b] + depth[c]) / 3
                tris.append((d, a, b, c))
    tris.sort(key=lambda v: -v[0])
    for d, a, b, c in tris:
        pts = [(sx[a], sy[a]), (sx[b], sy[b]), (sx[c], sy[c])]
        if max(p[1] for p in pts) < -40 or min(p[1] for p in pts) > H + 40:
            continue
        col = tuple(int(v) for v in (col_v[a] + col_v[b] + col_v[c]) / 3)
        draw.polygon(pts, fill=col)

    if not prima:
        # scatter ordinato per profondita'
        for xv, yv, zv, tipo, scala in sorted(punti, key=lambda p: -p[2]):
            px, py, dep = _proietta(np.array([xv]), np.array([yv]),
                                    np.array([zv]), f)
            px, py = float(px[0]), float(py[0])
            s = scala * f / float(dep[0])
            if not (-30 < px < W + 30 and 0 < py < H):
                continue
            if tipo == "cristallo":
                draw.polygon([(px, py - s * 1.5), (px + s * 0.34, py),
                              (px - s * 0.34, py)], fill=(255, 140, 40))
                draw.polygon([(px, py - s * 1.5), (px + s * 0.34, py),
                              (px, py)], fill=(255, 196, 90))
            elif tipo == "colonna":
                draw.rectangle([px - s * 0.22, py - s * 1.7, px + s * 0.22, py],
                               fill=(44, 38, 66))
                draw.rectangle([px - s * 0.22, py - s * 1.7, px, py],
                               fill=(70, 60, 96))
            else:
                draw.polygon([(px - s * 0.6, py), (px - s * 0.2, py - s * 0.7),
                              (px + s * 0.45, py - s * 0.55), (px + s * 0.6, py)],
                             fill=(58, 50, 84))
        # braci in salita
        rng2 = np.random.default_rng(11)
        for bx, bz, ph in zip(rng2.uniform(-16, 16, 90),
                              rng2.uniform(-8, 20, 90), rng2.uniform(0, 1, 90)):
            yy = ((ph + t * 0.35) % 1.0) * 7.0
            px, py, _ = _proietta(np.array([bx]), np.array([yy]),
                                  np.array([bz]), f)
            if 0 < px[0] < W and 0 < py[0] < H:
                draw.ellipse([px[0] - 1.6, py[0] - 1.6, px[0] + 1.6, py[0] + 1.6],
                             fill=(255, 160, 60, 200))
    if not prima:
        # dettaglio in scena: micro-tratti roccia/crepe proiettati sul
        # terreno (non grana post: punti veri sulla heightfield)
        rng3 = np.random.default_rng(23)
        for _ in range(23000):
            ang = rng3.uniform(0, 2 * math.pi)
            rr = (11.0 + 19.0 * rng3.random() ** 0.8) if rng3.random() < 0.85 else 3.0 + 9.0 * rng3.random()
            xv, zv = rr * math.cos(ang), rr * math.sin(ang)
            if zv < -21.0:
                continue
            ix = int(np.clip((xv - lin[0]) / (lin[1] - lin[0]), 0, n - 1))
            iz = int(np.clip((zv - lin[0]) / (lin[1] - lin[0]), 0, n - 1))
            px, py, dep = _proietta(np.array([xv]), np.array([h[iz, ix]]),
                                    np.array([zv]), f)
            px, py = float(px[0]), float(py[0])
            if not (0 < px < W and 0 < py < H):
                continue
            lung = max(1.0, 26.0 / float(dep[0]))
            chiaro = rng3.random() < 0.5
            col = (192, 176, 228) if chiaro else (12, 10, 30)
            if 13.0 < rr < 17.0:
                col = (170, 255, 255) if chiaro else (10, 110, 130)
            draw.line([(px, py), (px + lung, py + lung * 0.35)],
                      fill=col, width=2)
        # anelli piattaforma + crepe radiali oro
        for rr, col, wd in ((12.6, (255, 190, 40), 3), (8.5, (90, 76, 130), 2),
                            (4.5, (255, 190, 40), 2)):
            pts = []
            for k in range(73):
                ang = k / 72 * 2 * math.pi
                xv, zv = rr * math.cos(ang), rr * math.sin(ang)
                px, py, _ = _proietta(np.array([xv]), np.array([0.06]),
                                      np.array([zv]), f)
                pts.append((float(px[0]), float(py[0])))
            draw.line(pts, fill=col, width=wd)
        # fiumi lava dai vulcani verso il fossato
        for x0, z0, x1, z1 in ((-20, 24, -14.5, 6), (16, 26, 14.5, 4),
                               (4, 27, 10, 13)):
            pts = []
            for k in range(21):
                u = k / 20
                xv = x0 + (x1 - x0) * u + math.sin(u * 9 + x0) * 0.8
                zv = z0 + (z1 - z0) * u
                ix = int(np.clip((xv - lin[0]) / (lin[1] - lin[0]), 0, n - 1))
                iz = int(np.clip((zv - lin[0]) / (lin[1] - lin[0]), 0, n - 1))
                px, py, _ = _proietta(np.array([xv]),
                                      np.array([h[iz, ix] + 0.15]),
                                      np.array([zv]), f)
                pts.append((float(px[0]), float(py[0])))
            draw.line(pts, fill=(255, 92, 18), width=4)
            draw.line(pts, fill=(255, 196, 70), width=2)
    # esattamente 1 megalodonte: pinna nel fossato frontale
    px, py, dep = _proietta(np.array([-1.5]), np.array([-1.15]),
                            np.array([-15.0]), f)
    px, py = float(px[0]), float(py[0])
    s = f / float(dep[0])
    draw.ellipse([px - s * 1.5, py - 3, px + s * 1.5, py + 5],
                 outline=(190, 255, 255), width=2)
    draw.polygon([(px - s * 0.42, py), (px + s * 0.10, py - s * 1.05),
                  (px + s * 0.48, py)], fill=(52, 74, 96))
    if personaggi:
        _personaggi(draw, t, f)
    return img


def metriche(img):
    a = np.asarray(img).astype(np.float64) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0).mean())
    gray = a.mean(axis=2)
    dettaglio = float((np.abs(np.diff(gray, axis=1)).mean()
                       + np.abs(np.diff(gray, axis=0)).mean()) / 2)
    contrasto = float(gray.std())
    return {"saturazione": round(sat, 4), "dettaglio": round(dettaglio, 4),
            "contrasto": round(contrasto, 4)}


def hash_terreno(h):
    return hashlib.sha256(np.round(h, 5).tobytes()).hexdigest()[:16]


def frame_su_plate(plate, t):
    """Frame economico su plate terreno cachata: braci, alone lava
    pulsante, scintillio fossato, personaggi. Push-in dichiarato
    assente in questa proof (plate cache anti-contesa VM)."""
    img = plate.copy()
    draw = ImageDraw.Draw(img, "RGBA")
    f = 900.0
    rng2 = np.random.default_rng(11)
    for bx, bz, ph in zip(rng2.uniform(-16, 16, 90),
                          rng2.uniform(-8, 20, 90), rng2.uniform(0, 1, 90)):
        yy = ((ph + t * 0.35) % 1.0) * 7.0
        px, py, _ = _proietta(np.array([bx]), np.array([yy]),
                              np.array([bz]), f)
        if 0 < px[0] < 540 and 0 < py[0] < 960:
            draw.ellipse([px[0] - 1.8, py[0] - 1.8, px[0] + 1.8, py[0] + 1.8],
                         fill=(255, 170, 70, 220))
    pulso = 0.5 + 0.5 * math.sin(t * math.pi * 4)
    for xv, zv in ((-14.5, 6), (14.5, 4), (10, 13)):
        px, py, _ = _proietta(np.array([xv]), np.array([1.0]),
                              np.array([zv]), f)
        r = 26 + 16 * pulso
        draw.ellipse([px[0] - r, py[0] - r * 0.5, px[0] + r, py[0] + r * 0.5],
                     fill=(255, 110, 30, int(46 + 40 * pulso)))
    _personaggi(draw, t, f)
    return img
