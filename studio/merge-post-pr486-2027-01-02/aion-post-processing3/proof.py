#!/usr/bin/env python3
"""Proof PostProcessing3 su frame grezzi Grafica3D1 (SDF arena 1v1)."""
import json
import pathlib
import subprocess

import numpy as np
from PIL import Image

from post_processing3 import (PipelinePost, applica_lut, compila_lut,
                              grade_puntuale, metrics, aces_filmic,
                              grana_temporale)

ROOT = pathlib.Path(__file__).parent
SRC = ROOT.parent / "aion-grafica3d1" / "frames_full"
OUT = ROOT / "frames_out"
OUT.mkdir(exist_ok=True)
W, H = 540, 960

files = sorted(SRC.glob("f*.ppm"))
assert len(files) == 12, f"frame attesi 12, trovati {len(files)}"

# --- controlli unitari logiche
x = np.linspace(0, 2, 200, dtype=np.float32)
assert np.all(np.diff(aces_filmic(x)) >= -1e-6), "ACES non monotona"
lut = compila_lut(33)
rng = np.random.default_rng(7)
campione = rng.random((64, 64, 3), dtype=np.float32)
err_lut = float(np.abs(applica_lut(campione, lut) - grade_puntuale(campione)).mean())
assert err_lut < 0.01, f"errore LUT troppo alto {err_lut}"
base = np.full((32, 32, 3), 0.5, dtype=np.float32)
g0 = grana_temporale(base, frame_idx=0)
g1 = grana_temporale(base, frame_idx=1)
assert float(np.abs(g0 - g1).mean()) > 0.001, "grana congelata tra frame"

pipe = PipelinePost(usa_lut=True)
prima, dopo, frames = [], [], []
for i, f in enumerate(files):
    im = Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS)
    a = np.asarray(im)
    prima.append(metrics(a))
    out = pipe.run(a, frame_idx=i)
    Image.fromarray(out).save(OUT / f"f{i:03d}.png")
    dopo.append(metrics(out))
    frames.append(out)

diffs = [float(np.abs(frames[i].astype(float) - frames[i - 1].astype(float)).mean())
         for i in range(1, len(frames))]
diffs_prima_src = []
for i in range(1, len(files)):
    a = np.asarray(Image.open(files[i]).convert("RGB").resize((W, H), Image.LANCZOS)).astype(float)
    b = np.asarray(Image.open(files[i - 1]).convert("RGB").resize((W, H), Image.LANCZOS)).astype(float)
    diffs_prima_src.append(float(np.abs(a - b).mean()))


def avg(ms, k):
    return round(float(np.mean([m[k] for m in ms])), 4)


gate = {
    "agente": "PostProcessing3",
    "tecnica": ("pipeline post originale: grade luce lineare ACES compilato LUT33, "
                "dettaglio multi-scala anti-alone, CAS sharpen, bloom multi-scala "
                "ginocchio morbido, halation, aberrazione cromatica radiale, "
                "vignetta, grana temporale; DOF radiale disponibile spento"),
    "frame_nativi": len(files),
    "output": "540x960, 12 frame nativi pingpong 24fps dichiarato, upscale lanczos dichiarato",
    "prima": {k: avg(prima, k) for k in prima[0]},
    "dopo": {k: avg(dopo, k) for k in dopo[0]},
    "benchmark_mechacat": {"saturazione": 0.337, "dettaglio_gradiente": 0.0562,
                           "contrasto": 0.155},
    "soglia_monitor_dettaglio": 0.025,
    "motion_medio_prima": round(float(np.mean(diffs_prima_src)), 3),
    "motion_medio_dopo": round(float(np.mean(diffs)), 3),
    "frame_congelati": int(sum(1 for d in diffs if d < 0.05)),
    "errore_medio_lut": round(err_lut, 5),
    "tempi_pass_ms_ultimo_frame": pipe.tempi_ms,
    "invarianti": ("Aion sinistra 2.6m 1 dente oro cravatta oro, rivale destra 4.2m "
                   "scala 1.615 solo occhio destro anatomico rosso, 1 megalodonte, niente testo"),
}
gate["gate_pixel"] = {
    "saturazione_>=0.30": gate["dopo"]["saturazione"] >= 0.30,
    "dettaglio_>=soglia_monitor_0.025": gate["dopo"]["dettaglio_gradiente"] >= 0.025,
    "dettaglio_>=0.040": gate["dopo"]["dettaglio_gradiente"] >= 0.040,
    "contrasto_>=0.14": gate["dopo"]["contrasto"] >= 0.14,
    "clipping_<=0.08": gate["dopo"]["clipping"] <= 0.08,
    "frozen_zero": gate["frame_congelati"] == 0,
}
gate["pass_pixel_monitor"] = bool(
    gate["gate_pixel"]["saturazione_>=0.30"]
    and gate["gate_pixel"]["dettaglio_>=soglia_monitor_0.025"]
    and gate["gate_pixel"]["contrasto_>=0.14"]
    and gate["gate_pixel"]["clipping_<=0.08"]
    and gate["gate_pixel"]["frozen_zero"])
(ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))

# prima/dopo sul frame centrale + contact 6 beat
mid = len(files) // 2
old = Image.open(files[mid]).convert("RGB").resize((W, H), Image.LANCZOS)
new = Image.open(OUT / f"f{mid:03d}.png")
sheet = Image.new("RGB", (W * 2, H))
sheet.paste(old, (0, 0)); sheet.paste(new, (W, 0))
sheet.save(ROOT / "prima-dopo.png")
idx = np.linspace(0, len(files) - 1, 6).astype(int)
contact = Image.new("RGB", (W // 2 * 3, H // 2 * 2))
for j, i in enumerate(idx):
    contact.paste(Image.open(OUT / f"f{i:03d}.png").resize((W // 2, H // 2)),
                  ((j % 3) * W // 2, (j // 3) * H // 2))
contact.save(ROOT / "contact.png")

# video: pingpong dichiarato 12->24 frame @24fps = 2s, audio esistente loudnorm -14
audio_src = ROOT.parent / "aion-grafica3d1" / "audio.wav"
cmd = ["ffmpeg", "-y", "-framerate", "12", "-i", str(OUT / "f%03d.png"),
       "-i", str(audio_src),
       "-filter_complex",
       "[0:v]split[a][b];[b]reverse[br];[a][br]concat=n=2:v=1:a=0,fps=24[v];"
       "[1:a]atrim=0:2,loudnorm=I=-14:TP=-1.5:LRA=11[a]",
       "-map", "[v]", "-map", "[a]", "-t", "2",
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
       "-c:a", "aac", "-shortest", str(ROOT / "proof-2s.mp4")]
subprocess.run(cmd, check=True, capture_output=True)
probe = subprocess.run(
    ["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
     "-show_entries", "stream=width,height,r_frame_rate,nb_read_frames",
     "-show_entries", "format=duration", "-of", "json", str(ROOT / "proof-2s.mp4")],
    check=True, capture_output=True, text=True)
gate["ffprobe"] = json.loads(probe.stdout)
(ROOT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
print(json.dumps(gate, indent=2, ensure_ascii=False))
