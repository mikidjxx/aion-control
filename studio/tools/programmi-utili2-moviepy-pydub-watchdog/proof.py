import os, sys, json, math, wave, struct, threading, time
os.environ["FFMPEG_BINARY"]="ffmpeg"
sys.path.insert(0, os.path.expanduser("~/workspace/aion-programmi-utili2/vendor"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from programmi_utili2 import REGISTRO, mix_audio_cue, watch_import_once
OUT=os.path.dirname(os.path.abspath(__file__)); W,H=270,480

def beat(i):
    im=Image.new("RGB",(W,H),(38,22,74)); d=ImageDraw.Draw(im)
    d.polygon([(70,300),(135,120),(200,300)],fill=(74,44,52))
    d.polygon([(122,165),(135,120),(148,165),(140,205),(132,180)],fill=(255,120,30))
    d.rectangle([0,300,W,360],fill=(30,160,170))          # fossato
    d.polygon([(105,340),(125,318),(140,340)],fill=(20,60,90)) # pinna 1 megalodonte
    d.ellipse([15,330,255,455],fill=(52,40,44),outline=(255,180,40),width=3)
    ax=55+(18 if i==1 else 0); rx=185-(10 if i==2 else 0)
    d.ellipse([ax-34,235,ax+34,305],fill=(245,175,35))    # criniera oro
    d.ellipse([ax-22,248,ax+22,300],fill=(70,130,150))    # testa squalo
    d.rectangle([ax-18,300,ax+18,385],fill=(18,18,28))     # smoking
    d.polygon([(ax-6,305),(ax+6,305),(ax,345)],fill=(245,190,40))
    d.ellipse([ax+8,282,ax+15,290],fill=(255,210,60))     # 1 dente oro
    if i==1:
        for r in (38,52,66): d.ellipse([ax-r,225-r//2,ax+r,320+r//2],outline=(255,200,60),width=3)
    d.ellipse([rx-42,205,rx+42,300],fill=(70,48,36))       # rivale
    d.ellipse([rx-30,295,rx+30,400],fill=(92,64,44))
    d.ellipse([rx+8,240,rx+20,252],fill=(255,40,40))       # solo occhio destro rosso
    d.line([rx-22,238,rx-8,250],fill=(30,20,18),width=4)   # sinistro cicatrice
    return im

frames=[beat(i) for i in range(3)]
for i,f in enumerate(frames): f.save(f"{OUT}/beat{i}.png")
# audio synth originale: base + cue ruggito
def wav(path,fn,dur=3.0,sr=22050):
    with wave.open(path,"wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
        w.writeframes(b"".join(struct.pack("<h",int(30000*fn(t/sr))) for t in range(int(dur*sr))))
wav(f"{OUT}/base.wav",lambda t:0.18*math.sin(2*math.pi*90*t)*(1+0.3*math.sin(2*math.pi*2*t)))
wav(f"{OUT}/cue.wav",lambda t:0.7*math.sin(2*math.pi*(180-90*t)*t)*math.exp(-2.2*t),1.2)
audio=mix_audio_cue(f"{OUT}/base.wav",f"{OUT}/cue.wav",f"{OUT}/mix.wav",cue_ms=1000)
# MoviePy montaggio sequenziale 3 beat + audio
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips
clips=[ImageClip(f"{OUT}/beat{i}.png").with_duration(1.0) for i in range(3)]
final=concatenate_videoclips(clips,method="compose").with_audio(AudioFileClip(f"{OUT}/mix.wav"))
final.write_videofile(f"{OUT}/proof-montaggio-3s.mp4",fps=12,codec="libx264",audio_codec="aac",logger=None)
dur=final.duration; final.close()
# watchdog auto-import
inbox=f"{OUT}/inbox"; os.makedirs(inbox,exist_ok=True)
for f in os.listdir(inbox): os.remove(os.path.join(inbox,f))
def drop():
    time.sleep(0.4); open(f"{inbox}/clip-nuova.mp4","wb").write(b"fake")
threading.Thread(target=drop).start()
found=watch_import_once(inbox,timeout_s=5)
# prima/dopo
sheet=Image.new("RGB",(W*2+18,H+44),(16,14,34)); d=ImageDraw.Draw(sheet)
sheet.paste(frames[0],(6,38))
for i,f in enumerate(frames): sheet.paste(f.resize((W//3,H//3)),(W+12+i*(W//3),38))
# waveform dopo
import wave as wv
with wv.open(f"{OUT}/mix.wav") as w:
    raw=np.frombuffer(w.readframes(w.getnframes()),dtype=np.int16).astype(float)/32768
for x in range(260):
    seg=raw[x*len(raw)//260:(x+1)*len(raw)//260]; a=float(np.max(np.abs(seg))) if len(seg) else 0
    d.line([W+12+x,250-a*55,W+12+x,250+a*55],fill=(255,200,60))
d.text((8,10),"PRIMA: 1 beat statico",fill=(255,255,255))
d.text((W+14,10),"DOPO: MoviePy 3 beat + pydub audio + watchdog import",fill=(255,220,120))
d.text((W+14,330),f"watchdog rilevato: {os.path.basename(found[0]) if found else 'NO'}",fill=(160,255,190))
d.text((W+14,360),f"audio peak {audio['peak_dbfs']} dBFS  durata {dur:.1f}s 12fps",fill=(255,255,255))
sheet.save(f"{OUT}/prima-dopo.png")
gate={"programmi":REGISTRO,"moviepy_durata_s":dur,"audio":audio,
 "watchdog_rilevato":[os.path.basename(f) for f in found],
 "licenze_ok":all(r["licenza"] in ("MIT","Apache-2.0") for r in REGISTRO),
 "zero_spend":True,"niente_carta":True}
gate["PASS"]=bool(dur==3.0 and found and gate["licenze_ok"] and audio["peak_dbfs"]<0)
json.dump(gate,open(f"{OUT}/gate.json","w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
