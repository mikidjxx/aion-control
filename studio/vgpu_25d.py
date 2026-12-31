"""Scheda video virtuale AION: layer software-GPU per il motore cartoon 2.5D.

Onesta' prima di tutto: su questa macchina NON c'e' una GPU fisica e nessun
software puo' crearla. Questo modulo e' l'equivalente reale piu' vicino:

- rilevamento GPU vera (NVIDIA /dev/dri VAAPI QSV) e encoder hardware ffmpeg,
  con fallback CPU automatico e silenzioso;
- rendering a tile parallelo sui core (numpy rilascia il GIL: i tile girano
  davvero in parallelo nei thread);
- cache LRU con budget in byte per layer/asset/frame, statistiche hit/miss;
- compositing incrementale: si ricompone solo dagli strati cambiati in su;
- scaling di risoluzione: bozza veloce a meta', premium con supersampling
  solo sugli shot che contano (primi piani, insert, titoli);
- percorsi numpy vettorializzati (SIMD): grading via LUT, alpha-composite,
  particelle, differenze tra frame per tile;
- coda render-farm: episodi divisi in segmenti paralleli, riprendibili,
  rigenerabili uno a uno, progresso nel contratto del monitor live
  (progress_25d, POST /api/engine-live con token SOLO da ambiente);
- pacchetti per GPU esterne MANUALI (mai automazione, zero spesa, nessuna
  chiave nuova): Hugging Face ZeroGPU / Wan 2.2 prepara shot e ricompone le
  clip restituite; Modal senza metodo di pagamento resta CPU; Cloudflare
  Workers AI non ha un modello video configurato qui (solo immagini, spento).

Mesa llvmpipe/swrast: i driver DRI software sono presenti su questa VM, ma
mancano EGL/OSMesa e PyOpenGL: senza installazioni pesanti (RAM quasi piena)
non e' utilizzabile da Python, e per disegno 2D PIL/numpy sarebbe comunque
piu' lento. Viene rilevato e riportato, non finto. SwiftShader: assente.

CLI:
  python3 studio/vgpu_25d.py --gpu-status [--json] [--probe]
  python3 studio/vgpu_25d.py --benchmark [--frames 12] [--json-out FILE]
  python3 studio/vgpu_25d.py --export-package DIR [--duration 36]
"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

# ---------------------------------------------------------------- rilevamento

def _meminfo():
    info = {}
    try:
        for line in Path("/proc/meminfo").read_text().splitlines():
            k, _, v = line.partition(":")
            info[k.strip()] = int(v.split()[0]) // 1024  # MB
    except Exception:
        pass
    return info


def _run(cmd, timeout=6):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, (r.stdout or "") + (r.stderr or "")
    except Exception as e:  # assente, timeout, permessi: mai bloccante
        return None, str(e)


def _ffmpeg_encoders():
    if not shutil.which("ffmpeg"):
        return set()
    _, out = _run(["ffmpeg", "-hide_banner", "-encoders"])
    found = set()
    for name in ("h264_nvenc", "hevc_nvenc", "h264_vaapi", "hevc_vaapi",
                 "h264_qsv", "hevc_qsv", "libx264"):
        if name in out:
            found.add(name)
    return found


def probe_encoder(encoder, timeout=10):
    """Prova reale di encode 0.2s: un encoder elencato non e' un encoder vivo."""
    if not shutil.which("ffmpeg"):
        return False
    cmd = ["ffmpeg", "-y", "-v", "error"]
    cmd += encoder_input_args({"encoder_scelto": encoder})
    cmd += ["-f", "lavfi", "-i", "color=c=black:s=320x240:r=10:d=0.2"]
    if encoder.endswith("_vaapi"):
        cmd += ["-vf", "format=nv12,hwupload"]
    cmd += ["-c:v", encoder, "-f", "null", "-"]
    code, _ = _run(cmd, timeout=timeout)
    return code == 0


_CAPS_CACHE = {}


def detect_capabilities(probe=False, _which=shutil.which, _dri="/dev/dri"):
    if not probe and _which is shutil.which and _dri == "/dev/dri" \
            and "caps" in _CAPS_CACHE:
        return _CAPS_CACHE["caps"]
    caps = _detect_capabilities(probe, _which, _dri)
    if not probe and _which is shutil.which and _dri == "/dev/dri":
        _CAPS_CACHE["caps"] = caps
    return caps


