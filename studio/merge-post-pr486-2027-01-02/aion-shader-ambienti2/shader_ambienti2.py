#!/usr/bin/env python3
"""
AION Shader Ambienti 2 — shader procedurale originale per ambientazioni arena.
Meccanismi generici (nessun codice/asset esterno): gradiente cielo, aurora,
stelle hash, luna+glow, vulcani con lava emissiva pulsante, tribune con
pubblico hash, fossato turchese con riflessi speculari animati, piattaforma
basalto con crepe lava, nebbia di profondita', god rays, braci, vignetta,
tonemap filmico. Stessa matematica esportata come GLSL per Godot/WebGPU.
Invarianti: Aion sinistra 2,6m 1 dente oro cravatta oro; rivale destra 4,2m
scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo.
"""
import numpy as np
from PIL import Image, ImageDraw

W, H = 360, 640

GLSL = r"""
// AION ambient shader (Godot spatial / WebGL fragment, originale)
uniform float u_time;
float hash(vec2 p){ return fract(sin(dot(p, vec2(127.1,311.7)))*43758.5453); }
float noise(vec2 p){ vec2 i=floor(p), f=fract(p); f=f*f*(3.-2.*f);
  return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),
             mix(hash(i+vec2(0,1)),hash(i+vec2(1,1)),f.x), f.y); }
vec3 sky(vec2 uv, float t){
  vec3 c = mix(vec3(.05,.02,.16), vec3(.16,.05,.38), uv.y);
  c = mix(c, vec3(.0,.35,.42), pow(max(0.,1.-abs(uv.y-.62)*3.),2.)*.55);
  float aur = smoothstep(.75,.98, sin(uv.x*9.+t*.7+sin(uv.y*14.)*1.4)*.5+.5)
            * smoothstep(.45,.75,uv.y)*smoothstep(1.,.8,uv.y);
  c += vec3(.1,.9,.55)*aur*.35 + vec3(.45,.15,.9)*aur*.22;
  c += step(.9985, hash(floor(uv*vec2(180.,320.))))*vec3(.9);
  float moon = smoothstep(.055,.05,distance(uv,vec2(.78,.86)));
  c += moon*vec3(1.,.93,.75) + pow(max(0.,1.-distance(uv,vec2(.78,.86))*4.),3.)*vec3(.35,.3,.18);
  return c; }
float lava(vec2 p, float t){
  float n = noise(p*vec2(6.,22.)+vec2(0.,-t*.35));
  return smoothstep(.62,.92,n) * (.75+.25*sin(t*3.+p.y*20.)); }
vec3 water(vec2 uv, float t){
  float sp = pow(noise(uv*vec2(90.,160.)+vec2(t*2.2,-t*3.5)), 6.);
  return mix(vec3(0.,.32,.42), vec3(.05,.75,.78), uv.y) + sp*vec3(.8,1.,.95); }
vec3 fog(vec3 c, float depth, vec3 fogc){ return mix(c, fogc, clamp(depth,0.,1.)); }
"""

def hash2(x, y):
    s = np.sin(x * 127.1 + y * 311.7) * 43758.5453
    return s - np.floor(s)

def noise(x, y):
    xi, yi = np.floor(x), np.floor(y)
    xf, yf = x - xi, y - yi
    u, v = xf * xf * (3 - 2 * xf), yf * yf * (3 - 2 * yf)
    a, b = hash2(xi, yi), hash2(xi + 1, yi)
    c, d = hash2(xi, yi + 1), hash2(xi + 1, yi + 1)
    return a + (b - a) * u + (c - a) * v + (a - b - c + d) * u * v

def fbm(x, y):
    return 0.55 * noise(x, y) + 0.3 * noise(x * 2.1, y * 2.1) + 0.15 * noise(x * 4.3, y * 4.3)

def mixc(a, b, t):
    a = np.array(a, float); b = np.array(b, float)
    return a[None, None, :] * (1 - t[..., None]) + b[None, None, :] * t[..., None]

def ellipse(u, v, cx, cy, rx, ry):
    return ((u - cx) / rx) ** 2 + ((v - cy) / ry) ** 2

