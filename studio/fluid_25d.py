"""Grafica fluida AION: fps veri, motion blur, interpolazione, camera morbida.

Mirko: «miglioralo ancora per far sì che diventi una grafica ancor più fluida».

Principi (misurati, non promessi):
- fps nativi 24/30/60: il motore disegna davvero più frame, non li duplica.
- motion blur ad accumulo con shutter angle: i sub-frame dentro l'otturatore
  vengono mediati, come una camera vera (180° = mezzo intervallo di frame).
- anti-aliasing temporale leggero con controllo ghosting: una piccola quota
  del frame precedente smorza il tremolio senza scie visibili.
- interpolazione ottica ffmpeg (minterpolate mci) per portare clip 24/30fps
  a 60fps in post; fallback frame-blend (tmix) se il filtro manca.
- easing smootherstep e camera a molla criticamente smorzata: niente scatti
  a inizio/fine movimento, niente judder da tempi irregolari.
- movimento sub-pixel: gli offset camera/scena restano float fino al disegno.

Default pratico per la coda: preset "fluido" = 30fps nativi, shutter 180°
con 2 sub-frame, TAA 0.15. Il 60 nativo e l'interpolato 60 sono opt-in.
"""
import math
import shutil
import subprocess
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

FPS_CHOICES = (24, 30, 60)
PRESETS = {
    # nome: fps, sub-frame blur, shutter gradi, TAA alpha, interpolazione post
    "cinema": {"fps": 24, "blur_samples": 1, "shutter_deg": 180.0,
               "temporal_aa": 0.0, "interpolation": "nessuna"},
    "fluido": {"fps": 30, "blur_samples": 2, "shutter_deg": 180.0,
               "temporal_aa": 0.15, "interpolation": "nessuna"},
    "fluido60": {"fps": 60, "blur_samples": 2, "shutter_deg": 180.0,
                 "temporal_aa": 0.10, "interpolation": "nessuna"},
    "interpolato60": {"fps": 30, "blur_samples": 2, "shutter_deg": 180.0,
                      "temporal_aa": 0.15, "interpolation": "ottica60"},
}
DEFAULT_PRESET = "fluido"
INTERPOLATIONS = ("nessuna", "ottica60", "blend60")


def validate_fluid(params):
    """Preset + override sicuri; ritorna dict completo o solleva ValueError."""
    p = dict(params or {})
    preset = str(p.get("fluid_preset") or DEFAULT_PRESET)
    if preset not in PRESETS:
        raise ValueError("fluid_preset non valido: " + preset)
    out = {"fluid_preset": preset, **PRESETS[preset]}
    if p.get("fps") is not None:
        fps = int(p["fps"])
        out["fps"] = min(FPS_CHOICES, key=lambda c: abs(c - fps)) if fps > 12 \
            else max(12, fps)
    if p.get("blur_samples") is not None:
        out["blur_samples"] = int(min(6, max(1, int(p["blur_samples"]))))
    if p.get("shutter_deg") is not None:
        out["shutter_deg"] = float(min(360.0, max(0.0, float(p["shutter_deg"]))))
    if p.get("temporal_aa") is not None:
        out["temporal_aa"] = float(min(0.45, max(0.0, float(p["temporal_aa"]))))
    if p.get("interpolation") is not None:
        if p["interpolation"] not in INTERPOLATIONS:
            raise ValueError("interpolation non valida: " + str(p["interpolation"]))
        out["interpolation"] = p["interpolation"]
    return out


# --------------------------------------------------------------- easing/camera
def smootherstep(x):
    """Easing C2 (derivata e curvata nulle agli estremi): partenze/arrivi morbidi."""
    x = min(1.0, max(0.0, float(x)))
    return x * x * x * (x * (x * 6.0 - 15.0) + 10.0)


def ease_in_out(x):
    return smootherstep(x)


class DampedCamera:
    """Camera a molla criticamente smorzata: insegue il target senza overshoot.

    Aggiornata a dt fisso 1/fps: niente judder da tempi irregolari. Gli
    offset restano float (sub-pixel) fino al disegno.
    """

    def __init__(self, x=0.0, y=0.0, zoom=1.0, omega=4.5):
        self.pos = np.array([float(x), float(y), float(zoom)], dtype=np.float64)
        self.vel = np.zeros(3, dtype=np.float64)
        self.omega = float(omega)  # rad/s: più alto = camera più reattiva

    def step(self, target, dt):
        target = np.asarray(target, dtype=np.float64)
        dt = min(max(float(dt), 1e-4), 0.1)
        # Integrazione semi-implicita stabile anche a 24fps.
        accel = self.omega ** 2 * (target - self.pos) - 2.0 * self.omega * self.vel
        self.vel += accel * dt
        self.pos += self.vel * dt
        return tuple(self.pos)


def subpixel_offset(t, speed_x=0.0, speed_y=0.0):
    """Offset continuo (mai arrotondato a intero prima del disegno)."""
    return (float(t) * float(speed_x), float(t) * float(speed_y))


