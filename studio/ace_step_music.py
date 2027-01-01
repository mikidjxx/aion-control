"""AION Batch3-2: ACE-Step music node + audio finishing (-14 LUFS).
ACE-Step v1 code+weights Apache-2.0; 1.5 MIT (verify checkpoint card before
commercial ship; LoRA checkpoints may be OpenRAIL -> blocked by gate).
MusicGen/MMAudio weights CC-BY-NC -> hard-blocked. No GPU on this VM and HF
ZeroGPU quota ~exhausted, Kaggle account too new: node therefore ships as
quota-guarded HF-Space client + Kaggle job package, dry-run by default.
Finishing (loudnorm) is local, real, and measured in the proof."""
from __future__ import annotations
import json, re, subprocess, time
from dataclasses import dataclass, field
from pathlib import Path

BLOCKED = {"musicgen": "CC-BY-NC weights", "mmaudio": "CC-BY-NC weights",
           "audiocraft": "CC-BY-NC weights"}
ALLOWED_CHECKPOINTS = {  # name -> (license, commercial)
    "ACE-Step-v1-3.5B": ("Apache-2.0", True),
    "Ace-Step1.5-turbo": ("MIT (card; re-verify at download)", True),
    "Ace-Step1.5-base": ("MIT (card; re-verify at download)", True),
}
TARGET_LUFS, TARGET_TP, TARGET_LRA = -14.0, -1.5, 11.0  # YouTube/TikTok/IG

def license_gate(checkpoint: str) -> dict:
    low = checkpoint.lower()
    for bad, why in BLOCKED.items():
        if bad in low:
            return {"allowed": False, "reason": f"{bad}: {why}, non-commercial"}
    if "lora" in low or "openrail" in low:
        return {"allowed": False, "reason": "LoRA/OpenRAIL checkpoint: use-restricted, blocked"}
    for name, (lic, comm) in ALLOWED_CHECKPOINTS.items():
        if name.lower() in low:
            return {"allowed": comm, "license": lic, "checkpoint": name}
    return {"allowed": False, "reason": f"unknown checkpoint {checkpoint}: verify license first"}

@dataclass
class MusicJob:
    tags: str                       # style prompt, e.g. "cartoon orchestral, playful, 140 bpm"
    lyrics: str = "[inst]"
    duration_s: int = 30
    checkpoint: str = "ACE-Step-v1-3.5B"
    seed: int = 42
    def validate(self):
        g = license_gate(self.checkpoint)
        if not g["allowed"]:
            raise ValueError(g["reason"])
        if not (10 <= self.duration_s <= 240):
            raise ValueError("duration_s must be 10..240 (shorts: 15-60 typical)")
        if len(self.tags) < 8:
            raise ValueError("tags too vague: genre + mood + tempo/instruments")
        return g
    def payload(self) -> dict:
        self.validate()
        return {"checkpoint": self.checkpoint, "tags": self.tags, "lyrics": self.lyrics,
                "duration_s": self.duration_s, "seed": self.seed,
                "format": "wav", "finish": {"lufs": TARGET_LUFS, "tp": TARGET_TP}}

class QuotaGuard:
    """Ledger so a shared/exhausted free quota is never hammered blindly."""
    def __init__(self, ledger: str | Path, daily_cap: int = 4, cooldown_s: int = 900):
        self.path = Path(ledger); self.daily_cap = daily_cap; self.cooldown_s = cooldown_s
    def _load(self):
        return json.loads(self.path.read_text()) if self.path.exists() else {"runs": []}
    def check(self, now: float | None = None) -> dict:
        now = now or time.time(); runs = self._load()["runs"]
        today = [r for r in runs if now - r < 86400]
        if len(today) >= self.daily_cap:
            return {"allowed": False, "reason": f"daily cap {self.daily_cap} reached; use Kaggle package or wait"}
        if runs and now - max(runs) < self.cooldown_s:
            return {"allowed": False, "reason": f"cooldown {self.cooldown_s}s (ZeroGPU quota protection)"}
        return {"allowed": True, "used_today": len(today), "cap": self.daily_cap}
    def record(self, now: float | None = None):
        d = self._load(); d["runs"].append(now or time.time())
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(d))

