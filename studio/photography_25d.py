"""Strumenti fotografici/cinematografici + cartoonizzazione + stack NVIDIA.

Toolkit procedurale (Pillow/numpy) per il motore AION: ottiche, rig camera,
grammatica inquadrature, luci fotografiche, pellicola/colore, metodi per
rendere il render piu' cartonato, registro renderer e detection NVIDIA onesta.

Nessuna dipendenza proprietaria: se una GPU NVIDIA e' presente viene rilevata
e usata dai percorsi CUDA/NVENC/OptiX; altrimenti girano gli equivalenti
software (upscale+flusso ottico stile DLSS, path tracing CPU stile RTX,
fisica Godot/pymunk stile PhysX, cleanup audio stile Broadcast).
"""
from __future__ import annotations

import math
import shutil
import subprocess
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

# ---------------------------------------------------------------- ottiche
@dataclass(frozen=True)
class Lens:
    name: str
    focal_mm: float
    aperture: float          # f-number
    distortion: float = 0.0  # -barrel .. +pincushion
    vignette: float = 0.25

    @property
    def fov_deg(self) -> float:  # verticale, sensore 24mm
        return math.degrees(2 * math.atan(12.0 / self.focal_mm))

    @property
    def dof_strength(self) -> float:  # 0 tutto a fuoco .. 1 bokeh forte
        return max(0.0, min(1.0, (2.8 - self.aperture) / 2.2 + 0.25))

LENSES = {
    "fisheye8": Lens("Fisheye 8mm", 8, 2.8, -0.55, 0.45),
    "wide14": Lens("Grandangolo 14mm", 14, 2.8, -0.18, 0.35),
    "wide24": Lens("Wide 24mm", 24, 2.0, -0.06, 0.28),
    "normal35": Lens("Normale 35mm", 35, 1.8, 0.0, 0.22),
    "portrait50": Lens("Ritratto 50mm", 50, 1.4, 0.01, 0.30),
    "tele85": Lens("Tele 85mm", 85, 1.8, 0.02, 0.26),
    "tele135": Lens("Tele 135mm", 135, 2.0, 0.02, 0.22),
}

@dataclass
class CameraSettings:
    lens: str = "wide24"
    shutter_deg: float = 180.0     # angolo otturatore -> motion blur
    iso: int = 400                 # -> grana
    exposure_ev: float = 0.0
    white_balance_k: int = 5600
    focus: float = 0.5             # 0 vicino .. 1 lontano (rack focus)
    shot: str = "MS"               # ECU CU MS WS EWS
    angle: str = "eye"             # low high dutch eye top
    dutch_deg: float = 0.0

    @property
    def motion_blur(self) -> float:
        return max(0.0, min(1.0, self.shutter_deg / 360.0))

    @property
    def grain(self) -> float:
        return max(0.0, min(1.0, math.log2(max(self.iso, 100) / 100) / 6.0))

SHOT_SCALE = {"ECU": 2.6, "CU": 2.0, "MS": 1.35, "WS": 1.0, "EWS": 0.72}

# ---------------------------------------------------------------- rig camera
def rig_pose(kind: str, t: float, dur: float) -> dict:
    """Posa camera normalizzata: x/y pan, zoom, rot, shake. t in secondi."""
    u = max(0.0, min(1.0, t / max(dur, 1e-6)))
    e = u * u * (3 - 2 * u)  # smoothstep
    pose = dict(x=0.0, y=0.0, zoom=1.0, rot=0.0, shake=0.0)
    if kind == "dolly_in":   pose["zoom"] = 1.0 + 0.55 * e
    elif kind == "dolly_out": pose["zoom"] = 1.55 - 0.55 * e
    elif kind == "crash_zoom": pose["zoom"] = 1.0 + 1.1 * min(1.0, u * 6) ** 2
    elif kind == "orbit":    pose.update(x=0.16 * math.sin(u * math.pi * 2), zoom=1.12)
    elif kind == "tracking": pose["x"] = -0.22 + 0.44 * e
    elif kind == "crane":    pose.update(y=0.18 - 0.36 * e, zoom=1.0 + 0.3 * e)
    elif kind == "whip_pan": pose["x"] = 0.85 * math.sin(u * math.pi) * (1 if u < .5 else -1) * (1 - u)
    elif kind == "handheld": pose.update(shake=0.012, x=0.01 * math.sin(t * 7.3), y=0.01 * math.cos(t * 6.1))
    elif kind == "dutch_push": pose.update(rot=-7 + 14 * e, zoom=1.0 + 0.4 * e)
    elif kind == "shake_impact": pose["shake"] = 0.05 * math.exp(-3.2 * t)
    return pose