# --------------------------------------------------------------- frame pipeline
def shutter_times(t, fps, samples, shutter_deg=180.0):
    """Tempi dei sub-frame dentro l'otturatore, centrati su t."""
    if samples <= 1 or shutter_deg <= 0:
        return [float(t)]
    span = (float(shutter_deg) / 360.0) / float(fps)
    return [float(t) - span / 2.0 + span * i / (samples - 1) for i in range(samples)]


def accumulate(frames, weights=None):
    """Media (pesata) dei sub-frame = motion blur fisico, niente scie finte."""
    if len(frames) == 1:
        return frames[0]
    weights = weights or [1.0] * len(frames)
    acc = np.zeros(np.asarray(frames[0]).shape, dtype=np.float32)
    for f, w in zip(frames, weights):
        acc += np.asarray(f, dtype=np.float32) * float(w)
    return Image.fromarray(
        np.clip(acc / sum(weights), 0, 255).astype(np.uint8))


def temporal_aa(frame, prev, alpha):
    """Mescola una quota alpha del frame precedente (anti-tremolio).

    alpha <= 0.45 per costruzione: oltre si vedrebbero scie (ghosting).
    Ritorna (immagine, array da conservare per il prossimo frame).
    """
    arr = np.asarray(frame, dtype=np.float32)
    if prev is None or alpha <= 0:
        return frame, arr
    mixed = arr * (1.0 - alpha) + prev * alpha
    return Image.fromarray(np.clip(mixed, 0, 255).astype(np.uint8)), mixed


def soft_glow(frame, radius=6, strength=0.18):
    """Bloom morbido economico: blur + screen blend, solo su preset premium."""
    if strength <= 0:
        return frame
    blur = frame.filter(ImageFilter.GaussianBlur(radius))
    a = np.asarray(frame, dtype=np.float32) / 255.0
    b = np.asarray(blur, dtype=np.float32) / 255.0
    screen = 1.0 - (1.0 - a) * (1.0 - b * strength)
    return Image.fromarray(np.clip(screen * 255.0, 0, 255).astype(np.uint8))


# --------------------------------------------------------------- interpolazione
def ffmpeg_has_minterpolate():
    if not shutil.which("ffmpeg"):
        return False
    out = subprocess.run(["ffmpeg", "-hide_banner", "-filters"],
                         capture_output=True, text=True, timeout=20).stdout
    return "minterpolate" in out


def interpolate_video(in_path, out_path, target_fps=60, mode="ottica60"):
    """Porta una clip a target_fps: ottica (minterpolate mci) o blend (tmix).

    Ritorna dict con metodo usato davvero; solleva RuntimeError se ffmpeg
    fallisce (niente successi finti).
    """
    in_path, out_path = Path(in_path), Path(out_path)
    if mode == "ottica60" and ffmpeg_has_minterpolate():
        vf = (f"minterpolate=fps={int(target_fps)}:mi_mode=mci:"
              "mc_mode=aobmc:me_mode=bidir:vsbmc=1")
        method = "minterpolate-mci"
    else:
        vf = f"tmix=frames=3:weights='1 2 1',fps={int(target_fps)}"
        method = "tmix-blend"
    cmd = ["ffmpeg", "-y", "-v", "error", "-i", str(in_path), "-vf", vf,
           "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18",
           "-preset", "medium", "-c:a", "copy", "-movflags", "+faststart",
           str(out_path)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=1800)
    if r.returncode != 0 or not out_path.exists():
        raise RuntimeError("interpolazione ffmpeg: " + (r.stderr or "")[-400:])
    return {"file": str(out_path), "bytes": out_path.stat().st_size,
            "target_fps": int(target_fps), "method": method}


def probe_video(path):
    """fps/durata/dimensioni veri dal file (ffprobe), per i report misurati."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
         "stream=width,height,r_frame_rate,nb_frames:format=duration,size",
         "-of", "default=noprint_wrappers=1", str(path)],
        capture_output=True, text=True, timeout=60).stdout
    data = {}
    for line in out.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            data[k.strip()] = v.strip()
    fps = 0.0
    if "/" in data.get("r_frame_rate", ""):
        num, den = data["r_frame_rate"].split("/")
        fps = float(num) / float(den) if float(den) else 0.0
    return {"width": int(data.get("width", 0)), "height": int(data.get("height", 0)),
            "fps": round(fps, 3), "frames": int(data.get("nb_frames", 0) or 0),
            "duration_s": round(float(data.get("duration", 0) or 0), 3),
            "bytes": int(data.get("size", 0) or 0)}


def info():
    return {"presets": {k: dict(v) for k, v in PRESETS.items()},
            "default": DEFAULT_PRESET,
            "minterpolate": ffmpeg_has_minterpolate(),
            "note": "30fps nativi + motion blur 180° di default; 60 nativo o "
                    "interpolato opt-in; TAA con tetto anti-ghosting"}
