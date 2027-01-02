#!/usr/bin/env python3
"""SSRReflection3 - Screen Space Reflection originale per AION (CPU, numpy/PIL).

Meccanismi generici ricostruiti originalmente (nessun codice copiato):
- ray marching in screen space contro il depth buffer (come SSR Unreal/Unity/Godot)
- normale acqua perturbata da onde, pavimento bagnato rugoso (blur mip approssimato)
- Fresnel Schlick, fade ai bordi schermo, spessore (thickness) per gli hit
- fallback colore ambiente dove il raggio esce dallo schermo (limite noto SSR)
Licenze riferimenti solo per ruolo: Godot MIT, three.js MIT, Blender GPL esterno.
"""
import json, math, os, subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

W, H = 360, 640
OUT = os.path.dirname(os.path.abspath(__file__))
rng = np.random.default_rng(20270102)

# ---------- scena sintetica arena con depth ----------
def scena(t):
    """Ritorna color float32 HxWx3 0..1, depth metri, maschera riflettente, rugosita."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    col = np.zeros((H, W, 3), np.float32)
    # cielo viola->blu
    sky = np.stack([0.10 + 0.10 * (1 - v), 0.05 + 0.05 * (1 - v), 0.28 + 0.18 * (1 - v)], -1)
    col[:] = sky
    depth = np.full((H, W), 30.0, np.float32)
    # stelle
    st = rng.random((H, W)) > 0.9985
    col[st & (v < 0.45)] = [0.9, 0.92, 1.0]
    img = Image.fromarray((np.clip(col, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(img, 'RGBA')
    dep = Image.fromarray((depth * 8).astype(np.uint8)); dd = ImageDraw.Draw(dep)
    pulse = 0.75 + 0.25 * math.sin(t * 6.28)
    # luna
    d.ellipse([268, 38, 322, 92], fill=(235, 238, 255, 255))
    d.ellipse([282, 50, 296, 64], fill=(205, 210, 235, 255))
    # vulcani con lava
    for cx, hh, ww in [(58, 210, 150), (300, 185, 165), (180, 150, 120)]:
        d.polygon([(cx - ww/2, 330), (cx, 330 - hh), (cx + ww/2, 330)], fill=(38, 30, 58, 255))
        dd.polygon([(cx - ww/2, 330), (cx, 330 - hh), (cx + ww/2, 330)], fill=int(25 * 8))
        for k in range(3):
            x0 = cx + (k - 1) * 12
            d.line([(x0, 330 - hh + 8), (x0 + (k - 1) * 16, 322)], fill=(255, int(90 + 90 * pulse), 20, 255), width=5)
    # tribune + pubblico
    d.rectangle([0, 318, W, 372], fill=(52, 36, 84, 255)); dd.rectangle([0, 318, W, 372], fill=int(20 * 8))
    for i in range(240):
        x = (i * 37) % W; y = 326 + (i * 53) % 40
        c = [(255, 190, 60), (90, 220, 210), (240, 120, 160), (170, 150, 255)][i % 4]
        d.ellipse([x, y, x + 5, y + 5], fill=c + (255,))
    # fossato acqua turchese
    d.rectangle([0, 372, W, 430], fill=(10, 120, 140, 255)); dd.rectangle([0, 372, W, 430], fill=int(11 * 8))
    # pinna megalodonte (esattamente 1) con scia
    fx = 285 + 18 * math.sin(t * 3.14)
    d.polygon([(fx - 16, 418), (fx, 388), (fx + 18, 418)], fill=(30, 60, 90, 255))
    dd.polygon([(fx - 16, 418), (fx, 388), (fx + 18, 418)], fill=int(10.5 * 8))
    d.arc([fx - 34, 404, fx + 34, 428], 10, 170, fill=(190, 240, 245, 200), width=2)
    # piattaforma basalto bagnata (riflettente rugosa)
    d.polygon([(28, 430), (332, 430), (W, H), (0, H)], fill=(34, 30, 52, 255))
    dd.polygon([(28, 430), (332, 430), (W, H), (0, H)], fill=int(9 * 8))
    for i in range(7):  # crepe lava
        x = 30 + i * 48
        d.line([(x, 452 + (i % 3) * 40), (x + 26, 486 + (i % 3) * 40), (x + 10, 522 + (i % 3) * 34)],
               fill=(255, int(80 + 80 * pulse), 25, 230), width=3)
    d.ellipse([52, 438, 308, 492], outline=(255, 200, 60, 255), width=4)  # anello oro
    # personaggi: Aion sx 2.6m, rivale dx 4.2m (scala 1.615), bob acting
    bob = 4 * math.sin(t * 12.56); bob2 = 3 * math.sin(t * 12.56 + 1.2)
    # rivale gorilla
    rx, ry, rs = 248, 300 + bob2, 1.0
    d.ellipse([rx - 52, ry - 118, rx + 52, ry + 62], fill=(42, 38, 48, 255))          # torso
    d.ellipse([rx - 40, ry - 78, rx + 40, ry + 30], fill=(196, 160, 120, 255))        # petto tan
    d.ellipse([rx - 38, ry - 168, rx + 38, ry - 92], fill=(52, 46, 58, 255))          # testa
    d.ellipse([rx - 26, ry - 140, rx + 26, ry - 96], fill=(150, 118, 92, 255))        # muso
    d.ellipse([rx + 8, ry - 146, rx + 20, ry - 134], fill=(255, 30, 30, 255))         # solo occhio dx anatomico rosso
    d.line([(rx - 20, ry - 146), (rx - 6, ry - 138)], fill=(20, 18, 24, 255), width=4)  # cicatrice sx
    d.ellipse([rx - 92, ry - 92, rx - 44, ry + 58], fill=(42, 38, 48, 255))            # braccia
    d.ellipse([rx + 44, ry - 92, rx + 92, ry + 58], fill=(42, 38, 48, 255))
    dd.ellipse([rx - 92, ry - 168, rx + 92, ry + 62], fill=int(12 * 8))
    # Aion: criniera oro, testa squalo grigio-blu, smoking, cravatta oro, 1 dente oro
    ax, ay = 104, 356 + bob
    for k in range(14):
        a = k / 14 * 6.283
        x1, y1 = ax + 46 * math.cos(a), ay - 92 + 46 * math.sin(a)
        d.polygon([(ax, ay - 92), (x1 - 10, y1), (x1 + 10, y1)], fill=(245, 180, 40, 255))
    d.ellipse([ax - 34, ay - 58, ax + 34, ay + 66], fill=(16, 18, 34, 255))           # smoking
    d.polygon([(ax - 8, ay - 52), (ax + 8, ay - 52), (ax, ay + 34)], fill=(255, 200, 60, 255))  # cravatta oro
    d.ellipse([ax - 30, ay - 126, ax + 30, ay - 62], fill=(92, 128, 160, 255))        # testa grigio-blu (via ciano)
    d.polygon([(ax - 6, ay - 132), (ax + 4, ay - 156), (ax + 12, ay - 130)], fill=(92, 128, 160, 255))  # pinna
    d.ellipse([ax - 18, ay - 104, ax - 8, ay - 94], fill=(10, 10, 16, 255))
    d.ellipse([ax + 8, ay - 104, ax + 18, ay - 94], fill=(10, 10, 16, 255))
    d.arc([ax - 20, ay - 96, ax + 20, ay - 64], 15, 165, fill=(240, 245, 250, 255), width=4)
    d.polygon([(ax + 6, ay - 78), (ax + 14, ay - 78), (ax + 10, ay - 64)], fill=(255, 210, 60, 255))  # 1 dente oro
    d.ellipse([ax - 58, ay - 44, ax - 30, ay + 48], fill=(16, 18, 34, 255))
    d.ellipse([ax + 30, ay - 74, ax + 56, ay + 20], fill=(16, 18, 34, 255))           # braccio alzato ruggito
    dd.ellipse([ax - 58, ay - 156, ax + 58, ay + 66], fill=int(12 * 8))
    # braci
    for i in range(60):
        x = (i * 61 + int(t * 90)) % W; y = H - ((i * 47 + int(t * 160)) % 300)
        d.ellipse([x, y, x + 3, y + 3], fill=(255, 160, 50, 220))
    col = np.asarray(img).astype(np.float32) / 255.0
    depth = np.asarray(dep).astype(np.float32) / 8.0
    # depth piattaforma/acqua con gradiente prospettico vero
    rows = np.arange(H, dtype=np.float32)[:, None]
    depth = np.where(rows > 430, 14 - (rows - 430) / 210 * 8, depth).astype(np.float32)
    depth = np.where((rows >= 372) & (rows <= 430), 12 - (rows - 372) / 58 * 3, depth).astype(np.float32)
    refl = np.zeros((H, W), np.float32); rough = np.ones((H, W), np.float32)
    refl[372:431] = 1.0; rough[372:431] = 0.12          # acqua liscia
    refl[431:] = 0.85; rough[431:] = 0.45               # basalto bagnato
    return col, depth, refl, rough

# ---------- SSR: ray marching screen space ----------
def ssr(col, depth, refl, rough, t, passi=18):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = xx / W, yy / H
    # normale: acqua onde, pavimento piatto
    onda = np.sin(u * 90 + t * 25) * 0.06 + np.sin(v * 140 - t * 18) * 0.05
    nx = np.where(refl > 0.9, onda, onda * 0.25)
    nz = np.where(refl > 0.9, np.cos(u * 70 - t * 20) * 0.05, 0.0)
    N = np.stack([nx, np.ones_like(nx), nz], -1)
    N /= np.linalg.norm(N, axis=-1, keepdims=True)
    # punto ricostruito + direzione vista
    P = np.stack([(u - .5) * depth * .9, (.5 - v) * depth * 1.6, depth], -1)
    V = P / np.linalg.norm(P, axis=-1, keepdims=True)
    R = V - 2 * np.sum(V * N, -1, keepdims=True) * N
    # buffer rugoso (mip approssimato) per pavimento
    blur = np.asarray(Image.fromarray((col * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(3))).astype(np.float32) / 255
    hit_col = np.zeros_like(col); hit = np.zeros((H, W), bool); attivo = refl > 0
    Q = P.copy()
    for s in range(passi):
        passo = 0.45 + s * 0.34
        Q = Q + R * passo
        qu = .5 + Q[..., 0] / np.maximum(Q[..., 2], .1) / .9
        qv = .5 - Q[..., 1] / np.maximum(Q[..., 2], .1) / 1.6
        dentro = attivo & ~hit & (qu > .01) & (qu < .99) & (qv > .01) & (qv < .99) & (Q[..., 2] > 1)
        if not dentro.any():
            continue
        ix = np.clip((qu * W).astype(int), 0, W - 1); iy = np.clip((qv * H).astype(int), 0, H - 1)
        dbuf = depth[iy, ix]
        colpito = dentro & (Q[..., 2] >= dbuf - 0.6) & (Q[..., 2] <= dbuf + 2.2)
        src = np.where((rough > .3)[..., None], blur, col)
        hit_col[colpito] = src[iy, ix][colpito]
        hit |= colpito
    # Fresnel Schlick + fade bordi + fallback ambiente
    cosi = np.clip(-np.sum(V * N, -1), 0, 1)
    fres = 0.04 + 0.96 * (1 - cosi) ** 5
    forza = refl * np.clip(fres * 5.2 + .18, 0, .95) * (1 - rough * .30)
    ambiente = np.array([.16, .10, .34], np.float32)
    riflesso = np.where(hit[..., None], hit_col, ambiente)
    out = col * (1 - forza[..., None]) + riflesso * forza[..., None]
    # scintillio acqua
    out[372:431] += (np.sin(u[372:431] * 160 + t * 40) > .92)[..., None] * .08
    stats = dict(hit_rate_riflettenti=float(hit[attivo].mean()), copertura=float(attivo.mean()),
                 fresnel_medio=float(fres[attivo].mean()))
    return np.clip(out, 0, 1), stats

def metriche(a):
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-6), 0).mean())
    lum = a @ np.array([.299, .587, .114], np.float32)
    det = float((np.abs(np.diff(lum, axis=1)).mean() + np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return dict(saturazione=round(sat, 4), dettaglio=round(det, 4), contrasto=round(float(lum.std()), 4))

def main():
    frames, prima, dopo, stats = [], None, None, None
    for i in range(24):
        t = i / 24
        col, depth, refl, rough = scena(t)
        out, stats = ssr(col, depth, refl, rough, t)
        if i == 12:
            prima, dopo = col.copy(), out.copy()
        frames.append((out * 255).astype(np.uint8))
    # prima/dopo
    pd = Image.new('RGB', (W * 2 + 8, H), (12, 10, 24))
    pd.paste(Image.fromarray((prima * 255).astype(np.uint8)), (0, 0))
    pd.paste(Image.fromarray((dopo * 255).astype(np.uint8)), (W + 8, 0))
    pd.save(f'{OUT}/prima-dopo.png')
    # contact 6 beat
    ct = Image.new('RGB', (W // 2 * 3, H // 2 * 2), (12, 10, 24))
    for k, i in enumerate([0, 5, 10, 14, 19, 23]):
        ct.paste(Image.fromarray(frames[i]).resize((W // 2, H // 2)), ((k % 3) * W // 2, (k // 3) * H // 2))
    ct.save(f'{OUT}/contact.png')
    # video 540x960 24fps (12 nativi duplicati dichiarati: 24 frame @12fps -> 2s)
    raw = subprocess.Popen(['ffmpeg', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}',
                            '-r', '12', '-i', '-', '-vf', 'scale=540:960:flags=lanczos,fps=24',
                            '-c:v', 'libx264', '-pix_fmt', 'yuv420p', f'{OUT}/proof-2s.mp4'],
                           stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for f in frames:
        raw.stdin.write(f.tobytes())
    raw.stdin.close(); raw.wait()
    m0, m1 = metriche(prima), metriche(dopo)
    diffs = [float(np.abs(frames[i].astype(float) - frames[i - 1].astype(float)).mean()) for i in range(1, 24)]
    bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
    gate = dict(agente='SSRReflection3', prima=m0, dopo=m1, benchmark_mecha_cat=bench, ssr=stats,
                frozen=int(sum(1 for d in diffs if d < 0.05)), motion_medio=round(float(np.mean(diffs)), 3),
                frame_nativi=24, fps_nativi=12, output='540x960 24fps duplicazione dichiarata',
                gate_pixel_pass=bool(m1['saturazione'] >= .30 and m1['dettaglio'] >= .025 and m1['contrasto'] >= .14),
                monitor_film3d='FAIL', zero_spend=True, merge=False)
    json.dump(gate, open(f'{OUT}/gate.json', 'w'), indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))

if __name__ == '__main__':
    main()