def render(t=0.0, full=True):
    yy, xx = np.mgrid[0:H, 0:W].astype(float)
    u, v = xx / W, 1 - yy / H  # v: 0 basso, 1 alto
    if not full:  # prima: piatto, niente shader
        img = mixc((0.10, 0.08, 0.22), (0.20, 0.14, 0.38), v)
        img[v < 0.42] = (0.13, 0.11, 0.20)
        img[ellipse(u, v, .5, .30, .46, .17) < 1] = (0.16, 0.14, 0.18)
        img[ellipse(u, v, .5, .30, .34, .115) < 1] = (0.20, 0.18, 0.22)
    else:
        # cielo + aurora + stelle + luna
        img = mixc((0.16, 0.05, 0.38), (0.03, 0.01, 0.14), np.clip(v, 0, 1))
        band = np.exp(-((v - 0.60) ** 2) / 0.012)
        img += band[..., None] * np.array([0.0, 0.20, 0.24])
        aur = np.clip(np.sin(u * 9 + t * 0.9 + np.sin(v * 14) * 1.4) * .5 + .5, 0, 1) ** 6
        aur *= np.clip((v - .55) * 4, 0, 1) * np.clip((1 - v) * 5, 0, 1)
        img += aur[..., None] * np.array([0.08, 0.55, 0.32])
        img += (aur ** 2)[..., None] * np.array([0.30, 0.05, 0.45])
        stars = (hash2(np.floor(u * 180), np.floor(v * 320)) > 0.9975) & (v > 0.55)
        img[stars] += 0.85
        md = np.sqrt((u - .78) ** 2 + ((v - .86) * 1.78) ** 2)
        img += np.clip(1 - md * 4, 0, 1)[..., None] ** 3 * np.array([.30, .26, .14])
        img[md < 0.052] = (1.0, 0.94, 0.78)
        img[(md < 0.052) & (fbm(u * 60, v * 60) > .62)] = (0.82, 0.78, 0.66)
        # vulcani fondo con lava
        for cx, hgt, wid in [(0.10, 0.34, 0.30), (0.93, 0.40, 0.34), (0.55, 0.20, 0.42)]:
            cone = (v > 0.40) & (v < 0.40 + hgt) & (np.abs(u - cx) < wid * (1 - (v - 0.40) / hgt) + 0.012)
            shade = 0.10 + 0.16 * fbm(u * 26 + cx * 40, v * 26)
            img[cone] = np.stack([shade, shade * .72, shade * 1.25], -1)[cone]
            lv = np.clip((fbm(u * 9 + cx * 30, v * 30 - t * 0.25) - 0.60) * 3.2, 0, 1)
            lv *= cone * np.clip((v - .42) * 5, 0, 1) * (0.8 + 0.2 * np.sin(t * 3 + v * 22))
            img += lv[..., None] * np.array([1.15, 0.38, 0.05])
            crater = ellipse(u, v, cx, 0.40 + hgt, 0.035, 0.012) < 1
            img[crater] = (1.0, 0.45, 0.08)
        # tribune + pubblico hash
        trib = (v > 0.385) & (v < 0.52) & (ellipse(u, v, .5, .30, .62, .30) > 0.55)
        img[trib] = (0.10, 0.07, 0.20)
        cell = hash2(np.floor(u * 90), np.floor(v * 150))
        crowd = trib & (cell > 0.35)
        pal = np.stack([0.25 + .65 * hash2(np.floor(u*90)+9, np.floor(v*150)),
                        0.15 + .55 * cell,
                        0.35 + .60 * hash2(np.floor(u*90), np.floor(v*150)+7)], -1)
        bob = 0.75 + 0.25 * np.sin(t * 6 + cell * 40)
        img[crowd] = (pal * bob[..., None])[crowd]
        rim = trib & (np.abs(v - 0.52) < 0.006)
        img[rim] = (1.0, 0.72, 0.15)
        # fossato turchese + riflessi + 1 pinna megalodonte
        moat = ellipse(u, v, .5, .30, .47, .175) < 1
        wat = mixc((0.0, 0.30, 0.40), (0.04, 0.72, 0.76), np.clip((v - .12) * 3, 0, 1))
        sp = np.clip(fbm(u * 90 + t * 1.6, v * 170 - t * 2.4) - 0.52, 0, 1) ** 2 * 3.2
        wat += sp[..., None] * np.array([0.55, 0.85, 0.80])
        img[moat] = wat[moat]
        fx = 0.5 + 0.30 * np.sin(t * 0.55)
        fin = (np.abs(u - fx) < 0.028 * (1 - (v - 0.205) / 0.075)) & (v > 0.205) & (v < 0.28)
        img[fin] = (0.10, 0.16, 0.24)
        wake = ellipse(u, v, fx, 0.205, 0.075, 0.016) < 1
        img[wake] += np.array([0.10, 0.22, 0.20])
        # piattaforma basalto + crepe lava + anello oro
        plat_e = ellipse(u, v, .5, .30, .345, .118)
        plat = plat_e < 1
        bas = 0.09 + 0.34 * fbm(u * 46, v * 84)
        img[plat] = np.stack([bas, bas * .92, bas * 1.30], -1)[plat]
        crack = np.clip((fbm(u * 14 + 7, v * 26) - 0.63) * 4.0, 0, 1) * plat
        crack *= 0.75 + 0.25 * np.sin(t * 2.6 + u * 30)
        img += crack[..., None] * np.array([1.10, 0.34, 0.04])
        seam = plat & ((np.abs(np.sin(u*80))<0.08)|(np.abs(np.sin(v*150))<0.08))
        img[seam] *= 0.55
        ring = plat & (plat_e > 0.90)
        img[ring] = (0.95, 0.68, 0.12)
        # nebbia profondita' + god rays
        fogf = np.clip((v - 0.36) * 1.1, 0, 0.42) * (0.6 + 0.4 * fbm(u * 5 + t * .12, v * 5))
        img = img * (1 - fogf[..., None]) + np.array([0.30, 0.22, 0.48]) * fogf[..., None] * 0.55
        rays = np.clip(np.sin((u * 1.4 + v * 0.9) * 16 - t * 0.7), 0, 1) ** 8
        img += (rays * np.clip(v - .35, 0, 1) * 0.16)[..., None] * np.array([1.0, 0.80, 0.45])
    im = Image.fromarray((np.clip(img, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    # ombre contatto
    d.ellipse([58, 452, 150, 478], fill=(0, 0, 0, 110))
    d.ellipse([205, 438, 330, 478], fill=(0, 0, 0, 120))
    # Aion sinistra 2,6m: criniera oro, testa turchese, smoking, cravatta oro, 1 dente oro
    for i in range(14):
        a = i / 14 * 6.283
        x0, y0 = 104 + 30 * np.cos(a), 300 + 34 * np.sin(a)
        d.polygon([(104, 300), (x0 - 9, y0), (104 + 46 * np.cos(a), 300 + 50 * np.sin(a)), (x0 + 9, y0)],
                  fill=(242, 168, 24, 255))
    d.rounded_rectangle([82, 330, 126, 455], 16, fill=(16, 18, 34, 255))
    d.polygon([(97, 336), (111, 336), (104, 392)], fill=(245, 240, 225, 255))
    d.polygon([(100, 340), (108, 340), (106, 384), (102, 384)], fill=(245, 178, 20, 255))
    d.ellipse([76, 268, 132, 332], fill=(38, 150, 165, 255))
    d.polygon([(84, 322), (124, 322), (104, 344)], fill=(30, 120, 140, 255))
    d.ellipse([88, 292, 99, 303], fill=(10, 10, 16, 255)); d.ellipse([110, 292, 121, 303], fill=(10, 10, 16, 255))
    d.rectangle([99, 318, 107, 330], fill=(255, 196, 32, 255))  # unico dente oro
    d.rounded_rectangle([58, 345, 84, 425], 12, fill=(16, 18, 34, 255))
    d.rounded_rectangle([124, 330, 148, 405], 12, fill=(16, 18, 34, 255))
    # Rivale destra 4,2m (scala 1,615): gorilla scuro, petto tan, solo occhio destro anatomico rosso
    d.ellipse([212, 205, 328, 460], fill=(38, 34, 44, 255))
    d.ellipse([238, 300, 304, 430], fill=(168, 128, 92, 255))
    d.ellipse([196, 270, 240, 445], fill=(30, 27, 38, 255))
    d.ellipse([302, 270, 346, 445], fill=(30, 27, 38, 255))
    d.ellipse([232, 168, 310, 272], fill=(52, 46, 58, 255))
    d.ellipse([248, 222, 296, 266], fill=(150, 112, 84, 255))
    d.rectangle([242, 196, 302, 212], fill=(24, 21, 30, 255))
    d.ellipse([252, 212, 264, 224], fill=(255, 40, 40, 255))   # occhio destro anatomico
    d.line([282, 214, 294, 222], fill=(120, 100, 95, 255), width=4)  # cicatrice sinistro
    if full:
        # braci deterministiche + micro-grana dettaglio
        rng = np.random.default_rng(7)
        for i in range(130):
            bx = (rng.random() * W + t * (6 + i % 13)) % W
            by = (rng.random() * H - t * (22 + i % 29)) % H
            r = 1 + i % 3
            d.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 150 + i % 80, 40, 170))
        arr = np.asarray(im).astype(float) / 255
        grain = (fbm(u * 330, v * 330) - .5) * 0.20
        arr += grain[..., None]
        arr = arr / (arr + 0.82) * 1.82  # tonemap filmico morbido
        im = Image.fromarray((np.clip(arr, 0, 1) * 255).astype(np.uint8))
    return im.resize((540, 960), Image.LANCZOS)

def metrics(im):
    a = np.asarray(im).astype(float) / 255
    mx, mn = a.max(-1), a.min(-1)
    sat = float(np.mean(np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0)))
    lum = a @ np.array([.299, .587, .114])
    det = float((np.abs(np.diff(lum, axis=1)).mean() + np.abs(np.diff(lum, axis=0)).mean()) / 2)
    return {"saturazione": round(sat, 4), "dettaglio": round(det, 4),
            "contrasto": round(float(lum.std()), 4)}

