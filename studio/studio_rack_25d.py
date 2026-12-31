"""Rack hardware virtuale dello studio AION: moduli software presentati
come un rack da studio, con prestazioni MISURATE su test piccoli.

Onesta': nessun hardware nuovo esiste. La "GPU virtuale" e' un contratto
software: se studio/vgpu_25d.py e' presente (lavoro Virtual GPU) lo usa,
altrimenti dichiara backend CPU numpy/Pillow. I "nodi render" sono un
pool di thread locali, la "storage" una cache LRU, camera/luci preset.
Lo stato JSON e' compatibile col contratto live-monitor di
progress_25d.py (stesse chiavi base + sezione "rack").
"""
import hashlib
import importlib.util
import json
import os
import shutil
import sys
import threading
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import photoshop_25d as photo  # noqa: E402

ENGINE = "aion-studio-rack-v1"


# ---------------------------------------------------------------- GPU virt.
class VirtualGPU:
    """Contratto GPU: delega a vgpu_25d se integrato, altrimenti CPU."""

    def __init__(self):
        self._vgpu = None
        spec = importlib.util.find_spec("vgpu_25d")
        if spec is not None:
            try:
                import vgpu_25d
                self._vgpu = vgpu_25d
            except Exception:
                self._vgpu = None
        self.ops = 0
        self.seconds = 0.0

    @property
    def backend(self):
        return "vgpu_25d" if self._vgpu else "cpu-numpy-pillow (stub contratto)"

    def capabilities(self):
        caps = {"backend": self.backend, "real_gpu": False,
                "vgpu_status": None,
                "opencv": photo.HAS_CV2,
                "note": "nessuna GPU fisica aggiunta: accelerazione = "
                        "numpy vettorizzato + cache + tiling lato motore"}
        if self._vgpu and hasattr(self._vgpu, "detect_capabilities"):
            try:
                full = self._vgpu.detect_capabilities(probe=False)
                caps["vgpu"] = full
                caps["real_gpu"] = bool(full.get("gpu_reale"))
                if hasattr(self._vgpu, "rack_status"):
                    caps["vgpu_status"] = self._vgpu.rack_status(full)
            except Exception as exc:  # mai bloccare lo studio
                caps["vgpu_error"] = str(exc)[:120]
        return caps

    def run(self, fn, *args, **kw):
        t0 = time.perf_counter()
        out = fn(*args, **kw)
        self.ops += 1
        self.seconds += time.perf_counter() - t0
        return out

    def status(self):
        out = {"backend": self.backend, "ops": self.ops,
               "busy_s": round(self.seconds, 3),
               "avg_op_ms": round(1000 * self.seconds / self.ops, 2)
               if self.ops else 0}
        caps = self.capabilities()
        out["real_gpu"] = caps["real_gpu"]
        if caps.get("vgpu_status"):
            out["vgpu"] = caps["vgpu_status"]
        return out


# ---------------------------------------------------------------- nodi
class RenderNodes:
    """Pool di worker locali (thread): stato, coda, tempi misurati."""

    def __init__(self, workers=2):
        self.workers = max(1, int(workers))
        self._pool = ThreadPoolExecutor(max_workers=self.workers,
                                        thread_name_prefix="aion-node")
        self._lock = threading.Lock()
        self.submitted = self.completed = self.failed = 0
        self._active = 0
        self._seconds = 0.0

    def submit(self, fn, *args, **kw):
        with self._lock:
            self.submitted += 1

        def job():
            t0 = time.perf_counter()
            with self._lock:
                self._active += 1
            try:
                out = fn(*args, **kw)
                with self._lock:
                    self.completed += 1
                return out
            except Exception:
                with self._lock:
                    self.failed += 1
                raise
            finally:
                with self._lock:
                    self._active -= 1
                    self._seconds += time.perf_counter() - t0
        return self._pool.submit(job)

    def status(self):
        with self._lock:
            return {"workers": self.workers, "active": self._active,
                    "queue": max(0, self.submitted - self.completed
                                 - self.failed - self._active),
                    "submitted": self.submitted, "completed": self.completed,
                    "failed": self.failed,
                    "busy_s": round(self._seconds, 3)}

    def shutdown(self):
        self._pool.shutdown(wait=True)


# ---------------------------------------------------------------- storage
class AssetCache:
    """Cache LRU in RAM per asset/frame (byte), con statistiche reali."""

    def __init__(self, max_bytes=64 * 1024 * 1024):
        self.max_bytes = int(max_bytes)
        self._items = OrderedDict()
        self._bytes = 0
        self.hits = self.misses = self.evictions = 0

    @staticmethod
    def key_for(path):
        p = Path(path)
        stat = p.stat()
        raw = f"{p.resolve()}:{stat.st_mtime_ns}:{stat.st_size}"
        return hashlib.sha256(raw.encode()).hexdigest()[:24]

    def get(self, key):
        if key in self._items:
            self.hits += 1
            self._items.move_to_end(key)
            return self._items[key]
        self.misses += 1
        return None

    def put(self, key, data):
        size = len(data)
        if size > self.max_bytes:
            return False
        if key in self._items:
            self._bytes -= len(self._items.pop(key))
        while self._bytes + size > self.max_bytes and self._items:
            _, old = self._items.popitem(last=False)
            self._bytes -= len(old)
            self.evictions += 1
        self._items[key] = data
        self._bytes += size
        return True

    def status(self):
        total = self.hits + self.misses
        return {"items": len(self._items), "bytes": self._bytes,
                "max_bytes": self.max_bytes, "hits": self.hits,
                "misses": self.misses, "evictions": self.evictions,
                "hit_rate": round(self.hits / total, 3) if total else 0}