def kaggle_package(job: MusicJob, out_dir: str | Path) -> dict:
    """Self-contained GPU job to run when Kaggle account matures / on Mirko PC."""
    job.validate(); out = Path(out_dir); out.mkdir(parents=True, exist_ok=True)
    (out / "kernel-metadata.json").write_text(json.dumps({
        "id": "aion/ace-step-music", "title": "AION ACE-Step music", "code_file": "run_ace.py",
        "language": "python", "kernel_type": "script", "is_private": True,
        "enable_gpu": True, "enable_internet": True}, indent=2))
    (out / "job.json").write_text(json.dumps(job.payload(), indent=2))
    (out / "run_ace.py").write_text(
        '"""Run on Kaggle GPU (T4) or local CUDA PC. NOT run on the AION VM (no GPU)."""\n'
        "import json, subprocess, sys\n"
        "job = json.load(open('job.json'))\n"
        "subprocess.check_call([sys.executable,'-m','pip','install','-q','ace-step'])\n"
        "# ACE-Step v1 CLI/API: tags + lyrics + duration -> wav; then AION loudnorm -14 LUFS\n"
        "from acestep.pipeline_ace_step import ACEStepPipeline\n"
        "pipe = ACEStepPipeline(checkpoint_dir=None, dtype='bfloat16')\n"
        "pipe(format='wav', audio_duration=job['duration_s'], prompt=job['tags'],\n"
        "     lyrics=job['lyrics'], infer_step=60, guidance_scale=15.0,\n"
        "     manual_seeds=str(job['seed']), save_path='ace_out.wav')\n"
        "print('saved ace_out.wav -> download, then studio.ace_step_music.finish_audio()')\n")
    return {"dir": str(out), "files": sorted(p.name for p in out.iterdir()),
            "backend": "kaggle-gpu-package", "executed": False}

def hf_space_request(job: MusicJob, guard: QuotaGuard, dry_run: bool = True) -> dict:
    """HF Space path. Dry-run default: quota ~exhausted, never fire blind."""
    job.validate(); q = guard.check()
    if not q["allowed"]:
        return {"status": "quota-blocked", **q, "fallback": "kaggle_package()"}
    if dry_run:
        return {"status": "dry-run", "payload": job.payload(), "quota": q,
                "note": "set dry_run=False only with fresh ZeroGPU quota"}
    raise RuntimeError("live HF call intentionally not wired until quota verified; use package")

# --- audio finishing: real, local, measured -------------------------------
def _ffmpeg(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", *args], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr[-800:])
    return r.stderr

def measure_lufs(path: str | Path) -> dict:
    err = _ffmpeg(["-i", str(path), "-af",
                   f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
                   "-f", "null", "-"])
    m = re.search(r"\{\s*\"input_i\".*?\}", err, re.S)
    if not m:
        raise RuntimeError("loudnorm measurement not found")
    d = json.loads(m.group(0))
    return {"integrated_lufs": float(d["input_i"]), "true_peak": float(d["input_tp"]),
            "lra": float(d["input_lra"]), "threshold": float(d["input_thresh"])}

def finish_audio(src: str | Path, dst: str | Path) -> dict:
    """Two-pass loudnorm to -14 LUFS / -1.5 TP (platform target), verified."""
    before = measure_lufs(src)
    err = _ffmpeg(["-i", str(src), "-af",
                   f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA={TARGET_LRA}:print_format=json",
                   "-f", "null", "-"])
    d = json.loads(re.search(r"\{\s*\"input_i\".*?\}", err, re.S).group(0))
    filt = (f"loudnorm=I={TARGET_LUFS}:TP={TARGET_TP}:LRA={TARGET_LRA}"
            f":measured_I={d['input_i']}:measured_TP={d['input_tp']}"
            f":measured_LRA={d['input_lra']}:measured_thresh={d['input_thresh']}"
            f":offset={d['target_offset']}:linear=true")
    Path(dst).parent.mkdir(parents=True, exist_ok=True)
    _ffmpeg(["-y", "-i", str(src), "-af", filt, "-ar", "48000", str(dst)])
    after = measure_lufs(dst)
    return {"before": before, "after": after, "target_lufs": TARGET_LUFS,
            "within_1_lu": abs(after["integrated_lufs"] - TARGET_LUFS) <= 1.0, "out": str(dst)}
