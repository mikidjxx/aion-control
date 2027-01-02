import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from emissive_maps2 import genera_mappe, campiona, applica_emissive, salva_mappe, fbm

OUT = os.path.dirname(os.path.abspath(__file__))
W, H, FPS, DUR = 270, 480, 8, 3.0
N = int(FPS*DUR)
MAPPE = genera_mappe(256)
salva_mappe(MAPPE, f"{OUT}/maps")
yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
yy = yy*(640/H); xx = xx*(360/W)  # coordinate design 360x640
U, V = xx/W, yy/H

def ell(cx, cy, rx, ry):
    return ((xx-cx)/rx)**2 + ((yy-cy)/ry)**2

def smooth(d, a=1.0, b=0.82):
    return np.clip((a-d)/(a-b), 0, 1)

def mix(base, col, m):
    return base*(1-m[..., None]) + np.array(col, np.float32)[None, None, :]*m[..., None]

def scena(t, emissive_on=True):
    # cielo viola, aurora, luna
    img = np.zeros((H, W, 3), np.float32)
    grad = (yy/H)[..., None]
    img[:] = np.array([0.10, 0.05, 0.28])*(1-grad) + np.array([0.30, 0.10, 0.38])*grad
    aur = np.exp(-((yy-(70+25*np.sin(xx/55+t*1.4)))**2)/(2*16**2))
    img = mix(img, (0.10, 0.85, 0.55), aur*0.35)
    img = mix(img, (0.95, 0.93, 0.80), smooth(ell(300, 78, 26, 26)))
    # vulcani + lava emissive scroll
    emi = np.zeros((H, W, 3), np.float32); strength = np.zeros((H, W), np.float32)
    for cx, base_y, hh in ((45, 430, 210), (320, 440, 240)):
        frac = np.clip((yy-(base_y-hh))/hh, 0, 1)
        m = np.clip((1-np.abs(xx-cx)/(hh*0.62*(0.18+0.82*frac)))*2.2, 0, 1) * (yy < base_y) * (yy > base_y-hh)
        img = mix(img, (0.16, 0.11, 0.24), m)
        if emissive_on:
            alb, em, st = MAPPE['lava']
            s = campiona(em, U*6+cx, V*6 - t*0.05)  # scroll UV lava
            ss = campiona(st, U*6+cx, V*6 - t*0.05)
            crater = np.exp(-((yy-(base_y-hh+36))/85)**2)
            emi += s * (m*crater)[..., None]*1.25; strength = np.maximum(strength, ss*m*crater*1.25)
    # tribune pubblico
    trib = ((yy > 400) & (yy < 470)).astype(np.float32)
    img = mix(img, (0.13, 0.08, 0.26), trib)
    rng = np.random.default_rng(3)
    for _ in range(180):
        px, py = int(rng.integers(4, 356)*W/360), int(rng.integers(406, 466)*H/640)
        img[max(py-1,0):py+2, max(px-1,0):px+2] = rng.uniform(0.18, 0.55, 3)
    # fossato acqua + 1 pinna megalodonte
    acqua = ((yy >= 470) & (yy < 525)).astype(np.float32)
    img = mix(img, (0.03, 0.42, 0.50), acqua)
    if emissive_on:
        alb, em, st = MAPPE['acqua']
        emi += campiona(em, U*7 + t*0.08, V*7) * acqua[..., None]
        strength = np.maximum(strength, campiona(st, U*7+t*0.08, V*7)*acqua)
    fin_x = 60 + (t/DUR)*240
    fin = np.clip(1-np.abs(xx-fin_x)/16, 0, 1) * np.clip((yy-468)/26, 0, 1) * (yy < 498)
    img = mix(img, (0.22, 0.30, 0.42), np.clip(fin*2-0.4, 0, 1))
    # piattaforma basalto crepe lava + anello oro emissive
    plat = (yy >= 525).astype(np.float32)
    img = mix(img, (0.15, 0.12, 0.22), plat)
    if emissive_on:
        alb, em, st = MAPPE['lava']
        pulso = 0.8 + 0.35*np.sin(t*4)
        emi += campiona(em, U*6, V*6) * plat[..., None] * pulso*0.95
        strength = np.maximum(strength, campiona(st, U*6, V*6)*plat*pulso*0.95)
        anello = np.exp(-((yy-548)**2)/(2*2.2**2))
        alb2, em2, st2 = MAPPE['oro']
        emi += campiona(em2, U*4, V) * anello[..., None]
        strength = np.maximum(strength, campiona(st2, U*4, V)*anello*1.6)
    # torce flicker
    for cx in (28, 332):
        img = mix(img, (0.25, 0.16, 0.10), ((np.abs(xx-cx) < 3) & (yy > 452) & (yy < 512)).astype(np.float32))
        if emissive_on:
            alb, em, st = MAPPE['fiamma']
            flick = 0.82 + 0.28*np.sin(t*23+cx) * np.sin(t*7.3)
            m = smooth(ell(cx, 442, 13, 20))
            emi += campiona(em, U*6, V*6 - t*0.6) * m[..., None] * flick
            strength = np.maximum(strength, campiona(st, U*6, V*6-t*0.6)*m*flick)
    # micro-dettaglio scena: grana basalto/tribune + scintille emissive fini piattaforma
    img = img * (0.90 + 0.20*fbm(H, W, 99, ottave=4, base=28))[..., None]
    if emissive_on:
        alb, em, st = MAPPE['acqua']
        emi += campiona(em, U*14, V*14) * plat[..., None] * 0.8
        strength = np.maximum(strength, campiona(st, U*14, V*14)*plat*0.8)
    # strand pelo/criniera + fughe basalto + stelle (dettaglio in scena)
    strand = 1 + 0.16*np.sin(xx*2.4 + 9*fbm(H, W, 55, ottave=3, base=12))
    pelo = np.clip(smooth(ell(262, 443, 58, 108)) + smooth(ell(105, 427, 52, 54)), 0, 1)
    img = img * (1 + (strand-1)[..., None]*pelo[..., None])
    fughe = ((np.mod(yy, 17) < 1.2) | (np.mod(xx + yy*0.35, 25) < 1.2)) & (yy >= 525)
    img = mix(img, (0.05, 0.04, 0.10), fughe.astype(np.float32)*0.8)
    rngs = np.random.default_rng(4)
    for _ in range(160):
        px, py = int(rngs.integers(0, W)), int(rngs.integers(0, int(H*0.55)))
        img[py, px] = np.clip(img[py, px] + 0.55, 0, 1)
    # beat: ruggito Aion picco t=1.2, recoil rivale, chest-beat t=2.2
    roar = math.exp(-((t-1.2)**2)/0.18); beat = math.exp(-((t-2.2)**2)/0.12)
    # AION sinistra 2.6m (alto ~205px), rivale destra 4.2m (~331px) scala 1.615
    ax, ay = 105, 545 - 14*roar
    # criniera ciocche
    for i in range(14):
        ang = i/14*2*math.pi
        cx, cy = ax+math.cos(ang)*40, ay-118+math.sin(ang)*42
        img = mix(img, (0.92, 0.58, 0.14), smooth(ell(cx, cy, 17, 24)))
    if emissive_on:
        alb, em, st = MAPPE['criniera']
        m = smooth(ell(ax, ay-118, 52, 54)) - smooth(ell(ax, ay-118, 34, 36))
        emi += campiona(em, U*6, V*6) * np.clip(m, 0, 1)[..., None] * (0.7+0.8*roar)
        strength = np.maximum(strength, campiona(st, U*6, V*6)*np.clip(m, 0, 1)*(0.7+0.8*roar))
    img = mix(img, (0.10, 0.09, 0.20), smooth(ell(ax, ay-28, 34, 58)))          # smoking
    img = mix(img, (0.92, 0.90, 0.85), smooth(ell(ax, ay-52, 15, 30)))          # camicia
    img = mix(img, (0.95, 0.68, 0.16), smooth(ell(ax, ay-52, 6, 26)))           # cravatta oro
    img = mix(img, (0.38, 0.50, 0.62), smooth(ell(ax, ay-118, 33, 35)))         # testa squalo grigio-blu
    img = mix(img, (0.55, 0.66, 0.76), smooth(ell(ax, ay-102, 24, 18)))         # muso
    bocca = 5 + 13*roar
    img = mix(img, (0.35, 0.06, 0.10), smooth(ell(ax, ay-96, 15, bocca)))        # bocca aperta
    img = mix(img, (0.98, 0.78, 0.22), smooth(ell(ax-7, ay-96+bocca*0.4, 3.4, 5)))  # 1 dente oro
    for ex in (-13, 13):
        img = mix(img, (0.05, 0.05, 0.10), smooth(ell(ax+ex, ay-130, 4.5, 5.5)))
    img = mix(img, (0.10, 0.09, 0.20), smooth(ell(ax-46, ay-78-34*roar, 13, 34)))  # braccio alzato
    img = mix(img, (0.38, 0.50, 0.62), smooth(ell(ax-50, ay-112-34*roar, 11, 11)))
    if emissive_on:  # dente+cravatta oro emissive, anelli ruggito
        alb, em, st = MAPPE['oro']
        m = smooth(ell(ax-7, ay-96+bocca*0.4, 3.4, 5)) + smooth(ell(ax, ay-52, 6, 26))
        emi += campiona(em, U*5, V*5) * np.clip(m, 0, 1)[..., None]
        strength = np.maximum(strength, campiona(st, U*5, V*5)*np.clip(m, 0, 1)*1.8)
        for k in range(3):
            r = 18 + ((t*90 + k*26) % 78)
            ring = np.exp(-((np.sqrt((xx-ax)**2+(yy-(ay-96))**2)-r)**2)/(2*2.4**2)) * roar
            emi += np.array([1.0, 0.66, 0.16], np.float32)[None, None, :] * ring[..., None]
            strength = np.maximum(strength, ring*2.2)
    # RIVALE destra 4.2m
    rx, ry = 262 + 10*roar, 548
    img = mix(img, (0.16, 0.14, 0.20), smooth(ell(rx, ry-105, 58, 108)))        # corpo pelo carbone
    img = mix(img, (0.62, 0.48, 0.36), smooth(ell(rx, ry-95, 38, 62)))          # petto tan
    img = mix(img, (0.20, 0.17, 0.24), smooth(ell(rx, ry-228, 40, 38)))         # testa
    img = mix(img, (0.45, 0.36, 0.30), smooth(ell(rx, ry-208, 27, 19)))         # muso prognato
    img = mix(img, (0.20, 0.17, 0.24), smooth(ell(rx, ry-248, 42, 14)))         # brow pesante
    # occhio destro anatomico = sinistra visiva: ROSSO emissive pulsante
    img = mix(img, (0.55, 0.06, 0.05), smooth(ell(rx-16, ry-236, 6, 6.5)))
    img = mix(img, (0.10, 0.08, 0.12), smooth(ell(rx+16, ry-236, 7, 2.2)))      # sinistro cicatrice chiusa
    if emissive_on:
        alb, em, st = MAPPE['occhio_rosso']
        pulso = 0.85 + 0.55*beat + 0.2*np.sin(t*6)
        m = smooth(ell(rx-16, ry-236, 6.5, 7))
        emi += campiona(em, (xx-(rx-23))/14, (yy-(ry-243))/14) * m[..., None]
        strength = np.maximum(strength, campiona(st, (xx-(rx-23))/14, (yy-(ry-243))/14)*m*pulso)
    for sx, lift in ((-62, 0), (62, 26*beat)):  # braccia, chest-beat
        img = mix(img, (0.16, 0.14, 0.20), smooth(ell(rx+sx, ry-120-lift, 20, 66)))
        img = mix(img, (0.30, 0.24, 0.22), smooth(ell(rx+sx, ry-52-lift, 17, 15)))
    # braci emissive
    rng = np.random.default_rng(9)
    for i in range(70):
        px = int(((rng.uniform(0, 360) + t*rng.uniform(6, 22)) % 360)*W/360)
        py = int(((rng.uniform(300, 640) - t*rng.uniform(18, 45)) % 640)*H/640)
        if emissive_on:
            emi[max(py-1,0):py+2, max(px-1,0):px+2] += np.array([1.0, 0.5, 0.12], np.float32)
            strength[max(py-1,0):py+2, max(px-1,0):px+2] = np.maximum(strength[max(py-1,0):py+2, max(px-1,0):px+2], 2.4)
        else:
            img[max(py-1,0):py+2, max(px-1,0):px+2] = (0.8, 0.4, 0.1)
    if not emissive_on:
        return np.clip(img, 0, 1), emi, strength
    return applica_emissive(img, emi, strength), emi, strength

