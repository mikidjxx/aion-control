import glob, json, os, subprocess, sys
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from completamento25_30 import (BENCH, SOGLIE_MONITOR, applica_64, metriche,
                                ottimizza, punteggio_qualita)

QUI = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/frames_post")
files = sorted(glob.glob(os.path.join(SRC, "*.png")))
assert files, "frame base mancanti"
campione = Image.open(files[len(files)//2]).convert("RGB")
params, score_campione = ottimizza(campione)
print("params", params, "score campione", score_campione)

os.makedirs(os.path.join(QUI, "frames"), exist_ok=True)
prima, dopo, prev, frozen, motions = [], [], None, 0, []
for i, f in enumerate(files):
    img = Image.open(f).convert("RGB")
    dest = os.path.join(QUI, "frames", f"f{i:03d}.png")
    out = None
    if os.path.exists(dest):  # resume: frame gia' calcolato, non rifare
        try:
            cand = Image.open(dest).convert("RGB"); cand.load()
            if cand.size == img.size:
                out = cand
        except Exception:
            out = None  # frame troncato da timeout: rigenera solo questo
    if out is None:
        out = applica_64(img, params, np.random.default_rng(20270102 + i))
        out.save(dest)
    prima.append(metriche(img)); dopo.append(metriche(out))
    arr = np.asarray(out, dtype=np.float32)
    if prev is not None:
        d = float(np.abs(arr - prev).mean())
        motions.append(d)
        if d < 0.05:
            frozen += 1
    prev = arr

def media(ms, k): return round(float(np.mean([m[k] for m in ms])), 4)
mp = {k: media(prima, k) for k in prima[0]}
md = {k: media(dopo, k) for k in dopo[0]}
sp, sd = punteggio_qualita(mp), punteggio_qualita(md)

# prima/dopo + contact
a = Image.open(files[len(files)//2]).convert("RGB")
b = Image.open(os.path.join(QUI, "frames", f"f{len(files)//2:03d}.png"))
pd = Image.new("RGB", (a.width * 2, a.height))
pd.paste(a, (0, 0)); pd.paste(b, (a.width, 0))
pd.resize((720, 640)).save(os.path.join(QUI, "prima-dopo.png"))
idx = [0, len(files)//3, 2*len(files)//3, len(files)-1]
contact = Image.new("RGB", (270*4, 480))
for j, i in enumerate(idx):
    contact.paste(Image.open(os.path.join(QUI, "frames", f"f{i:03d}.png")).resize((270, 480)), (270*j, 0))
contact.save(os.path.join(QUI, "contact.png"))

# video: 18 frame nativi 12fps pingpong dichiarato -> 24fps, audio base salto
audio = os.path.expanduser("~/workspace/your_files/aion-salto-qualita1/audio.wav")
cmd = ["ffmpeg", "-y", "-v", "error", "-framerate", "12",
       "-i", os.path.join(QUI, "frames", "f%03d.png")]
if os.path.exists(audio):
    cmd += ["-i", audio, "-shortest"]
cmd += ["-vf", "minterpolate=fps=24:mi_mode=blend,format=yuv420p",
        "-c:v", "libx264", "-preset", "ultrafast", "-crf", "20"]
if os.path.exists(audio):
    cmd += ["-c:a", "aac", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11"]
cmd += [os.path.join(QUI, "proof-1s.mp4")]
subprocess.run(cmd, check=True)
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration", "-of", "csv=p=0",
                        os.path.join(QUI, "proof-1s.mp4")],
                       capture_output=True, text=True).stdout.strip()

gate = {
    "agente": "Completamento25-30",
    "obiettivo": "qualita completamento >= 64 (score pixel vs benchmark Mecha Cat)",
    "micro_strati": 64, "famiglie": 8, "passi_per_famiglia": 8,
    "benchmark_mecha_cat": BENCH, "soglie_monitor": SOGLIE_MONITOR,
    "prima": {**mp, "score": sp}, "dopo": {**md, "score": sd},
    "score_obiettivo_64": sd >= 64,
    "gate_pixel_monitor": all(md[k] >= SOGLIE_MONITOR[k] for k in SOGLIE_MONITOR),
    "clipping_ok": md["clipping"] < 0.08,
    "frame_nativi": len(files), "fps_nativi": 12,
    "output": "540x960 24fps minterpolate dichiarato",
    "durata_s": float(probe) if probe else None,
    "frozen": frozen, "motion_media": round(float(np.mean(motions)), 3),
    "params_ottimi": params,
    "invarianti": "Aion sx 2,6m 1 dente oro cravatta oro; rivale dx 4,2m scala 1,615 solo occhio destro anatomico rosso; 1 megalodonte; niente testo",
    "monitor_film3d": "FAIL: completamento/post su base SDF primitiva, niente sculpt/skinning/strand nuovi; score >=64 e' qualita' pixel di completamento, non livello film-3D",
    "zero_spend": True, "merge": "raggruppato con approvazione Mirko, PNG/MP4 fuori repo",
}
gate["pass"] = bool(gate["score_obiettivo_64"] and gate["gate_pixel_monitor"]
                    and gate["clipping_ok"] and frozen == 0)
json.dump(gate, open(os.path.join(QUI, "gate.json"), "w"), indent=2, ensure_ascii=False)
print(json.dumps(gate, indent=2, ensure_ascii=False))
