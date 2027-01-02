#!/usr/bin/env python3
"""Build proof v009: minterpolate dichiarato 12->24fps + audio loudnorm -14 LUFS,
prima/dopo, contact, gate JSON (pixel vs Mecha Cat, motion, frozen, cue sync, LUFS)."""
import subprocess, json, pathlib, re
import numpy as np
from PIL import Image, ImageDraw
ROOT=pathlib.Path(__file__).parent
YF=ROOT.parent
def run(cmd):
    print("+"," ".join(map(str,cmd))); subprocess.run(cmd,check=True)
run(["python3",str(ROOT/"audio_sync.py")])
# video: 36 frame nativi 12fps -> 24fps minterpolate dichiarato + audio loudnorm
out=YF/"aion-agente1-rig-audio-mane-3s.mp4"
import os
if not os.environ.get("SKIP_VIDEO"): run(["ffmpeg","-y","-framerate","12","-i",str(ROOT/"frames/f_%03d.png"),
         "-i",str(ROOT/"audio_sync.wav"),
         "-filter_complex","[0:v]minterpolate=fps=24:mi_mode=mci:mc_mode=aobmc:vsbmc=1[v];[1:a]loudnorm=I=-14:TP=-1:LRA=11[a]",
         "-map","[v]","-map","[a]","-t","3.0","-c:v","libx264","-pix_fmt","yuv420p","-crf","19",
         "-c:a","aac","-b:a","160k","-movflags","+faststart",str(out)])
# metriche pixel monitor
def metrics(path):
    im=np.asarray(Image.open(path).convert("RGB"),dtype=float)/255.0
    mx,mn=im.max(2),im.min(2); sat=np.where(mx>0,(mx-mn)/np.maximum(mx,1e-9),0).mean()
    lum=im.mean(2); grad=np.abs(np.diff(lum,axis=1)).mean()+np.abs(np.diff(lum,axis=0)).mean()  # stessa metrica monitor
    return {"sat":round(float(sat),4),"grad":round(float(grad),4),
            "contrast":round(float(lum.std()),4),"lum":round(float(lum.mean()),4)}