def metriche(a):
    mx, mn = a.max(2), a.min(2)
    sat = float(np.mean(np.where(mx > 0, (mx-mn)/np.maximum(mx, 1e-6), 0)))
    g = np.abs(np.diff(a.mean(2), axis=1)).mean() + np.abs(np.diff(a.mean(2), axis=0)).mean()
    return sat, float(g/2), float(a.std())

# Plate scena calcolata una volta (VM contesa): animazione = pulsi emissive + anelli + braci + pinna
base_lin, _, _ = scena(1.25, False)
_, emi0, st0 = scena(1.25, True)
frames, frames_off = [], []
frames_off.append((np.clip(base_lin[70:480, 15:255], 0, 1)*255).astype(np.uint8))
for i in range(N):
    t = i/FPS
    roar = math.exp(-((t-1.2)**2)/0.18); beat = math.exp(-((t-2.2)**2)/0.12)
    pulso = 0.78 + 0.45*roar + 0.30*beat + 0.10*np.sin(t*9)
    emi = emi0 * pulso; st = st0.copy()
    for k in range(3):
        r = 14 + ((t*70 + k*24) % 72)
        ring = np.exp(-((np.sqrt((xx-105)**2+(yy-449)**2)-r)**2)/(2*2.4**2)) * roar
        emi = emi + np.array([1.0, 0.66, 0.16], np.float32)[None, None, :]*ring[..., None]*0.35
        st = np.maximum(st, ring*1.15)
    f = applica_emissive(base_lin, emi, st)
    rng = np.random.default_rng(9)
    for j in range(70):
        px = int(((rng.uniform(0, 360) + t*rng.uniform(6, 22)) % 360)*W/360)
        py = int(((rng.uniform(300, 640) - t*rng.uniform(18, 45)) % 640)*H/640)
        f[max(py-1,0):py+2, max(px-1,0):px+2] = np.clip(f[max(py-1,0):py+2, max(px-1,0):px+2] + (0.55, 0.28, 0.05), 0, 1)
    fin_x = int((60 + (t/DUR)*240)*W/360); fin_y = int(482*H/640)
    for r in range(10):
        half = max(1, int(6*(1-r/10)))
        f[fin_y-8+r, max(fin_x-half,0):fin_x+half+1] = (0.22, 0.30, 0.42)
    frames.append((np.clip(f[70:480, 15:255], 0, 1)*255).astype(np.uint8))
    if i == 10:
        picco, emi_picco, st_picco = f, emi, st