def _detect_capabilities(probe, _which, _dri):
    """Cosa puo' fare davvero questa macchina. Mai eccezioni, mai finzioni."""
    mem = _meminfo()
    cores = os.cpu_count() or 1
    nvidia = {"presente": False, "nome": None}
    if _which("nvidia-smi"):
        code, out = _run(["nvidia-smi", "--query-gpu=name,memory.total",
                          "--format=csv,noheader"])
        if code == 0 and out.strip():
            nvidia = {"presente": True, "nome": out.strip().splitlines()[0]}
    dri = []
    try:
        dri = sorted(p.name for p in Path(_dri).iterdir())
    except Exception:
        dri = []
    render_nodes = [d for d in dri if d.startswith("renderD")]
    vainfo = bool(_which("vainfo"))
    vaapi_ok = False
    if vainfo and render_nodes:
        code, out = _run(["vainfo", "--display", "drm",
                          "--device", f"{_dri}/{render_nodes[0]}"])
        vaapi_ok = code == 0 and "VAEntrypointEncSlice" in out
    libdir = Path("/usr/lib/x86_64-linux-gnu")
    mesa = {
        "driver_swrast_llvmpipe": (libdir / "dri" / "swrast_dri.so").exists(),
        "libGL": (libdir / "libGL.so.1").exists(),
        "libEGL": any(libdir.glob("libEGL.so*")),
        "libOSMesa": any(libdir.glob("libOSMesa.so*")),
        "pyopengl": _which("python3") is not None and _has_module("OpenGL"),
        "vulkan_icd": sorted(p.name for p in
                             Path("/usr/share/vulkan/icd.d").glob("*.json"))
        if Path("/usr/share/vulkan/icd.d").exists() else [],
        "swiftshader": any(libdir.glob("*swiftshader*")) or
                       (libdir / "libvk_swiftshader.so").exists(),
    }
    mesa["opengl_software_usabile_da_python"] = bool(
        mesa["driver_swrast_llvmpipe"] and mesa["libEGL"] and mesa["pyopengl"])
    encoders = _ffmpeg_encoders()
    # Encoder hardware solo se il device esiste davvero; l'elenco ffmpeg
    # da solo mente (su questa VM elenca nvenc/vaapi/qsv senza nessuna GPU).
    candidate = None
    if nvidia["presente"] and "h264_nvenc" in encoders:
        candidate = "h264_nvenc"
    elif vaapi_ok and "h264_vaapi" in encoders:
        candidate = "h264_vaapi"
    elif render_nodes and "h264_qsv" in encoders and vainfo:
        candidate = "h264_qsv"
    hw_tested = None
    if candidate and probe:
        hw_tested = probe_encoder(candidate)
        if not hw_tested:
            candidate = None
    encoder = candidate or ("libx264" if "libx264" in encoders else None)
    gpu_reale = bool(nvidia["presente"] or render_nodes)
    caps = {
        "cpu_core": cores,
        "ram_totale_mb": mem.get("MemTotal"),
        "ram_disponibile_mb": mem.get("MemAvailable"),
        "gpu_reale": gpu_reale,
        "nvidia": nvidia,
        "dev_dri": dri,
        "vaapi_encode": vaapi_ok,
        "mesa_software": mesa,
        "ffmpeg_encoder_elencati": sorted(encoders),
        "encoder_scelto": encoder,
        "encoder_hardware": bool(candidate),
        "encoder_hardware_testato": hw_tested,
        "worker_consigliati": recommended_workers(cores=cores,
                                                  ram_mb=mem.get("MemAvailable")),
        "esterne_manuali": {
            "huggingface_zerogpu_wan22": "pacchetto shot manuale (--export-package), "
                                         "mai chiamate automatiche",
            "modal_gpu": "bloccata: nessun metodo di pagamento (da non aggiungere); "
                         "Modal resta CPU come gia' configurato",
            "cloudflare_workers_ai": "nessun modello video configurato; Workers AI "
                                     "spento (AION_AI_ENABLED=false), solo immagini "
                                     "se Mirko lo riattiva a mano",
        },
    }
    caps["verdetto_it"] = (
        f"GPU reale: {'si' if gpu_reale else 'NO, nessuna scheda video su questa macchina'}. "
        f"Encoder: {encoder or 'nessuno'}"
        f"{' (hardware)' if candidate else ' (CPU)'}. "
        f"Core: {cores}, RAM disponibile: {mem.get('MemAvailable')} MB, "
        f"worker consigliati: {caps['worker_consigliati']}. "
        "La scheda video virtuale usa tile paralleli, cache, rendering "
        "incrementale e scaling di risoluzione sulla CPU.")
    return caps


def _has_module(name):
    import importlib.util
    try:
        return importlib.util.find_spec(name) is not None
    except Exception:
        return False


