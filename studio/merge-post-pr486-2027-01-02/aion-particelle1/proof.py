import glob, json, time, subprocess, os
import numpy as np
from PIL import Image, ImageDraw
from particelle import ParticlePool, render

HERE = os.path.dirname(os.path.abspath(__file__))
base_files = sorted(glob.glob('/home/hatch/workspace/your_files/aion-salto-qualita1/frames_post/*.png'))
base = [np.array(Image.open(f).convert('RGB')) for f in base_files]
seq = base + base[-7:-1][::-1]               # 24 frame, pingpong dichiarato
pool = ParticlePool(cap=7000)
frames, counts, t0 = [], [], time.time()
for i, fr in enumerate(seq):
    t = i / 24.0
    # braci lava continue dal basso (3 profondita'), fumo laterale
    pool.emit(46, (270, 945), (230, 12), (0, -95), (26, 34), 2.6, 2.6, 0)
    pool.emit(7, (60, 880), (30, 60), (16, -42), (10, 14), 3.4, 7.5, 2)
    pool.emit(7, (485, 880), (30, 60), (-16, -42), (10, 14), 3.4, 7.5, 2)
    if i == 9:   # picco ruggito Aion (sinistra): burst scintille oro + polvere
        pool.emit(420, (185, 330), (26, 26), (150, -60), (210, 190), 1.15, 2.2, 1)
        pool.emit(160, (270, 895), (190, 10), (0, -120), (120, 60), 1.5, 3.4, 3)
    if i == 15:  # chest-beat rivale (destra): burst + onda polvere
        pool.emit(360, (390, 300), (30, 34), (-90, -40), (230, 210), 1.05, 2.2, 1)
        pool.emit(200, (330, 895), (210, 10), (0, -150), (150, 70), 1.6, 3.6, 3)
    pool.step(1/24, t); counts.append(pool.n)
    frames.append(render(pool, fr))
ms = (time.time() - t0) / len(frames) * 1000

def metrics(imgs):
    sats, dets, cons = [], [], []
    for a in imgs[::6]:
        f = a.astype(np.float32) / 255; mx, mn = f.max(2), f.min(2)
        sats.append(float(((mx - mn) / np.maximum(mx, 1e-6)).mean()))
        g = f.mean(2); dets.append(float((np.abs(np.diff(g, axis=0)).mean() + np.abs(np.diff(g, axis=1)).mean()) / 2))
        cons.append(float(g.std()))
    return dict(saturazione=round(np.mean(sats), 4), dettaglio=round(np.mean(dets), 4), contrasto=round(np.mean(cons), 4))

mb, ma = metrics(seq), metrics(frames)
motion = float(np.mean([np.abs(frames[i].astype(int) - frames[i-1].astype(int)).mean() for i in range(1, len(frames))]))
frozen = int(sum(np.abs(frames[i].astype(int) - frames[i-1].astype(int)).mean() < 0.05 for i in range(1, len(frames))))
os.makedirs(f'{HERE}/frames', exist_ok=True)
for i, fr in enumerate(frames): Image.fromarray(fr).save(f'{HERE}/frames/f{i:03d}.png')
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', '24', '-i', f'{HERE}/frames/f%03d.png',
                '-i', '/home/hatch/workspace/your_files/aion-salto-qualita1/audio.wav',
                '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-shortest', f'{HERE}/proof-particelle-1s.mp4'], check=True)
# prima/dopo + contact
pd = Image.new('RGB', (1080, 960)); pd.paste(Image.fromarray(seq[12]), (0, 0)); pd.paste(Image.fromarray(frames[12]), (540, 0))
d = ImageDraw.Draw(pd); d.rectangle([0, 0, 150, 34], fill=(10, 10, 30)); d.text((10, 9), 'PRIMA', fill=(255, 220, 90))
d.rectangle([540, 0, 700, 34], fill=(10, 10, 30)); d.text((550, 9), 'PARTICELLE1', fill=(255, 220, 90))
pd.save(f'{HERE}/prima-dopo.png')
ct = Image.new('RGB', (1080, 640))
for j, idx in enumerate([3, 7, 11, 15, 19, 23]):
    ct.paste(Image.fromarray(frames[idx]).resize((360, 640)), ((j % 3) * 360, (j // 3) * 320)) if False else None
ct = Image.new('RGB', (1080, 1280))
for j, idx in enumerate([3, 7, 11, 15, 19, 23]):
    ct.paste(Image.fromarray(frames[idx]).resize((360, 640)), ((j % 3) * 360, (j // 3) * 640))
ct.save(f'{HERE}/contact.png')
gate = dict(agente='Particelle1', prima=mb, dopo=ma,
            benchmark_mecha_cat=dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155),
            soglia_monitor_dettaglio=0.025, frame=len(frames), fps=24, pingpong_dichiarato=True,
            particelle_max=int(max(counts)), particelle_media=int(np.mean(counts)),
            ms_per_frame_cpu=round(ms, 1), motion=round(motion, 3), frozen=frozen,
            gate_pixel='PASS' if ma['saturazione'] >= 0.30 and ma['contrasto'] >= 0.14 else 'FAIL',
            dettaglio_vs_benchmark=round(ma['dettaglio'] / 0.0562, 3),
            monitor_film3d='FAIL (particelle su base SDF, niente sculpt/strand veri)')
json.dump(gate, open(f'{HERE}/gate.json', 'w'), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))
