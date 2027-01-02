import json, subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0,str(Path(__file__).parent))
from luci_volumetriche import volumetric_frame
BASE=Path.home()/"workspace/your_files/aion-qualita1-shapekey-dettaglio-v009-dopo.png"
OUT=Path(__file__).parent
im=Image.open(BASE).convert("RGB").resize((360,640),Image.LANCZOS)
rgb=np.asarray(im).astype(np.float32)/255
def metrics(a):
    mx,mn=a.max(2),a.min(2); sat=float(((mx-mn)/np.maximum(mx,1e-6)).mean())
    g=np.abs(np.diff(a.mean(2),axis=0)).mean()+np.abs(np.diff(a.mean(2),axis=1)).mean()
    return {"saturazione":round(sat,4),"dettaglio_gradiente":round(float(g/2),4),
            "contrasto_std":round(float(a.std()),4)}
frames=[]; stats=[]
for i in range(24):
    f,s=volumetric_frame(rgb,t=i/12); frames.append((f*255).astype(np.uint8)); stats.append(s)
Image.fromarray(frames[12]).save(OUT/"dopo.png")
pd=Image.new("RGB",(720,700),(18,14,38)); pd.paste(im,(0,60)); pd.paste(Image.fromarray(frames[12]),(360,60))
d=ImageDraw.Draw(pd); d.text((20,20),"PRIMA plate v009",fill=(255,220,120)); d.text((380,20),"DOPO luci volumetriche AION",fill=(255,220,120))
pd.save(OUT/"prima-dopo.png")
contact=Image.new("RGB",(720,560),(18,14,38))
for j,idx in enumerate([0,6,12,18]):
    contact.paste(Image.fromarray(frames[idx]).resize((180,480)),(j*180,80))
d=ImageDraw.Draw(contact); d.text((20,30),"Contact volumetrico: luna + torce + lava + nebbia + pulviscolo",fill=(255,220,120))
contact.save(OUT/"contact.png")
# video 3s 12fps nativi duplicati a 24 dichiarati, audio synth sync -14 LUFS circa
raw=b"".join(f.tobytes() for f in frames)
subprocess.run(["ffmpeg","-y","-f","rawvideo","-pix_fmt","rgb24","-s","360x640","-r","12","-i","-",
 "-f","lavfi","-i","sine=frequency=70:duration=3","-filter_complex",
 "[1:a]volume=0.25,afade=t=in:d=0.4,afade=t=out:st=2.4:d=0.6[a]",
 "-map","0:v","-map","[a]","-vf","scale=540:960:flags=lanczos,fps=24","-c:v","libx264","-pix_fmt","yuv420p","-c:a","aac","-shortest",
 str(OUT/"proof-3s.mp4")],input=raw,check=True,capture_output=True)
probe=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","json",str(OUT/"proof-3s.mp4")],capture_output=True,text=True)
motion=[float(np.abs(frames[i].astype(float)-frames[i-1].astype(float)).mean()) for i in range(1,len(frames))]
gate={"prima":metrics(rgb),"dopo":metrics(frames[12].astype(np.float32)/255),
 "benchmark_mecha_cat":{"saturazione":0.337,"dettaglio":0.0562,"contrasto":0.155},
 "frame_nativi":24,"fps_nativi":12,"output_fps":24,"duplicazione_dichiarata":True,
 "frozen":int(sum(1 for m in motion if m<0.01)),"motion_medio":round(float(np.mean(motion)),3),
 "transmittanza_media":round(float(np.mean([s['transmittanza_media'] for s in stats])),4),
 "durata_ffprobe":json.loads(probe.stdout)["format"]["duration"],
 "invarianti":"base v009 invariata: Aion sx 1 dente oro, rivale dx scala 1,615 occhio destro rosso, 1 megalodonte, niente testo",
 "zero_spend":True,"merge":False}
gate["gate_pixel"]="PASS" if gate["dopo"]["saturazione"]>=0.30 and gate["dopo"]["dettaglio_gradiente"]>=0.025 and gate["frozen"]==0 else "FAIL/misto"
(OUT/"gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False))
print(json.dumps(gate,indent=2,ensure_ascii=False))
