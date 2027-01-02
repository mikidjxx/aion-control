"""AION RAM optimizer + nuovi nodi software/AI/GPU gratuiti (batch 3).

Problema reale misurato 2027-01-02: VM 7.8 GiB, 7.3 GiB usati, 544 MiB
disponibili. Causa: un solo ffmpeg con 9 input e 9 minterpolate in parallelo
nello stesso filtergraph (RSS 3.1 GiB). Regola nuova: mai piu' di un
minterpolate alla volta, segmenti processati in sequenza su file intermedi,
thread cappati, budget RAM esplicito prima di lanciare qualsiasi job pesante.
"""
from __future__ import annotations

import os
from collections import OrderedDict

# Stime RSS misurate/osservate in VM (MiB) per tipo di job a 720x1280.
JOB_RSS_MIB = {
    "minterpolate-720x1280": 900,
    "minterpolate-480x832": 450,
    "x264-medium-720x1280": 700,
    "x264-fast-720x1280": 450,
    "godot-movie-720x1280": 600,
    "blender-cycles-cpu": 1500,
    "ort-inference-cpu": 250,
    "pil-composite-720x1280": 350,
    "ffmpeg-xfade-only": 400,
}

RESERVE_MIB = 1200  # daemon + sistema + margine anti-OOM


def meminfo() -> dict:
    out = {}
    try:
        with open("/proc/meminfo") as fh:
            for line in fh:
                k, _, rest = line.partition(":")
                out[k.strip()] = int(rest.split()[0]) // 1024  # MiB
    except OSError:
        pass
    return {"total_mib": out.get("MemTotal", 0),
            "available_mib": out.get("MemAvailable", 0),
            "swap_free_mib": out.get("SwapFree", 0)}