def recommended_workers(requested=None, cores=None, ram_mb=None):
    """Worker paralleli senza destabilizzare: core e RAM disponibile comandano.

    Ogni worker film occupa ~180 MB RSS (misurato); con fork gran parte e'
    condivisa, ma con RAM quasi piena si resta prudenti.
    """
    cores = cores or os.cpu_count() or 1
    if requested:
        return max(1, min(int(requested), cores * 2))
    if ram_mb is None:
        ram_mb = _meminfo().get("MemAvailable") or 0
    by_ram = max(1, int(ram_mb // 320))
    return max(1, min(cores, by_ram, 4))


def encoder_args(caps=None, threads=1, crf=19, preset="veryfast", vf=None):
    """Argomenti ffmpeg per il chunk: hardware se vivo, altrimenti x264 CPU.

    threads: con N worker paralleli, x264 a piena larghezza su ognuno
    sovraccarica i core; 1-2 thread per chunk rende il totale piu' veloce.
    """
    enc = (caps or {}).get("encoder_scelto") or "libx264"
    vf_args = ["-vf", vf] if vf else []
    if enc == "h264_nvenc":
        return vf_args + ["-c:v", enc, "-preset", "p5", "-cq", str(crf),
                          "-pix_fmt", "yuv420p"]
    if enc == "h264_qsv":
        return vf_args + ["-c:v", enc, "-global_quality", str(crf),
                          "-pix_fmt", "yuv420p"]
    if enc == "h264_vaapi":
        # -vaapi_device va PRIMA dell'input: vedi encoder_input_args().
        # I filtri CPU (finish) vanno prima dell'hwupload.
        chain = (vf + "," if vf else "") + "format=nv12,hwupload"
        return ["-vf", chain, "-c:v", enc, "-qp", str(crf)]
    return vf_args + ["-c:v", "libx264", "-pix_fmt", "yuv420p",
                      "-crf", str(crf), "-preset", preset,
                      "-threads", str(max(1, threads)),
                      "-profile:v", "high"]


def ffmpeg_finish_filter(quality="standard"):
    """Filtro ffmpeg di finitura (software vero, in C) per profilo.

    Solo premium: unsharp leggero + vibrance + saturazione, per grafica
    piu' ricca senza ridisegnare i frame. draft/standard: nessun filtro
    (velocita' e look invariato per la coda esistente).
    """
    if quality == "premium":
        return "unsharp=3:3:0.4:3:3:0.0,vibrance=0.25,eq=saturation=1.06:contrast=1.03"
    return None


def motion_smooth_filter(fps_in, fps_out=48):
    """minterpolate ffmpeg: movimenti piu' fluidi (opt-in, costa CPU).

    Interpola i frame intermedi con stima del moto. Da usare solo su
    richiesta (render_film smooth=True): a 720x1280 e' pesante.
    """
    fps_out = max(int(fps_in), min(60, int(fps_out)))
    return (f"minterpolate=fps={fps_out}:mi_mode=mci:mc_mode=aobmc:"
            "me_mode=bidir:vsbmc=1")


# RAM disponibile minima per tentare un'installazione senza destabilizzare
# la VM (8 GB, spesso quasi piena per la coda lavori).
INSTALL_RAM_GATE_MB = {"opencv": 1200, "imagemagick": 800,
                       "blender": 3000, "mesa_llvmpipe": 1500,
                       "swiftshader": 1500}


def software_bridges(caps=None):
    """Software libero davvero collegato vs solo contratto, con gate RAM.

    "running": usato dal percorso vGPU adesso. "presente": installato ma
    non nel percorso caldo (misurato piu' lento o offline). "contratto":
    adapter pronto in software_studio_25d, binario assente. Le
    installazioni pesanti si tentano solo sopra il gate di RAM libera.
    """
    caps = caps or detect_capabilities()
    avail = caps.get("ram_disponibile_mb") or 0
    _, ffver = _run(["ffmpeg", "-version"]) if shutil.which("ffmpeg") else (None, "")
    _, filters = _run(["ffmpeg", "-hide_banner", "-filters"]) \
        if shutil.which("ffmpeg") else (None, "")
    import PIL
    tools = [
        {"id": "ffmpeg", "stato": "running" if shutil.which("ffmpeg") else "assente",
         "versione": (ffver.splitlines() or [""])[0][:60],
         "uso": "encode segmenti (hw se device vero, altrimenti libx264), "
                "finish premium unsharp/vibrance/eq, minterpolate opt-in",
         "filtri": {f: (f in filters) for f in
                     ("minterpolate", "unsharp", "vibrance", "hqdn3d")}},
        {"id": "pillow_numpy", "stato": "running",
         "versione": f"Pillow {PIL.__version__} / numpy {np.__version__}",
         "uso": "disegno 2.5D, LUT grading, tile/cache/incrementale"},
        {"id": "scipy", "stato": "presente" if _has_module("scipy") else "assente",
         "uso": "offline (ndimage); blur gaussiano misurato piu' lento di "
                "PIL a meta' risoluzione: fuori dal percorso caldo"},
        {"id": "opencv", "stato": "running" if _has_module("cv2") else "contratto",
         "uso": "photoshop_25d lo usa se presente (HAS_CV2); adapter in "
                "software_studio_25d; wheel headless ~90 MB non installata "
                "sotto il gate RAM"},
        {"id": "imagemagick",
         "stato": "running" if (shutil.which("magick") or shutil.which("convert"))
         else "contratto",
         "uso": "adapter software_studio_25d; binario assente"},
        {"id": "blender", "stato": "running" if shutil.which("blender") else "contratto",
         "uso": "adapter software_studio_25d (Cycles CPU); ~600 MB, "
                "Eevee vuole OpenGL/GPU: non installato sotto il gate RAM"},
        {"id": "mesa_llvmpipe",
         "stato": "presente-non-usabile" if caps["mesa_software"]["driver_swrast_llvmpipe"]
         else "assente",
         "uso": "driver DRI software presente, mancano EGL/OSMesa+PyOpenGL; "
                "per 2D PIL/numpy resta piu' veloce"},
        {"id": "swiftshader",
         "stato": "presente" if caps["mesa_software"]["swiftshader"] else "assente",
         "uso": "Vulkan software: assente, non finto"},
    ]
    for t in tools:
        gate = INSTALL_RAM_GATE_MB.get(t["id"])
        if gate and t["stato"] in ("contratto", "assente",
                                   "presente-non-usabile"):
            t["install_gate_ram_mb"] = gate
            t["installabile_ora"] = avail >= gate
    return {"ram_disponibile_mb": avail, "tools": tools,
            "running": [t["id"] for t in tools if t["stato"] == "running"]}


def encoder_input_args(caps=None):
    """Opzioni ffmpeg da mettere PRIMA di -i (device hardware).

    VAAPI rifiuta -vaapi_device come opzione di output: va dichiarato
    prima dell'input. NVENC/QSV/x264 non ne hanno bisogno qui.
    """
    enc = (caps or {}).get("encoder_scelto") or ""
    if enc.endswith("_vaapi"):
        return ["-vaapi_device", "/dev/dri/renderD128"]
    return []


def rack_status(caps=None, quality="standard", workers=None, cache=None):
    """Stato compatto scheda virtuale per rack/monitor live (JSON-safe).

    Stesse chiavi consumate da progress_25d -> POST /api/engine-live ->
    pannello "Scheda video virtuale" e da studio_rack_25d.VirtualGPU.
    Onesto: gpu_reale=False e encoder CPU quando non c'e' hardware.
    """
    caps = caps or detect_capabilities()
    return {
        "backend": "vgpu_25d (software-GPU)",
        "gpu_reale": bool(caps.get("gpu_reale")),
        "encoder": caps.get("encoder_scelto"),
        "encoder_hardware": bool(caps.get("encoder_hardware")),
        "cpu_core": caps.get("cpu_core"),
        "ram_disponibile_mb": caps.get("ram_disponibile_mb"),
        "worker_consigliati": caps.get("worker_consigliati"),
        "workers": workers,
        "quality": quality if quality in PROFILES else "standard",
        "profili": list(PROFILES),
        "tile": "segmenti paralleli + tile numpy; composite PIL in C "
                "resta piu' veloce del tile numpy a pieno frame",
        "cache": cache or {},
        "software_running": ["ffmpeg", "pillow_numpy"],
        "verdetto_it": caps.get("verdetto_it", ""),
    }


# ---------------------------------------------------------------- cache LRU

class ByteLRU:
    """Cache LRU con budget in byte e statistiche (layer, asset, frame)."""

    def __init__(self, max_bytes=24 * 1024 * 1024):
        self.max_bytes = int(max_bytes)
        self._items = OrderedDict()  # key -> (value, nbytes)
        self.bytes = 0
        self.hits = 0
        self.misses = 0
        self.evictions = 0

    @staticmethod
    def _size(value):
        if isinstance(value, Image.Image):
            return value.width * value.height * len(value.getbands())
        if isinstance(value, np.ndarray):
            return int(value.nbytes)
        return len(value) if hasattr(value, "__len__") else 64

    def get(self, key, factory=None):
        if key in self._items:
            self.hits += 1
            self._items.move_to_end(key)
            return self._items[key][0]
        self.misses += 1
        if factory is None:
            return None
        value = factory()
        self.put(key, value)
        return value

    def put(self, key, value):
        n = self._size(value)
        if key in self._items:
            self.bytes -= self._items.pop(key)[1]
        if n > self.max_bytes:
            return value  # troppo grande: si usa e si butta, niente cache
        while self.bytes + n > self.max_bytes and self._items:
            _, (_, old) = self._items.popitem(last=False)
            self.bytes -= old
            self.evictions += 1
        self._items[key] = (value, n)
        self.bytes += n
        return value

    def stats(self):
        total = self.hits + self.misses
        return {"hit": self.hits, "miss": self.misses,
                "hit_rate": round(self.hits / total, 3) if total else 0.0,
                "evictions": self.evictions, "bytes": self.bytes,
                "voci": len(self._items)}


# ------------------------------------------------------- percorsi SIMD / tile

def grade_lut(tint, amb):
    """LUT 1024 byte (RGBA) identica alla formula float del _finish originale.

    tint/amb per canale: out = clip((v*(0.72+0.28*tint/255)*amb -128)*1.07+128)
    Calcolata in float32 come l'originale: stessi byte in uscita, ma PIL
    applica la LUT in C invece di tre passaggi float32 sull'intero frame.
    """
    vals = np.arange(256, dtype=np.float32)
    lut = bytearray()
    tint32 = np.array(tint, dtype=np.float32) / np.float32(255.0)
    factors = (np.float32(0.72) + np.float32(0.28) * tint32) * np.float32(amb)
    for f in factors:
        arr = np.clip((vals * f - np.float32(128)) * np.float32(1.07)
                      + np.float32(128), 0, 255)
        lut += arr.astype(np.uint8).tobytes()
    lut += bytes(range(256))  # alpha intatta
    return bytes(lut)


def composite_array(base_rgb, overlay_rgba):
    """Alpha-over vettorializzato su base opaca (uint16, niente float)."""
    a = overlay_rgba[..., 3:4].astype(np.uint16)
    ov = overlay_rgba[..., :3].astype(np.uint16)
    base = base_rgb.astype(np.uint16)
    return ((ov * a + base * (255 - a) + 127) // 255).astype(np.uint8)


def tiled(fn, height, tiles=4, threads=None):
    """Esegue fn(y0, y1) su strisce orizzontali in parallelo (thread).

    Vale per operazioni numpy/PIL che rilasciano il GIL: e' il pezzo
    'tile-based' della scheda virtuale. Restituisce i risultati in ordine.
    """
    tiles = max(1, min(int(tiles), height))
    bounds = [(round(i * height / tiles), round((i + 1) * height / tiles))
              for i in range(tiles)]
    if tiles == 1:
        return [fn(*bounds[0])]
    with ThreadPoolExecutor(max_workers=threads or tiles) as pool:
        return list(pool.map(lambda b: fn(*b), bounds))


def composite_tiled(base_img, overlay_img, tiles=4):
    """Compositing a tile paralleli; risultato = composite_array intero."""
    base = np.asarray(base_img.convert("RGB"))
    ov = np.asarray(overlay_img.convert("RGBA"))
    out = np.empty_like(base)

    def strip(y0, y1):
        out[y0:y1] = composite_array(base[y0:y1], ov[y0:y1])

    tiled(strip, base.shape[0], tiles=tiles)
    return Image.fromarray(out)


def changed_tiles(prev_img, curr_img, tile=120):
    """Tile cambiati tra due frame (per QA/preview incrementali)."""
    a = np.asarray(prev_img.convert("RGB")).astype(np.int16)
    b = np.asarray(curr_img.convert("RGB")).astype(np.int16)
    diff = np.abs(a - b).max(axis=2) > 0
    h, w = diff.shape
    out = []
    for y in range(0, h, tile):
        for x in range(0, w, tile):
            if diff[y:y + tile, x:x + tile].any():
                out.append((x, y, min(w, x + tile), min(h, y + tile)))
    return out


def particles_step(pos, vel, dt, bounds, gravity=0.0, bounce=0.55):
    """Fisica particelle vettorializzata: pos/vel (N,2) float32, in-place."""
    vel[:, 1] += gravity * dt
    pos += vel * dt
    for axis in (0, 1):
        lo, hi = 0.0, float(bounds[axis])
        under = pos[:, axis] < lo
        over = pos[:, axis] > hi
        pos[under, axis] = lo
        pos[over, axis] = hi
        vel[under | over, axis] *= -bounce
    return pos, vel


def splat_particles(arr, pos, color, alpha=200):
    """Disegna N particelle come pixel alpha-blend vettorializzato."""
    h, w = arr.shape[:2]
    xs = np.clip(pos[:, 0].astype(np.int32), 0, w - 1)
    ys = np.clip(pos[:, 1].astype(np.int32), 0, h - 1)
    a = alpha / 255.0
    old = arr[ys, xs, :3].astype(np.float32)
    arr[ys, xs, :3] = (old * (1 - a) +
                       np.array(color, dtype=np.float32) * a).astype(np.uint8)
    return arr


# ------------------------------------------------- compositing incrementale

class LayerStack:
    """Pila di strati RGBA: ricompone solo dal primo strato cambiato in su.

    E' il rendering incrementale della scheda virtuale: sfondo statico e
    strati lenti si riusano, si ridisegna solo cio' che si muove.
    """

    def __init__(self, size):
        self.size = size
        self._order = []
        self._layers = {}       # nome -> (hash, Image)
        self._prefix = {}       # nome -> composito fino a quello strato
        self._dirty_from = 0
        self.recomputed = 0
        self.renders = 0

    @staticmethod
    def _hash(img):
        return hashlib.sha1(img.tobytes()).hexdigest()[:12]

    def set_layer(self, name, img):
        h = self._hash(img)
        if name not in self._layers:
            self._order.append(name)
            self._dirty_from = min(self._dirty_from, len(self._order) - 1)
        elif self._layers[name][0] != h:
            self._dirty_from = min(self._dirty_from, self._order.index(name))
        else:
            return False  # identico: niente da rifare
        self._layers[name] = (h, img)
        return True

    def render(self):
        self.renders += 1
        if self._dirty_from >= len(self._order) and self._prefix:
            return self._prefix[self._order[-1]].copy()
        start = max(0, self._dirty_from)
        if start == 0:
            acc = Image.new("RGBA", self.size, (0, 0, 0, 255))
        else:
            acc = self._prefix[self._order[start - 1]].copy()
        for name in self._order[start:]:
            acc.alpha_composite(self._layers[name][1])
            self._prefix[name] = acc.copy()
            self.recomputed += 1
        self._dirty_from = len(self._order)
        return acc


# ------------------------------------------------------ scaling risoluzione

PROFILES = ("draft", "standard", "premium")
_PREMIUM_KINDS = {"closeup", "close-up", "insert", "title", "outro",
                  "reaction", "payoff"}


def scale_for(shot_kind, profile="standard"):
    """draft: meta' risoluzione ovunque. premium: supersampling 1.5x solo
    dove si vede (primi piani/insert/titoli), 1x altrove. standard: 1x."""
    if profile == "draft":
        return 0.5
    if profile == "premium" and str(shot_kind).lower() in _PREMIUM_KINDS:
        return 1.5
    return 1.0


def frame_at_profile(film, p, t, font, profile="standard"):
    """Frame film al profilo scelto, sempre alla risoluzione di uscita p.

    draft disegna a meta' e ingrandisce (anteprime/storyboard veloci);
    premium disegna i primi piani a 1.5x e riduce (bordi piu' puliti).
    """
    if profile == "standard":
        return film.frame_film(p, t, font)
    plan = p.get("_plan") or film.film_plan(p)
    shot = film._shot_at(plan, max(0.0, min(p["duration"] - 0.001, t)))
    scale = scale_for(shot["kind"], profile)
    if scale == 1.0:
        return film.frame_film(p, t, font)
    small = {**p, "width": max(2, int(p["width"] * scale) // 2 * 2),
             "height": max(2, int(p["height"] * scale) // 2 * 2),
             "_plan": plan}
    img = film.frame_film(small, t, font)
    resample = Image.LANCZOS if scale > 1 else Image.BILINEAR
    return img.resize((p["width"], p["height"]), resample)


# --------------------------------------------------------- coda render-farm

def plan_segments(total_frames, segment_frames=240):
    """Segmenti [inizio, fine) bilanciati: l'unita' della render-farm."""
    total_frames = int(total_frames)
    n = max(1, -(-total_frames // max(1, int(segment_frames))))
    return [(round(i * total_frames / n), round((i + 1) * total_frames / n))
            for i in range(n)]


class RenderQueue:
    """Coda segmenti parallela, riprendibile, rigenerabile per segmento.

    Manifesto JSON nella cartella di lavoro: un segmento e' 'fatto' solo se
    il file esiste, e' abbastanza grande e (se registrato) l'hash combacia.
    Interrompere e rilanciare riusa i segmenti pronti; regen(ids) ne forza
    la rigenerazione. Il progresso va al reporter del monitor live
    (progress_25d: campi frame/queue/workers, POST con token da ambiente).
    """

    def __init__(self, work_dir, key, segments):
        self.dir = Path(work_dir)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.key = key
        self.segments = list(segments)
        self.manifest_path = self.dir / f"queue-{key}.json"
        self.state = self._load()

    def seg_path(self, i):
        return self.dir / f"seg-{self.key}-{i:02d}.mp4"

    def _load(self):
        try:
            data = json.loads(self.manifest_path.read_text(encoding="utf-8"))
            if data.get("segments") == [list(s) for s in self.segments]:
                return data
        except Exception:
            pass
        return {"key": self.key,
                "segments": [list(s) for s in self.segments], "done": {}}

    def _save(self):
        tmp = self.manifest_path.with_suffix(".tmp.json")
        tmp.write_text(json.dumps(self.state, ensure_ascii=False, indent=1),
                       encoding="utf-8")
        os.replace(tmp, self.manifest_path)

    @staticmethod
    def _file_hash(path):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        return h.hexdigest()[:16]

    def is_done(self, i, min_bytes=10000):
        path = self.seg_path(i)
        if not path.exists() or path.stat().st_size <= min_bytes:
            return False
        recorded = self.state["done"].get(str(i), {})
        if recorded.get("hash"):
            return recorded["hash"] == self._file_hash(path)
        return True  # file legacy senza hash: vale la dimensione

    def pending(self, regen=()):
        regen = set(regen or ())
        return [i for i in range(len(self.segments))
                if i in regen or not self.is_done(i)]

    def mark_done(self, i, seconds=None):
        path = self.seg_path(i)
        self.state["done"][str(i)] = {
            "bytes": path.stat().st_size, "hash": self._file_hash(path),
            "seconds": round(seconds, 2) if seconds else None,
            "at": time.strftime("%Y-%m-%dT%H:%M:%S%z")}
        self._save()

    def run(self, job_for, workers=1, regen=(), reporter=None,
            total_frames=None, on_poll=None):
        """job_for(i) -> (callable_picklable, arg) oppure callable(i).

        Con workers>1 usa un Pool fork: job_for deve restituire funzioni
        importabili (es. film_25d._chunk_job). In seriale accetta closure.
        """
        todo = self.pending(regen)
        reused = len(self.segments) - len(todo)
        frames_done = sum(b - a for i, (a, b) in enumerate(self.segments)
                          if i not in todo)
        if reporter is not None:
            reporter.update(phase="render", frame=frames_done,
                            queue=len(todo), workers=workers,
                            message=f"Coda segmenti: {len(todo)} da renderizzare, "
                                    f"{reused} gia' pronti riusati", force=True)
        t0 = time.time()
        if todo and workers > 1 and len(todo) > 1:
            import multiprocessing as mp
            jobs = [job_for(i) for i in todo]
            with mp.get_context("fork").Pool(min(workers, len(todo))) as pool:
                results = [pool.apply_async(fn, (arg,)) for fn, arg in jobs]
                if on_poll is not None:
                    while not all(r.ready() for r in results):
                        on_poll()
                        time.sleep(0.5)
                for i, res in zip(todo, results):
                    res.get()
                    self.mark_done(i, time.time() - t0)
                    frames_done += self.segments[i][1] - self.segments[i][0]
                    if reporter is not None:
                        reporter.update(frame=frames_done,
                                        queue=len(todo) - todo.index(i) - 1,
                                        message=f"Segmento {i} pronto")
        else:
            for n, i in enumerate(todo):
                ts = time.time()
                job = job_for(i)
                if isinstance(job, tuple):
                    job[0](job[1])
                else:
                    job(i)
                self.mark_done(i, time.time() - ts)
                if on_poll is not None:
                    on_poll()  # anteprima monitor anche in seriale/1 worker
                frames_done += self.segments[i][1] - self.segments[i][0]
                if reporter is not None:
                    reporter.update(frame=frames_done,
                                    queue=len(todo) - n - 1,
                                    message=f"Segmento {i} pronto")
        return {"segments": len(self.segments), "rendered": len(todo),
                "reused": reused, "seconds": round(time.time() - t0, 2),
                "queue_file": str(self.manifest_path)}


# --------------------------------------------- pacchetti GPU esterne manuali

def export_external_package(p, out_dir, film=None):
    """Pacchetto shot per GPU esterna MANUALE (HF ZeroGPU Wan 2.2 e simili).

    Prepara prompt, frame iniziale/finale e istruzioni; NON chiama nessun
    servizio, non usa chiavi, non spende. Le clip restituite (shot-XX.mp4)
    si ricompongono con film_25d.composite_ai_clips / --composite.
    """
    if film is None:
        import film_25d as film
    p = film.validate_film(p)
    plan = film.film_plan(p)
    out = Path(out_dir)
    (out / "refs").mkdir(parents=True, exist_ok=True)
    data = film.export_shot_list(p, out)  # shotlist.json + refs centrali
    font = film._font_fn()
    pp = {**p, "_plan": plan}
    for shot, entry in zip(plan["shots"], data["shots"]):
        for label, tt in (("start", shot["at"] + 0.04),
                          ("end", shot["until"] - 0.04)):
            ref = out / "refs" / f"shot-{shot['index']:02d}-{label}.png"
            film.frame_film(pp, tt, font).save(ref)
            entry[f"reference_{label}"] = str(ref.relative_to(out))
        entry["wan22"] = {
            "modello": "Wan 2.2 (Hugging Face ZeroGPU, combo manuale)",
            "durata_s": shot["dur"], "fps": p["fps"],
            "formato": f"{p['width']}x{p['height']} verticale 9:16",
            "image_to_video": entry["reference_start"],
            "nota": "Un'azione leggibile, max due protagonisti attivi, "
                    "anatomia stabile, nessun testo a schermo.",
        }
        (out / f"shot-{shot['index']:02d}-prompt.txt").write_text(
            entry["prompt"] + "\n\nNegative: " + entry["negative_prompt"] + "\n",
            encoding="utf-8")
    manifest = {
        **data,
        "tipo": "pacchetto-gpu-esterna-manuale",
        "regole": ["Nessuna chiamata automatica: genera a mano, una clip per shot.",
                   "Zero spesa, nessun account o chiave nuova.",
                   "Salva le clip come shot-XX.mp4 in questa cartella.",
                   "Ricomponi: python3 studio/film_25d.py --composite QUESTA_CARTELLA "
                   "--out film.mp4 (gli shot mancanti usano il render procedurale)."],
        "rotte": {
            "huggingface_zerogpu_wan22": "manuale, quota gratuita ZeroGPU; "
                                         "prototipi in integrations/zerogpu restano spenti",
            "modal_gpu": "BLOCCATA senza metodo di pagamento (da non aggiungere); "
                         "Modal attuale = solo CPU",
            "cloudflare_workers_ai": "nessun modello video configurato; "
                                     "AION_AI_ENABLED=false; utile al massimo per "
                                     "keyframe immagine se Mirko lo riattiva",
            "muse_video": "combo manuale equivalente: stessi prompt e reference",
        },
    }
    (out / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "ISTRUZIONI.md").write_text(
        "# Pacchetto GPU esterna (manuale)\n\n" +
        "\n".join(f"- {r}" for r in manifest["regole"]) +
        "\n\nDettagli per shot in manifest.json e shot-XX-prompt.txt.\n",
        encoding="utf-8")
    return manifest


# ------------------------------------------- QA, budget, storage (dashboard)

def frame_quality_metrics(img):
    """Metriche immagine reali (numpy): luce, contrasto, colore, nitidezza.

    Punteggio euristico 0-100 per dashboard/trend, NON un giudizio
    estetico: penalizza frame neri/bruciati, piatti, desaturati, sfocati.
    """
    arr = np.asarray(img.convert("RGB")).astype(np.float32)
    lum = arr.mean(axis=2)
    mean_lum = float(lum.mean())
    contrast = float(lum.std())
    saturation = float((arr.max(axis=2) - arr.min(axis=2)).mean())
    black = float((lum < 12).mean())
    blown = float((lum > 245).mean())
    gx = np.abs(np.diff(lum, axis=1)).mean()
    gy = np.abs(np.diff(lum, axis=0)).mean()
    sharpness = float((gx + gy) / 2)
    score = 100.0
    score -= max(0.0, black - 0.25) * 120          # troppo nero
    score -= max(0.0, blown - 0.15) * 100          # bruciato
    score -= max(0.0, 45 - contrast) * 0.5         # piatto
    score -= max(0.0, 55 - saturation) * 0.3       # desaturato
    score -= max(0.0, 7.0 - sharpness) * 2.0       # sfocato
    if mean_lum < 35 or mean_lum > 225:
        score -= 12
    return {"score": round(max(0.0, min(100.0, score)), 1),
            "luminanza_media": round(mean_lum, 1),
            "contrasto": round(contrast, 1),
            "saturazione": round(saturation, 1),
            "frazione_nera": round(black, 3),
            "frazione_bruciata": round(blown, 3),
            "nitidezza": round(sharpness, 2)}


def _segment_midframe(seg_path):
    """Un frame centrale del segmento via ffmpeg (software vero), o None."""
    if not shutil.which("ffmpeg") or not Path(seg_path).exists():
        return None
    import io
    cmd = ["ffmpeg", "-v", "error", "-ss", "0.5", "-i", str(seg_path),
           "-frames:v", "1", "-vf", "scale=180:-2", "-f", "image2pipe",
           "-vcodec", "png", "-"]
    try:
        out = subprocess.run(cmd, capture_output=True, timeout=20).stdout
        return Image.open(io.BytesIO(out)).convert("RGB") if out else None
    except Exception:
        return None


def segment_qa(work_dir, key, segments):
    """QA per segmento + trend: scrive qa-<key>.json nella work dir.

    Dashboard data: score per segmento, media/minimo, trend rispetto
    alla QA precedente sullo stesso key (storico nel file, max 20).
    """
    work = Path(work_dir)
    queue = RenderQueue(work, key, segments)
    rows = []
    for i, (a, b) in enumerate(segments):
        img = _segment_midframe(queue.seg_path(i))
        row = {"segmento": i, "frame": [a, b],
               "bytes": queue.seg_path(i).stat().st_size
               if queue.seg_path(i).exists() else 0}
        row.update(frame_quality_metrics(img) if img is not None
                   else {"score": None, "errore": "frame non estratto"})
        rows.append(row)
    scores = [r["score"] for r in rows if r["score"] is not None]
    qa_path = work / f"qa-{key}.json"
    history = []
    try:
        history = json.loads(qa_path.read_text(encoding="utf-8")).get(
            "storico", [])
    except Exception:
        pass
    mean = round(sum(scores) / len(scores), 1) if scores else None
    trend = None
    if history and mean is not None and history[-1].get("media") is not None:
        trend = round(mean - history[-1]["media"], 1)
    result = {"key": key, "segmenti": rows, "media": mean,
              "minimo": min(scores) if scores else None,
              "trend_vs_precedente": trend,
              "at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
              "storico": (history + [{"media": mean,
                                       "at": time.strftime(
                                           "%Y-%m-%dT%H:%M:%S%z")}])[-20:]}
    try:
        qa_path.write_text(json.dumps(result, ensure_ascii=False, indent=1),
                           encoding="utf-8")
    except Exception:
        pass
    result["qa_file"] = str(qa_path)
    return result


def storage_budget(work_dir, budget_mb=512):
    """Uso disco della work dir render: segmenti, preview, manifesti."""
    work = Path(work_dir)
    groups = {"segmenti": 0, "preview_progresso": 0, "manifesti_qa": 0,
              "audio_concat": 0, "altro": 0}
    files = 0
    if work.exists():
        for f in work.rglob("*"):
            if not f.is_file():
                continue
            files += 1
            n = f.stat().st_size
            if f.name.startswith("seg-") and f.suffix == ".mp4":
                groups["segmenti"] += n
            elif f.name.startswith(("prog-", "prev-")) or ".tmp" in f.name:
                groups["preview_progresso"] += n
            elif f.name.startswith(("queue-", "qa-")):
                groups["manifesti_qa"] += n
            elif f.name.startswith(("audio-", "concat-")):
                groups["audio_concat"] += n
            else:
                groups["altro"] += n
    total = sum(groups.values())
    return {"work_dir": str(work), "files": files,
            "gruppi_mb": {k: round(v / 1048576, 2) for k, v in groups.items()},
            "totale_mb": round(total / 1048576, 2),
            "budget_mb": budget_mb,
            "oltre_budget": total > budget_mb * 1048576,
            "disco_libero_mb": round(shutil.disk_usage(
                work if work.exists() else ".").free / 1048576)}


def cleanup_intermediates(work_dir, budget_mb=512, dry_run=True,
                          keep_segments=True):
    """Pulizia sicura intermedi: solo prog-/prev-/tmp (e segmenti se chiesto).

    Mai fuori dalla work dir, mai file sconosciuti. dry_run=True di
    default: riporta cosa cancellerebbe senza toccare niente.
    """
    work = Path(work_dir).resolve()
    removed, freed = [], 0
    if work.exists():
        for f in sorted(work.iterdir()):
            if not f.is_file():
                continue
            disposable = (f.name.startswith(("prog-", "prev-"))
                          or ".tmp" in f.name
                          or (not keep_segments
                              and f.name.startswith("seg-")
                              and f.suffix == ".mp4"))
            if disposable:
                removed.append(f.name)
                freed += f.stat().st_size
                if not dry_run:
                    f.unlink()
    return {"dry_run": dry_run, "keep_segments": keep_segments,
            "rimossi": removed, "liberati_mb": round(freed / 1048576, 2),
            "storage": storage_budget(work, budget_mb)}


# fps di disegno misurati 2026-12-31 (720x1280, 1 worker, VM sotto carico
# coda): base prudente per le stime, non una promessa.
_MEASURED_FPS = {"draft": 12.0, "standard": 8.0, "premium": 2.5}


def render_budget(p, workers=1, quality="standard", caps=None,
                  smooth=False, budget_mb=512, work_dir=None):
    """Stima costo render + avvisi budget (RAM, worker, disco, profilo)."""
    caps = caps or detect_capabilities()
    frames = int(round(float(p.get("duration", 36)) * int(p.get("fps", 24))))
    scale = {"draft": 0.5, "standard": 1.0, "premium": 1.5}[quality]
    megapix = (p.get("width", 720) * scale) * (p.get("height", 1280) * scale) / 1e6
    fps_worker = _MEASURED_FPS[quality] * (0.92 / max(0.1, megapix)) ** 0.5
    workers = max(1, int(workers)) if str(workers).isdigit() else \
        caps["worker_consigliati"]
    est_s = frames / max(0.1, fps_worker * workers)
    if smooth:
        est_s *= 3.0  # minterpolate misurato: molto piu' lento dell'encode
    warnings = []
    avail = caps.get("ram_disponibile_mb") or 0
    if avail < 600:
        warnings.append(f"RAM disponibile bassa ({avail} MB): worker "
                        "consigliati " + str(caps["worker_consigliati"]))
    if workers > caps["worker_consigliati"]:
        warnings.append(f"worker {workers} sopra i consigliati "
                        f"({caps['worker_consigliati']}) per core/RAM")
    if quality == "premium":
        warnings.append("premium: supersampling primi piani + finish "
                        "ffmpeg, costo ~3x standard")
    if smooth:
        warnings.append("smooth/minterpolate: re-encode pesante, "
                        "stima triplicata")
    if work_dir:
        st = storage_budget(work_dir, budget_mb)
        if st["oltre_budget"]:
            warnings.append(f"work dir {st['totale_mb']} MB oltre budget "
                            f"{budget_mb} MB: cleanup_intermediates()")
        if st["disco_libero_mb"] < 1024:
            warnings.append(f"disco libero basso: {st['disco_libero_mb']} MB")
    return {"frames": frames, "quality": quality, "workers": workers,
            "fps_stimati_totali": round(fps_worker * workers, 2),
            "secondi_stimati": round(est_s),
            "base_stima": "fps misurati 720x1280 sotto carico coda, "
                          "scalati per megapixel e worker",
            "avvisi": warnings}


# ---------------------------------------------------------------- benchmark

def benchmark(frames=12, width=720, height=1280, film=None):
    """Misure oneste sul campione: frame, profili, cache, encode.

    Confronta il percorso attuale con se stesso (profili/worker/cache):
    il 'prima' storico e' nel documento docs/scheda-video-virtuale.md,
    misurato sul codice pre-layer con lo stesso campione.
    """
    if film is None:
        import film_25d as film
    import resource
    p = film.validate_film({"duration": 36, "width": width, "height": height,
                            "fps": 24})
    p["_plan"] = film.film_plan(p)
    font = film._font_fn()
    film.frame_film(p, 10.0, font)  # riscaldamento cache
    out = {"campione": f"{width}x{height}, frame da t=10s (battaglia), "
                        f"{frames} frame", "profili": {}}
    for profile in PROFILES:
        t0 = time.perf_counter()
        for i in range(frames):
            frame_at_profile(film, p, 10 + i / 24, font, profile)
        dt = time.perf_counter() - t0
        out["profili"][profile] = {"secondi": round(dt, 2),
                                   "fps_render": round(frames / dt, 2)}
    # Cache layer: stesso stack, uno strato cambia su tre.
    stack = LayerStack((width, height))
    bg = Image.new("RGBA", (width, height), (40, 60, 120, 255))
    mid = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    fg = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    for name, img in (("sfondo", bg), ("mezzo", mid), ("primo", fg)):
        stack.set_layer(name, img)
    stack.render()
    before = stack.recomputed
    fg2 = fg.copy()
    fg2.putpixel((10, 10), (255, 0, 0, 255))
    stack.set_layer("primo", fg2)
    stack.render()
    out["incrementale"] = {"strati_totali": 3,
                           "strati_ricomposti_cambio_primo_piano":
                               stack.recomputed - before}
    # Encode CPU: 24 frame raw gia' disegnati -> x264 veryfast.
    raw = film.frame_film(p, 10.0, font).tobytes()
    caps = detect_capabilities()
    for label, preset in (("veryfast", "veryfast"), ("faster", "faster")):
        cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", f"{width}x{height}", "-r", "24",
               "-i", "-"] + encoder_args(caps, threads=2, preset=preset) + \
              ["-f", "null", "-"]
        t0 = time.perf_counter()
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE,
                                stderr=subprocess.DEVNULL)
        for _ in range(24):
            proc.stdin.write(raw)
        proc.stdin.close()
        proc.wait()
        out.setdefault("encode_24_frame_s", {})[label] = round(
            time.perf_counter() - t0, 2)
    out["encoder"] = caps["encoder_scelto"]
    out["ram_picco_mb"] = round(
        resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024)
    out["capacita"] = {k: caps[k] for k in
                       ("cpu_core", "ram_disponibile_mb", "gpu_reale",
                        "worker_consigliati")}
    return out


def status_text(caps):
    lines = ["=== Scheda video virtuale AION ===", caps["verdetto_it"], ""]
    lines.append(f"GPU NVIDIA: {'si: ' + str(caps['nvidia']['nome']) if caps['nvidia']['presente'] else 'no'}")
    lines.append(f"Device /dev/dri: {caps['dev_dri'] or 'nessuno'}")
    lines.append(f"VAAPI encode: {'si' if caps['vaapi_encode'] else 'no'}")
    m = caps["mesa_software"]
    lines.append(f"Mesa software (swrast/llvmpipe): driver={'si' if m['driver_swrast_llvmpipe'] else 'no'}, "
                 f"EGL={'si' if m['libEGL'] else 'no'}, PyOpenGL={'si' if m['pyopengl'] else 'no'} "
                 f"-> OpenGL software da Python: {'usabile' if m['opengl_software_usabile_da_python'] else 'NON usabile senza installazioni'}")
    lines.append(f"Vulkan ICD: {m['vulkan_icd'] or 'nessuno'}; SwiftShader: {'si' if m['swiftshader'] else 'no'}")
    lines.append(f"ffmpeg elenca: {', '.join(caps['ffmpeg_encoder_elencati'])} "
                 "(elencato non vuol dire vivo: serve il device)")
    lines.append(f"Encoder scelto: {caps['encoder_scelto']}"
                 f"{' hardware' if caps['encoder_hardware'] else ' CPU'}")
    lines.append("")
    lines.append("GPU esterne (solo manuali, zero spesa):")
    for k, v in caps["esterne_manuali"].items():
        lines.append(f"  - {k}: {v}")
    return "\n".join(lines)


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="Scheda video virtuale AION")
    ap.add_argument("--gpu-status", action="store_true")
    ap.add_argument("--probe", action="store_true",
                    help="prova reale dell'encoder hardware candidato")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--benchmark", action="store_true")
    ap.add_argument("--software-bridges", action="store_true",
                    help="software libero running vs contratto, gate RAM")
    ap.add_argument("--storage", metavar="DIR",
                    help="budget storage work dir render")
    ap.add_argument("--cleanup", metavar="DIR",
                    help="pulizia intermedi (dry-run salvo --apply)")
    ap.add_argument("--apply", action="store_true")
    ap.add_argument("--budget-mb", type=int, default=512)
    ap.add_argument("--render-budget", action="store_true",
                    help="stima costo/avvisi per --duration")
    ap.add_argument("--frames", type=int, default=12)
    ap.add_argument("--json-out")
    ap.add_argument("--export-package", metavar="DIR")
    ap.add_argument("--duration", type=float, default=36)
    args = ap.parse_args(argv)
    if args.export_package:
        manifest = export_external_package({"duration": args.duration},
                                           args.export_package)
        print(json.dumps({"pacchetto": args.export_package,
                          "shot": len(manifest["shots"])}, ensure_ascii=False))
        return 0
    if args.benchmark:
        result = benchmark(frames=max(2, args.frames))
        text = json.dumps(result, ensure_ascii=False, indent=2)
        if args.json_out:
            Path(args.json_out).write_text(text, encoding="utf-8")
        print(text)
        return 0
    if args.storage:
        print(json.dumps(storage_budget(args.storage, args.budget_mb),
                         ensure_ascii=False, indent=2)); return 0
    if args.cleanup:
        print(json.dumps(cleanup_intermediates(
            args.cleanup, args.budget_mb, dry_run=not args.apply),
            ensure_ascii=False, indent=2)); return 0
    if args.render_budget:
        print(json.dumps(render_budget(
            {"duration": args.duration, "fps": 24, "width": 720,
             "height": 1280}, workers=0), ensure_ascii=False, indent=2))
        return 0
    if args.software_bridges:
        print(json.dumps(software_bridges(), ensure_ascii=False, indent=2))
        return 0
    caps = detect_capabilities(probe=args.probe)
    print(json.dumps(caps, ensure_ascii=False, indent=2) if args.json
          else status_text(caps))
    return 0


if __name__ == "__main__":
    sys.exit(main())
