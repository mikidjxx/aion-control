import json, os, subprocess
import numpy as np
from PIL import Image
from completamento18_30 import applica_64, metriche, ottimizza, punteggio, BENCH

SRC = os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/frames_post")
OUT = os.path.dirname(os.path.abspath(__file__))
files = sorted(f for f in os.listdir(SRC) if f.endswith(".png"))
frames = [np.asarray(Image.open(os.path.join(SRC,f)).convert("RGB").resize((270,480)),dtype=np.float64)/255 for f in files]  # meta' risoluzione, VM contesa
print("frame", len(frames), frames[0].shape)
campione = [frames[len(frames)//2], frames[-1]]
params, score, med, provati = ottimizza(campione)
print("params", params, "score", score, "provati", provati)
os.makedirs(os.path.join(OUT,"frames"), exist_ok=True)
prima = [metriche(f) for f in frames]
dopo_frames, dopo = [], []
for i,f in enumerate(frames):
    d = applica_64(f, params); dopo_frames.append(d); dopo.append(metriche(d))
    Image.fromarray((d*255).astype(np.uint8)).save(os.path.join(OUT,"frames",f"f{i:03d}.png"))
def mediana(ms): return {k: round(float(np.median([m[k] for m in ms])),4) for k in ms[0]}
mp, md = mediana(prima), mediana(dopo)
motion = float(np.mean([np.abs(dopo_frames[i+1]-dopo_frames[i]).mean()*255 for i in range(len(dopo_frames)-1)]))
frozen = int(sum(1 for i in range(len(dopo_frames)-1) if np.abs(dopo_frames[i+1]-dopo_frames[i]).mean()<1e-4))
# prima/dopo frame picco (meta')
i = len(frames)//2
pd = Image.new("RGB",(frames[0].shape[1]*2, frames[0].shape[0]))
pd.paste(Image.fromarray((frames[i]*255).astype(np.uint8)),(0,0))
pd.paste(Image.fromarray((dopo_frames[i]*255).astype(np.uint8)),(frames[0].shape[1],0))
pd.save(os.path.join(OUT,"prima-dopo.png"))
# contact 6 frame dopo
sel = [dopo_frames[j] for j in np.linspace(0,len(dopo_frames)-1,6).astype(int)]
w,h = frames[0].shape[1]//2, frames[0].shape[0]//2
ct = Image.new("RGB",(w*3,h*2))
for j,s in enumerate(sel):
    ct.paste(Image.fromarray((s*255).astype(np.uint8)).resize((w,h)),((j%3)*w,(j//3)*h))
ct.save(os.path.join(OUT,"contact.png"))
# video 12 nativi -> 24 duplicazione dichiarata, audio originale proof
subprocess.run(["ffmpeg","-y","-framerate","12","-i",os.path.join(OUT,"frames","f%03d.png"),
 "-i",os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/proof-1s.mp4"),
 "-map","0:v","-map","1:a","-vf","fps=24,scale=540:960:flags=lanczos","-c:v","libx264","-pix_fmt","yuv420p",
 "-c:a","aac","-shortest",os.path.join(OUT,"proof-1s.mp4")],check=True,capture_output=True)
probe = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration",
 "-of","csv=p=0",os.path.join(OUT,"proof-1s.mp4")],capture_output=True,text=True).stdout.strip()
gate = {
 "agente":"Completamento18-30",
 "obiettivo":"ottimizzazione completamento verso qualita 64 (da 55.1/100)",
 "metodo":"ottimizzatore deterministico parametri + finishing 64 micro-strati (8 famiglie x 8 passi) su proof SaltoQualita1",
 "combinazioni_provate":provati,"parametri_scelti":params,
 "frame_nativi":len(frames),"output":"270x480 lavorati (VM contesa load>30) upscale 540x960 24fps duplicazione dichiarati, audio originale, metriche a 270x480",
 "prima_mediana":mp,"dopo_mediana":md,"benchmark_mechacat":BENCH,
 "score_pixel_prima":punteggio(mp),"score_pixel_dopo":punteggio(md),
 "motion_medio":round(motion,3),"frame_congelati":frozen,"durata_s":probe,
 "gate_pixel":{"saturazione":md["saturazione"]>=BENCH["saturazione"],
   "dettaglio_soglia_monitor":md["dettaglio"]>=0.025,
   "dettaglio_benchmark_pieno":md["dettaglio"]>=BENCH["dettaglio"],
   "contrasto":md["contrasto"]>=BENCH["contrasto"],
   "clipping_sotto_8pct":md["clipping"]<0.08,"frozen_zero":frozen==0},
 "livello_animazione":"55.1/100 invariato semanticamente: finishing alza pixel, non sculpt/acting; target 64 richiede fusione moduli (vedi report)",
 "invarianti":"Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra 4.2m scala 1.615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo in scena",
 "zero_spend":True,"merge":False}
json.dump(gate,open(os.path.join(OUT,"gate.json"),"w"),indent=2,ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