RIGS = ["dolly_in", "dolly_out", "crash_zoom", "orbit", "tracking", "crane",
        "whip_pan", "handheld", "dutch_push", "shake_impact", "static"]

# ---------------------------------------------------------------- luci foto
@dataclass
class LightRig:
    name: str
    key_color: tuple = (255, 240, 220); key_intensity: float = 1.0
    fill_ratio: float = 0.35           # contrasto key:fill
    rim_color: tuple = (120, 220, 255); rim_intensity: float = 0.7
    back_intensity: float = 0.4
    gel: tuple | None = None           # gelatina colore sul key
    temperature_k: int = 5600
    softbox: float = 0.6               # diffusione/ombra morbida 0..1
    gobo: str | None = None            # finestre, foglie, strisce...
    practicals: list = field(default_factory=list)

LIGHT_RIGS = {
    "giorno": LightRig("Giorno pieno", temperature_k=5600),
    "tramonto": LightRig("Tramonto caldo", (255, 190, 130), 1.05, 0.3, (255, 120, 180), 0.8, temperature_k=3200),
    "notte_neon": LightRig("Notte neon", (170, 200, 255), 0.8, 0.2, (255, 80, 200), 1.0, gel=(255, 80, 200), temperature_k=4200),
    "studio": LightRig("Studio softbox", (255, 255, 255), 1.0, 0.5, (255, 230, 180), 0.5, softbox=0.95),
    "drammatica": LightRig("Drammatica low-key", (255, 235, 210), 1.15, 0.08, (140, 200, 255), 0.9, softbox=0.15, gobo="strisce"),
}

def kelvin_tint(k: int) -> tuple[float, float, float]:
    """Moltiplicatori RGB approssimati per temperatura colore."""
    t = max(2200, min(9000, k)) / 100.0
    r = 1.0 if t <= 66 else max(0.45, 1.29 * (t - 60) ** -0.13)
    b = 1.0 if t >= 66 else max(0.35, 0.54 * math.log(max(t - 10, 1)) - 0.62)
    g = max(0.55, min(1.0, 0.39 * math.log(max(t, 1)) - 0.63)) if t <= 66 else max(0.6, 1.15 * (t - 50) ** -0.08)
    return (r, g, b)

# ---------------------------------------------------------------- pellicola
FILM_LOOKS = {
    "pulito":      dict(sat=1.05, contrast=1.03, grain=0.10, halation=0.0, split=((0, 0, 0), (0, 0, 0))),
    "pellicola35": dict(sat=1.12, contrast=1.10, grain=0.45, halation=0.35, split=((8, 2, -10), (14, 6, -4))),
    "technicolor": dict(sat=1.35, contrast=1.12, grain=0.25, halation=0.15, split=((-6, 4, 12), (18, 4, -10))),
    "pastello":    dict(sat=0.82, contrast=0.94, grain=0.18, halation=0.25, split=((6, 0, 10), (10, 8, 2))),
    "noir":        dict(sat=0.0, contrast=1.28, grain=0.55, halation=0.1, split=((0, 0, 6), (6, 6, 0))),
}

def _arr(img: Image.Image) -> np.ndarray:
    return np.asarray(img.convert("RGB")).astype(np.float32)

def _img(a: np.ndarray) -> Image.Image:
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))