# ---------------------------------------------------------------- rig
CAMERA_RIGS = {
    "statico": {"move": "statico", "fov_deg": 50, "note": "camera ferma"},
    "tracking_laterale": {"move": "tracking_laterale", "fov_deg": 55,
                          "note": "segue di lato, zoom fermo (regola 4)"},
    "push_in_lento": {"move": "push_in_lento", "fov_deg": 45,
                      "note": "avvicinamento lento, centro fermo"},
    "pull_back": {"move": "pull_back", "fov_deg": 60,
                  "note": "allontanamento, rivela l'arena"},
    "closeup_volto": {"move": "push_in_lento", "fov_deg": 35,
                      "note": "primo piano payoff/thumbnail"},
}
LIGHTING_RIGS = {
    "arena_giorno": {"preset": "arena", "temp": 400, "vignette": 0.3,
                     "glow": 0.0, "saturation": 1.08},
    "tramonto_volcano": {"preset": "warm", "temp": 1200, "vignette": 0.45,
                         "glow": 0.35, "saturation": 1.12},
    "notte_luna": {"preset": "cold", "temp": -1200, "vignette": 0.55,
                   "glow": 0.2, "saturation": 0.9},
    "studio_scheda": {"preset": None, "temp": 0, "vignette": 0.0,
                      "glow": 0.0, "saturation": 1.0},
    "teal_orange_cinema": {"preset": "teal_orange", "temp": 200,
                           "vignette": 0.4, "glow": 0.25, "saturation": 1.1},
}


def apply_lighting_rig(img, rig="arena_giorno"):
    if rig not in LIGHTING_RIGS:
        raise ValueError(f"rig luci non valido: {rig} (usa {sorted(LIGHTING_RIGS)})")
    cfg = LIGHTING_RIGS[rig]
    out = photo.grade(img, preset=cfg["preset"], temp=cfg["temp"],
                      saturation=cfg["saturation"])
    if cfg["glow"]:
        out = photo.glow(out, strength=cfg["glow"])
    if cfg["vignette"]:
        out = photo.vignette(out, cfg["vignette"])
    return out


# ---------------------------------------------------------------- inventario
def _has_module(name):
    return importlib.util.find_spec(name) is not None


def needs_inventory(studio_dir=None):
    """Cosa serve allo studio, cosa c'e', cosa manca (onesto, misurato)."""
    studio = Path(studio_dir or Path(__file__).resolve().parent)
    font, font_name = photo.find_font(24)
    del font
    items = [
        {"need": "fotoritocco/compositing", "status": "presente",
         "detail": "photoshop_25d.py (Pillow+numpy"
                   + (", OpenCV presente" if photo.HAS_CV2
                      else ", OpenCV assente: non installato, non serve") + ")"},
        {"need": "editor grafici esterni (GIMP/Krita/Inkscape/ImageMagick)",
         "status": "assenti",
         "detail": "non installati e non installati da qui (RAM/peso); "
                   "la suite headless copre i bisogni del motore"},
        {"need": "font titoli", "status": "presente",
         "detail": f"{font_name} (Baloo2 OFL nel repo, fallback DejaVu/Noto/default)"},
        {"need": "musica/SFX", "status": "presente",
         "detail": "generatori procedurali in sound.py (music/effect/piano/pad); "
                   "nessuna libreria di campioni esterni"},
        {"need": "TTS voci", "status": "hook presente, runtime da verificare",
         "detail": "sound.speak usa kokoro-onnx (requirements.txt); in questo "
                   f"ambiente kokoro_onnx={'si' if _has_module('kokoro_onnx') else 'NO'}"
                   " -> senza modello locale le voci non parlano"},
        {"need": "ffmpeg encode/mux", "status":
         "presente" if shutil.which("ffmpeg") else "assente",
         "detail": shutil.which("ffmpeg") or "non trovato nel PATH"},
        {"need": "storage/cache asset", "status": "presente",
         "detail": "AssetCache LRU in RAM (studio_rack_25d) + file su disco; "
                   "nessun object storage esterno (zero spesa)"},
        {"need": "coda render", "status": "presente (locale)",
         "detail": "RenderNodes thread pool + coda segmenti del Director; "
                   "nessuna coda distribuita/cloud"},
        {"need": "monitoraggio live", "status": "presente",
         "detail": "progress_25d.py -> JSON per #engine-live; rack.status() "
                   "usa le stesse chiavi base"},
        {"need": "GPU", "status": "virtuale (software-GPU vgpu_25d)",
         "detail": VirtualGPU().backend + "; tile/cache/incrementale/"
                   "segmenti su CPU, encoder hardware solo se device vero; "
                   "nessuna GPU fisica aggiunta"},
        {"need": "AI esterne (immagini/video)", "status": "solo manuale",
         "detail": "nessuna automazione a pagamento; import manuale dal sito"},
    ]
    return {"studio_dir": str(studio), "items": items,
            "gaps": [i["need"] for i in items
                     if i["status"] not in ("presente", "presente (locale)")]}



