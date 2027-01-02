#!/usr/bin/env python3
import sys, json, subprocess
sys.path.insert(0, "/home/hatch/workspace/your_files/aion-tool-filtri")
sys.path.insert(0, "/home/hatch/workspace/aion-tool-install/vendor")
import numpy as np, cv2
from PIL import Image, ImageDraw
from filtri import correzione_opencv, enhance_pillow, genera_lut_cube, applica_video_ffmpeg, metriche, PRESET_FFMPEG

BASE = "/home/hatch/workspace/your_files"
OUT = f"{BASE}/aion-tool-filtri"
frame = Image.open(f"{BASE}/aion-agente1-v008-mechacat/frames/beauty_014.png").convert("RGB")
prima = np.array(frame)

# Tool2 OpenCV + Tool3 Pillow
dopo_cv = correzione_opencv(prima)
dopo = np.array(enhance_pillow(Image.fromarray(dopo_cv)))

# Tool3 LUT cube + Tool1 FFmpeg video (preset + LUT)
lut = genera_lut_cube(f"{OUT}/aion-film-look.cube")
video_in = f"{BASE}/aion-agente1-v008-mechacat-3s.mp4"
video_out = f"{OUT}/aion-filtri-correzione-2s.mp4"
applica_video_ffmpeg(video_in, video_out, preset="aion_film", lut_cube=lut)

# contact prima/dopo con etichette
w, h = frame.size
contact = Image.new("RGB", (w * 2 + 12, h + 44), (18, 16, 34))
contact.paste(Image.fromarray(prima), (0, 44)); contact.paste(Image.fromarray(dopo), (w + 12, 44))
d = ImageDraw.Draw(contact)
d.text((10, 12), "PRIMA arena v008", fill=(255, 220, 120))
d.text((w + 22, 12), "DOPO filtri OpenCV+Pillow", fill=(140, 255, 190))
contact.save(f"{OUT}/prima-dopo-filtri.png")
Image.fromarray(dopo).save(f"{OUT}/dopo-filtri.png")

# frozen check video corretto
cap = cv2.VideoCapture(video_out); prev = None; diffs = []; n = 0
while True:
    ok, fr = cap.read()
    if not ok: break
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32); n += 1
    if prev is not None: diffs.append(float(np.abs(g - prev).mean()))
    prev = g
cap.release()
probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
    "stream=width,height,r_frame_rate,duration", "-of", "json", video_out],
    capture_output=True, text=True).stdout

m_prima, m_dopo = metriche(prima), metriche(dopo)
gate = {
    "tool": [
        {"nome": "FFmpeg filter chain", "licenza": "LGPL/GPL (uso commerciale consentito, obblighi su distribuzione binario)",
         "filtri": "eq/vibrance/colorbalance/curves/colortemperature/hqdn3d/unsharp/vignette/lut3d",
         "preset": list(PRESET_FFMPEG)},
        {"nome": "OpenCV 4.10 correzione", "licenza": "Apache-2.0 (commerciale libero)",
         "filtri": "gray-world WB parziale, CLAHE canale L, gamma, bilateral denoise, unsharp"},
        {"nome": "Pillow + LUT .cube originale AION", "licenza": "HPND (commerciale libero), LUT originale nostra",
         "filtri": "S-curve, split-tone ombre calde/alte luci oro, saturazione, ImageEnhance, UnsharpMask"},
    ],
    "prima": m_prima, "dopo": m_dopo,
    "delta": {k: round(m_dopo[k] - m_prima[k], 4) for k in m_prima},
    "video": {"frame": n, "diff_media": round(float(np.mean(diffs)), 3) if diffs else 0,
              "frozen": int(sum(1 for x in diffs if x < 0.05)), "probe": json.loads(probe)},
    "zero_spend": True, "merge": "NO, in attesa approvazione Mirko (regola ogni 3 tool)",
}
gate["pass"] = bool(m_dopo["saturazione"] > m_prima["saturazione"]
                    and m_dopo["contrasto_std"] >= m_prima["contrasto_std"]
                    and m_dopo["dettaglio_gradiente"] > m_prima["dettaglio_gradiente"]
                    and m_dopo["clipping_alte_pct"] < m_prima["clipping_alte_pct"] + 2.0 and gate["video"]["frozen"] == 0 and n > 10)
json.dump(gate, open(f"{OUT}/gate.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(gate, indent=1, ensure_ascii=False))
