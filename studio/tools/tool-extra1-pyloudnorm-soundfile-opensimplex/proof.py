import os, sys, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
from PIL import Image, ImageDraw
from tools_extra1 import loudness_lufs, normalize_lufs, write_wav, fbm_noise

OUT = os.path.expanduser("~/workspace/your_files/aion-tool-extra1")
rate = 48000
t = np.arange(rate * 4) / rate
# synth originale: ruggito (saw bassa + sub) 0-2s, morso chomp 2-2.4s, sparkle oro 2.4-4s
roar = 0.5 * np.sign(np.sin(2*np.pi*(70+40*t)*t)) * np.exp(-t*0.7) * (t < 2)
roar += 0.4 * np.sin(2*np.pi*45*t) * np.exp(-t*0.7) * (t < 2)
chomp = ((t >= 2) & (t < 2.4)) * 0.8 * np.sin(2*np.pi*180*(t-2)) * np.exp(-(t-2)*18)
spark = (t >= 2.4) * 0.25 * np.sin(2*np.pi*(900+600*(t-2.4))*t) * np.exp(-(t-2.4)*2)
mono = (roar + chomp + spark).astype(np.float64)
stereo = np.stack([mono, mono * 0.92], axis=1)
norm, lufs_before, lufs_after = normalize_lufs(stereo, rate, -14.0)
wav_info = write_wav(os.path.join(OUT, "proof-suoni-normalizzati.wav"), norm, rate)
peak = float(np.max(np.abs(norm)))

# opensimplex fbm: texture lava/braci + overlay dettaglio su frame arena
noise_small = fbm_noise(135, 240, seed=20270102, octaves=5, scale=30.0)
noise = np.asarray(Image.fromarray((noise_small*255).astype(np.uint8)).resize((540, 960), Image.BILINEAR), np.float32)/255.0
lava = np.zeros((960, 540, 3), np.uint8)
lava[..., 0] = (np.clip(noise*1.6-0.35, 0, 1) * 255).astype(np.uint8)
lava[..., 1] = (np.clip(noise*1.6-0.85, 0, 1) * 200).astype(np.uint8)
lava[..., 2] = (np.clip(noise*1.6-1.25, 0, 1) * 120).astype(np.uint8)
Image.fromarray(lava).save(os.path.join(OUT, "texture-lava-opensimplex.png"))

src = os.path.expanduser("~/workspace/your_files/aion-tool-filtri/dopo-filtri.png")
base = Image.open(src).convert("RGB").resize((540, 960))
arr = np.asarray(base).astype(np.float32) / 255.0
detail = (noise - 0.5)[..., None] * 0.38
after = Image.fromarray((np.clip(arr + detail, 0, 1) * 255).astype(np.uint8))
def grad(im):
    g = np.asarray(im.convert("L"), np.float32) / 255.0
    return float(np.mean(np.abs(np.gradient(g, axis=1))) + np.mean(np.abs(np.gradient(g, axis=0)))) / 2
sheet = Image.new("RGB", (1080, 960))
sheet.paste(base, (0, 0)); sheet.paste(after, (540, 0))
d = ImageDraw.Draw(sheet)
d.rectangle([0, 0, 200, 34], fill=(0, 0, 0)); d.text((10, 10), "PRIMA", fill=(255, 255, 255))
d.rectangle([540, 0, 740, 34], fill=(0, 0, 0)); d.text((550, 10), "DOPO noise fbm", fill=(255, 220, 80))
sheet.save(os.path.join(OUT, "prima-dopo-tool-extra1.png"))

gate = {
  "tool": ["pyloudnorm 0.2.0 MIT", "soundfile 0.14.0 BSD-3", "opensimplex 0.4.5.1 MIT"],
  "lufs_prima": round(lufs_before, 2), "lufs_dopo": round(lufs_after, 2),
  "target_lufs": -14.0, "peak": round(peak, 3), "wav": wav_info,
  "noise_mean": round(float(noise.mean()), 4), "noise_std": round(float(noise.std()), 4),
  "dettaglio_prima": round(grad(base), 4), "dettaglio_dopo": round(grad(after), 4),
  "pass": bool(abs(lufs_after + 14.0) <= 1.5 and peak <= 0.89 and noise.std() > 0.1
               and grad(after) > grad(base) and wav_info["channels"] == 2),
  "gap": "loudness/noise veri; non trasforma mesh primitive in film-3D, semantico monitor resta FAIL",
  "zero_spend": True, "merge": "in attesa approvazione Mirko, regola ogni 3 tool",
}
json.dump(gate, open(os.path.join(OUT, "gate.json"), "w"), indent=2, ensure_ascii=False)
open(os.path.join(OUT, "report.md"), "w").write(
  "# CampoToolExtra1 — 3 tool mancanti extra\n\n"
  "- pyloudnorm MIT: loudness BS.1770, normalizzazione -14 LUFS per proof con audio sync.\n"
  "- soundfile BSD-3: I/O WAV stereo 48kHz PCM16.\n"
  "- opensimplex MIT: fbm 5 ottave texture lava/pattern, overlay dettaglio frame arena.\n\n"
  f"LUFS {gate['lufs_prima']} -> {gate['lufs_dopo']} (target -14), peak {gate['peak']}, "
  f"dettaglio {gate['dettaglio_prima']} -> {gate['dettaglio_dopo']}. Gate PASS={gate['pass']}.\n"
  "Vendor 4,3MB fuori repo in ~/workspace/aion-tool-extra1/vendor. Zero spend, niente carta.\n"
  "Gap: tool veri suoni/pattern, non salto film-3D.\n")
print(json.dumps(gate, indent=2, ensure_ascii=False))