_BASE = None
def animate_plate(t):
    """Plate shader statica cachata (una volta) + strati shader animati economici:
    aurora che scorre, scintillio acqua (roll), lava pulsante, braci, pinna."""
    global _BASE
    if _BASE is None:
        _BASE = np.asarray(render(0.0, full=True)).astype(float) / 255
    a = _BASE.copy()
    yy, xx = np.mgrid[0:960, 0:540].astype(float)
    u, v = xx / 540, 1 - yy / 960
    aur = np.clip(np.sin(u * 9 + t * 1.6 + np.sin(v * 14) * 1.4), 0, 1) ** 6
    aur *= np.clip((v - .62) * 5, 0, 1) * np.clip((1 - v) * 6, 0, 1)
    a += aur[..., None] * np.array([0.02, 0.16, 0.10])
    spark = (hash2(np.floor(u * 160) + int(t * 12), np.floor(v * 300)) > 0.986) & (v > 0.13) & (v < 0.34)
    a[spark] += np.array([0.25, 0.45, 0.42])
    lava_pulse = (np.clip((_BASE[..., 0] - _BASE[..., 2]) - 0.25, 0, 1)
                  * (0.10 + 0.10 * np.sin(t * 5)))
    a += lava_pulse[..., None] * np.array([1.0, 0.35, 0.05])
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    d = ImageDraw.Draw(im, "RGBA")
    rng = np.random.default_rng(11)
    for i in range(90):
        bx = (rng.random() * 540 + t * (10 + i % 17)) % 540
        by = (rng.random() * 960 - t * (34 + i % 41)) % 960
        r = 1 + i % 3
        d.ellipse([bx - r, by - r, bx + r, by + r], fill=(255, 150 + i % 80, 40, 160))
    fx = 270 + 150 * np.sin(t * 0.9)
    d.polygon([(fx - 16, 660), (fx + 16, 660), (fx, 600)], fill=(26, 41, 61, 255))
    return im

