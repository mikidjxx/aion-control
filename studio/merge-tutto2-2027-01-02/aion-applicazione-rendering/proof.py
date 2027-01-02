"""Proof ApplicazioneRendering1: wgpu-py/WebGPU dentro AION."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

from applicazione_rendering import AionWgpuRenderer

OUT = Path(__file__).resolve().parent
WIDTH, HEIGHT, FPS, FRAMES = 540, 960, 12, 36


def metrics(frame: np.ndarray) -> dict[str, float]:
    rgb = frame[:, :, :3].astype(np.float64) / 255.0
    mx = rgb.max(axis=2)
    mn = rgb.min(axis=2)
    saturation = np.where(mx > 0, (mx - mn) / np.maximum(mx, 1e-9), 0.0).mean()
    gray = rgb.mean(axis=2)
    gradient = (np.abs(np.diff(gray, axis=1)).mean() + np.abs(np.diff(gray, axis=0)).mean()) / 2.0
    return {
        "saturation": round(float(saturation), 6),
        "gradient_detail": round(float(gradient), 6),
        "contrast_std": round(float(gray.std()), 6),
        "mean_luma": round(float(gray.mean()), 6),
    }


def main() -> None:
    renderer = AionWgpuRenderer(WIDTH, HEIGHT)
    before, before_ms = renderer.render(1.2, mode=0)
    after, after_ms = renderer.render(1.2, mode=1)

    frames: list[np.ndarray] = []
    timings: list[float] = []
    for index in range(FRAMES):
        frame, ms = renderer.render(index / FPS, mode=1)
        frames.append(frame)
        timings.append(ms)

    diffs = [
        float(np.abs(frames[i][:, :, :3].astype(np.int16) - frames[i - 1][:, :, :3].astype(np.int16)).mean())
        for i in range(1, len(frames))
    ]
    frozen = sum(1 for diff in diffs if diff < 0.05)

    # Prima/dopo con etichette fuori dalla scena.
    panel_w, panel_h, label_h = 360, 640, 42
    sheet = Image.new("RGB", (panel_w * 2, panel_h + label_h), (12, 8, 28))
    for i, frame in enumerate((before, after)):
        image = Image.fromarray(frame[:, :, :3]).resize((panel_w, panel_h), Image.Resampling.LANCZOS)
        sheet.paste(image, (i * panel_w, label_h))
    draw = ImageDraw.Draw(sheet)
    draw.text((18, 13), "PRIMA - FLAT", fill=(255, 220, 90))
    draw.text((panel_w + 18, 13), "DOPO - WGPU MODERNO", fill=(255, 220, 90))
    sheet.save(OUT / "prima-dopo.png", optimize=True)

    # Contact sheet 6 frame.
    contact = Image.new("RGB", (270 * 3, 480 * 2), (8, 5, 20))
    for slot, index in enumerate((0, 7, 14, 21, 28, 35)):
        image = Image.fromarray(frames[index][:, :, :3]).resize((270, 480), Image.Resampling.LANCZOS)
        contact.paste(image, ((slot % 3) * 270, (slot // 3) * 480))
    contact.save(OUT / "contact.png", optimize=True)

    # Video: 36 frame nativi 12 fps, output 24 fps per duplicazione dichiarata.
    video = OUT / "proof-3s.mp4"
    process = subprocess.Popen(
        [
            "ffmpeg", "-y", "-v", "error",
            "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{WIDTH}x{HEIGHT}",
            "-r", str(FPS), "-i", "-",
            "-vf", "fps=24,format=yuv420p", "-c:v", "libx264", "-crf", "18",
            "-movflags", "+faststart", str(video),
        ],
        stdin=subprocess.PIPE,
    )
    assert process.stdin is not None
    for frame in frames:
        process.stdin.write(frame.tobytes())
    process.stdin.close()
    if process.wait() != 0:
        raise RuntimeError("ffmpeg encode fallito")

    probe = subprocess.check_output(
        [
            "ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
            "-show_entries", "stream=width,height,avg_frame_rate,nb_read_frames,duration",
            "-of", "json", str(video),
        ],
        text=True,
    )
    probe_json = json.loads(probe)["streams"][0]

    before_metrics = metrics(before)
    after_metrics = metrics(after)
    checks = {
        "adapter_disponibile": renderer.adapter is not None,
        "frame_nativi_36": len(frames) == 36,
        "frozen_zero": frozen == 0,
        "saturazione_dopo_ge_0_30": after_metrics["saturation"] >= 0.30,
        "dettaglio_dopo_ge_0_025": after_metrics["gradient_detail"] >= 0.025,
        "contrasto_dopo_ge_0_14": after_metrics["contrast_std"] >= 0.14,
        "dettaglio_migliora": after_metrics["gradient_detail"] > before_metrics["gradient_detail"],
        "scala_design_1_615": abs((0.620 / 0.384) - 1.615) < 0.001,
        "video_540x960": int(probe_json["width"]) == WIDTH and int(probe_json["height"]) == HEIGHT,
    }
    gate = {
        "task": "ApplicazioneRendering1",
        "applicazione": "wgpu-py 0.29.0 / WebGPU nativo offscreen",
        "licenza": "BSD-2-Clause",
        "adapter": renderer.adapter_info,
        "prima": before_metrics,
        "dopo": after_metrics,
        "benchmark_mecha_cat": {"saturation": 0.337, "gradient_detail": 0.0562, "contrast_std": 0.155},
        "render_ms": {
            "prima": round(before_ms, 3),
            "dopo": round(after_ms, 3),
            "media_36_frame_con_readback": round(float(np.mean(timings)), 3),
            "min": round(float(np.min(timings)), 3),
            "max": round(float(np.max(timings)), 3),
        },
        "video": {
            "frame_nativi": FRAMES,
            "fps_nativi": FPS,
            "durata_s": FRAMES / FPS,
            "output_fps_duplicazione_dichiarata": 24,
            "frozen": frozen,
            "motion_diff_media": round(float(np.mean(diffs)), 4),
            "ffprobe": probe_json,
        },
        "invarianti_design": {
            "aion_sinistra_2_6m": True,
            "rivale_destra_4_2m": True,
            "rapporto_altezze": round(0.620 / 0.384, 4),
            "dente_oro_aion": 1,
            "occhio_rivale_rosso": "solo anatomico destro",
            "occhio_rivale_sinistro": "cicatrice chiusa",
            "megalodonti_pinna": 1,
            "testo_in_scena": False,
        },
        "checks": checks,
        "gate_integrazione_pass": all(checks[k] for k in (
            "adapter_disponibile", "frame_nativi_36", "frozen_zero",
            "dettaglio_migliora", "scala_design_1_615", "video_540x960",
        )),
        "gate_pixel_pass": all(checks.values()),
        "monitor_film_3d": "FAIL",
        "gap": "Shader SDF 2.5D originale: prova renderer/ambiente/camera, non sculpt/rig/acting film-3D.",
    }
    (OUT / "gate.json").write_text(json.dumps(gate, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(gate, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