def _software_rack_section():
    """Sezione software del rack; mai bloccare lo stato se qualcosa manca."""
    try:
        import software_studio_25d as sw
        return sw.software_rack_status()["software_rack"]
    except Exception as exc:  # onesto, non finto
        return {"engine": "aion-software-studio-v1", "error": str(exc)[:160],
                "counts": {}, "tools": [], "routes": []}

# ---------------------------------------------------------------- rack
class StudioRack:
    def __init__(self, workers=2, cache_mb=64, job="studio-rack"):
        self.job = job
        self.gpu = VirtualGPU()
        self.nodes = RenderNodes(workers)
        self.cache = AssetCache(cache_mb * 1024 * 1024)
        self.camera_rig = "tracking_laterale"
        self.lighting_rig = "arena_giorno"
        self.started = time.time()
        self.log = []

    def status(self):
        """JSON compatibile col contratto progress_25d/#engine-live."""
        nodes = self.nodes.status()
        return {
            "job": self.job, "mode": "studio-rack", "template": "",
            "brief": "rack virtuale: GPU/nodi/cache/rig (software)",
            "phase": "render", "scene": "", "shot": 0, "frame": 0,
            "total_frames": 0, "percent": 0.0, "eta_s": None,
            "elapsed_s": round(time.time() - self.started, 1),
            "workers": nodes["workers"], "queue": nodes["queue"],
            "log": list(self.log[-40:]), "preview": "",
            "updated_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
            "status": "running",
            "rack": {
                "engine": ENGINE,
                "virtual_gpu": self.gpu.status(),
                "render_nodes": nodes,
                "asset_cache": self.cache.status(),
                "camera_rig": {"name": self.camera_rig,
                               **CAMERA_RIGS[self.camera_rig]},
                "lighting_rig": {"name": self.lighting_rig,
                                 **LIGHTING_RIGS[self.lighting_rig]},
                "photoshop": photo.capabilities(),
                # Rack software (software_studio_25d): detection leggera
                # which/moduli, etichette oneste pronto/mancante/pesante.
                "software": _software_rack_section(),
            },
        }

    def benchmark_small(self, size=(480, 270)):
        """Misura reale su immagini piccole (niente render lunghi)."""
        from PIL import Image, ImageDraw
        plate = Image.new("RGBA", size, (90, 140, 200, 255))
        d = ImageDraw.Draw(plate)
        d.rectangle([0, size[1] * 2 // 3, size[0], size[1]], fill=(210, 170, 90, 255))
        d.ellipse([size[0] - 90, 20, size[0] - 30, 80], fill=(255, 220, 80, 255))
        char = Image.new("RGBA", (120, 160), (0, 255, 0, 255))
        d = ImageDraw.Draw(char)
        d.ellipse([35, 10, 85, 60], fill=(240, 180, 120, 255))
        d.rectangle([40, 60, 80, 140], fill=(200, 40, 40, 255))
        results = {}
        for name, fn in [
            ("cutout_chroma", lambda: photo.cutout(char, "chroma",
                                                   key_color=(0, 255, 0))),
            ("composite_plate", lambda: photo.composite_over_plate(
                photo.cutout(char, "chroma", key_color=(0, 255, 0)), plate,
                pos=(180, 90))),
            ("grade_arena", lambda: photo.grade(plate, preset="arena")),
            ("thumbnail_1280x720", lambda: photo.director_thumbnail(
                plate, "AION ARENA")),
            ("upscale2", lambda: photo.upscale(plate, 2.0)),
        ]:
            t0 = time.perf_counter()
            self.gpu.run(fn)
            results[name] = round((time.perf_counter() - t0) * 1000, 1)
        futs = [self.nodes.submit(photo.grade, plate, preset="warm")
                for _ in range(4)]
        t0 = time.perf_counter()
        for f in futs:
            f.result()
        results["nodes_4x_grade_ms"] = round((time.perf_counter() - t0) * 1000, 1)
        results["size"] = list(size)
        return results

    def shutdown(self):
        self.nodes.shutdown()


if __name__ == "__main__":
    rack = StudioRack()
    print(json.dumps({"benchmark_ms": rack.benchmark_small(),
                      "status": rack.status(),
                      "inventory": needs_inventory()},
                     indent=1, ensure_ascii=False, default=str))
    rack.shutdown()
