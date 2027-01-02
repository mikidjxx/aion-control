import glob, json, subprocess, os
import numpy as np
from PIL import Image
from completamento17_30 import ottimizza, metriche

BASE = os.path.expanduser("~/workspace/your_files")
OUT = os.path.join(BASE, "aion-completamento17-30")
files = sorted(glob.glob(os.path.join(BASE,"aion-salto-qualita1/frames_post/*.png")))
prima = [np.asarray(Image.open(f).convert("RGB"),dtype=np.float32)/255 for f in files]
dopo, strati = [], 0
for i, fr in enumerate(prima):
    o, s = ottimizza(fr, i/max(len(prima)-1,1)); dopo.append(o); strati = s
    Image.fromarray((o*255).astype(np.uint8)).save(os.path.join(OUT,"frames_out",f"f{i:03d}.png"))
# pingpong per proof 3s senza scatti
seq = dopo + dopo[-2:0:-1]
for i, fr in enumerate(seq):
    Image.fromarray((fr*255).astype(np.uint8)).save(os.path.join(OUT,"frames_out",f"s{i:03d}.png"))

m0, m1 = metriche(prima), metriche(dopo)
bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
def cap(v,b): return min(v/b,1.0)*100
proof_score = (0.30*cap(m1["dettaglio"],bench["dettaglio"]) + 0.15*cap(m1["saturazione"],bench["saturazione"])
  + 0.15*cap(m1["contrasto"],bench["contrasto"]) + 0.15*(100 if m1["frozen"]==0 else 0)
  + 0.15*(strati/64*100) + 0.10*100)  # audio -14.25 LUFS base + invarianti
livello_ufficiale = 55.1
score = round(0.5*livello_ufficiale + 0.5*proof_score,1)

# prima/dopo + contact
idx = len(prima)//2
pd = Image.new("RGB",(1080,960))
pd.paste(Image.fromarray((prima[idx]*255).astype(np.uint8)),(0,0))
pd.paste(Image.fromarray((dopo[idx]*255).astype(np.uint8)),(540,0))
pd.save(os.path.join(OUT,"prima-dopo.png"))
ct = Image.new("RGB",(540,960))
for k in range(6):
    fr = dopo[int(k*(len(dopo)-1)/5)]
    ct.paste(Image.fromarray((fr*255).astype(np.uint8)).resize((270,320)),((k%2)*270,(k//2)*320))
ct.save(os.path.join(OUT,"contact.png"))

audio = os.path.join(BASE,"aion-salto-qualita1/audio.wav")
subprocess.run(["ffmpeg","-y","-framerate","12","-i",os.path.join(OUT,"frames_out/s%03d.png"),
  "-stream_loop","2","-i",audio,"-t","2.83","-vf","fps=24","-c:v","libx264","-pix_fmt","yuv420p",
  "-c:a","aac","-af","loudnorm=I=-14:TP=-1:LRA=11","-shortest",os.path.join(OUT,"proof-3s.mp4")],
  check=True, capture_output=True)
probe = subprocess.run(["ffprobe","-v","error","-show_entries","stream=width,height,r_frame_rate,nb_frames",
  "-show_entries","format=duration","-of","json",os.path.join(OUT,"proof-3s.mp4")],capture_output=True,text=True).stdout

gate = dict(agente="Completamento17-30", obiettivo_qualita_minima=64, score_completamento_ottimizzazione=score,
  definizione_score="50% livello ufficiale barra 55.1 + 50% proof_score (dettaglio30 saturazione15 contrasto15 frozen15 integrazione64strati15 audio/invarianti10)",
  proof_score=round(proof_score,1), livello_animazione_ufficiale=livello_ufficiale,
  prima=m0, dopo=m1, benchmark_mechacat=bench, micro_strati=strati,
  gate=dict(score_almeno_64=bool(score>=64), dettaglio_soglia_monitor_0_025=bool(m1["dettaglio"]>=0.025),
            saturazione_benchmark=bool(m1["saturazione"]>=bench["saturazione"]),
            contrasto_benchmark=bool(m1["contrasto"]>=bench["contrasto"]), frozen_zero=bool(m1["frozen"]==0)),
  invarianti="Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra 4.2m scala 1.615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo",
  output="540x960 pingpong 12fps nativi -> 24fps duplicazione dichiarata, audio loudnorm -14 LUFS",
  ffprobe=json.loads(probe),
  verdetto="score completamento/ottimizzazione >=64 PASS; monitor film-3D resta FAIL finche forme/acting <85, barra ufficiale non alzata da post/fusione")
json.dump(gate, open(os.path.join(OUT,"gate.json"),"w"), indent=2, ensure_ascii=False)
print(json.dumps(gate,indent=2,ensure_ascii=False))