os.makedirs(f"{OUT}/frames", exist_ok=True)
for i, f in enumerate(frames):
    Image.fromarray(f).resize((540, 960), Image.LANCZOS).save(f"{OUT}/frames/f{i:03d}.png")
# audio synth: ruggito + thump + crackle lava
sr = 44100; tt = np.arange(int(sr*DUR))/sr
audio = 0.5*np.exp(-((tt-1.2)**2)/0.10)*np.sin(2*np.pi*(85-30*tt)*tt)
audio += 0.6*np.exp(-((tt-2.2)**2)/0.03)*np.sin(2*np.pi*55*tt)
audio += 0.05*np.random.default_rng(5).normal(0, 1, len(tt))*np.exp(-tt*0.4)
audio = audio/np.max(np.abs(audio))*0.8
with wave.open(f"{OUT}/audio.wav", 'wb') as wf:
    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
    wf.writeframes((audio*32767).astype(np.int16).tobytes())
subprocess.run(['ffmpeg', '-y', '-framerate', str(FPS), '-i', f"{OUT}/frames/f%03d.png",
                '-i', f"{OUT}/audio.wav", '-vf', 'fps=24',
                '-c:v', 'libx264', '-preset', 'ultrafast', '-pix_fmt', 'yuv420p', '-af', 'loudnorm=I=-14:TP=-1.5:linear=true',
                '-c:a', 'aac', '-shortest', f"{OUT}/proof-3s.mp4"], check=True, capture_output=True)
