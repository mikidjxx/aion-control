"""Interpolazione frame + upscale anime selettivi (equivalenti misurati).

RIFE / Real-ESRGAN veri richiedono torch + GPU/VRAM: in questa VM torch
e' assente, nessuna GPU, RAM libera ~1.7GB -> non installati (onesto).
Equivalenti gratuiti integrati e misurati:
- interpolazione: ffmpeg minterpolate (motion-compensated, mi_mode=mci,
  aobmc) 30->60fps, selettiva sui tratti lenti; nativo 60fps preferito
  quando il render lo consente (Ep.8 e' nativo, niente artefatti);
- upscale anime: lanczos + denoise leggero + unsharp mascherato +
  saturazione, selettivo su plate/asset a bassa risoluzione.
Benchmark riproducibile: python3 studio/interp_upscale_25d.py bench <mp4>
misura tempo, fps in/out e PSNR upscale vs riferimento nativo.
"""
from __future__ import annotations
import os, subprocess, sys, tempfile, time

UPSCALE_FILTER = ("hqdn3d=1.2:1.2:3:3,scale={w}:{h}:flags=lanczos,"
                  "unsharp=5:5:0.85:5:5:0.0,eq=saturation=1.06")
INTERP_FILTER = ("minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:"
                 "me_mode=bidir:vsbmc=1")


def status() -> dict:
    torch_ok = True
    try:
        import torch  # noqa
    except Exception:
        torch_ok = False
    return {"rife_realesrgan": "bloccato: torch assente, nessuna GPU, RAM libera bassa"
            if not torch_ok else "torch presente: valutare RIFE/Real-ESRGAN",
            "torch": torch_ok, "gpu": False,
            "interp_equivalente": "ffmpeg minterpolate mci/aobmc (misurato)",
            "upscale_equivalente": "lanczos+hqdn3d+unsharp anime (misurato)",
            "politica": "nativo 60fps/720x1280 quando possibile; interp/upscale selettivi"}


def interpolate(src, dst, fps=60):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src,
                    "-vf", INTERP_FILTER.format(fps=fps),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-an", dst], check=True)
    return dst


def upscale(src, dst, w=720, h=1280):
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src,
                    "-vf", UPSCALE_FILTER.format(w=w, h=h),
                    "-c:v", "libx264", "-preset", "fast", "-crf", "19",
                    "-pix_fmt", "yuv420p", "-an", dst], check=True)
    return dst


def _probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                          "-show_entries", "stream=width,height,avg_frame_rate,nb_frames",
                          "-of", "csv=p=0", path], capture_output=True, text=True).stdout.strip()
    return out


def bench(src, seconds=3):
    """Misura su clip reale: interp 30->60 e upscale 540x960->720x1280 PSNR."""
    tmp = tempfile.mkdtemp(prefix="aion-interp-")
    base30 = os.path.join(tmp, "base30.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", "5", "-t", str(seconds),
                    "-i", src, "-vf", "fps=30,scale=720:1280", "-an",
                    "-c:v", "libx264", "-crf", "16", base30], check=True)
    t0 = time.time(); interp = os.path.join(tmp, "interp60.mp4")
    interpolate(base30, interp, 60); t_interp = time.time() - t0
    small = os.path.join(tmp, "small.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", base30,
                    "-vf", "scale=540:960", "-an", "-c:v", "libx264", "-crf", "18", small],
                   check=True)
    t0 = time.time(); up = os.path.join(tmp, "up.mp4")
    upscale(small, up); t_up = time.time() - t0
    psnr = subprocess.run(["ffmpeg", "-v", "info", "-i", up, "-i", base30,
                           "-filter_complex", "psnr", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    psnr_line = [l for l in psnr.splitlines() if "PSNR" in l and "average" in l]
    return {"clip": src, "secondi": seconds,
            "interp_30_60": {"probe": _probe(interp), "tempo_s": round(t_interp, 2)},
            "upscale_540_720": {"probe": _probe(up), "tempo_s": round(t_up, 2),
                                "psnr_vs_nativo": psnr_line[-1].split("]")[-1].strip()
                                if psnr_line else "n/d"},
            "status": status()}


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "bench":
        import json
        print(json.dumps(bench(sys.argv[2]), indent=1, ensure_ascii=False))
    else:
        print(status())
