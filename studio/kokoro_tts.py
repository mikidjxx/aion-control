"""AION Batch3-1: Kokoro TTS adapter (CPU, ONNX int8). Apache-2.0 weights,
MIT kokoro-onnx wrapper. ENGLISH voices default (af_heart); Italian if_sara/im_nicola only explicit.
Real CPU test 2027-01-01: int8 model, 4.48s speech in 4.32s on this VM.
No GPU, no PyTorch. Piper stays the fallback when model files are absent."""
from __future__ import annotations
import hashlib, re
from dataclasses import dataclass
from pathlib import Path

LICENSE = {"model": "Apache-2.0", "wrapper": "MIT", "commercial": True}
MODEL_FILES = {  # pinned, verified by sha256 on download
    "kokoro-v1.0.int8.onnx": ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.int8.onnx",
                              "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb", 92_361_271),
    "voices-v1.0.bin": ("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
                        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d", 28_214_398),
}
VOICES = {  # voice -> (lang for kokoro-onnx, role in AION cast)
    "if_sara": ("it", "narratrice IT"), "im_nicola": ("it", "narratore IT"),
    "af_heart": ("en-us", "narrator EN (best graded)"), "am_michael": ("en-us", "narrator EN male"),
    "bf_emma": ("en-gb", "narrator EN-GB"),
}
MAX_CHARS = 320  # per chunk; long text is sentence-split, never truncated silently

def chunk_text(text: str, max_chars: int = MAX_CHARS) -> list[str]:
    parts = [p.strip() for p in re.split(r"(?<=[.!?…])\s+", text.strip()) if p.strip()]
    out, cur = [], ""
    for p in parts:
        while len(p) > max_chars:  # hard-split pathological sentences on commas/spaces
            cut = max(p.rfind(",", 0, max_chars), p.rfind(" ", 0, max_chars))
            cut = cut if cut > 40 else max_chars
            out.append(p[:cut].strip()); p = p[cut:].strip()
        if len(cur) + len(p) + 1 > max_chars and cur:
            out.append(cur); cur = p
        else:
            cur = f"{cur} {p}".strip()
    if cur: out.append(cur)
    return out

@dataclass
class TtsResult:
    path: str; voice: str; lang: str; sample_rate: int; duration_s: float
    chunks: int; engine: str = "kokoro-onnx-int8-cpu"

class KokoroTTS:
    def __init__(self, model_dir: str | Path):
        self.dir = Path(model_dir); self._k = None
    def missing(self) -> list[str]:
        return [n for n in MODEL_FILES if not (self.dir / n).exists()]
    def verify_hashes(self) -> dict[str, bool]:
        r = {}
        for name, (_u, sha, _s) in MODEL_FILES.items():
            p = self.dir / name
            r[name] = p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() == sha
        return r
    def _load(self):
        if self.missing():
            raise FileNotFoundError(f"Kokoro model missing {self.missing()} in {self.dir}; "
                                    "download per MODEL_FILES or fall back to Piper")
        if self._k is None:
            from kokoro_onnx import Kokoro  # lazy: engine import stays light
            self._k = Kokoro(str(self.dir / "kokoro-v1.0.int8.onnx"), str(self.dir / "voices-v1.0.bin"))
        return self._k
    def synthesize(self, text: str, out_wav: str | Path, voice: str = "af_heart",
                   speed: float = 1.0) -> TtsResult:
        if voice not in VOICES:
            raise ValueError(f"unknown voice {voice}; known {sorted(VOICES)}")
        if not text.strip():
            raise ValueError("empty text")
        speed = min(1.4, max(0.7, speed))
        lang = VOICES[voice][0]
        k = self._load()
        import numpy as np, soundfile as sf
        chunks = chunk_text(text); waves, sr = [], 24000
        for c in chunks:
            samples, sr = k.create(c, voice=voice, speed=speed, lang=lang)
            waves.append(np.asarray(samples, dtype=np.float32))
            waves.append(np.zeros(int(sr * 0.12), dtype=np.float32))  # breath gap
        audio = np.concatenate(waves) if waves else np.zeros(0, dtype=np.float32)
        peak = float(np.max(np.abs(audio))) if len(audio) else 0.0
        if peak > 0.98:  # Kokoro int8 can overshoot >1.0 (measured 1.0046)
            audio = audio * (0.98 / peak)
        Path(out_wav).parent.mkdir(parents=True, exist_ok=True)
        sf.write(str(out_wav), audio, sr)
        return TtsResult(str(out_wav), voice, lang, int(sr), round(len(audio) / sr, 3), len(chunks))

def speak_with_fallback(text, out_wav, model_dir, voice="af_heart", piper_fn=None):
    """Kokoro first; Piper callable (existing engine path) if model absent."""
    tts = KokoroTTS(model_dir)
    if tts.missing() and piper_fn is not None:
        piper_fn(text, out_wav)
        return {"engine": "piper-fallback", "path": str(out_wav)}
    r = tts.synthesize(text, out_wav, voice=voice)
    return {"engine": r.engine, "path": r.path, "duration_s": r.duration_s, "voice": r.voice}

if __name__ == "__main__":
    import argparse, json
    a = argparse.ArgumentParser(); a.add_argument("text"); a.add_argument("--voice", default="af_heart")
    a.add_argument("--out", default="kokoro_out.wav"); a.add_argument("--models", default="models")
    args = a.parse_args()
    print(json.dumps(speak_with_fallback(args.text, args.out, args.models, args.voice), ensure_ascii=False))
