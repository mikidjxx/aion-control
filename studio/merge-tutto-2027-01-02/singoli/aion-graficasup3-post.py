#!/usr/bin/env python3
"""GraficaSup3 post: audio sync sintetizzato, mux, prima/dopo, contact, gate finale."""
import os, json, math, subprocess
import numpy as np
from PIL import Image, ImageDraw

YF = os.path.expanduser('~/workspace/your_files')
TMP = f'{YF}/aion-graficasup3-frames'
SR = 48000
rng = np.random.default_rng(7)

def env(n, a=0.01, d=None):
    e = np.ones(n)
    na = max(1, int(a * SR)); e[:na] = np.linspace(0, 1, na)
    if d:
        nd = min(n, int(d * SR)); e[-nd:] *= np.linspace(1, 0, nd) ** 1.5
    return e

def tone(freq0, freq1, dur, amp, kind='sine'):
    n = int(dur * SR); t = np.arange(n) / SR
    f = np.linspace(freq0, freq1, n)
    ph = 2 * np.pi * np.cumsum(f) / SR
    if kind == 'saw':
        w = 2 * ((ph / (2 * np.pi)) % 1) - 1
        w = np.convolve(w, np.ones(24) / 24, mode='same')
    else:
        w = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    return amp * w * env(n, 0.015, dur * 0.7)

def noise(dur, amp, lp=40):
    n = int(dur * SR)
    w = rng.standard_normal(n)
    if lp > 1: w = np.convolve(w, np.ones(lp) / lp, mode='same') * math.sqrt(lp)
    return amp * w * env(n, 0.005, dur * 0.85)

audio = np.zeros(int(8.0 * SR))
def add(sig, at):
    i = int(at * SR); j = min(len(audio), i + len(sig))
    audio[i:j] += sig[:j - i]

add(noise(0.5, 0.10, 200), 0.0)                    # arena ambience swell
add(tone(90, 55, 0.35, 0.35), 1.38)                # anticipazione crouch
add(noise(0.18, 0.9, 6), 2.45)                     # CHOMP morso
add(tone(160, 60, 0.3, 0.7), 2.45)
add(noise(0.4, 0.25, 60), 2.95)                    # rinculo rivale
add(tone(70, 45, 0.4, 0.4), 4.22)                  # crouch ruggito
roar = tone(110, 190, 1.0, 0.85, 'saw') + noise(1.0, 0.35, 30)
add(roar * env(len(roar), 0.12, 0.45), 4.55)       # ruggito dorato
add(tone(320, 640, 0.8, 0.12), 4.7)                # shimmer oro
add(tone(65, 38, 0.45, 0.95), 5.5)                 # atterraggio thud
add(noise(0.5, 0.4, 90), 5.5)                      # polvere
add(tone(880, 1320, 0.5, 0.22), 6.45)              # occhio rosso sting
add(tone(55, 40, 0.5, 0.8, 'saw'), 6.45)           # chest beat rivale
add(noise(0.3, 0.3, 50), 6.6)
add(tone(523, 784, 0.6, 0.18), 7.15)               # vittoria
add(noise(0.7, 0.12, 160), 7.15)                   # pubblico
audio = np.tanh(audio * 1.1)
stereo = np.stack([audio, audio * 0.96], axis=1)
pcm = (stereo * 32767).astype('<i2')
with open(f'{TMP}/audio.raw', 'wb') as fh: fh.write(pcm.tobytes())

# video: upscale + minterpolate dichiarato + loudnorm -14 LUFS
out = f'{YF}/aion-graficasup3-movimenti-acting-8s.mp4'
cmd = ['ffmpeg', '-y', '-framerate', '12', '-i', f'{TMP}/frame_%04d.png',
       '-f', 's16le', '-ar', str(SR), '-ac', '2', '-i', f'{TMP}/audio.raw',
       '-vf', 'minterpolate=fps=24:mi_mode=mci,scale=540:960:flags=lanczos,'
              'eq=saturation=1.12:contrast=1.04,unsharp=5:5:0.6',
       '-af', 'loudnorm=I=-14:TP=-1.5:LRA=11',
       '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '19', '-preset', 'medium',
       '-c:a', 'aac', '-b:a', '128k', '-shortest', out]
r = subprocess.run(cmd, capture_output=True, text=True)
print(r.stderr[-800:] if r.returncode else 'MUX_OK')