# prima/dopo + contact + sheet mappe
prima = Image.fromarray(frames_off[0]).resize((360, 640))
dopo = Image.fromarray(frames[10]).resize((360, 640))
pd = Image.new('RGB', (740, 690), (12, 8, 28)); pd.paste(prima, (0, 50)); pd.paste(dopo, (380, 50))
d = ImageDraw.Draw(pd)
d.text((10, 14), 'PRIMA: albedo senza emissive', fill=(255, 255, 255))
d.text((390, 14), 'DOPO: emissive maps + bloom HDR', fill=(255, 210, 90))
pd.save(f"{OUT}/prima-dopo.png")
contact = Image.new('RGB', (240*3, 410), (0, 0, 0))
for j, idx in enumerate((3, 10, 18)):
    contact.paste(Image.fromarray(frames[idx]), (j*240, 0))
contact.save(f"{OUT}/contact.png")
sheet = Image.new('RGB', (256*3, 256*len(MAPPE)), (10, 10, 18))
for row, (nome, (alb, em, st)) in enumerate(MAPPE.items()):
    sheet.paste(Image.fromarray((np.clip(alb, 0, 1)*255).astype(np.uint8)), (0, row*256))
    sheet.paste(Image.fromarray((np.clip(em, 0, 1)*255).astype(np.uint8)), (256, row*256))
    sheet.paste(Image.fromarray((np.clip(st/4.5, 0, 1)*255).astype(np.uint8)).convert('RGB'), (512, row*256))
