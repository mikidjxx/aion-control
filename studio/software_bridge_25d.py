"""Bridge software libero REALE per il motore (headless, zero spesa).

Stato misurato su questa macchina (2026-12-31, RAM ~8GB quasi piena):
- OpenCV headless: INSTALLATO e funzionante da ~/workspace/tools/pydeps
  (pip --target, wheel opencv-python-headless) -> tracking/rotoscope/QA.
- ffmpeg/ffprobe: presenti di sistema -> encode, probe, filtri.
- Pillow+numpy: presenti -> pittura sprite, compositing.
- ImageMagick: installazione apt tentata, timeout (RAM/scarico lento):
  NON installato; bridge pronto se compare `convert`/`magick`.
- Inkscape/GIMP/Krita/Blender: NON installati (pesanti per la RAM libera);
  solo contratto documentato, nessuna promessa. Blender: prova piccola
  solo se la RAM libera lo consente, mai destabilizzare la macchina.
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

_PYDEPS = Path.home() / "workspace" / "tools" / "pydeps"
if _PYDEPS.exists() and str(_PYDEPS) not in sys.path:
    sys.path.insert(0, str(_PYDEPS))


def _cv2():
    try:
        import cv2
        return cv2
    except Exception:
        return None


def status():
    cv2 = _cv2()
    tools = {}
    for name, bins in (("ffmpeg", ["ffmpeg"]), ("ffprobe", ["ffprobe"]),
                       ("imagemagick", ["magick", "convert"]),
                       ("inkscape", ["inkscape"]), ("gimp", ["gimp"]),
                       ("krita", ["krita"]), ("blender", ["blender"])):
        found = next((shutil.which(b) for b in bins if shutil.which(b)), None)
        tools[name] = {"installed": bool(found), "path": found,
                       "mode": "running" if found else "contract-only"}
    tools["opencv"] = {"installed": cv2 is not None,
                       "version": cv2.__version__ if cv2 else None,
                       "path": str(_PYDEPS) if cv2 else None,
                       "mode": "running" if cv2 else "contract-only",
                       "uses": ["rotoscope Lucas-Kanade", "QA blur/edge",
                                "tracking riferimento"]}
    try:
        import PIL
        tools["pillow_numpy"] = {"installed": True, "version": PIL.__version__,
                                 "mode": "running"}
    except Exception:
        tools["pillow_numpy"] = {"installed": False, "mode": "contract-only"}
    return {"tools": tools, "zero_spend": True,
            "note": "running = eseguito davvero in questo ambiente; "
                    "contract-only = interfaccia pronta, binario assente"}


def opencv_qa(img):
    """QA con OpenCV: nitidezza (varianza Laplaciano), bordi, esposizione."""
    cv2 = _cv2()
    if cv2 is None:
        return {"backend": "none", "ok": False,
                "reason": "OpenCV non installato"}
    import numpy as np
    a = np.asarray(img.convert("RGB"))
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY)
    lap_var = float(cv2.Laplacian(gray, cv2.CV_64F).var())
    edges = float((cv2.Canny(gray, 60, 160) > 0).mean())
    return {"backend": "opencv " + cv2.__version__, "ok": True,
            "laplacian_variance": round(lap_var, 1),
            "edge_density": round(edges, 4),
            "mean_exposure": round(float(gray.mean()), 1),
            "blurry": lap_var < 60}


def ffmpeg_probe(path):
    exe = shutil.which("ffprobe")
    if not exe:
        return {"backend": "none", "ok": False}
    out = subprocess.run(
        [exe, "-v", "error", "-show_entries",
         "stream=codec_name,width,height,r_frame_rate:format=duration,size",
         "-of", "json", str(path)], capture_output=True, text=True, timeout=30)
    import json
    return {"backend": "ffprobe", "ok": out.returncode == 0,
            "probe": json.loads(out.stdout or "{}")}


def imagemagick_cleanup(in_path, out_path):
    """Cleanup batch ImageMagick se presente; altrimenti fallback onesto."""
    exe = shutil.which("magick") or shutil.which("convert")
    if not exe:
        return {"backend": "none", "ok": False,
                "reason": "ImageMagick non installato: usare cleanup "
                          "Photoshop-equivalente Pillow"}
    cmd = [exe, str(in_path), "-auto-level", "-sharpen", "0x1", str(out_path)]
    out = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    return {"backend": "imagemagick", "ok": out.returncode == 0,
            "stderr": out.stderr[-300:]}


def blender_feasible(min_free_mb=2500):
    """Blender solo se la RAM libera basta davvero (mai destabilizzare)."""
    free_mb = None
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemAvailable:"):
                free_mb = int(line.split()[1]) // 1024
    except Exception:
        pass
    return {"blender_installed": bool(shutil.which("blender")),
            "mem_available_mb": free_mb,
            "feasible_now": bool(shutil.which("blender")) and
            (free_mb or 0) >= min_free_mb,
            "note": "prova piccola headless solo con RAM libera >= %dMB"
                    % min_free_mb}
