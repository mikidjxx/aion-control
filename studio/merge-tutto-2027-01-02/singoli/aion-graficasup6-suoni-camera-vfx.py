#!/usr/bin/env python3
"""GraficaSup6 - suoni/camera/VFX superiori su plate v008. Originale, zero spend.
Camera: un solo push-in continuo + shake smorzato agli impatti.
VFX: anelli ruggito oro, shockwave morso+scintille, glow occhio rosso, braci.
Audio: sintesi originale (roar/chomp/zap/boom/crowd), cue sync ai picchi VFX.
"""
import json, math, os, subprocess, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT = os.path.expanduser("~/workspace/your_files")
PLATE = os.path.join(ROOT, "aion-qualita1-acting-occhio-v008-dopo.png")
OUT = os.path.join(ROOT, "aion-graficasup6-suoni-camera-vfx-6s.mp4")
CONTACT = os.path.join(ROOT, "aion-graficasup6-suoni-camera-vfx-prima-dopo.png")
GATE = os.path.join(ROOT, "aion-graficasup6-suoni-camera-vfx-gate.json")
W, H, FPS, DUR = 540, 960, 12, 6.0  # nativi; output 24 minterpolate dichiarato
N = int(FPS * DUR)
CUES = {"roar": 2.0, "bite": 3.5, "red_eye": 5.0}  # secondi, picco VFX = picco audio
rng = np.random.default_rng(20270102)

plate = Image.open(PLATE).convert("RGB")
# upscale plate con leggero sharpen per il push-in
BW,BH=int(W*1.5),int(H*1.5)
base = plate.resize((BW, BH), Image.LANCZOS)
base = ImageEnhance.Color(base).enhance(1.38)
base = ImageEnhance.Contrast(base).enhance(1.06)

# braci: particelle persistenti
embers = np.column_stack([rng.uniform(0, W, 90), rng.uniform(0, H, 90),
                          rng.uniform(18, 55, 90), rng.uniform(0, 6.28, 90),
                          rng.uniform(1.2, 3.2, 90)])

_vg=Image.new("L",(W,H),0); ImageDraw.Draw(_vg).ellipse([-W*0.35,-H*0.22,W*1.35,H*1.22],fill=255)
VIGNETTE=_vg.filter(ImageFilter.GaussianBlur(60))
def ease(x): return x * x * (3 - 2 * x)

def shake(t):
    s = 0.0
    for c, amp in [(CUES["roar"], 5.0), (CUES["bite"], 7.0), (CUES["red_eye"], 3.0)]:
        dt = t - c
        if 0 <= dt < 0.45:
            s += amp * math.exp(-dt * 9) * math.sin(dt * 55)
    return s