before=metrics(ROOT/"frames_before/f_000.png")
after=metrics(ROOT/"frames/f_019.png")   # picco ruggito 1.65s
frames=sorted((ROOT/"frames").glob("f_*.png"))
arrs=[np.asarray(Image.open(f).convert("RGB"),dtype=float) for f in frames]
diffs=[float(np.abs(arrs[i+1]-arrs[i]).mean()) for i in range(len(arrs)-1)]
frozen=sum(1 for d in diffs if d<0.05)
# prima/dopo + contact
b=Image.open(ROOT/"frames_before/f_000.png"); a=Image.open(ROOT/"frames/f_019.png")
sheet=Image.new("RGB",(b.width+a.width+12,b.height+44),(10,8,24)); d=ImageDraw.Draw(sheet)
d.text((8,10),"PRIMA parrucca dritta + corpi statici, niente audio",fill=(255,190,90))
d.text((b.width+20,10),"DOPO rig IK + criniera naturale + audio sync",fill=(120,255,170))
sheet.paste(b,(0,44)); sheet.paste(a,(b.width+12,44))
sheet.save(YF/"aion-agente1-rig-audio-mane-prima-dopo.png")
idx=[0,7,13,19,25,30,33,35]
th=[Image.open(frames[i]).resize((270,480)) for i in idx]
cs=Image.new("RGB",(270*4,480*2),(10,8,24))
for j,im in enumerate(th): cs.paste(im,((j%4)*270,(j//4)*480))
cs.save(YF/"aion-agente1-rig-audio-mane-contact.png")
# loudness misura + cue onset (energia finestre 50ms su wav sorgente)
r=subprocess.run(["ffmpeg","-i",str(out),"-af","loudnorm=print_format=json","-f","null","-"],
                 capture_output=True,text=True)
m=re.search(r'"input_i"\s*:\s*"(-?[\d.]+)"',r.stderr); lufs=float(m.group(1)) if m else None
m=re.search(r'"input_tp"\s*:\s*"(-?[\d.]+)"',r.stderr); tp=float(m.group(1)) if m else None
import wave
with wave.open(str(ROOT/"audio_sync.wav")) as w:
    raw=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float)/32768
    mono=raw.reshape(-1,2).mean(1); sr=w.getframerate()
def win_rms(t0,t1):
    s=mono[int(t0*sr):int(t1*sr)]; return round(float(np.sqrt((s**2).mean())),4)
cues={"inhale_0.90-1.30":win_rms(0.95,1.28),"roar_peak_1.55-1.75":win_rms(1.55,1.75),
      "roar_tail_1.90-2.05":win_rms(1.90,2.05),"chestbeat_2.08":win_rms(2.08,2.20),
      "chestbeat_2.34":win_rms(2.34,2.46),"stomp_2.58":win_rms(2.58,2.72),
      "quiet_0.20-0.60":win_rms(0.20,0.60)}
probe=json.loads(subprocess.check_output(["ffprobe","-v","quiet","-print_format","json",
    "-show_streams","-show_format",str(out)]))
gate={"benchmark":"Mecha Cat","benchmark_metrics":{"sat":0.337,"grad":0.0562,"contrast":0.155},
 "before_wig_static_noaudio":before,"after_rig_mane_audio":after,
 "pixel_gate_after":{"sat>=0.30":after["sat"]>=0.30,"grad>=0.025":after["grad"]>=0.025,
                     "contrast>=0.14":after["contrast"]>=0.14},
 "rig":"hips/spine/chest/neck gerarchici, IK analitica 2-ossa gambe+braccia (ginocchio avanti, gomito indietro), piedi piantati contatto, squash-stretch volume conservato, ombre contatto dinamiche, mani ai polsi IK",
 "mane":"criniera naturale: 3200 strand in ~162 ciocche raggruppate (clump len/colore/droop per ciocca), gravita' laterale, radice scura->punta oro, secondary-motion lag a molla; prima 1100 strand corti dritti uniformi",
 "audio":{"cues_rms":cues,"lufs_integrated":lufs,"true_peak":tp,
          "sync":"inhale 0.90, ruggito 1.35-2.05 picco 1.65 = mascella/anello frame f_019, chest-beat 2.08/2.34, stomp 2.58 = piede rivale a terra"},
 "motion_mean_diff":round(float(np.mean(diffs)),3),"frozen_frames":frozen,
 "native_frames":len(frames),"native":"540x960 12fps Godot 4.8 llvmpipe CPU",
 "output":"540x960 24fps minterpolate dichiarato + AAC stereo loudnorm -14 LUFS, 3.0s",
 "streams":[s["codec_type"] for s in probe["streams"]],
 "duration":round(float(probe["format"]["duration"]),3),
 "identity":"Aion sx 1 dente oro cravatta oro grigio-blu via ciano; rivale dx piu' grande solo occhio destro anatomico rosso, sinistro cicatrice chiusa; niente testo",
 "zero_spend":True,"merge":False}
gate["pixel_pass"]=all(gate["pixel_gate_after"].values())
gate["audio_pass"]=bool(lufs and -15.5<=lufs<=-12.5 and cues["roar_peak_1.55-1.75"]>3*cues["quiet_0.20-0.60"])
gate["semantic_verdict"]=("FAIL film-3D onesto (monitor): rig/audio/criniera veri e misurati, "
  "ma mesh sculpt-blob, giunti a segmenti visibili, mani grandi, fondo arena semplificato; "
  "prossimo sculpt topologia pulita GLB + skinning vero + hero Wan/LTX o GPU PC")
(YF/"aion-agente1-rig-audio-mane-gate.json").write_text(json.dumps(gate,indent=1,ensure_ascii=False))
print(json.dumps(gate,indent=1,ensure_ascii=False))
