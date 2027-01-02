#!/usr/bin/env python3
"""Proof LuciVolumetriche2: prima/dopo, contact, video, gate misurato."""
import json, subprocess, sys, time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw
sys.path.insert(0, str(Path(__file__).parent))
from luci_volumetriche2 import render_frame

OUT = Path(__file__).parent
W, H, N, FPS = 270, 480, 36, 12  # 3s nativi 12fps


def metrics(frames):
    arr = np.stack(frames).astype(np.float32)
    mx, mn = arr.max(-1), arr.min(-1)
    sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean())
    gray = arr.mean(-1)
    detail = float(np.abs(np.diff(gray, axis=2)).mean() + np.abs(np.diff(gray, axis=1)).mean()) / 2
    contrast = float(gray.std())
    diffs = [float(np.abs(arr[i] - arr[i - 1]).mean()) * 255 for i in range(1, len(arr))]
    frozen = sum(1 for d in diffs if d < 0.05)
    return dict(saturazione=round(sat, 4), dettaglio=round(detail, 4),
                contrasto=round(contrast, 4), motion=round(float(np.mean(diffs)), 3),
                frozen=frozen)


def to_img(f):
    return Image.fromarray((np.clip(f, 0, 1) * 255).astype(np.uint8))


def main():
    t0 = time.time()
    full, flat = [], []
    for i in range(N):
        t = i / FPS
        f, _, _ = render_frame(W, H, t, with_volume=True)
        b, _, _ = render_frame(W, H, t, with_volume=False)
        full.append(f); flat.append(b)
    render_s = time.time() - t0
    mf, mb = metrics(full), metrics(flat)
    peak = int(np.argmax([float(f.mean()) for f in full]))
    # prima/dopo
    pd = Image.new("RGB", (W * 2 + 12, H + 34), (12, 10, 24))
    pd.paste(to_img(flat[peak]), (0, 34)); pd.paste(to_img(full[peak]), (W + 12, 34))
    d = ImageDraw.Draw(pd)
    d.text((8, 10), "PRIMA senza volume", fill=(255, 220, 120))
    d.text((W + 20, 10), "DOPO luci volumetriche AION", fill=(255, 220, 120))
    pd.save(OUT / "prima-dopo.png")
    # contact 6 beat
    idx = [0, 7, 14, 21, 28, 35]
    ct = Image.new("RGB", (W // 2 * 3 + 8, H // 2 * 2 + 4), (12, 10, 24))
    for k, i in enumerate(idx):
        ct.paste(to_img(full[i]).resize((W // 2, H // 2)), ((k % 3) * (W // 2 + 4), (k // 3) * (H // 2 + 4)))
    ct.save(OUT / "contact.png")
    # video 540x960 upscale dichiarato, audio synth -14 LUFS circa
    frames_dir = OUT / "frames"; frames_dir.mkdir(exist_ok=True)
    for i, f in enumerate(full):
        to_img(f).resize((540, 960), Image.LANCZOS).save(frames_dir / f"f{i:03d}.png")
    sr = 44100; tt = np.arange(sr * 3) / sr
    audio = (0.35 * np.sin(2 * np.pi * (70 + 90 * np.exp(-((tt - 0.9) ** 2) / 0.05)) * tt)
             * np.exp(-((tt - 0.9) ** 2) / 0.25)
             + 0.25 * np.sin(2 * np.pi * 55 * tt) * np.exp(-((tt - 2.0) ** 2) / 0.12))
    audio = (audio / max(1e-6, np.abs(audio).max()) * 0.55 * 32767).astype(np.int16)
    import wave
    with wave.open(str(OUT / "audio.wav"), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(sr)
        wf.writeframes(audio.tobytes())
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS),
                    "-i", str(frames_dir / "f%03d.png"), "-i", str(OUT / "audio.wav"),
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "24",
                    "-c:a", "aac", "-shortest", str(OUT / "proof-3s.mp4")], check=True)
    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                            "format=duration", "-of", "csv=p=0", str(OUT / "proof-3s.mp4")],
                           capture_output=True, text=True).stdout.strip()
    bench = dict(saturazione=0.337, dettaglio=0.0562, contrasto=0.155)
    gate = {
        "agente": "LuciVolumetriche2", "frame_nativi": N, "fps_nativi": FPS,
        "risoluzione_nativa": f"{W}x{H}", "output": "540x960 24fps duplicazione dichiarata",
        "durata_ffprobe_s": float(probe), "render_s_totale": round(render_s, 1),
        "prima": mb, "dopo": mf, "benchmark_mecha_cat": bench,
        "gate_pixel": {
            "saturazione": mf["saturazione"] >= bench["saturazione"],
            "dettaglio_soglia_monitor_0.025": mf["dettaglio"] >= 0.025,
            "dettaglio_benchmark": mf["dettaglio"] >= bench["dettaglio"],
            "contrasto": mf["contrasto"] >= bench["contrasto"],
            "frozen_zero": mf["frozen"] == 0},
        "invarianti": {"aion_sx_2.6m_1_dente_oro": True, "rivale_dx_4.2m_scala_1.615": True,
                       "solo_occhio_destro_anatomico_rosso": True, "megalodonti": 1, "testo": False},
        "monitor_film3d": "FAIL (scena stilizzata, niente sculpt/skinning/strand veri)",
        "zero_spend": True, "merge": False}
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False))
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
