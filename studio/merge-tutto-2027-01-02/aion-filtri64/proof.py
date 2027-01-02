#!/usr/bin/env python3
import sys, json, time, subprocess
sys.path.insert(0, "/home/hatch/workspace/your_files/aion-filtri64")
sys.path.insert(0, "/home/hatch/workspace/aion-tool-install/vendor")
import numpy as np, cv2
from PIL import Image, ImageDraw
from filtri64 import applica_64, applica_7, metriche, hue_shift_medio

BASE = "/home/hatch/workspace/your_files"
OUT = f"{BASE}/aion-filtri64"
frame = Image.open(f"{BASE}/aion-agente1-v008-mechacat/frames/beauty_014.png").convert("RGB")
prima = np.array(frame)

t0 = time.time(); dopo7, deltas7 = applica_7(prima); t7 = time.time() - t0
t0 = time.time(); dopo64, registro = applica_64(prima); t64 = time.time() - t0

m0, m7, m64 = metriche(prima), metriche(dopo7), metriche(dopo64)
d64 = [r["delta_medio_lsb"] for r in registro]

# contact 3 pannelli prima / 7 strati / 64 strati
w, h = frame.size
contact = Image.new("RGB", (w * 3 + 24, h + 44), (18, 16, 34))
for i, arr in enumerate([prima, dopo7, dopo64]):
    contact.paste(Image.fromarray(arr), (i * (w + 12), 44))
d = ImageDraw.Draw(contact)
d.text((10, 12), "PRIMA arena v008", fill=(255, 220, 120))
d.text((w + 22, 12), "7 STRATI grossolani", fill=(255, 170, 140))
d.text((2 * w + 34, 12), "64 MICRO-STRATI", fill=(140, 255, 190))
contact.save(f"{OUT}/prima-7-64-strati.png")
Image.fromarray(dopo64).save(f"{OUT}/dopo-64-strati.png")

# video: applica 64 strati ai frame veri v008, coerenza temporale
cap = cv2.VideoCapture(f"{BASE}/aion-agente1-v008-mechacat-3s.mp4")
frames = []
while True:
    ok, fr = cap.read()
    if not ok:
        break
    frames.append(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB))
cap.release()
frames = frames[::4][:12]  # campione leggero CPU (VM contesa)
print(f"frame video da correggere: {len(frames)}", flush=True)
t0 = time.time()
corretti = [applica_64(f)[0] for f in frames]
t_video = time.time() - t0
diffs = [float(np.abs(cv2.cvtColor(corretti[i], cv2.COLOR_RGB2GRAY).astype(np.float32)
                      - cv2.cvtColor(corretti[i - 1], cv2.COLOR_RGB2GRAY).astype(np.float32)).mean())
         for i in range(1, len(corretti))]
video_out = f"{OUT}/aion-filtri64-2s.mp4"
vh, vw = corretti[0].shape[:2]
proc = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
                         "-s", f"{vw}x{vh}", "-r", "12", "-i", "-", "-c:v", "libx264",
                         "-pix_fmt", "yuv420p", "-crf", "18", video_out], stdin=subprocess.PIPE)
for f in corretti:
    proc.stdin.write(f.tobytes())
proc.stdin.close(); proc.wait()

gate = {
    "idea": "Mirko: filtri 64 strati non 7, micro-passi = precisione",
    "strati_64": len(registro),
    "gruppi": "8 gruppi x 8 strati (wb/curva/vibrance bande/split zone/dettaglio multiscala/denoise-bloom-vignetta/rolloff-ombre/polish)",
    "delta_strato_lsb": {"media_64": round(float(np.mean(d64)), 3), "max_64": round(float(np.max(d64)), 3),
                         "media_7": round(float(np.mean(deltas7)), 3), "max_7": round(float(np.max(deltas7)), 3)},
    "prima": m0, "dopo_7_strati": m7, "dopo_64_strati": m64,
    "hue_shift_gradi": {"7_strati": hue_shift_medio(prima, dopo7), "64_strati": hue_shift_medio(prima, dopo64)},
    "tempo_frame_s": {"7_strati": round(t7, 3), "64_strati": round(t64, 3)},
    "video": {"frame_corretti": len(corretti), "risoluzione": f"{vw}x{vh}", "fps": 12,
              "diff_media": round(float(np.mean(diffs)), 3) if diffs else 0,
              "frozen": int(sum(1 for x in diffs if x < 0.05)),
              "tempo_totale_s": round(t_video, 1)},
    "zero_spend": True,
    "merge": "NO, in attesa approvazione Mirko (regola ogni 3 tool)",
}
gate["pass"] = bool(
    len(registro) == 64
    and np.max(d64) < np.max(deltas7)                      # ogni micro-strato piu' fine del passo grosso
    and m64["dettaglio_gradiente"] > m0["dettaglio_gradiente"]
    and m64["dettaglio_gradiente"] >= m7["dettaglio_gradiente"] * 0.95
    and m64["clipping_alte_pct"] < m0["clipping_alte_pct"]
    and m64["clipping_alte_pct"] < m7["clipping_alte_pct"]
    and m64["clipping_alte_pct"] <= 8.0                    # soglia supervisore
    and gate["hue_shift_gradi"]["64_strati"] <= gate["hue_shift_gradi"]["7_strati"]
    and gate["video"]["frozen"] == 0 and len(corretti) > 10)
json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=1, ensure_ascii=False)
json.dump(registro, open(f"{OUT}/registro-64-strati.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))
