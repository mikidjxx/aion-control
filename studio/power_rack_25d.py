#!/usr/bin/env python3
"""
power_rack_25d.py — "scheda video virtuale" per il motore 2.5D di AION-STUDIO.

Onestà prima di tutto: nella VM di Muse NON c'è una GPU fisica
(niente /dev/dri, niente NVIDIA/Intel/Apple GPU). Questo modulo non inventa
hardware: moltiplica la potenza *reale* disponibile con le tecniche che i
render farm usano da sempre, adattate a ~4 core / ~8 GB RAM:

  1. Worker pool tarato su CPU + RAM libera (mai più worker di quanti la RAM
     regge: con RAM stretta, troppi processi = swap = più lento del seriale).
  2. Tile paralleli: il frame si taglia in piastrelle renderizzate in parallelo.
  3. Cache frame/asset (hash contenuto, LRU in RAM + su disco): sfondi,
     character sheet e frame identici non si ri-renderizzano mai.
  4. Rendering incrementale / dirty-region: si ridisegna solo ciò che cambia.
  5. Supersampling selettivo: 2x solo dove l'occhio lo vede (eroi, bordi,
     testo), 1x su sfondo e movimento veloce.
  6. Percorso numpy/SIMD: operazioni vettoriali che rilasciano il GIL e
     usano AVX2/AVX-512/NEON quando presenti.
  7. Detection software-GL (Mesa llvmpipe, SwiftShader, libEGL per Eevee)
     e hardware-encode ffmpeg (nvenc/qsv/vaapi/videotoolbox) con fallback
     CPU sempre pronto. ATTENZIONE: un encoder *compilato* in ffmpeg non è
     un encoder *utilizzabile*: senza device GPU fallisce a runtime, quindi
     la detection distingue "listed" da "device_present" e, su richiesta,
     fa una probe reale di 1 frame.
  8. Profili LOD/qualità adattiva: bozza / standard / premium / fluido60.
  9. Profiling con report del collo di bottiglia.
 10. Coda render-farm a segmenti con resume (stato JSONL append-only):
     se il processo muore, i segmenti completati restano completati e quelli
     "claimed" tornano in coda. È la stessa forma che servirebbe per
     distribuire i segmenti su più macchine (PC di Mirko, cloud gratuito).

Solo stdlib; numpy è opzionale e usato se presente. Zero spesa, nessuna rete.
"""
from __future__ import annotations

import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from collections import OrderedDict
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Iterable, Optional

try:  # numpy è un acceleratore, non un requisito
    import numpy as _np  # type: ignore
except Exception:  # pragma: no cover
    _np = None

__all__ = [
    "SystemInfo", "detect_system", "recommend_workers", "simd_info",
    "Tile", "tile_plan", "hash_key", "FrameCache",
    "plan_incremental", "dirty_tile_ratio", "supersampling_factor",
    "detect_software_gl", "detect_hardware_encode", "best_encoder",
    "QualityProfile", "PROFILES", "get_profile", "adapt_profile",
    "Profiler", "RenderFarmQueue", "parallel_map", "alpha_composite",
]

MB = 1024 * 1024


# --------------------------------------------------------------------------
# 1. Sistema e taratura worker pool
# --------------------------------------------------------------------------

@dataclass
class SystemInfo:
    cpu_count: int
    cpu_affinity: int                 # core su cui il processo può girare
    cpu_quota_cores: Optional[float]  # quota cgroup se esposta (None = ignota)
    ram_total_mb: int
    ram_available_mb: int
    platform: str
    python: str
    numpy_version: Optional[str]
    has_gpu_device: bool  # /dev/dri o nvidia-smi: False nella VM Muse

    def to_dict(self) -> dict:
        return asdict(self)


def _meminfo_mb() -> tuple[int, int]:
    total = avail = 0
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                total = int(line.split()[1]) // 1024
            elif line.startswith("MemAvailable:"):
                avail = int(line.split()[1]) // 1024
    except OSError:
        pass
    if not total:  # fallback non-Linux
        total = avail = 4096
    return total, avail or total


def _cpu_quota_cores() -> Optional[float]:
    """Quota CPU cgroup v2/v1 se esposta. nproc=4 non significa 4 core di
    potenza effettiva su una VM condivisa: se la quota è nota, la taratura
    dei worker la rispetta invece di lanciare thread che si contendono."""
    try:  # cgroup v2: "MAX PERIOD" oppure "quota period" in microsecondi
        parts = Path("/sys/fs/cgroup/cpu.max").read_text().split()
        if len(parts) == 2 and parts[0] != "max":
            return int(parts[0]) / int(parts[1])
        if len(parts) == 2:
            return None
    except (OSError, ValueError):
        pass
    try:  # cgroup v1
        quota = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_quota_us").read_text())
        period = int(Path("/sys/fs/cgroup/cpu/cpu.cfs_period_us").read_text())
        if quota > 0 and period > 0:
            return quota / period
    except (OSError, ValueError):
        pass
    return None