def plan_parallelism(job: str, total_mib: int | None = None,
                     available_mib: int | None = None) -> dict:
    """Quanti job di questo tipo possono girare insieme senza OOM."""
    info = meminfo()
    total = total_mib if total_mib is not None else info["total_mib"]
    avail = available_mib if available_mib is not None else info["available_mib"]
    rss = JOB_RSS_MIB[job]
    budget = max(0, min(total - RESERVE_MIB, avail + rss))  # il job stesso conta
    parallel = max(1, budget // rss) if budget >= rss else 0
    # Regola dura AION: minterpolate sempre 1 alla volta, anche con RAM libera,
    # perche' e' CPU-bound e il parallelismo esplode RSS senza guadagno.
    if job.startswith("minterpolate"):
        parallel = min(parallel, 1)
    threads = 4 if parallel <= 1 else max(1, 4 // parallel)
    return {"job": job, "rss_mib": rss, "budget_mib": budget,
            "max_parallel": parallel, "threads_per_job": threads,
            "sequential": parallel <= 1,
            "ok": parallel >= 1,
            "reason_it": ("sequenziale obbligatorio (minterpolate)" if job.startswith("minterpolate")
                          else "budget RAM" if parallel <= 1 else "parallelismo entro budget")}


def sequential_segment_commands(segments: list[str], workdir: str,
                                width: int = 720, height: int = 1280,
                                fps: int = 60, threads: int = 2) -> list[list[str]]:
    """Un comando ffmpeg per segmento (minterpolate singolo), poi concat.

    Sostituisce il filtergraph unico con N minterpolate paralleli che ha
    portato la VM a 544 MiB disponibili.
    """
    cmds = []
    for i, seg in enumerate(segments):
        out = os.path.join(workdir, f"seg{i:02d}-60fps.mp4")
        cmds.append([
            "ffmpeg", "-y", "-v", "error", "-threads", str(threads),
            "-filter_threads", "1", "-i", seg,
            "-vf", (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
                    f"crop={width}:{height},"
                    f"minterpolate=fps={fps}:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1,"
                    "format=yuv420p"),
            "-c:v", "libx264", "-preset", "fast", "-crf", "18",
            "-x264-params", f"threads={threads}", "-an", out])
    return cmds


def rss_guard(pid_rss_mib: int, limit_mib: int) -> dict:
    return {"ok": pid_rss_mib <= limit_mib,
            "action": "continua" if pid_rss_mib <= limit_mib else "pausa-e-serializza",
            "rss_mib": pid_rss_mib, "limit_mib": limit_mib}


class ByteLRU:
    """Cache layer/asset con tetto in byte, non in numero di elementi."""

    def __init__(self, max_bytes: int):
        self.max_bytes = max_bytes
        self._d: OrderedDict[str, bytes] = OrderedDict()
        self._size = 0

    def put(self, key: str, data: bytes) -> bool:
        if len(data) > self.max_bytes:
            return False
        if key in self._d:
            self._size -= len(self._d.pop(key))
        while self._size + len(data) > self.max_bytes:
            _, old = self._d.popitem(last=False)
            self._size -= len(old)
        self._d[key] = data
        self._size += len(data)
        return True

    def get(self, key: str) -> bytes | None:
        if key not in self._d:
            return None
        self._d.move_to_end(key)
        return self._d[key]

    @property
    def size_bytes(self) -> int:
        return self._size


# --- Nuovi nodi batch 3: software/AI locale + GPU trial onesti -------------
NEW_NODES = [
    {"id": "onnxruntime-cpu", "kind": "ai-locale", "status": "attivo-verificato",
     "license": "MIT", "cost": 0, "ram_mib": 250,
     "use_it": "inferenza CPU modelli ONNX (upscale/QA/segmentazione) senza torch",
     "guard_it": "solo CPUExecutionProvider in VM; modelli con licenza commerciale"},
    {"id": "openvino-cpu", "kind": "ai-locale", "status": "da-installare",
     "license": "Apache-2.0", "cost": 0, "ram_mib": 400,
     "use_it": "quantizzazione INT8/INT4 e inferenza Intel CPU/iGPU/NPU (PC Mirko)",
     "guard_it": "installare solo se ORT non basta; wheel pesante"},
    {"id": "ncnn-vulkan", "kind": "ai-locale", "status": "da-installare",
     "license": "BSD-3-Clause", "cost": 0, "ram_mib": 200,
     "use_it": "RIFE/Real-ESRGAN leggeri via Vulkan su GPU integrata PC",
     "guard_it": "serve GPU/Vulkan reale: non in VM"},
    {"id": "llama-cpp-locale", "kind": "ai-locale", "status": "da-installare",
     "license": "MIT", "cost": 0, "ram_mib": 2500,
     "use_it": "LLM locale quantizzato GGUF per storyboard/metadata offline",
     "guard_it": "modello <=3B Q4 in VM (RAM); mai insieme a render pesante"},
    {"id": "sherpa-onnx", "kind": "ai-locale", "status": "da-installare",
     "license": "Apache-2.0", "cost": 0, "ram_mib": 300,
     "use_it": "TTS/ASR offline leggero su ORT, voci inglesi di riserva",
     "guard_it": "voci/modelli con licenza commerciale verificata"},
    {"id": "render-network-blender", "kind": "gpu-trial", "status": "manuale-da-verificare",
     "license": "crediti una tantum", "cost": 0, "ram_mib": 0,
     "use_it": "Blender Cycles su GPU decentralizzate, crediti gratis nuovi utenti Blender (50-100 EUR riportati)",
     "guard_it": "verificare saldo reale dopo signup; MAI comprare crediti/carta; scene cifrate non riscaricabili: backup locale"},
    {"id": "akash-trial", "kind": "gpu-trial", "status": "quarantena",
     "license": "trial $1/30gg no carta", "cost": 0, "ram_mib": 0,
     "use_it": "deploy Docker CPU trial",
     "guard_it": "onboarding ufficiale: trial CPU-only, GPU richiede crediti oltre trial/carta -> NON conta come GPU gratis"},
    {"id": "molab-notebook", "kind": "gpu-manuale", "status": "manuale",
     "license": "free notebook", "cost": 0, "ram_mib": 0,
     "use_it": "notebook con GPU/RAM ampia per esperimenti Wan/LTX",
     "guard_it": "quota/commerciale non garantiti: solo test finche' non verificato"},
    {"id": "paperspace-gradient-free", "kind": "gpu-manuale", "status": "manuale",
     "license": "free tier progetti pubblici", "cost": 0, "ram_mib": 0,
     "use_it": "GPU free tier notebook (M4000) progetti pubblici",
     "guard_it": "progetti pubblici: niente asset privati; commerciale da verificare"},
]


def node_guard(node_id: str, *, spend: float = 0.0, card: bool = False) -> dict:
    node = next((n for n in NEW_NODES if n["id"] == node_id), None)
    if node is None:
        return {"ok": False, "reason_it": "nodo sconosciuto"}
    if spend > 0 or card:
        return {"ok": False, "reason_it": "zero spese: niente carta/acquisti"}
    if node["status"] == "quarantena":
        return {"ok": False, "reason_it": node["guard_it"]}
    return {"ok": True, "status": node["status"], "reason_it": node["guard_it"]}
