"""AION Shot Compiler v9 (MotoreMigliore9).

Soluzione originale per far funzionare meglio il motore AION:
un unico compilatore di shot invece di moduli scollegati che
ri-renderizzano tutto e scoprono gli errori a fine pipeline.

1. Contratto shot dichiarativo + validazione FAIL-FAST:
   invarianti arena/identita/camera/audio/budget controllati in
   millisecondi, PRIMA di spendere un solo ciclo di render.
2. DAG incrementale con cache per hash di contenuto:
   ogni nodo e' chiave = hash(parametri + chiavi a monte).
   Run identico = 0 nodi rieseguiti. Cambiare un parametro
   riesegue solo i nodi a valle (dirty-propagation).
3. Budget precisione 64 micro-strati allocato per zona
   (regola Mirko: 64 strati, non 7) con largest-remainder.
4. Guardia risorse: legge load/RAM reali e sceglie seriale/proxy
   sotto contesa invece di andare in OOM o saturare la VM.

Zero dipendenze nuove: numpy + Pillow gia' nel motore.
Nessuna GPU, nessuna carta, nessun servizio esterno.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

import numpy as np
from PIL import Image, ImageFilter

# ---------------------------------------------------------------- contratto

SHOT_OK = {
    "shot_id": "arena-roar-01",
    "aion_side": "left",
    "rival_side": "right",
    "aion_height_m": 2.6,
    "rival_height_m": 4.2,
    "megalodon_count": 1,
    "aion_gold_teeth": 1,
    "rival_red_eye": "anatomical_right",
    "rival_left_eye": "missing_scar",
    "text_in_scene": False,
    "camera_moves": 1,
    "margin_px_min": 24,
    "audio_lufs": -14.0,
    "fps": 24,
    "duration_s": 3.0,
    "budget_weights": {  # pesi zona -> allocazione 64 strati
        "faces_hands": 16, "characters": 14, "vfx": 10,
        "crowd": 8, "arena": 8, "sky": 8,
    },
}


def validate_shot(spec: dict) -> list[str]:
    """Fail-fast: ritorna la lista degli errori, vuota se lo shot e' valido."""
    e = []
    if spec.get("aion_side") != "left":
        e.append("aion_side deve essere left")
    if spec.get("rival_side") != "right":
        e.append("rival_side deve essere right")
    ah, rh = spec.get("aion_height_m", 0), spec.get("rival_height_m", 0)
    if ah <= 0 or abs(rh / ah - 4.2 / 2.6) > 0.02:
        e.append(f"scala rivale/aion {rh/ah if ah else 0:.3f} != 1.615")
    if spec.get("megalodon_count") != 1:
        e.append("megalodon_count deve essere esattamente 1")
    if spec.get("aion_gold_teeth") != 1:
        e.append("aion_gold_teeth deve essere esattamente 1")
    if spec.get("rival_red_eye") != "anatomical_right":
        e.append("occhio rosso rivale solo anatomico destro")
    if spec.get("rival_left_eye") != "missing_scar":
        e.append("occhio sinistro rivale mancante/cicatrice")
    if spec.get("text_in_scene"):
        e.append("niente testo in scena")
    if spec.get("camera_moves") != 1:
        e.append("un solo movimento camera per shot")
    if spec.get("margin_px_min", 0) < 24:
        e.append("margini soggetti < 24px")
    if abs(spec.get("audio_lufs", 0) + 14.0) > 1.0:
        e.append("audio fuori da -14 LUFS +-1")
    if spec.get("fps") not in (12, 24, 30, 60):
        e.append("fps non supportati")
    return e


def allocate_budget64(weights: dict) -> dict:
    """Alloca esattamente 64 micro-strati per zona (largest remainder)."""
    total = float(sum(weights.values()))
    raw = {k: 64.0 * v / total for k, v in weights.items()}
    base = {k: int(np.floor(v)) for k, v in raw.items()}
    rest = 64 - sum(base.values())
    for k in sorted(raw, key=lambda k: raw[k] - base[k], reverse=True)[:rest]:
        base[k] += 1
    return base


def resource_guard() -> dict:
    """Legge load/RAM reali: sotto contesa seriale + proxy, mai OOM."""
    load1 = os.getloadavg()[0]
    mem_avail_mb = None
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                if line.startswith("MemAvailable:"):
                    mem_avail_mb = int(line.split()[1]) // 1024
                    break
    except OSError:
        pass
    contended = load1 > os.cpu_count() * 2 or (mem_avail_mb is not None and mem_avail_mb < 1024)
    return {
        "load1": round(load1, 2),
        "cpu": os.cpu_count(),
        "mem_available_mb": mem_avail_mb,
        "mode": "serial+proxy-preview" if contended else "parallel+full",
        "workers": 1 if contended else min(4, os.cpu_count()),
        "heavy_stage_serial": True,  # regola RAM: mai 2 render pesanti insieme
    }


# ---------------------------------------------------------------- operazioni

def _grade(img: np.ndarray, strength: float) -> np.ndarray:
    x = np.arange(256, dtype=np.float32) / 255.0
    curve = np.clip(x + strength * 0.18 * x * (1 - x) * (x - 0.5) * 4, 0, 1)
    lut = (curve * 255).astype(np.uint8)
    out = lut[img].astype(np.float32) / 255.0
    gray = out.mean(axis=2, keepdims=True)
    out = np.clip(gray + (out - gray) * (1.0 + strength * 0.25), 0, 1)
    return (out * 255).astype(np.uint8)