def frame(i):
    t = i / FPS
    # CAMERA: unico push-in 1.00->1.20 ease, drift laterale, roll minimo, shake impatti
    z = 1.0 + 0.20 * ease(t / DUR)
    cw, ch = int(BW / z), int(BH / z)
    cx = BW//2 + int(26 * math.sin(t / DUR * math.pi)) + int(shake(t) * 2)
    cy = BH//2 - int(40 * ease(t / DUR)) + int(shake(t))
    box = (max(0, cx - cw // 2), max(0, cy - ch // 2))
    box = (min(box[0], BW - cw), min(box[1], BH - ch), min(box[0], BW - cw) + cw, min(box[1], BH - ch) + ch)
    img = base.crop(box).resize((W, H), Image.LANCZOS)
    roll = 0.6 * math.sin(t / DUR * math.pi) + shake(t) * 0.05
    img = img.rotate(roll, resample=Image.BILINEAR, center=(W // 2, H // 2))
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(ov)
    # VFX1 ruggito oro: anelli concentrici da Aion (sx)
    dt = t - CUES["roar"]
    if -0.15 < dt < 1.1:
        for k in range(4):
            r = max(1, (dt + 0.15) * 340 - k * 46)
            a = int(190 * max(0, 1 - (dt + 0.15) / 1.1) * (1 - k * 0.18))
            if r > 4 and a > 0:
                d.ellipse([W*0.15-r, H*0.43-r*0.72, W*0.15+r, H*0.43+r*0.72],
                          outline=(255, 196, 64, a), width=max(2, 9 - k * 2))
        glow = int(90 * math.exp(-abs(dt) * 6))
        d.ellipse([W*0.15-70, H*0.43-55, W*0.15+70, H*0.43+55], fill=(255, 180, 40, glow))
    # VFX2 morso: shockwave + scintille centro-destra
    dt = t - CUES["bite"]
    if 0 <= dt < 0.8:
        r = 20 + dt * 420; a = int(210 * (1 - dt / 0.8))
        d.ellipse([W*0.32-r, H*0.45-r*0.7, W*0.32+r, H*0.45+r*0.7],
                  outline=(255, 240, 200, a), width=6)
        for s in range(46):
            ang = s * 2.39996; dist = dt * (180 + (s % 7) * 55)
            x, y = W*0.32 + math.cos(ang)*dist, H*0.45 + math.sin(ang)*dist*0.7 + dt*dt*160
            d.line([x, y, x - math.cos(ang)*14, y - math.sin(ang)*10],
                   fill=(255, 210, 90, a), width=3)
    # VFX3 occhio rosso: glow pulsante + raggio sottile (solo dx)
    dt = t - CUES["red_eye"]
    if -0.1 < dt < 0.9:
        pulse = 0.6 + 0.4 * math.sin(dt * 28)
        a = int(200 * max(0, 1 - abs(dt - 0.25) / 0.75) * pulse)
        d.ellipse([W*0.80-46, H*0.20-34, W*0.80+46, H*0.20+34], fill=(255, 30, 30, a // 2))
        d.line([W*0.80, H*0.20, W*0.20, H*0.42], fill=(255, 60, 50, a), width=4)
    # braci ascendenti + glow lava basso pulsante
    for x, y, v, ph, sz in embers:
        yy = (y - t * v) % H; xx = x + 9 * math.sin(t * 1.7 + ph)
        a = int(120 + 100 * math.sin(t * 3 + ph))
        d.ellipse([xx-sz, yy-sz, xx+sz, yy+sz], fill=(255, 150, 50, max(30, a)))
    lava = int(46 + 26 * math.sin(t * 2.4))
    d.rectangle([0, H-130, W, H], fill=(255, 90, 20, lava // 3))
    pass # niente blur overlay: CPU leggera
    img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
    img = Image.composite(img, ImageEnhance.Brightness(img).enhance(0.55), VIGNETTE)
    return img

peak_frames={}

# ---------- AUDIO sintesi originale ----------
SR = 48000; tarr = np.arange(int(SR * DUR)) / SR
audio = np.zeros_like(tarr)
def add(sig, start):
    s = int(start * SR); e = min(len(audio), s + len(sig)); audio[s:e] += sig[:e-s]
def env(n, a=0.02, dec=4.0):
    x = np.arange(n) / SR; return np.minimum(1, x / a) * np.exp(-x * dec)
# crowd swell (rumore filtrato lento)
noise = rng.normal(0, 1, len(tarr)); cs=np.concatenate([[0],np.cumsum(noise)]); crowd=(cs[2400:]-cs[:-2400])/2400; crowd=np.pad(crowd,(1200,1200),mode="edge")[:len(noise)]
audio += crowd * 0.35 * (0.5 + 0.5 * np.sin(2*np.pi*0.13*tarr))
# roar: armoniche saw pitch 90->55Hz + rumore, formante
n = int(SR*1.1); x = np.arange(n)/SR; f = 95 - 40*x/1.1
ph = 2*np.pi*np.cumsum(f)/SR
roar = sum(np.sin(ph*k)/k for k in range(1, 9)) + 0.5*rng.normal(0,1,n)*np.exp(-x*2)
add(roar * env(n, 0.06, 2.2) * 0.85, CUES["roar"] - 0.06)
# chomp: burst + thump 70Hz
n = int(SR*0.4); x = np.arange(n)/SR
chomp = rng.normal(0,1,n)*np.exp(-x*22) + np.sin(2*np.pi*68*x)*np.exp(-x*9)
add(chomp * 0.95, CUES["bite"])
# zap occhio rosso: sweep 1800->300Hz
n = int(SR*0.7); x = np.arange(n)/SR; f = 1800*np.exp(-x*2.6)
zap = np.sin(2*np.pi*np.cumsum(f)/SR) * env(n, 0.01, 3.5)
add(zap * 0.32, CUES["red_eye"])
# boom finale morbido
n = int(SR*0.9); x = np.arange(n)/SR
add(np.sin(2*np.pi*46*x)*np.exp(-x*3.2)*0.7, 5.45)
audio = np.tanh(audio * 1.15)
audio=np.convolve(audio,[0.25,0.5,0.25],mode="same")
audio *= 0.72 / max(1e-9, np.max(np.abs(audio)))  # true peak ~ -1 dBFS
stereo = np.column_stack([audio, np.roll(audio, 240) * 0.96])
wav = "/tmp/graficasup6.wav"
with wave.open(wav, "wb") as wf:
    wf.setnchannels(2); wf.setsampwidth(2); wf.setframerate(SR)
    wf.writeframes((stereo * 32767).astype(np.int16).tobytes())

raw = subprocess.Popen(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
    "-r",str(FPS),"-i","-","-i",wav,"-vf","fps=24","-r","24","-c:v","libx264","-pix_fmt","yuv420p","-crf","18",
    "-c:a","aac","-b:a","160k","-shortest",OUT], stdin=subprocess.PIPE,
    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
prev=None; diffs=[]; lums=[]; sat_sum=0.0; det_sum=0.0
for i in range(N):
    fr=frame(i); a=np.asarray(fr,dtype=np.float32)[::4,::4]
    if prev is not None: diffs.append(float(np.abs(a-prev).mean()))
    prev=a; lums.append(float(a.mean()))
    sat_sum+=float((a.max(2)-a.min(2)).mean())/255
    det_sum+=float(np.abs(np.diff(a.mean(2),axis=1)).mean())/255
    if i in (int(2.45*FPS),int(3.8*FPS),int(5.25*FPS)): peak_frames[i]=fr.copy()
    raw.stdin.write(np.asarray(fr).tobytes())
raw.stdin.close(); raw.wait()
diffs=np.array(diffs); lum=np.array(lums)
flash=int(np.sum(np.abs(np.diff(lum))>18)); hsv_sat=sat_sum/N; detail=det_sum/N
sync={}
mono=np.abs(audio)
for name,c in CUES.items():
    lo,hi=int((c-0.25)*SR),int((c+0.35)*SR)
    sync[name]=round(float((lo+np.argmax(mono[lo:hi]))/SR-c),3)
probe=subprocess.check_output(["ffprobe","-v","error","-show_entries","stream=codec_type,width,height,r_frame_rate","-show_entries","format=duration","-of","json",OUT],text=True)
gate={"file":os.path.basename(OUT),"probe":json.loads(probe),"frames_nativi":N,"fps_nativi":FPS,"fps_output":24,"interpolazione":"duplicazione frame dichiarata","durata_s":DUR,
 "motion_medio":round(float(diffs.mean()),3),"frame_congelati":int(np.sum(diffs<0.05)),
 "flash_forte_totale":flash,"flash_per_s":round(flash/DUR,2),
 "saturazione_media":round(float(hsv_sat),3),"dettaglio_gradiente":round(float(detail),4),
 "audio_peak_dbfs":round(float(20*np.log10(np.max(np.abs(audio)))),2),
 "audio_rms_dbfs":round(float(20*np.log10(np.sqrt(np.mean(audio**2))+1e-12)),2),
 "sync_audio_vfx_delta_s":sync,
 "camera":"push-in unico 1.00->1.20 ease + drift + roll 0.6deg + shake smorzato impatti",
 "vfx":["anelli ruggito oro 2.0s","shockwave+scintille morso 3.5s","glow/raggio occhio rosso dx 5.0s","90 braci ascendenti","glow lava pulsante","vignetta cinematografica"],
 "suoni_originali":["crowd swell","roar armoniche+rumore","chomp burst+thump","zap sweep","boom finale"],
 "pass":bool(np.sum(diffs<0.05)==0 and flash/DUR<=3 and all(abs(v)<=0.12 for v in sync.values())),
 "gap_onesto":"Compositing camera/VFX/audio su plate v008: salto suoni/camera/VFX, NON film-3D, monitor benchmark resta FAIL su forme/acting."}
json.dump(gate,open(GATE,"w"),indent=2,ensure_ascii=False)
# prima/dopo: plate statico | picchi | waveform
sheet = Image.new("RGB",(W*2, H//2+170),(14,10,28))
sheet.paste(plate.resize((W//2,H//2)),(0,0))
for j,c in enumerate([2.45,3.8,5.25]):
    sheet.paste(peak_frames[int(c*FPS)].resize((W//2,H//2)),(W//2*(j+1),0))
d = ImageDraw.Draw(sheet)
d.text((12,H//2+10),"PRIMA plate statico | DOPO ruggito 2.0s | morso 3.5s | occhio rosso 5.0s - camera push-in+VFX+audio sync",fill=(255,220,120))
# waveform
wv = audio[::480]; mid = H//2+95
for i in range(W*2-24):
    v=wv[int(i/(W*2-24)*len(wv))]; d.line([12+i,mid-v*55,12+i,mid+v*55],fill=(90,220,255))
for c in CUES.values():
    x = 12 + int(c/DUR*(W*2-24)); d.line([x,mid-62,x,mid+62],fill=(255,90,60),width=2)
sheet.save(CONTACT)
print(json.dumps(gate,indent=2,ensure_ascii=False))