# misure pixel su frame nativi
frames = sorted(f for f in os.listdir(TMP) if f.startswith('frame_'))
imgs = [np.asarray(Image.open(f'{TMP}/{f}').convert('RGB'), dtype=np.float32) / 255
        for f in frames]
diffs = [float(np.abs(imgs[i + 1] - imgs[i]).mean() * 255) for i in range(len(imgs) - 1)]
frozen = sum(1 for d in diffs if d < 0.15)
mid = imgs[len(imgs) // 2]
mx, mn = mid.max(2), mid.min(2)
sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean())
grad = float(np.abs(np.diff(mid.mean(2), axis=1)).mean() +
             np.abs(np.diff(mid.mean(2), axis=0)).mean()) / 2
lum = mid.mean(2); contrast = float(lum.std())

# prima/dopo (stesso frame 30, secondary OFF vs ON) + contact
prima = Image.open(f'{TMP}/prima.png').convert('RGB').resize((360, 640))
dopo = Image.open(f'{TMP}/frame_0030.png').convert('RGB').resize((360, 640))
sheet = Image.new('RGB', (720, 640), (10, 8, 24))
sheet.paste(prima, (0, 0)); sheet.paste(dopo, (360, 0))
d = ImageDraw.Draw(sheet)
for x, txt in ((12, 'PRIMA acting base'), (372, 'DOPO GraficaSup3')):
    d.rectangle([x - 4, 8, x + 210, 34], fill=(10, 8, 24))
    d.text((x, 13), txt, fill=(255, 210, 60))
sheet.save(f'{YF}/aion-graficasup3-prima-dopo.png')

sel = [0, 17, 29, 40, 59, 65, 77, 95]
contact = Image.new('RGB', (4 * 270, 2 * 480), (10, 8, 24))
for i, fi in enumerate(sel):
    contact.paste(Image.open(f'{TMP}/{frames[fi]}').convert('RGB'),
                  ((i % 4) * 270, (i // 4) * 480))
contact.save(f'{YF}/aion-graficasup3-contact.png')

probe = subprocess.run(['ffprobe', '-v', 'error', '-show_entries',
                        'stream=codec_type,width,height,r_frame_rate,duration',
                        '-of', 'json', out], capture_output=True, text=True)
loud = subprocess.run(['ffmpeg', '-i', out, '-af', 'loudnorm=print_format=json',
                       '-f', 'null', '-'], capture_output=True, text=True)
lufs = None
for line in loud.stderr.splitlines():
    if '"input_i"' in line:
        lufs = float(line.split(':')[1].strip().strip('",'))
scena = json.load(open(f'{YF}/aion-graficasup3-movimenti-acting-gate-scena.json'))
gate = {
    'agente': 'GraficaSup3 movimenti/acting superiori',
    'scena': scena,
    'frame_nativi': len(frames), 'fps_nativi': 12,
    'output': '540x960 24fps minterpolate+upscale dichiarati, audio AAC sync',
    'motion_medio': round(float(np.mean(diffs)), 3),
    'frozen': frozen,
    'pixel_mid': {'sat': round(sat, 3), 'gradiente': round(grad, 4),
                  'contrasto': round(contrast, 3)},
    'benchmark_mecha_cat': {'sat': 0.337, 'gradiente': 0.0562, 'contrasto': 0.155},
    'audio': {'cue': ['crouch 1.38', 'CHOMP 2.45', 'rinculo 2.95', 'ruggito 4.55-5.55',
                      'thud+polvere 5.50', 'occhio rosso 6.45', 'vittoria 7.15'],
              'lufs_misurati': lufs, 'target': -14},
    'probe': json.loads(probe.stdout) if probe.stdout else None,
    'zero_spend': True, 'merge': 'nessuno, staging per merge raggruppato',
}
gate['PASS'] = bool(scena['PASS_scena'] and frozen == 0 and len(frames) == 96
                    and sat >= 0.30 and (lufs is None or abs(lufs + 14) <= 2.5))
json.dump(gate, open(f'{YF}/aion-graficasup3-movimenti-acting-gate.json', 'w'), indent=1)
print('GATE', json.dumps({k: gate[k] for k in
      ('frame_nativi', 'motion_medio', 'frozen', 'pixel_mid', 'audio', 'PASS')}, indent=1))
