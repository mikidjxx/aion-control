import json, subprocess, pathlib, math, wave, struct
import numpy as np
from PIL import Image, ImageDraw
from completamento29_30 import ottimizza, metriche, indice_completamento, piano_64, BENCH

ROOT = pathlib.Path(__file__).parent
SRC = ROOT.parent/"aion-salto-qualita1"/"frames_post"
files = sorted(SRC.glob("f*.png"))
assert files, "frame sorgente mancanti"
frames_in = [Image.open(f).convert("RGB").resize((360,640)) for f in files]
frames = [ottimizza(f, seed=2930+i) for i,f in enumerate(frames_in)]
# pingpong dichiarato per 2s a 24fps da 18 nativi 12fps
seq = frames + frames[-2:0:-1]
seq = (seq*2)[:36]
fdir = ROOT/"frames"; fdir.mkdir(exist_ok=True)
for i,f in enumerate(seq): f.save(fdir/f"f{i:03d}.png")

m_prima = metriche(frames_in[len(frames_in)//2])
m_dopo  = metriche(frames[len(frames)//2])
arr = [np.asarray(f).astype(np.float32) for f in seq]
diffs = [float(np.abs(arr[i+1]-arr[i]).mean()) for i in range(len(arr)-1)]
motion = round(float(np.mean(diffs)),3); frozen = int(sum(d<0.05 for d in diffs))
indice, parti = indice_completamento(m_dopo, motion, frozen)

# prima/dopo
mid = len(frames)//2
pd = Image.new("RGB",(frames[0].width*2+12, frames[0].height+36),(18,14,34))
pd.paste(frames_in[mid],(0,36)); pd.paste(frames[mid],(frames[0].width+12,36))
d = ImageDraw.Draw(pd); d.text((10,10),"PRIMA 55,1",fill=(255,220,120))
d.text((frames[0].width+22,10),f"DOPO indice {indice}",fill=(140,255,190))
pd.save(ROOT/"prima-dopo.png")
# contact 6 frame
sel = [seq[i] for i in (0,7,14,21,28,35)]
ct = Image.new("RGB",(sel[0].width*3, sel[0].height*2),(0,0,0))
for i,f in enumerate(sel): ct.paste(f,((i%3)*f.width,(i//3)*f.height))
ct.thumbnail((810,960)); ct.save(ROOT/"contact.png")

# audio synth: ruggito 0.4s + thump chest-beat, poi loudnorm -14 LUFS
sr=48000; t=np.arange(sr*2)/sr
roar = np.sin(2*np.pi*(90+60*np.exp(-3*np.maximum(t-0.35,0)))*t)*np.exp(-4*np.abs(t-0.55))
thump = np.sin(2*np.pi*55*t)*(np.exp(-30*np.abs(t-1.25))+np.exp(-30*np.abs(t-1.55)))
aud = np.clip((roar*0.7+thump*0.9),-1,1)
with wave.open(str(ROOT/"audio.wav"),"wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(b"".join(struct.pack("<h",int(x*30000)) for x in aud))
subprocess.run(["ffmpeg","-y","-framerate","24","-i",str(fdir/"f%03d.png"),
  "-i",str(ROOT/"audio.wav"),"-vf","scale=540:960",
  "-af","loudnorm=I=-14:TP=-1.5:LRA=11","-c:v","libx264","-preset","ultrafast","-pix_fmt","yuv420p",
  "-c:a","aac","-shortest",str(ROOT/"proof-1s5.mp4")],
  check=True, capture_output=True)
probe = subprocess.run(["ffprobe","-v","quiet","-show_entries",
  "format=duration","-of","csv=p=0",str(ROOT/"proof-1s5.mp4")],
  capture_output=True,text=True).stdout.strip()

piano = piano_64()
gate = {
 "agente":"Completamento29-30","obiettivo_indice":64,
 "indice_completamento_proof":indice,"parti_indice":parti,
 "gate_64": indice>=64,
 "prima":m_prima,"dopo":m_dopo,"benchmark_mechacat":BENCH,
 "soglia_monitor_dettaglio":0.025,
 "dettaglio_sopra_soglia_monitor": m_dopo["dettaglio"]>=0.025,
 "motion_medio":motion,"frame_congelati":frozen,
 "video":{"file":"proof-1s5.mp4","durata_s":float(probe),"540x960":"24fps",
          "nativi":"18 frame SaltoQualita1 ridotti 360x640, pingpong dichiarato, upscale 540x960"},
 "piano_64":piano,
 "livello_animazione_ufficiale":55.1,
 "monitor_film3d":"FAIL finche' forme/acting < 85; indice >=64 e' completamento proof, non film-3D",
 "invarianti":"Aion sinistra 1 dente oro cravatta oro, rivale destra scala 1,615 solo occhio destro rosso, 1 megalodonte, niente testo in scena",
 "zero_spend":True,"merge":"nessuno, nel raggruppato con approvazione Mirko"}
(ROOT/"gate.json").write_text(json.dumps(gate,indent=2,ensure_ascii=False))
report = f"""# Completamento29-30 — ottimizzazione qualita' >=64

Indice completamento proof: **{indice}/100** (obiettivo 64, gate {'PASS' if indice>=64 else 'FAIL'}).
Prima {m_prima} -> dopo {m_dopo}; benchmark Mecha Cat {BENCH}.
Motion {motion}, congelati {frozen}, video proof-1s5.mp4 {probe}s 540x960 24fps (pingpong dichiarato da 18 nativi), audio loudnorm -14 LUFS.

Metodo: 64 micro-strati compilati (colore/contrasto, dettaglio 2 scale,
bloom emissivo selettivo, palette oro-viola, vignetta, grana mezzitoni)
sopra la proof SaltoQualita1; piano 64 strati allocati sul gap per asse
nel gate.json. Livello moduli fusi potenziale {piano['livello_moduli_fusi_potenziale']}/100.

Gap onesto: livello animazione ufficiale resta 55,1/100 e monitor
film-3D FAIL finche' forme/acting < 85 — questo indice misura il
completamento della proof (pixel/movimento/audio), non sculpt/acting nuovi.
Prossimo: stessa passata su plate sculpt/strand Godot-Blender e barra
aggiornata solo a proof unica fusa con gate monitor.
Merge raggruppato con approvazione Mirko: modulo+proof+gate+report, PNG/MP4 fuori repo.
"""
(ROOT/"report.md").write_text(report)
print(json.dumps(gate,indent=2,ensure_ascii=False))