def _detail(img: np.ndarray, strength: float) -> np.ndarray:
    blur = np.asarray(
        Image.fromarray(img).filter(ImageFilter.GaussianBlur(2))
    ).astype(np.float32)
    out = img.astype(np.float32) + strength * (img.astype(np.float32) - blur)
    return np.clip(out, 0, 255).astype(np.uint8)


def _vignette_mask(shape) -> np.ndarray:
    h, w = shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2)
    return np.clip(1.15 - 0.55 * d ** 2, 0, 1).astype(np.float32)


def _embers(shape, seed: int, count: int) -> np.ndarray:
    h, w = shape[:2]
    rng = np.random.default_rng(seed)
    layer = np.zeros((h, w, 3), dtype=np.float32)
    ys = rng.integers(0, h, count)
    xs = rng.integers(0, w, count)
    layer[ys, xs] += np.array([1.0, 0.55, 0.15], dtype=np.float32)
    layer[np.clip(ys + 1, 0, h - 1), xs] += np.array([0.5, 0.25, 0.05], dtype=np.float32)
    return layer


def _composite(base, mask, embers, vignette_strength):
    out = base.astype(np.float32) / 255.0
    factor = 1.0 - vignette_strength * (1.0 - mask)
    out = out * factor[:, :, None] + embers * 0.35
    return (np.clip(out, 0, 1) * 255).astype(np.uint8)


def metrics(img: np.ndarray) -> dict:
    a = img.astype(np.float32) / 255.0
    mx, mn = a.max(axis=2), a.min(axis=2)
    sat = float(((mx - mn) / np.maximum(mx, 1e-6)).mean())
    g = a.mean(axis=2)
    grad = float((np.abs(np.diff(g, axis=1)).mean() + np.abs(np.diff(g, axis=0)).mean()) / 2)
    return {
        "saturation": round(sat, 4),
        "detail_gradient": round(grad, 4),
        "contrast_std": round(float(g.std()), 4),
        "clipping_high_pct": round(float((a > 0.98).mean() * 100), 3),
    }


# ---------------------------------------------------------------- compilatore

def _key(name: str, params: dict, upstream: list[str]) -> str:
    payload = json.dumps({"n": name, "p": params, "u": upstream}, sort_keys=True)
    return hashlib.sha256(payload.encode()).hexdigest()[:16]


class ShotCompiler:
    """DAG incrementale: cache per hash, dirty-propagation a valle."""

    def __init__(self):
        self.cache: dict[str, object] = {}

    def compile_and_run(self, spec: dict, image: np.ndarray, params: dict):
        t0 = time.perf_counter()
        errors = validate_shot(spec)
        if errors:  # fail-fast: zero nodi eseguiti, zero render sprecato
            return None, {"rejected": True, "errors": errors, "executed": [],
                          "cached": [], "seconds": time.perf_counter() - t0}
        budget = allocate_budget64(spec["budget_weights"])
        executed, cached, values, keys = [], [], {}, {}

        def node(name, node_params, upstream, fn):
            k = _key(name, node_params, [keys[u] for u in upstream])
            keys[name] = k
            if k in self.cache:
                cached.append(name)
                values[name] = self.cache[k]
            else:
                values[name] = fn()
                self.cache[k] = values[name]
                executed.append(name)
            return values[name]

        src_hash = hashlib.sha256(image.tobytes()).hexdigest()[:16]
        node("source", {"hash": src_hash}, [], lambda: image)
        node("grade64", {"s": params["grade_strength"], "layers": budget["characters"]},
             ["source"], lambda: _grade(values["source"], params["grade_strength"]))
        node("detail", {"s": params["detail_strength"], "layers": budget["faces_hands"]},
             ["grade64"], lambda: _detail(values["grade64"], params["detail_strength"]))
        node("vignette_mask", {"shape": list(image.shape)}, [],
             lambda: _vignette_mask(image.shape))
        node("embers", {"seed": params["ember_seed"], "count": params["ember_count"],
                        "layers": budget["vfx"]}, [],
             lambda: _embers(image.shape, params["ember_seed"], params["ember_count"]))
        node("composite", {"vignette": params["vignette_strength"]},
             ["detail", "vignette_mask", "embers"],
             lambda: _composite(values["detail"], values["vignette_mask"],
                                values["embers"], params["vignette_strength"]))
        node("metrics", {}, ["composite"], lambda: metrics(values["composite"]))
        manifest_hash = _key("manifest", {"spec": spec, "params": params},
                             [keys[k] for k in sorted(keys)])
        return values["composite"], {
            "rejected": False, "executed": executed, "cached": cached,
            "budget64": budget, "metrics": values["metrics"],
            "manifest_hash": manifest_hash,
            "seconds": time.perf_counter() - t0,
        }


def naive_run(spec: dict, image: np.ndarray, params: dict):
    """Baseline attuale: riesegue tutto sempre, valida solo alla fine."""
    t0 = time.perf_counter()
    graded = _grade(image, params["grade_strength"])
    detailed = _detail(graded, params["detail_strength"])
    mask = _vignette_mask(image.shape)
    embers = _embers(image.shape, params["ember_seed"], params["ember_count"])
    out = _composite(detailed, mask, embers, params["vignette_strength"])
    m = metrics(out)
    errors = validate_shot(spec)  # scoperto DOPO aver pagato tutto il render
    return out, {"rejected": bool(errors), "errors": errors,
                 "executed": ["source", "grade64", "detail", "vignette_mask",
                              "embers", "composite", "metrics"],
                 "metrics": m, "seconds": time.perf_counter() - t0}