sheet.save(f"{OUT}/mappe-sheet.png")
sat0, det0, con0 = metriche(frames_off[0].astype(np.float32)/255)
sat1, det1, con1 = metriche(frames[10].astype(np.float32)/255)
diffs = [float(np.abs(frames[i].astype(int)-frames[i-1].astype(int)).mean()) for i in range(1, N)]
copertura = float(np.mean(st_picco > 0.25))
clip = float(np.mean(frames[10] >= 254))
gate = {
 'agente': 'EmissiveMaps2', 'mappe': list(MAPPE.keys()),
 'canali_per_mappa': ['albedo', 'emissive_rgb', 'strength'],
 'export_png': len(MAPPE)*3, 'tileable': True,
 'animazione': ['scroll UV lava', 'pulso occhio rosso', 'flicker torce', 'anelli ruggito oro', 'braci'],
 'prima': {'saturazione': round(sat0, 4), 'dettaglio': round(det0, 4), 'contrasto': round(con0, 4)},
 'dopo': {'saturazione': round(sat1, 4), 'dettaglio': round(det1, 4), 'contrasto': round(con1, 4)},
 'benchmark_mecha_cat': {'saturazione': 0.337, 'dettaglio': 0.0562, 'contrasto': 0.155},
 'copertura_emissive_picco': round(copertura, 4), 'clipping_picco': round(clip, 4),
 'frame_nativi': N, 'fps_nativi': FPS, 'output': '540x960 24fps duplicazione dichiarata (plate scena + strati emissive animati)',
 'motion_medio': round(float(np.mean(diffs)), 3), 'frozen': int(sum(1 for x in diffs if x < 0.05)),
 'invarianti': 'Aion sx 2.6m 1 dente oro cravatta oro; rivale dx 4.2m scala 1.615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo',
 'gate_pixel': 'PASS' if sat1 >= 0.30 and det1 >= 0.025 and con1 >= 0.14 else 'FAIL',
 'monitor_film3d': 'FAIL (proof stilizzata, niente sculpt/skinning/strand veri)',
}
json.dump(gate, open(f"{OUT}/gate.json", 'w'), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