def apply_film(img, look="pellicola35", exposure_ev=0.0, wb_k=5600, seed=0):
    p = FILM_LOOKS[look]; a = _arr(img) * (2.0 ** exposure_ev)
    tint = kelvin_tint(wb_k); ref = kelvin_tint(5600)
    a *= np.array([tint[i] / ref[i] for i in range(3)], np.float32)
    gray = a.mean(axis=2, keepdims=True)
    a = gray + (a - gray) * p["sat"]
    a = (a - 128) * p["contrast"] + 128
    lum = (a.mean(axis=2, keepdims=True) / 255.0)
    sh, hi = p["split"]
    a += np.array(sh, np.float32) * (1 - lum) + np.array(hi, np.float32) * lum
    if p["halation"] > 0:  # alone caldo sulle alte luci
        glow = _arr(_img(a).filter(ImageFilter.GaussianBlur(9)))
        a += np.maximum(glow - 170, 0) * p["halation"] * np.array([1.0, 0.45, 0.25], np.float32)
    if p["grain"] > 0:
        rng = np.random.default_rng(seed)
        a += np.kron(rng.normal(0, 14 * p['grain'], (a.shape[0]//2+1, a.shape[1]//2+1)), np.ones((2,2)))[:a.shape[0],:a.shape[1]][..., None]
    return _img(a)

def vignette(img, strength=0.3):
    a = _arr(img); h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    d = np.sqrt(((x - w / 2) / (w / 2)) ** 2 + ((y - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
    return _img(a * (1 - strength * np.clip(d - 0.45, 0, 1) ** 2)[..., None])

def chromatic_aberration(img, px=2):
    a = _arr(img); out = a.copy()
    out[:, px:, 0] = a[:, :-px, 0]; out[:, :-px, 2] = a[:, px:, 2]
    return _img(out)

def lens_flare(img, cx=0.78, cy=0.18, strength=0.5):
    ov = Image.new("RGB", img.size, (0, 0, 0)); d = ImageDraw.Draw(ov)
    w, h = img.size
    for r, col in [(90, (60, 40, 20)), (45, (90, 60, 25)), (18, (140, 100, 40))]:
        d.ellipse([cx * w - r, cy * h - r, cx * w + r, cy * h + r], fill=col)
    for k in range(1, 5):  # ghost lungo l'asse
        gx, gy = cx + (0.5 - cx) * k * 0.42, cy + (0.5 - cy) * k * 0.42
        r = 12 + 9 * k
        d.ellipse([gx * w - r, gy * h - r, gx * w + r, gy * h + r], outline=(50, 70, 60), width=3)
    ov = ov.filter(ImageFilter.GaussianBlur(6))
    return _img(_arr(img) + _arr(ov) * strength)

def dof_blur(img, focus=0.5, strength=0.6):
    """DOF approssimata: sfoca alto/basso, fascia a fuoco a `focus` (rack focus)."""
    if strength <= 0.02: return img
    blur = img.filter(ImageFilter.GaussianBlur(2 + 10 * strength))
    h = img.height; y = np.arange(h, dtype=np.float32)
    band = np.exp(-((y / h - focus) ** 2) / (2 * (0.16 + 0.2 * (1 - strength)) ** 2))
    m = (1 - band * 0.92)[:, None, None]
    return _img(_arr(img) * (1 - m) + _arr(blur) * m)

# ---------------------------------------------------------------- cartoon
CARTOON_PRESETS = {
    "livello2_cel": dict(bands=4, ink=2, posterize=0, halftone=0.0, hatch=0.0, print_offset=0, paper=0.12),
    "cel_ink_forte": dict(bands=3, ink=6, posterize=6, halftone=0.0, hatch=0.0, print_offset=0, paper=0.08),
    "fumetto_retino": dict(bands=4, ink=4, posterize=5, halftone=0.65, hatch=0.0, print_offset=2, paper=0.3),
    "incisione": dict(bands=3, ink=4, posterize=4, halftone=0.0, hatch=0.7, print_offset=0, paper=0.35),
    "poster_pop": dict(bands=2, ink=5, posterize=3, halftone=0.25, hatch=0.0, print_offset=3, paper=0.05),
    "flat_rim": dict(bands=2, ink=3, posterize=0, halftone=0.0, hatch=0.0, print_offset=0, paper=0.0),
}

def cel_bands(img, bands=4):
    a = _arr(img) / 255.0
    lum = a.mean(axis=2, keepdims=True)
    q = np.round(lum * (bands - 1)) / max(bands - 1, 1)
    return _img(a * (0.35 + 0.85 * q / np.maximum(lum, 0.05)) * 255 * 0.82)

def ink_outlines(img, width=3, threshold=72):
    a = _arr(img); gray = a.mean(axis=2)
    gx = np.abs(np.gradient(gray, axis=1)); gy = np.abs(np.gradient(gray, axis=0))
    edge = (gx + gy) > threshold
    if width > 1:
        e = Image.fromarray((edge * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(width | 1))
        edge = np.asarray(e) > 0
    out = a.copy(); out[edge] = (26, 18, 44)
    return _img(out)

def posterize(img, levels=5):
    if levels <= 0: return img
    a = _arr(img) / 255.0
    return _img(np.round(a * (levels - 1)) / (levels - 1) * 255)

def halftone(img, strength=0.6, cell=7):
    a = _arr(img); h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    lum = a.mean(axis=2) / 255.0
    dist = np.sqrt(((x % cell) - cell / 2) ** 2 + ((y % cell) - cell / 2) ** 2)
    dot = dist < (1 - lum) * cell * 0.62
    out = a.copy(); m = dot & (lum < 0.82)
    out[m] = out[m] * (1 - strength) + np.array([30, 20, 60]) * strength
    return _img(out)

def hatching(img, strength=0.6, spacing=6):
    a = _arr(img); h, w = a.shape[:2]
    y, x = np.mgrid[0:h, 0:w]
    lum = a.mean(axis=2) / 255.0
    line = ((x + y) % spacing) == 0
    cross = ((x - y) % spacing) == 0
    out = a.copy()
    m1 = line & (lum < 0.55); m2 = cross & (lum < 0.3)
    out[m1] *= (1 - 0.55 * strength); out[m2] *= (1 - 0.55 * strength)
    return _img(out)

def paper_texture(img, strength=0.15, seed=7):
    rng = np.random.default_rng(seed)
    a = _arr(img); noise = np.kron(rng.normal(0, 26 * strength, (a.shape[0]//2+1, a.shape[1]//2+1)), np.ones((2,2)))[:a.shape[0],:a.shape[1]][..., None]
    fib = np.sin(np.arange(a.shape[0])[:, None] * 1.7) * 6 * strength
    return _img(a + noise + fib[..., None])

def cartoonize(img, preset="livello2_cel", seed=0):
    p = CARTOON_PRESETS[preset]
    out = cel_bands(img, p["bands"])
    if p["posterize"]: out = posterize(out, p["posterize"])
    if p["halftone"]: out = halftone(out, p["halftone"])
    if p["hatch"]: out = hatching(out, p["hatch"])
    if p["print_offset"]: out = chromatic_aberration(out, p["print_offset"])
    if p["paper"]: out = paper_texture(out, p["paper"], seed)
    if p["ink"]: out = ink_outlines(out, p["ink"])
    return out

def speed_lines(size, cx, cy, n=42, color=(255, 255, 255), seed=0, alpha=170):
    ov = Image.new("RGBA", size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(seed); w, h = size
    for i in range(n):
        ang = 2 * math.pi * i / n + rng.normal(0, 0.05)
        r0 = 0.16 + 0.2 * rng.random(); r1 = r0 + 0.35 + 0.5 * rng.random()
        d.line([cx + math.cos(ang) * r0 * w, cy + math.sin(ang) * r0 * h,
                cx + math.cos(ang) * r1 * w, cy + math.sin(ang) * r1 * h],
               fill=color + (alpha,), width=3)
    return ov

def impact_frame(img):
    a = _arr(img); gray = a.mean(axis=2, keepdims=True)
    return _img(np.where(gray > 120, 255, 18) * np.ones(3))

# ---------------------------------------------------------------- renderer
RENDERERS = {
    "godot": dict(kind="realtime3d", note="Godot 4.8 Movie Maker, fisica vera, toon/outline/bloom"),
    "threejs": dict(kind="webgl", note="three.js MeshToonMaterial + Outline/Bloom/LUT pass"),
    "babylon": dict(kind="webgl", note="Babylon.js alternativa WebGL"),
    "blender_cycles": dict(kind="pathtrace", note="Blender Cycles CPU; OptiX/CUDA se GPU NVIDIA"),
    "blender_eevee": dict(kind="realtime3d", note="Eevee: serve GL/GPU, software GL lento"),
    "mitsuba": dict(kind="pathtrace", note="Mitsuba 3 CPU still hero stile RTX"),
    "pyrender": dict(kind="qa", note="pyrender QA mesh/depth"),
    "ffmpeg": dict(kind="finishing", note="ffmpeg finishing, LUT, loudnorm, NVENC se GPU"),
    "pil_cel": dict(kind="2d", note="Renderer cel procedurale Livello 2 (questo modulo)"),
}

def renderer_status() -> dict:
    import os
    tools = os.path.expanduser("~/workspace/tools")
    def has(*paths): return any(os.path.exists(p) for p in paths)
    return {
        "godot": has(f"{tools}/godot/Godot_v4.8-stable_linux.x86_64"),
        "threejs": has(f"{tools}/threejs/node_modules"),
        "babylon": has(f"{tools}/babylon"),
        "blender_cycles": has(f"{tools}/blender-4.2.9") or bool(shutil.which("blender")),
        "blender_eevee": False,
        "mitsuba": has(f"{tools}/mitsuba-deps"),
        "pyrender": has(f"{tools}/pyrender-deps"),
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "pil_cel": True,
    }

# ---------------------------------------------------------------- NVIDIA
def nvidia_status() -> dict:
    """Detection onesta: GPU/CUDA/NVENC veri o equivalenti software attivi."""
    gpu = None
    if shutil.which("nvidia-smi"):
        try:
            out = subprocess.run(["nvidia-smi", "--query-gpu=name,memory.total",
                                  "--format=csv,noheader"], capture_output=True, text=True, timeout=10)
            if out.returncode == 0 and out.stdout.strip():
                gpu = out.stdout.strip().splitlines()[0]
        except Exception:
            gpu = None
    nvenc_compiled = False
    if shutil.which("ffmpeg"):
        try:
            out = subprocess.run(["ffmpeg", "-hide_banner", "-encoders"],
                                 capture_output=True, text=True, timeout=10)
            nvenc_compiled = "h264_nvenc" in out.stdout
        except Exception:
            pass
    present = gpu is not None
    return {
        "gpu_present": present,
        "gpu": gpu,
        "cuda": present,
        "nvenc_usable": present and nvenc_compiled,
        "nvenc_compiled_in_ffmpeg": nvenc_compiled,
        "optix_blender": present,
        "dlss": "hardware" if present else "equivalente: upscale + flusso ottico (OpenCV/ffmpeg minterpolate)",
        "rtx": "hardware" if present else "equivalente: path tracing CPU Mitsuba/Cycles + riflessi/GI approssimati Godot/three.js",
        "physx": "equivalente: fisica Godot + pymunk",
        "broadcast": "equivalente: cleanup audio ffmpeg (denoise/ducking/loudnorm), niente eco",
        "omniverse_usd": "pxr/usd-core non installato; interchange via glTF/OBJ (trimesh/pygltflib)",
        "render_farm": ("GPU NVIDIA rilevata: usare NVENC/OptiX/CUDA" if present
                        else "se il PC di Mirko con GPU NVIDIA entra nel farm: auto-detect e uso NVENC/OptiX/CUDA"),
    }

# ---------------------------------------------------------------- dinamismo
DYNAMISM_GATE = dict(motion_per_sec_min=650.0,  # diff/frame x fps: confronto equo 24 vs 60fps frozen_pct_max=0.5, low_pct_max=2.0,
                     shots_per_min_min=18.0, camera_path_min=18.0)

def dynamism_verdict(metrics: dict) -> dict:
    checks = {
        "motion": metrics.get("motion_mean", 0) * metrics.get("fps", 60) >= DYNAMISM_GATE["motion_per_sec_min"],
        "frozen": metrics.get("frozen_pct", 100) <= DYNAMISM_GATE["frozen_pct_max"],
        "low": metrics.get("low_pct", 100) <= DYNAMISM_GATE["low_pct_max"],
        "shots": metrics.get("shots_per_min", 0) >= DYNAMISM_GATE["shots_per_min_min"],
        "camera": metrics.get("camera_path", 0) >= DYNAMISM_GATE["camera_path_min"],
    }
    return {"pass": all(checks.values()), "checks": checks, "gate": DYNAMISM_GATE}

if __name__ == "__main__":
    import json
    print(json.dumps({"renderers": renderer_status(), "nvidia": nvidia_status(),
                      "lenses": list(LENSES), "rigs": RIGS,
                      "light_rigs": list(LIGHT_RIGS), "film": list(FILM_LOOKS),
                      "cartoon_presets": list(CARTOON_PRESETS)}, indent=2, ensure_ascii=False))