def detect_system() -> SystemInfo:
    total, avail = _meminfo_mb()
    try:
        affinity = len(os.sched_getaffinity(0))
    except (AttributeError, OSError):
        affinity = os.cpu_count() or 1
    return SystemInfo(
        cpu_count=os.cpu_count() or 1,
        cpu_affinity=affinity,
        cpu_quota_cores=_cpu_quota_cores(),
        ram_total_mb=total,
        ram_available_mb=avail,
        platform=platform.platform(),
        python=sys.version.split()[0],
        numpy_version=getattr(_np, "__version__", None) if _np is not None else None,
        has_gpu_device=Path("/dev/dri").exists() or shutil.which("nvidia-smi") is not None,
    )


def recommend_workers(
    profile: Optional["QualityProfile"] = None,
    *,
    cpu_count: Optional[int] = None,
    ram_available_mb: Optional[int] = None,
    ram_per_worker_mb: Optional[int] = None,
    reserve_mb: int = 512,
    cap: Optional[int] = None,
    shared_memory: bool = False,
) -> int:
    """Worker = min(core, RAM libera / RAM-per-worker, cap profilo).

    Regola d'oro su VM stretta: lasciare una riserva libera per
    sistema+ffmpeg, altrimenti lo swap uccide il guadagno del parallelo.
    La riserva si adatta: mai più di un quarto della RAM libera, o con
    poca RAM libera il pool si paralizzerebbe a 1 worker anche quando
    il lavoro è leggero. Ritorna sempre >= 1.

    shared_memory=True per pool di thread (numpy/ffmpeg): i thread
    condividono il processo, quindi il costo RAM per worker è ~1/4 di
    un processo isolato a piena risoluzione (il valore di profilo).
    """
    info = detect_system()
    if cpu_count is not None:
        cpus = cpu_count
    else:
        cpus = min(info.cpu_count, info.cpu_affinity)
        if info.cpu_quota_cores:
            import math
            cpus = min(cpus, max(1, math.ceil(info.cpu_quota_cores)))
    avail = ram_available_mb if ram_available_mb is not None else info.ram_available_mb
    per = ram_per_worker_mb or (profile.ram_per_worker_mb if profile else 350)
    if shared_memory:
        per = max(60, per // 4)
    hard_cap = cap if cap is not None else (profile.workers_cap if profile else cpus)
    reserve = min(reserve_mb, max(128, avail // 4))
    by_ram = max(1, (avail - reserve) // max(1, per))
    return max(1, min(cpus, by_ram, hard_cap))


def simd_info() -> dict:
    """Flag SIMD dalla CPU: dice se numpy può usare AVX2/AVX-512/NEON."""
    flags: set[str] = set()
    try:
        for line in Path("/proc/cpuinfo").read_text(errors="ignore").splitlines():
            if line.lower().startswith("flags") or line.lower().startswith("features"):
                flags.update(line.split(":", 1)[1].split())
                break
    except OSError:
        pass
    interesting = ["avx", "avx2", "avx512f", "fma", "sse4_2", "neon", "asimd"]
    found = [f for f in interesting if f in flags]
    return {
        "simd_flags": found,
        "numpy_available": _np is not None,
        "numpy_version": getattr(_np, "__version__", None) if _np is not None else None,
        "note": (
            "Operazioni numpy su array grandi rilasciano il GIL e usano SIMD: "
            "preferire compositing/blur/grade vettoriali a loop Python per-pixel. "
            "Per codice Python puro CPU-bound usare processi, non thread."
        ),
    }


# --------------------------------------------------------------------------
# 2. Tile paralleli
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class Tile:
    index: int
    x: int
    y: int
    w: int
    h: int

    @property
    def box(self) -> tuple[int, int, int, int]:
        return (self.x, self.y, self.x + self.w, self.y + self.h)


def tile_plan(width: int, height: int, *, tile_size: int = 256,
              cols: Optional[int] = None, rows: Optional[int] = None) -> list[Tile]:
    """Taglia il frame in piastrelle che coprono esattamente width×height.

    Default: piastrelle ~tile_size px (256 = buon compromesso cache/parallelo
    a 1080×1920 → 5×8=40 tile, abbastanza per bilanciare 4 worker anche se
    qualche tile è più pesante). cols/rows forzano la griglia.
    """
    if width <= 0 or height <= 0:
        raise ValueError("width/height devono essere positivi")
    n_cols = cols or max(1, -(-width // tile_size))
    n_rows = rows or max(1, -(-height // tile_size))
    tiles: list[Tile] = []
    idx = 0
    for r in range(n_rows):
        y0, y1 = r * height // n_rows, (r + 1) * height // n_rows
        for c in range(n_cols):
            x0, x1 = c * width // n_cols, (c + 1) * width // n_cols
            tiles.append(Tile(idx, x0, y0, x1 - x0, y1 - y0))
            idx += 1
    return tiles


# --------------------------------------------------------------------------
# 3. Cache frame/asset: hash contenuto, LRU RAM + disco
# --------------------------------------------------------------------------

def hash_key(*parts: Any) -> str:
    """Chiave stabile da stringhe/bytes/dict/list/numeri (JSON canonico)."""
    h = hashlib.sha256()
    for part in parts:
        if isinstance(part, (bytes, bytearray)):
            h.update(bytes(part))
        elif isinstance(part, str):
            h.update(part.encode("utf-8"))
        else:
            h.update(json.dumps(part, sort_keys=True, default=str).encode("utf-8"))
        h.update(b"\x00")
    return h.hexdigest()


class FrameCache:
    """Cache a due livelli per frame/asset renderizzati (bytes).

    - RAM: LRU con tetto in byte (default 256 MB: su 8 GB totali è prudente).
    - Disco (opzionale): un file per chiave in `disk_dir`, eviction LRU per
      mtime oltre `max_disk_mb`. Sopravvive ai riavvii: è ciò che rende il
      re-render dopo una modifica quasi istantaneo per le parti invariate.
    """

    def __init__(self, max_ram_mb: int = 256, disk_dir: Optional[str | Path] = None,
                 max_disk_mb: int = 2048):
        self.max_ram_bytes = max_ram_mb * MB
        self._ram: "OrderedDict[str, bytes]" = OrderedDict()
        self._ram_bytes = 0
        self.disk_dir = Path(disk_dir) if disk_dir else None
        self.max_disk_bytes = max_disk_mb * MB
        if self.disk_dir:
            self.disk_dir.mkdir(parents=True, exist_ok=True)
        self.hits = self.misses = self.disk_hits = 0

    # -- interni -----------------------------------------------------------
    def _disk_path(self, key: str) -> Path:
        return self.disk_dir / f"{key}.bin"  # type: ignore[operator]

    def _put_ram(self, key: str, data: bytes) -> None:
        if len(data) > self.max_ram_bytes:
            return  # un singolo frame enorme non deve svuotare la cache
        old = self._ram.pop(key, None)
        if old is not None:
            self._ram_bytes -= len(old)
        while self._ram and self._ram_bytes + len(data) > self.max_ram_bytes:
            _, evicted = self._ram.popitem(last=False)
            self._ram_bytes -= len(evicted)
        self._ram[key] = data
        self._ram_bytes += len(data)

    def _evict_disk(self) -> None:
        if not self.disk_dir:
            return
        files = sorted(self.disk_dir.glob("*.bin"), key=lambda p: p.stat().st_mtime)
        total = sum(p.stat().st_size for p in files)
        for p in files:
            if total <= self.max_disk_bytes:
                break
            total -= p.stat().st_size
            p.unlink(missing_ok=True)

    # -- API ---------------------------------------------------------------
    def get(self, key: str) -> Optional[bytes]:
        data = self._ram.get(key)
        if data is not None:
            self._ram.move_to_end(key)
            self.hits += 1
            return data
        if self.disk_dir:
            path = self._disk_path(key)
            if path.exists():
                data = path.read_bytes()
                path.touch()  # aggiorna mtime = "usato di recente" per l'LRU disco
                self._put_ram(key, data)
                self.hits += 1
                self.disk_hits += 1
                return data
        self.misses += 1
        return None

    def put(self, key: str, data: bytes) -> None:
        self._put_ram(key, data)
        if self.disk_dir:
            self._disk_path(key).write_bytes(data)
            self._evict_disk()

    def get_or_compute(self, key: str, compute: Callable[[], bytes]) -> tuple[bytes, bool]:
        """Ritorna (dati, era_in_cache). Il cuore del risparmio: compute()
        gira solo al primo render di quel contenuto esatto."""
        cached = self.get(key)
        if cached is not None:
            return cached, True
        data = compute()
        self.put(key, data)
        return data, False

    def stats(self) -> dict:
        total = self.hits + self.misses
        return {
            "hits": self.hits, "misses": self.misses, "disk_hits": self.disk_hits,
            "hit_rate": round(self.hits / total, 4) if total else 0.0,
            "ram_entries": len(self._ram), "ram_mb": round(self._ram_bytes / MB, 2),
            "disk_dir": str(self.disk_dir) if self.disk_dir else None,
        }


# --------------------------------------------------------------------------
# 4. Rendering incrementale / dirty-region
# --------------------------------------------------------------------------

def plan_incremental(prev_tile_hashes: list[str], curr_tile_hashes: list[str]) -> dict:
    """Confronta gli hash di contenuto per-tile tra frame precedente e nuovo.

    Ritorna quali tile vanno ridisegnate e quali si riusano dal frame prima.
    In una scena arena lo sfondo è statico: tipicamente >70% dei tile è
    pulito e il costo per frame crolla. Se le griglie differiscono, tutto
    è dirty (mai riusare a rischio di artefatti).
    """
    if len(prev_tile_hashes) != len(curr_tile_hashes) or not curr_tile_hashes:
        n = len(curr_tile_hashes)
        return {"dirty": list(range(n)), "clean": [], "dirty_ratio": 1.0 if n else 0.0,
                "reuse_ratio": 0.0}
    dirty = [i for i, (a, b) in enumerate(zip(prev_tile_hashes, curr_tile_hashes)) if a != b]
    clean = [i for i in range(len(curr_tile_hashes)) if i not in set(dirty)]
    ratio = len(dirty) / len(curr_tile_hashes)
    return {"dirty": dirty, "clean": clean,
            "dirty_ratio": round(ratio, 4), "reuse_ratio": round(1 - ratio, 4)}


def dirty_tile_ratio(prev_tile_hashes: list[str], curr_tile_hashes: list[str]) -> float:
    return plan_incremental(prev_tile_hashes, curr_tile_hashes)["dirty_ratio"]


# --------------------------------------------------------------------------
# 5. Supersampling selettivo
# --------------------------------------------------------------------------

def supersampling_factor(profile: "QualityProfile", *, region: str = "hero",
                         motion_px_per_frame: float = 0.0) -> int:
    """SSAA solo dove si vede. region: hero|edge|text|background|particle.

    - hero/edge/text fermi o lenti: fattore pieno del profilo (2x premium).
    - movimento veloce (>24 px/frame): 1x, il motion blur copre l'aliasing
      e il 2x costerebbe 4× i pixel per nulla.
    - background/particle: sempre 1x (lo sfondo si riusa dalla cache).
    """
    if region in ("background", "particle"):
        return 1
    if motion_px_per_frame > 24:
        return 1
    if motion_px_per_frame > 10:
        return max(1, profile.ssaa - 1) if profile.ssaa > 1 else 1
    return profile.ssaa


# --------------------------------------------------------------------------
# 6. Detection software-GL e hardware-encode
# --------------------------------------------------------------------------

def detect_software_gl() -> dict:
    """Cosa può disegnare in 3D/GL senza GPU fisica.

    - Mesa llvmpipe: OpenGL software su CPU (Godot 4.8 via Xvfb lo usa già).
    - SwiftShader: Vulkan/GL software (three.js WebGL in Chromium headless).
    - libEGL: serve a Blender Eevee headless.
    La detection è per presenza di librerie/driver/binari, non renderizza.
    """
    import ctypes.util

    def _find(names: Iterable[str], roots: Iterable[str]) -> Optional[str]:
        for root in roots:
            base = Path(root)
            if not base.exists():
                continue
            for name in names:
                hits = list(base.rglob(name))[:1]
                if hits:
                    return str(hits[0])
        return None

    mesa_roots = ["/usr/lib/x86_64-linux-gnu/dri", "/usr/lib/dri", "/usr/lib64/dri"]
    llvmpipe = _find(["swrast_dri.so", "*llvmpipe*"], mesa_roots)
    swiftshader = _find(
        ["libvk_swiftshader.so", "vk_swiftshader_icd.json"],
        ["/opt/meta-chromium", "/usr/lib/chromium", "/opt/google/chrome",
         str(Path.home() / ".cache/ms-playwright")],
    )
    # libEGL di sistema (Eevee headless) o quella bundled con Chromium.
    libegl = ctypes.util.find_library("EGL") or _find(
        ["libEGL.so"], ["/opt/meta-chromium", "/usr/lib/chromium"])
    return {
        "mesa_llvmpipe_driver": llvmpipe,
        "swiftshader": swiftshader,
        "libegl": libegl,
        "libgl": ctypes.util.find_library("GL"),
        "libgl_always_software_env": os.environ.get("LIBGL_ALWAYS_SOFTWARE"),
        "xvfb_run": shutil.which("xvfb-run"),
        # GODOT_BIN/BLENDER_BIN permettono al wrapper del motore di dichiarare
        # i binari fuori PATH (caso reale su questa VM) senza hardcodare path.
        "godot": os.environ.get("GODOT_BIN") or shutil.which("godot") or shutil.which("godot4"),
        "blender": os.environ.get("BLENDER_BIN") or shutil.which("blender"),
        "physical_gpu_device": Path("/dev/dri").exists(),
        "note": ("Senza GPU fisica: Godot→llvmpipe, three.js→SwiftShader, "
                 "Blender Cycles→CPU, Eevee→libEGL software. Funzionano, "
                 "ma ogni pixel lo paga la CPU: tile+cache+LOD sono la potenza."),
    }


_HW_ENCODERS = {  # nome ffmpeg -> device che deve esistere per usarlo davvero
    "h264_nvenc": "nvidia", "hevc_nvenc": "nvidia", "av1_nvenc": "nvidia",
    "h264_qsv": "intel_qsv", "hevc_qsv": "intel_qsv",
    "h264_vaapi": "vaapi", "hevc_vaapi": "vaapi",
    "h264_videotoolbox": "apple", "hevc_videotoolbox": "apple",
}


def detect_hardware_encode(probe: bool = False, probe_timeout_s: float = 6.0) -> dict:
    """Encoder ffmpeg: distingue compilato / device presente / provato.

    probe=True tenta un encode reale di 1 frame 64×64 per candidato con
    device presente (mai nella VM senza GPU: lì il fallback CPU è la risposta).
    """
    ffmpeg = shutil.which("ffmpeg")
    listed: list[str] = []
    if ffmpeg:
        try:
            out = subprocess.run([ffmpeg, "-hide_banner", "-encoders"],
                                 capture_output=True, text=True, timeout=15).stdout
            names = {ln.split()[1] for ln in out.splitlines()
                     if len(ln.split()) > 1 and ln.split()[0].startswith("V")}
            listed = sorted(n for n in _HW_ENCODERS if n in names)
            cpu = sorted(n for n in ("libx264", "libx265") if n in names)
        except (OSError, subprocess.TimeoutExpired):
            cpu = []
    else:
        cpu = []

    devices = {
        "nvidia": shutil.which("nvidia-smi") is not None or Path("/dev/nvidia0").exists(),
        "intel_qsv": Path("/dev/dri").exists(),
        "vaapi": Path("/dev/dri").exists(),
        "apple": platform.system() == "Darwin",
    }
    candidates = []
    for name in listed:
        kind = _HW_ENCODERS[name]
        entry = {"encoder": name, "kind": kind, "listed_in_ffmpeg": True,
                 "device_present": bool(devices.get(kind)), "probe_ok": None}
        if probe and entry["device_present"] and ffmpeg:
            entry["probe_ok"] = _probe_encoder(ffmpeg, name, probe_timeout_s)
        candidates.append(entry)

    usable = [c["encoder"] for c in candidates
              if c["device_present"] and c["probe_ok"] is not False]
    return {
        "ffmpeg": ffmpeg,
        "hardware_candidates": candidates,
        "usable_hardware_encoders": usable,
        "cpu_encoders": cpu,
        "fallback": "libx264" if "libx264" in cpu else (cpu[0] if cpu else None),
        "note": ("Encoder elencato da ffmpeg ≠ utilizzabile: senza device GPU "
                 "nvenc/qsv/vaapi falliscono a runtime. Nella VM Muse il "
                 "fallback CPU libx264 (preset veryfast/fast) è la via reale; "
                 "sul PC di Mirko o su un cloud con GPU la stessa detection "
                 "accende l'hardware da sola."),
    }


def _probe_encoder(ffmpeg: str, encoder: str, timeout_s: float) -> bool:
    try:
        r = subprocess.run(
            [ffmpeg, "-hide_banner", "-loglevel", "error", "-f", "lavfi",
             "-i", "color=black:s=64x64:r=1", "-frames:v", "1",
             "-c:v", encoder, "-f", "null", "-"],
            capture_output=True, text=True, timeout=timeout_s)
        return r.returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def best_encoder(profile: Optional["QualityProfile"] = None,
                 detection: Optional[dict] = None) -> dict:
    """Scelta encoder + argomenti ffmpeg pronti, hardware se vero, CPU altrimenti."""
    det = detection or detect_hardware_encode()
    preset = profile.encoder_preset if profile else "veryfast"
    crf = profile.crf if profile else 20
    usable = det.get("usable_hardware_encoders") or []
    # Preferisci h264 hardware (compatibilità Shorts/TikTok/Reels totale).
    for pref in ("h264_nvenc", "h264_qsv", "h264_vaapi", "h264_videotoolbox"):
        if pref in usable:
            return {"encoder": pref, "hardware": True,
                    "ffmpeg_args": ["-c:v", pref, "-preset", "p5" if "nvenc" in pref else "fast",
                                    "-cq", str(crf)] if "nvenc" in pref else
                                   ["-c:v", pref, "-global_quality", str(crf)]}
    return {"encoder": det.get("fallback") or "libx264", "hardware": False,
            "ffmpeg_args": ["-c:v", det.get("fallback") or "libx264",
                            "-preset", preset, "-crf", str(crf),
                            "-pix_fmt", "yuv420p", "-movflags", "+faststart"]}


# --------------------------------------------------------------------------
# 7. Profili qualità / LOD adattivo
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class QualityProfile:
    name: str
    width: int
    height: int
    fps: int
    ssaa: int               # supersampling massimo (selettivo, vedi sopra)
    tile_size: int
    workers_cap: int
    ram_per_worker_mb: int
    encoder_preset: str
    crf: int
    effects: str            # off|low|medium|high
    cache_ram_mb: int
    purpose: str

    def to_dict(self) -> dict:
        return asdict(self)


PROFILES: dict[str, QualityProfile] = {
    "bozza": QualityProfile(
        "bozza", 540, 960, 24, 1, 270, 4, 250, "veryfast", 26, "low", 128,
        "Anteprima/regia: iterazioni rapide, giudizio su tempi e gag."),
    "standard": QualityProfile(
        "standard", 1080, 1920, 30, 1, 256, 4, 350, "fast", 20, "medium", 256,
        "Pubblicazione normale Shorts/TikTok/Reels."),
    "premium": QualityProfile(
        "premium", 1080, 1920, 30, 2, 256, 4, 500, "medium", 17, "high", 384,
        "Massima qualità: SSAA selettivo 2x su eroi/testo, effetti pieni."),
    "fluido60": QualityProfile(
        "fluido60", 1080, 1920, 60, 1, 192, 4, 300, "veryfast", 20, "medium", 256,
        "Fluidità 60fps: tile più piccoli, niente SSAA, effetti medi. "
        "Il doppio dei frame si paga con cache+incrementale, non con la GPU."),
}
_PROFILE_ORDER = ["bozza", "standard", "premium"]  # fluido60 è un asse a parte


def get_profile(name: str) -> QualityProfile:
    try:
        return PROFILES[name]
    except KeyError:
        raise ValueError(f"profilo sconosciuto: {name!r} (validi: {sorted(PROFILES)})") from None


def adapt_profile(current: str, measured_fps: float, target_fps: Optional[float] = None) -> str:
    """LOD adattivo: se il render non tiene il ritmo, scendi di un gradino;
    se avanza potenza (>1.6× il target), sali. fluido60 scende a standard."""
    profile = get_profile(current)
    target = target_fps if target_fps is not None else profile.fps
    if measured_fps < 0.7 * target:
        if current == "fluido60":
            return "standard"
        i = _PROFILE_ORDER.index(current)
        return _PROFILE_ORDER[max(0, i - 1)]
    if measured_fps > 1.6 * target and current in _PROFILE_ORDER:
        i = _PROFILE_ORDER.index(current)
        return _PROFILE_ORDER[min(len(_PROFILE_ORDER) - 1, i + 1)]
    return current


# --------------------------------------------------------------------------
# 8. Profiling / collo di bottiglia
# --------------------------------------------------------------------------

class Profiler:
    """Timer per stadio: with profiler.stage('tile_render'): ..."""

    def __init__(self) -> None:
        self._totals: dict[str, float] = {}
        self._counts: dict[str, int] = {}
        self._t0 = time.perf_counter()

    @contextmanager
    def stage(self, name: str):
        start = time.perf_counter()
        try:
            yield
        finally:
            self.record(name, time.perf_counter() - start)

    def record(self, name: str, seconds: float) -> None:
        self._totals[name] = self._totals.get(name, 0.0) + seconds
        self._counts[name] = self._counts.get(name, 0) + 1

    def bottleneck_report(self) -> dict:
        total = sum(self._totals.values()) or 1e-9
        stages = [
            {"stage": name, "seconds": round(sec, 4), "calls": self._counts[name],
             "share_pct": round(100 * sec / total, 1),
             "avg_ms": round(1000 * sec / self._counts[name], 2)}
            for name, sec in sorted(self._totals.items(), key=lambda kv: -kv[1])
        ]
        return {
            "wall_s": round(time.perf_counter() - self._t0, 4),
            "stages": stages,
            "bottleneck": stages[0]["stage"] if stages else None,
            "hint": ("Ottimizza solo il primo stadio: sotto il 15% di share "
                     "il guadagno massimo è trascurabile (legge di Amdahl)."),
        }


# --------------------------------------------------------------------------
# 9. Coda render-farm a segmenti con resume (JSONL append-only)
# --------------------------------------------------------------------------

@dataclass
class Segment:
    segment_id: str
    start_frame: int
    end_frame: int  # esclusivo
    status: str = "pending"  # pending|claimed|done|failed
    worker: Optional[str] = None
    attempts: int = 0
    output: Optional[str] = None
    checksum: Optional[str] = None
    claimed_at: Optional[float] = None
    error: Optional[str] = None
    payload: dict = field(default_factory=dict)

    def to_dict(self) -> dict:
        return asdict(self)


class RenderFarmQueue:
    """Coda segmenti persistente: stato = log JSONL di eventi, replay all'apertura.

    - add_segment / claim / complete / fail appendono un evento (mai riscrivere
      la storia: un crash a metà scrittura perde al massimo l'ultimo evento).
    - resume(): i segmenti rimasti 'claimed' (worker morto) tornano pending;
      i 'done' restano done → il render riprende da dove si era fermato.
    - La stessa coda può essere alimentata da più worker/macchine condividendo
      il file (lock advisory best-effort su POSIX).
    """

    def __init__(self, state_path: str | Path, max_attempts: int = 3):
        self.state_path = Path(state_path)
        self.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.max_attempts = max_attempts
        self._segments: "OrderedDict[str, Segment]" = OrderedDict()
        self._replay()

    # -- persistenza -------------------------------------------------------
    def _append(self, event: dict) -> None:
        event = {"ts": time.time(), **event}
        with open(self.state_path, "a", encoding="utf-8") as fh:
            try:
                import fcntl
                fcntl.flock(fh, fcntl.LOCK_EX)
            except Exception:
                pass
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
            fh.flush()
            os.fsync(fh.fileno())

    def _replay(self) -> None:
        if not self.state_path.exists():
            return
        for line in self.state_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                continue  # ultima riga tronca da crash: si ignora, il resto vale
            kind, sid = ev.get("event"), ev.get("segment_id")
            if kind == "add" and sid not in self._segments:
                self._segments[sid] = Segment(
                    segment_id=sid, start_frame=ev["start_frame"],
                    end_frame=ev["end_frame"], payload=ev.get("payload") or {})
            elif sid in self._segments:
                seg = self._segments[sid]
                if kind == "claim":
                    seg.status, seg.worker = "claimed", ev.get("worker")
                    seg.claimed_at = ev.get("ts")
                elif kind == "complete":
                    seg.status, seg.output, seg.checksum = "done", ev.get("output"), ev.get("checksum")
                elif kind == "fail":
                    seg.attempts = ev.get("attempts", seg.attempts + 1)
                    seg.error = ev.get("error")
                    seg.status = "failed" if seg.attempts >= self.max_attempts else "pending"
                    seg.worker = None
                elif kind == "reset_claimed" and seg.status == "claimed":
                    seg.status, seg.worker, seg.claimed_at = "pending", None, None

    # -- API ---------------------------------------------------------------
    def add_segment(self, segment_id: str, start_frame: int, end_frame: int,
                    payload: Optional[dict] = None) -> Segment:
        if segment_id in self._segments:
            return self._segments[segment_id]  # idempotente: riaggiungere è sicuro
        if end_frame <= start_frame:
            raise ValueError("end_frame deve essere > start_frame")
        seg = Segment(segment_id, start_frame, end_frame, payload=payload or {})
        self._segments[segment_id] = seg
        self._append({"event": "add", "segment_id": segment_id,
                      "start_frame": start_frame, "end_frame": end_frame,
                      "payload": seg.payload})
        return seg

    def add_range(self, total_frames: int, segment_frames: int = 60,
                  prefix: str = "seg") -> list[Segment]:
        """Spezza un episodio in segmenti (60 frame = 1s a 60fps, 2s a 30fps)."""
        out = []
        for i, start in enumerate(range(0, total_frames, segment_frames)):
            out.append(self.add_segment(f"{prefix}-{i:04d}", start,
                                        min(total_frames, start + segment_frames)))
        return out

    def claim(self, worker_id: str) -> Optional[Segment]:
        for seg in self._segments.values():
            if seg.status == "pending":
                seg.status, seg.worker, seg.claimed_at = "claimed", worker_id, time.time()
                self._append({"event": "claim", "segment_id": seg.segment_id,
                              "worker": worker_id})
                return seg
        return None

    def complete(self, segment_id: str, output: str, checksum: Optional[str] = None) -> Segment:
        seg = self._segments[segment_id]
        seg.status, seg.output, seg.checksum = "done", output, checksum
        self._append({"event": "complete", "segment_id": segment_id,
                      "output": output, "checksum": checksum})
        return seg

    def fail(self, segment_id: str, error: str = "") -> Segment:
        seg = self._segments[segment_id]
        seg.attempts += 1
        seg.error = error
        seg.status = "failed" if seg.attempts >= self.max_attempts else "pending"
        seg.worker = None
        self._append({"event": "fail", "segment_id": segment_id,
                      "attempts": seg.attempts, "error": error})
        return seg

    def resume(self, stale_after_s: Optional[float] = None) -> int:
        """Riporta in coda i claimed orfani. stale_after_s=None → tutti
        (riavvio dopo crash); con un valore, solo quelli più vecchi di così
        (worker lento ma vivo non va derubato). Ritorna quanti resettati."""
        now = time.time()
        reset = 0
        for seg in self._segments.values():
            if seg.status != "claimed":
                continue
            if stale_after_s is not None and seg.claimed_at and now - seg.claimed_at < stale_after_s:
                continue
            seg.status, seg.worker, seg.claimed_at = "pending", None, None
            self._append({"event": "reset_claimed", "segment_id": seg.segment_id})
            reset += 1
        return reset

    def stats(self) -> dict:
        counts = {"pending": 0, "claimed": 0, "done": 0, "failed": 0}
        frames_done = frames_total = 0
        for seg in self._segments.values():
            counts[seg.status] = counts.get(seg.status, 0) + 1
            frames_total += seg.end_frame - seg.start_frame
            if seg.status == "done":
                frames_done += seg.end_frame - seg.start_frame
        return {**counts, "segments": len(self._segments),
                "frames_done": frames_done, "frames_total": frames_total,
                "progress_pct": round(100 * frames_done / frames_total, 1) if frames_total else 0.0}

    def get(self, segment_id: str) -> Optional[Segment]:
        return self._segments.get(segment_id)


# --------------------------------------------------------------------------
# 10. Esecuzione parallela + compositing vettoriale
# --------------------------------------------------------------------------

def parallel_map(fn: Callable[[Any], Any], items: Iterable[Any], *,
                 workers: Optional[int] = None, use_processes: bool = False,
                 profile: Optional[QualityProfile] = None) -> list[Any]:
    """Mappa fn su items preservando l'ordine.

    use_processes=False (thread): giusto per numpy/ffmpeg/IO (rilasciano il GIL).
    use_processes=True: giusto per Python puro CPU-bound (fn deve essere
    importabile/picklabile). workers=None → taratura automatica CPU/RAM.
    """
    items = list(items)
    n = workers if workers is not None else recommend_workers(
        profile, shared_memory=not use_processes)
    if n <= 1 or len(items) <= 1:
        return [fn(x) for x in items]
    pool_cls = ProcessPoolExecutor if use_processes else ThreadPoolExecutor
    with pool_cls(max_workers=n) as pool:
        return list(pool.map(fn, items))


def alpha_composite(base, overlay, alpha: float = 1.0):
    """Compositing 'over' vettoriale numpy (SIMD, niente loop per-pixel).

    base/overlay: array H×W×3 o H×W×4 uint8/float. Ritorna float32 H×W×3.
    Senza numpy solleva: il fallback per-pixel in Python è 100× più lento,
    meglio saperlo subito che scoprirlo dal benchmark.
    """
    if _np is None:
        raise RuntimeError("numpy non disponibile: alpha_composite richiede numpy")
    b = _np.asarray(base, dtype=_np.float32)[..., :3]
    o = _np.asarray(overlay, dtype=_np.float32)
    a = (o[..., 3:4] / 255.0 * alpha) if o.shape[-1] == 4 else _np.float32(alpha)
    return o[..., :3] * a + b * (1.0 - a)


if __name__ == "__main__":  # smoke/diagnostica rapida: python3 power_rack_25d.py
    print(json.dumps({
        "system": detect_system().to_dict(),
        "recommended_workers": {name: recommend_workers(p) for name, p in PROFILES.items()},
        "simd": simd_info(),
        "software_gl": detect_software_gl(),
        "hardware_encode": detect_hardware_encode(),
        "best_encoder_standard": best_encoder(get_profile("standard")),
        "profiles": {name: p.to_dict() for name, p in PROFILES.items()},
    }, indent=2, ensure_ascii=False))