if __name__ == "__main__":
    import json, os, subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    prima, dopo = render(0.0, full=False), render(0.0, full=True)
    comp = Image.new("RGB", (1080, 960))
    comp.paste(prima, (0, 0)); comp.paste(dopo, (540, 0))
    comp.save(os.path.join(here, "prima-dopo.png"))
    frames = [animate_plate(i / 12) for i in range(24)]  # 12fps nativi, 2s, plate cachata
    contact = Image.new("RGB", (1080, 960))
    for i, idx in enumerate([0, 6, 12, 18]):
        contact.paste(frames[idx].resize((270, 480)), ((i % 2) * 540 + 135, (i // 2) * 480))
    contact.save(os.path.join(here, "contact.png"))
    raw = b"".join(np.asarray(f).tobytes() for f in frames)
    subprocess.run(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "540x960",
                    "-r", "12", "-i", "-", "-vf", "fps=24", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    os.path.join(here, "proof-2s.mp4")], input=raw,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
    diffs = [float(np.abs(np.asarray(frames[i+1], float) - np.asarray(frames[i], float)).mean())
             for i in range(len(frames) - 1)]
    gate = {"prima": metrics(prima), "dopo": metrics(dopo),
            "benchmark_mecha_cat": {"saturazione": 0.337, "dettaglio": 0.0562, "contrasto": 0.155},
            "soglie_monitor": {"saturazione": 0.30, "dettaglio": 0.025, "contrasto": 0.14},
            "frame_nativi": 24, "fps_nativi": 12, "output_fps": 24,
            "duplicazione_dichiarata": True, "motion_medio": round(float(np.mean(diffs)), 3),
            "congelati": int(sum(1 for x in diffs if x < 0.01)),
            "invarianti": {"aion_sinistra_m": 2.6, "rivale_destra_m": 4.2, "scala": 1.615,
                           "dente_oro": 1, "occhio_rosso": "solo destro anatomico",
                           "megalodonti": 1, "testo": 0}}
    d_ = gate["dopo"]
    gate["gate_pixel"] = all(d_[k] >= gate["soglie_monitor"][k] for k in d_)
    gate["monitor_film3d"] = "FAIL finche forme/acting <85 (shader ambienti, personaggi proof)"
    json.dump(gate, open(os.path.join(here, "gate.json"), "w"), indent=2, ensure_ascii=False)
    print(json.dumps(gate, indent=2, ensure_ascii=False))
